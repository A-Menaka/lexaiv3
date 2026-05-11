"""
Streaming LLM service for Groq API.
"""

import os
import logging
from typing import Generator

from groq import Groq

logger = logging.getLogger(__name__)

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    logger.warning("GROQ_API_KEY is not set.")

try:
    _groq_client = Groq(api_key=groq_api_key)
except Exception as e:
    _groq_client = None
    logger.error(f"Failed to initialize Groq client: {e}")

def stream_generate_answer(messages: list) -> Generator[str, None, None]:
    """
    Calls Groq API with stream=True and yields text chunks.
    """
    if not _groq_client:
        yield "Error: Groq client not initialized. Check API key."
        return

    try:
        stream = _groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.3,
            max_tokens=2048,
            stream=True,
            timeout=30.0
        )
        
        for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                yield content
                
    except Exception as e:
        logger.error(f"Groq API streaming error: {e}")
        yield f"\n\n[Error generating response: {str(e)}]"

def test_groq_setup() -> str:
    """Send a simple prompt to verify Groq setup and print response."""
    if not _groq_client:
        return "Groq client not initialized. Check API key."
    try:
        completion = _groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": "Say 'Groq API is working!'"}]
        )
        return (completion.choices[0].message.content or "").strip() if completion.choices else ""
    except Exception as e:
        return f"Groq API test failed: {e}"
