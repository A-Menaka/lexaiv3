"""
Shared helper utilities.
"""

from pathlib import Path

from langchain_community.vectorstores import FAISS


def ensure_directory(path: Path) -> None:
    """Create directory if it does not already exist."""
    path.mkdir(parents=True, exist_ok=True)


def create_empty_faiss_store(embedding_function) -> FAISS:
    """
    Placeholder utility for future RAG support.
    """
    return FAISS.from_texts(["LexAI bootstrap document"], embedding_function)
