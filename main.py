"""
LexAI FastAPI application entrypoint.
"""

from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv()

from routes.api import router as api_router


app = FastAPI(
    title="LexAI",
    version="1.0.0",
    description="AI-based legal assistant API for text, voice, and document inputs.",
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

from auth.routes import router as auth_router
app.include_router(auth_router)

from routes.conversations import router as conv_router
app.include_router(conv_router)


@app.get("/health", tags=["health"])
async def health_check() -> dict:
    """Simple health check endpoint."""
    return {"status": "ok", "service": "LexAI"}

from services.streaming_llm_service import test_groq_setup

@app.get("/test-groq", tags=["health"])
async def test_groq() -> dict:
    """
    Test endpoint to verify Groq API setup.
    """
    result = test_groq_setup()
    return {"status": "success" if "failed" not in result.lower() else "error", "message": result}
