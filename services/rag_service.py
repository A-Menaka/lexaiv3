"""
RAG retrieval service powered by InLegalBERT + FAISS.
"""

from __future__ import annotations

import hashlib
import json
import os
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import faiss
import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

MODEL_NAME = "law-ai/InLegalBERT"
LEGAL_DOCS_DIR = Path("data") / "legal_docs"
INDEX_CACHE_DIR = Path("data") / ".legal_index_cache"
# Files matched by name only (any subfolder): not indexed as law text.
SKIP_INDEX_FILENAMES = frozenset({"sources.txt", "readme.txt"})
CHUNK_SIZE = 400
CHUNK_OVERLAP = 60
TOP_K = 3


@dataclass(frozen=True)
class RetrievalResult:
    """Single retrieval match."""

    text: str
    score: float
    source: str


class LegalRAGService:
    """
    Singleton-style retrieval service.
    Loads model and FAISS index once and reuses for all queries.
    """

    _instance: LegalRAGService | None = None

    def __init__(self) -> None:
        self._tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        self._model = AutoModel.from_pretrained(MODEL_NAME)
        self._model.eval()
        self._index: faiss.IndexFlatIP | None = None
        self._chunks: list[str] = []
        self._sources: list[str] = []
        self._build_index()

    @classmethod
    def get_instance(cls) -> LegalRAGService:
        """Return one shared service instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_legal_embedding(self, text: str) -> np.ndarray:
        """
        Generate a single normalized embedding for legal text.
        Uses attention-mask mean pooling with no gradients.
        """
        cleaned = (text or "").strip()
        if not cleaned:
            raise ValueError("Input text is empty for embedding.")

        encoded = self._tokenizer(
            cleaned,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True,
        )

        with torch.no_grad():
            output = self._model(**encoded)
            token_embeddings = output.last_hidden_state
            attention_mask = encoded["attention_mask"].unsqueeze(-1).expand(token_embeddings.shape)
            masked_embeddings = token_embeddings * attention_mask
            pooled = masked_embeddings.sum(dim=1) / attention_mask.sum(dim=1).clamp(min=1)

        vector = pooled.squeeze(0).detach().cpu().numpy().astype("float32")
        norm = np.linalg.norm(vector)
        if norm == 0:
            raise ValueError("Generated zero-norm embedding.")
        return vector / norm

    def retrieve_relevant_laws(self, query: str, top_k: int = TOP_K) -> list[RetrievalResult]:
        """
        Retrieve top-k relevant legal chunks for the user query.
        Returns an empty list if index is not available.
        """
        if self._index is None or self._index.ntotal == 0 or not self._chunks:
            return []

        query_vector = self.get_legal_embedding(query).reshape(1, -1)
        scores, indices = self._index.search(query_vector, top_k)

        matches: list[RetrievalResult] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self._chunks):
                continue
            matches.append(
                RetrievalResult(
                    text=self._chunks[idx],
                    score=float(score),
                    source=self._sources[idx],
                )
            )
        return matches

    def _build_index(self) -> None:
        """Load docs, split into chunks, embed, and build FAISS index once."""
        if not LEGAL_DOCS_DIR.exists():
            return

        files = _list_statute_files()
        if not files:
            return

        fingerprint = _fingerprint(files)
        force = os.environ.get("LEXAI_FORCE_REBUILD_INDEX", "").strip().lower() in (
            "1",
            "true",
            "yes",
        )
        if not force and self._try_load_cache(fingerprint):
            return

        self._chunks = []
        self._sources = []
        for file_path in files:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            for chunk in _split_text(content):
                self._chunks.append(chunk)
                self._sources.append(str(file_path))

        if not self._chunks:
            return

        vectors: list[np.ndarray] = []
        kept_chunks: list[str] = []
        kept_sources: list[str] = []
        for chunk, source in zip(self._chunks, self._sources):
            try:
                vectors.append(self.get_legal_embedding(chunk))
                kept_chunks.append(chunk)
                kept_sources.append(source)
            except Exception:
                continue

        if not vectors:
            self._chunks = []
            self._sources = []
            return

        matrix = np.vstack(vectors).astype("float32")
        self._chunks = kept_chunks
        self._sources = kept_sources
        self._index = faiss.IndexFlatIP(matrix.shape[1])
        self._index.add(matrix)
        _save_index_cache(fingerprint, self._index, self._chunks, self._sources)

    def _try_load_cache(self, fingerprint: str) -> bool:
        """Load persisted FAISS + chunk metadata if manifest matches."""
        manifest_path = INDEX_CACHE_DIR / "manifest.json"
        index_path = INDEX_CACHE_DIR / "index.faiss"
        meta_path = INDEX_CACHE_DIR / "chunks.pkl"
        if not manifest_path.is_file() or not index_path.is_file() or not meta_path.is_file():
            return False
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False
        expected = _manifest_payload(fingerprint)
        if manifest != expected:
            return False
        try:
            index = faiss.read_index(str(index_path))
            with meta_path.open("rb") as f:
                chunks, sources = pickle.load(f)
        except Exception:
            return False
        if index.ntotal != len(chunks) or len(chunks) != len(sources):
            return False
        self._index = index
        self._chunks = chunks
        self._sources = sources
        return True


def _list_statute_files() -> list[Path]:
    """All statute text files under legal_docs (recursive), excluding helper filenames."""
    raw = list(LEGAL_DOCS_DIR.rglob("*.txt")) + list(LEGAL_DOCS_DIR.rglob("*.md"))
    out: list[Path] = []
    for p in raw:
        if ".legal_index_cache" in p.parts:
            continue
        if p.name.lower() in SKIP_INDEX_FILENAMES:
            continue
        out.append(p)
    return sorted(out, key=lambda x: str(x).lower())


def _fingerprint(files: list[Path]) -> str:
    """Hash of paths + mtimes + sizes so edits invalidate the cache."""
    h = hashlib.sha256()
    for p in files:
        try:
            st = p.stat()
            h.update(f"{p.as_posix()}:{st.st_mtime_ns}:{st.st_size}\n".encode())
        except OSError:
            continue
    return h.hexdigest()


def _manifest_payload(fingerprint: str) -> dict[str, object]:
    return {
        "chunk_overlap": CHUNK_OVERLAP,
        "chunk_size": CHUNK_SIZE,
        "fingerprint": fingerprint,
        "model_name": MODEL_NAME,
    }


def _save_index_cache(
    fingerprint: str,
    index: faiss.Index,
    chunks: list[str],
    sources: list[str],
) -> None:
    try:
        INDEX_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        faiss.write_index(index, str(INDEX_CACHE_DIR / "index.faiss"))
        with (INDEX_CACHE_DIR / "chunks.pkl").open("wb") as f:
            pickle.dump((chunks, sources), f, protocol=pickle.HIGHEST_PROTOCOL)
        (INDEX_CACHE_DIR / "manifest.json").write_text(
            json.dumps(_manifest_payload(fingerprint), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    except OSError:
        pass


def retrieve_relevant_laws(query: str, top_k: int = TOP_K) -> list[RetrievalResult]:
    """Public retrieval API used by llm_service."""
    service = LegalRAGService.get_instance()
    return service.retrieve_relevant_laws(query=query, top_k=top_k)


def _split_text(text: str) -> Iterable[str]:
    """Chunk text into overlapping segments for retrieval."""
    stripped = (text or "").strip()
    if not stripped:
        return []

    chunks: list[str] = []
    start = 0
    text_len = len(stripped)
    while start < text_len:
        end = min(start + CHUNK_SIZE, text_len)
        chunk = stripped[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= text_len:
            break
        start = max(0, end - CHUNK_OVERLAP)
    return chunks
