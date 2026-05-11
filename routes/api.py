"""
API routes for LexAI.
"""

import base64
from pathlib import Path
import json

from fastapi import APIRouter, File, HTTPException, UploadFile, Depends, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.config import get_db
from database.models import User, Conversation
from auth.routes import get_current_user

from services.ocr_service import OCRDependencyError, extract_text_from_document
from services.rag_service import retrieve_relevant_laws
from services.speech_service import speech_to_text, text_to_speech
from services.text_service import clean_text
from routes.stream_helpers import event_stream_generator
from services.memory_service import clear_session

router = APIRouter(tags=["LexAI"])

class TextQueryRequest(BaseModel):
    """Request schema for text query endpoint."""
    conversation_id: int = Field(..., description="Unique conversation ID.")
    query: str = Field(..., min_length=2, description="Legal question from user.")
    language: str = Field(
        default="english", description="Preferred response language (english/tamil)."
    )
    synthesize_speech: bool = Field(
        default=False, description="Set true to include TTS response."
    )

def _verify_conversation_ownership(db: Session, current_user: User, conversation_id: int) -> Conversation:
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found or unauthorized")
    return conv

@router.post("/text-query")
async def text_query(
    payload: TextQueryRequest, 
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
) -> StreamingResponse:
    """
    Accept plain text legal query and return streaming LLM response.
    """
    _verify_conversation_ownership(db, current_user, payload.conversation_id)
    cleaned_query = clean_text(payload.query)
    
    return StreamingResponse(
        event_stream_generator(payload.conversation_id, cleaned_query, payload.language, payload.synthesize_speech),
        media_type="application/x-ndjson"
    )

@router.post("/voice-query")
async def voice_query(
    file: UploadFile = File(...),
    conversation_id: int = Form(...),
    language: str = Form("english"),
    synthesize_speech: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> StreamingResponse:
    """
    Accept audio, transcribe with Whisper, then stream LLM response.
    """
    _verify_conversation_ownership(db, current_user, conversation_id)
    _validate_file_extension(file.filename, {".mp3", ".wav", ".m4a", ".ogg", ".flac"})
    audio_bytes = await file.read()
    transcribed_text = speech_to_text(audio_bytes, file.filename or "voice_input.wav")

    if not transcribed_text.strip():
        raise HTTPException(status_code=400, detail="Could not transcribe audio input.")

    import uuid
    import os
    os.makedirs("./uploads", exist_ok=True)
    file_path = f"./uploads/{uuid.uuid4()}_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(audio_bytes)

    return StreamingResponse(
        event_stream_generator(conversation_id, transcribed_text, language, synthesize_speech, file.filename, "audio", file_path),
        media_type="application/x-ndjson"
    )

@router.post("/document-query")
async def document_query(
    file: UploadFile = File(...),
    conversation_id: int = Form(...),
    language: str = Form("english"),
    synthesize_speech: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> StreamingResponse:
    """
    Accept image/PDF document, run OCR, then stream LLM response.
    """
    _verify_conversation_ownership(db, current_user, conversation_id)
    _validate_file_extension(file.filename, {".png", ".jpg", ".jpeg", ".pdf", ".tiff"})
    document_bytes = await file.read()
    try:
        extracted_text = extract_text_from_document(document_bytes, file.filename or "doc")
    except OCRDependencyError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                "Document processing failed. Ensure OCR dependencies are installed and "
                "the file is a valid image/PDF."
            ),
        ) from exc
    cleaned_text = clean_text(extracted_text)

    if not cleaned_text:
        raise HTTPException(status_code=400, detail="No readable text found in document.")

    import uuid
    import os
    os.makedirs("./uploads", exist_ok=True)
    file_path = f"./uploads/{uuid.uuid4()}_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(document_bytes)

    return StreamingResponse(
        event_stream_generator(conversation_id, cleaned_text, language, synthesize_speech, file.filename, "document", file_path),
        media_type="application/x-ndjson"
    )

@router.post("/clear-session")
async def clear_session_route(
    conversation_id: int = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """Clear the backend conversation memory for a session."""
    _verify_conversation_ownership(db, current_user, conversation_id)
    clear_session(conversation_id)
    return {"status": "cleared"}

def _validate_file_extension(filename: str | None, valid_extensions: set[str]) -> None:
    """Validate uploaded filename extension."""
    if not filename:
        raise HTTPException(status_code=400, detail="File name is missing.")
    suffix = Path(filename).suffix.lower()
    if suffix not in valid_extensions:
        allowed = ", ".join(sorted(valid_extensions))
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Allowed types: {allowed}",
        )
