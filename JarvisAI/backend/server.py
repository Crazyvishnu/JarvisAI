import os
import sys
from typing import Optional

# Make the project root (one level up from backend/) importable, so
# `from memory import ...` resolves to JarvisAI/memory/ even when this
# script is run directly as `python server.py` from inside backend/.
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from agent import agent
from config import HOST, PORT
from memory import clear_history
from settings import load_settings, save_settings
from voice import synthesize_speech

app = FastAPI(title="JARVIS AI")


def _cors_origins():
    raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5175,http://127.0.0.1:5175",
    )
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


class SettingsModel(BaseModel):
    provider: str
    nvidia_api_key: str
    nvidia_model: str
    voice: bool


class ChatRequest(BaseModel):
    prompt: str
    session_id: Optional[str] = "default"


class VoiceRequest(BaseModel):
    text: str


app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "JARVIS is Online"}


def _run_chat(prompt: str, session_id: str = "default"):
    try:
        result = agent(prompt, session_id=session_id)

        return {
            "success": True,
            "response": result["response"],
            "provider": result["provider"],
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }


@app.get("/chat")
def chat(prompt: str, session_id: str = "default"):
    return _run_chat(prompt, session_id)


@app.post("/chat")
def chat_post(data: ChatRequest):
    return _run_chat(data.prompt, data.session_id or "default")


@app.post("/chat/reset")
def reset_chat(session_id: str = "default"):
    clear_history(session_id)
    return {"success": True}


@app.get("/settings")
def get_settings():
    return load_settings()


@app.post("/settings")
def update_settings(data: SettingsModel):
    save_settings(data.dict())
    return {"success": True}


@app.post("/voice/speak")
def voice_speak(data: VoiceRequest):
    settings = load_settings()

    if not settings.get("voice", True):
        return JSONResponse(
            status_code=409,
            content={"success": False, "error": "Voice output is disabled in settings."},
        )

    audio_path = synthesize_speech(data.text)

    return FileResponse(
        path=str(audio_path),
        media_type="audio/wav",
        filename="jarvis-voice.wav",
    )


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)
