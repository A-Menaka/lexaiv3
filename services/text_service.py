"""
Text processing utilities for LexAI.
"""

import re


def clean_text(text: str) -> str:
    """
    Normalize extracted/transcribed text before sending to LLM.
    """
    no_extra_spaces = re.sub(r"\s+", " ", text or "").strip()
    # Keep common punctuation and Tamil unicode text while removing noisy symbols.
    cleaned = re.sub(r"[^\w\s.,;:!?()'\-\"/@\u0B80-\u0BFF]", "", no_extra_spaces)
    return cleaned.strip()
