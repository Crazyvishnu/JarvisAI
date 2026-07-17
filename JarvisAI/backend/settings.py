import json
import os

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BACKEND_DIR, "settings.json")

DEFAULT_SETTINGS = {
    "provider": "auto",
    "nvidia_api_key": "",
    "nvidia_model": "meta/llama-3.3-70b-instruct",
    "voice": True
}


def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        save_settings(DEFAULT_SETTINGS)

    with open(SETTINGS_FILE, "r") as f:
        settings = json.load(f)

    return {**DEFAULT_SETTINGS, **settings}


def save_settings(data):
    settings = {**DEFAULT_SETTINGS, **data}

    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f, indent=4)
