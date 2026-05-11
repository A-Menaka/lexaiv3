# LexAI Chat Notes

## Transcript Link
- [LexAI RAG Upgrade Chat](df614064-9b34-405f-a1b7-c9a389859a7b)

## What We Built
- Kept existing FastAPI routes and Streamlit UI unchanged.
- Added legal-domain RAG retrieval using InLegalBERT (`law-ai/InLegalBERT`) + FAISS.
- Preserved Ollama (`llama3`) as the final response generator.
- Added resilient fallback behavior so users still get structured guidance when Ollama fails.

## Current End-to-End Flow
1. User submits a query from Streamlit (text/voice/document).
2. FastAPI route receives it:
   - text -> clean text
   - voice -> Whisper STT -> clean text
   - document -> OCR -> clean text
3. Query goes to retrieval layer:
   - InLegalBERT embedding
   - FAISS top-k similarity search over `data/legal_docs/`
4. Retrieved legal context is injected into the LLM prompt.
5. Ollama generates the final answer.
6. If Ollama fails, fallback still includes retrieved legal context.
7. Optional TTS audio is returned when enabled.

## Key Code Changes
- Added `services/rag_service.py`
  - Loads InLegalBERT tokenizer/model once (singleton pattern).
  - Chunks legal documents and builds FAISS index once.
  - Exposes `retrieve_relevant_laws(query, top_k=3)`.
- Updated `services/llm_service.py`
  - Calls retrieval before prompting Ollama.
  - Injects `Relevant Legal Context` into prompt.
  - Fallback now always includes:
    - Explanation
    - Relevant Law (retrieved context)
    - Suggested Next Steps
    - Warning
- Added legal knowledge files:
  - `data/legal_docs/employment_wages_india.txt`
  - `data/legal_docs/tenant_landlord_advance_india.txt`
- Updated `requirements.txt` with retrieval stack:
  - `transformers`, `torch`, `faiss-cpu`, `sentence-transformers`, `numpy`

## Fallback Behavior (Important)
- Retrieval is not skipped when Ollama fails.
- Even during timeout/error/empty generation, response still includes legal context under `Relevant Law`.
- This ensures users always get legally grounded guidance instead of only a connection error.

## Validation Performed
- Dependency install completed.
- Python compile checks passed on key files.
- Retrieval test queries worked:
  - "salary not paid"
  - "tenant not returning advance"
- Fallback output verified to include RAG context and required sections.

## Known Notes
- First run may be slower due to InLegalBERT model download/loading.
- Windows may show Hugging Face symlink warnings; this is non-blocking.
- Ollama availability still determines whether final output is model-generated or fallback-generated.

## Suggested Next Steps
1. Expand `data/legal_docs/` with more India-specific legal topics and state-level procedure docs.
2. Add source citation formatting in UI for clearer transparency.
3. Re-rank retrieved chunks to reduce occasional cross-topic hits.
4. Add lightweight retrieval unit tests and prompt response contract tests.

