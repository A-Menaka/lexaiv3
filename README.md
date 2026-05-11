# LexAI - AI Legal Assistant (Python)

LexAI is a modular FastAPI project that accepts legal input as:
- plain text,
- voice/audio files,
- documents (image/PDF via OCR),

and returns a simplified legal explanation with suggested next actions in bullet points.

## Features
- `POST /text-query` for direct text questions.
- `POST /voice-query` for Whisper speech-to-text + LLM analysis.
- `POST /document-query` for OCR (pytesseract) + LLM analysis.
- RAG retrieval using `law-ai/InLegalBERT` embeddings + FAISS from `data/legal_docs/`.
- Optional text-to-speech output (`gTTS`) returned as base64 audio.
- English + basic Tamil response preference.

## Installation
1. Create and activate a virtual environment.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Add environment variable:
   - `GROQ_API_KEY=<your_key>`
   - Optional: `GROQ_MODEL=llama-3.1-8b-instant`
4. Install local OCR prerequisites:
   - Tesseract OCR (required)
   - Poppler binaries (required for PDF OCR via `pdf2image`)

## Run
From project root:
`uvicorn main:app --reload`

API docs:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## User-Friendly UI
This project also includes a Streamlit interface:

1. Start API:
   `uvicorn main:app --reload`
2. In another terminal, run UI:
   `streamlit run ui_app.py`
3. Open the shown Streamlit URL (usually `http://localhost:8501`)

The UI has separate tabs for:
- text legal query,
- voice/audio upload query,
- document upload query (image/PDF),
with language selection and optional TTS playback.

## Test Samples
Sample inputs and ready commands are in:
- `data/sample_docs/`
- `data/sample_docs/test_api_commands.txt`

## Notes
- This assistant gives informational guidance, not final legal advice.
- Add legal text files under `data/legal_docs/` to improve retrieval grounding (recursive `.txt` / `.md`; see `data/legal_docs/SOURCES.txt` for official sources). A disk cache under `data/.legal_index_cache/` avoids re-embedding on every startup; set `LEXAI_FORCE_REBUILD_INDEX=1` to rebuild after bulk adds.
