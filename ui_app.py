"""
User-friendly Streamlit UI for LexAI - Conversational Edition.

Run:
streamlit run ui_app.py
"""

from __future__ import annotations

import base64
import json
import uuid
import requests
from typing import Any, Generator

import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"


def init_session() -> None:
    """Initialize session state variables."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "messages" not in st.session_state:
        # Initial greeting
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! I am LexAI, your legal assistant. How can I help you today?"}
        ]


def main() -> None:
    """Render Streamlit app."""
    st.set_page_config(page_title="LexAI Legal Assistant", page_icon="⚖️", layout="wide")
    init_session()

    st.title("⚖️ LexAI - AI Legal Assistant")
    st.caption("Detailed, contextual legal guidance based on Indian Law.")

    with st.sidebar:
        st.subheader("⚙️ Settings")
        api_url = st.text_input("FastAPI URL", value=API_BASE_URL)
        language = st.selectbox("Response Language", ["english", "tamil"], index=0)
        use_tts = st.checkbox("Generate audio output (TTS)")
        
        st.divider()
        st.subheader("📎 Attachments")
        st.caption("Upload a voice note or legal document to include in your next message.")
        attached_file = st.file_uploader(
            "Upload file (audio/image/PDF)", 
            type=["wav", "mp3", "m4a", "ogg", "flac", "png", "jpg", "jpeg", "pdf", "tiff"]
        )
        
        st.divider()
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.session_id = str(uuid.uuid4())
            st.session_state.messages = [
                {"role": "assistant", "content": "Chat cleared. Let's start fresh! How can I help?"}
            ]
            try:
                requests.post(f"{api_url}/clear-session", data={"session_id": st.session_state.session_id})
            except:
                pass
            st.rerun()

    # Render existing chat messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "audio" in msg and msg["audio"]:
                st.audio(base64.b64decode(msg["audio"]), format="audio/mp3")

    # Chat input
    if prompt := st.chat_input("Ask your legal question here..."):
        # Display user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate assistant response
        with st.chat_message("assistant"):
            if attached_file:
                st.info(f"Processing attachment: {attached_file.name}...")
                response_gen = process_file_query(api_url, attached_file, prompt, language, use_tts)
            else:
                response_gen = process_text_query(api_url, prompt, language, use_tts)

            full_response = st.write_stream(_stream_parser(response_gen))
            
            audio_data = None
            if st.session_state.get("latest_audio"):
                audio_data = st.session_state.latest_audio
                st.audio(base64.b64decode(audio_data), format="audio/mp3")
                st.session_state.latest_audio = None # reset
                
        # Save to memory
        st.session_state.messages.append({"role": "assistant", "content": full_response, "audio": audio_data})


def _stream_parser(response: requests.Response) -> Generator[str, None, None]:
    """Parse JSON lines from the streaming API and yield chunks."""
    if response.status_code >= 400:
        error_msg = _extract_error_message(response)
        yield f"**Error:** {error_msg}"
        return

    st.session_state.latest_audio = None
    try:
        for line in response.iter_lines():
            if line:
                data = json.loads(line)
                if "chunk" in data:
                    yield data["chunk"]
                if "audio_base64" in data:
                    st.session_state.latest_audio = data["audio_base64"]
    except Exception as exc:
        yield f"\n\n[Stream interrupted: {exc}]"


def process_text_query(api_url: str, query: str, language: str, use_tts: bool) -> requests.Response:
    """Call text query API."""
    payload = {
        "session_id": st.session_state.session_id,
        "query": query,
        "language": language,
        "synthesize_speech": use_tts
    }
    return requests.post(f"{api_url}/text-query", json=payload, stream=True, timeout=120)


def process_file_query(api_url: str, uploaded_file, query: str, language: str, use_tts: bool) -> requests.Response:
    """Determine if audio or doc, and call appropriate API."""
    suffix = uploaded_file.name.split('.')[-1].lower()
    if suffix in ["wav", "mp3", "m4a", "ogg", "flac"]:
        endpoint = "voice-query"
    else:
        endpoint = "document-query"
        
    files = {
        "file": (
            uploaded_file.name,
            uploaded_file.getvalue(),
            uploaded_file.type or "application/octet-stream",
        )
    }
    params = {
        "session_id": st.session_state.session_id,
        "language": language,
        "synthesize_speech": str(use_tts).lower()
    }
    return requests.post(f"{api_url}/{endpoint}", data=params, files=files, stream=True, timeout=300)


def _extract_error_message(response: requests.Response) -> str:
    """Extract clean API error detail if available."""
    try:
        payload = response.json()
        detail = payload.get("detail")
        if isinstance(detail, str):
            return detail
    except ValueError:
        pass
    return f"Request failed with status {response.status_code}: {response.text}"


if __name__ == "__main__":
    main()
