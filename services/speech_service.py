"""
Speech services: speech-to-text and text-to-speech.
"""

import tempfile
from pathlib import Path

import whisper
from gtts import gTTS

from utils.helpers import ensure_directory

TEMP_OUTPUT_DIR = Path("data") / "sample_docs"


def speech_to_text(audio_bytes: bytes, original_filename: str) -> str:
    """
    Convert uploaded audio bytes to text using Whisper.
    """
    suffix = Path(original_filename).suffix or ".wav"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_audio:
        temp_audio.write(audio_bytes)
        temp_audio_path = Path(temp_audio.name)

    try:
        model = whisper.load_model("base")
        result = model.transcribe(str(temp_audio_path))
        return (result.get("text") or "").strip()
    finally:
        if temp_audio_path.exists():
            temp_audio_path.unlink(missing_ok=True)


def text_to_speech(text: str, lang: str = "en") -> str:
    """
    Convert text output to speech audio file using gTTS.
    """
    ensure_directory(TEMP_OUTPUT_DIR)
    output_path = TEMP_OUTPUT_DIR / "lexai_response.mp3"
    tts = gTTS(text=text[:4000], lang=lang)
    tts.save(str(output_path))
    return str(output_path)
