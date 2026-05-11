import json
import base64
from pathlib import Path
from typing import Generator
from services.conversation_manager import process_chat_stream
from services.speech_service import text_to_speech

def _file_to_base64(path: str) -> str:
    binary = Path(path).read_bytes()
    return base64.b64encode(binary).decode("utf-8")

def event_stream_generator(
    conversation_id: int, 
    query: str, 
    language: str, 
    synthesize_speech: bool,
    file_name: str = None,
    file_type: str = None,
    file_path: str = None
) -> Generator[str, None, None]:
    """
    Yields Server-Sent Events (SSE) format or JSON lines.
    We will yield JSON lines for easier parsing in Streamlit.
    """
    full_text = ""
    for chunk in process_chat_stream(conversation_id, query, language, file_name, file_type, file_path):
        full_text += chunk
        # Yield JSON line
        yield json.dumps({"chunk": chunk}) + "\n"
        
    if synthesize_speech:
        try:
            audio_path = text_to_speech(full_text)
            audio_b64 = _file_to_base64(audio_path)
            yield json.dumps({"audio_base64": audio_b64}) + "\n"
        except Exception:
            pass
