from settings import load_settings
import requests
from openai import OpenAI
from config import (
    NVIDIA_API_KEY,
    NVIDIA_MODEL,
    OLLAMA_URL,
    OLLAMA_MODEL,
)


def get_nvidia_client():
    settings = load_settings()

    key = settings["nvidia_api_key"]

    if not key:
        key = NVIDIA_API_KEY

    return OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=key,
    )


def _build_messages(prompt, history=None):
    """history is [{"role": "user"/"assistant", "content": ...}, ...] oldest first."""
    messages = list(history) if history else []
    messages.append({"role": "user", "content": prompt})
    return messages


def ask_nvidia(prompt, history=None):

    client = get_nvidia_client()

    response = client.chat.completions.create(
        model=NVIDIA_MODEL,
        messages=_build_messages(prompt, history),
        max_tokens=500,
        temperature=0.7,
    )

    return response.choices[0].message.content


def ask_ollama(prompt, history=None):
    # Using /api/chat (not /api/generate) since it accepts a messages
    # array, which is what lets multi-turn history actually get used.
    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": OLLAMA_MODEL,
            "messages": _build_messages(prompt, history),
            "stream": False,
        },
        timeout=60,
    )

    response.raise_for_status()

    return response.json()["message"]["content"]


def ask_llm(prompt, history=None):

    settings = load_settings()

    provider = settings["provider"]

    if provider == "nvidia":
        answer = ask_nvidia(prompt, history)

        return {
            "provider": "NVIDIA",
            "response": answer,
        }

    elif provider == "ollama":
        answer = ask_ollama(prompt, history)

        return {
            "provider": "Ollama",
            "response": answer,
        }

    else:
        try:
            answer = ask_nvidia(prompt, history)

            return {
                "provider": "NVIDIA",
                "response": answer,
            }

        except Exception:

            answer = ask_ollama(prompt, history)

            return {
                "provider": "Ollama",
                "response": answer,
            }