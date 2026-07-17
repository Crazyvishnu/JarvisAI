import threading
import tempfile
from pathlib import Path
from uuid import uuid4

import pyttsx3

_ENGINE_LOCK = threading.Lock()
_ENGINE = None


def _get_engine():
    global _ENGINE

    with _ENGINE_LOCK:
        if _ENGINE is None:
            engine = pyttsx3.init()
            engine.setProperty("rate", 180)
            engine.setProperty("volume", 1.0)

            voices = engine.getProperty("voices") or []

            if voices:
                engine.setProperty("voice", voices[0].id)

            _ENGINE = engine

    return _ENGINE


def synthesize_speech(text):
    cleaned = (text or "").strip()

    if not cleaned:
        raise ValueError("Text is empty")

    output_path = Path(tempfile.gettempdir()) / f"jarvis_tts_{uuid4().hex}.wav"
    engine = _get_engine()

    with _ENGINE_LOCK:
        engine.save_to_file(cleaned, str(output_path))
        engine.runAndWait()

    return output_path
