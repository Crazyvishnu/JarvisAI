import os
import re
from pathlib import Path

import requests

from project_paths import resolve_project_path


def _response(message):
    return {
        "provider": "Telegram",
        "response": message,
    }


def _extract_message(prompt):
    text = prompt.strip()
    lowered = text.lower()

    triggers = (
        "telegram send ",
        "send telegram ",
        "telegram message ",
        "telegram to ",
    )

    if not lowered.startswith(triggers):
        return None

    for prefix in ("telegram send ", "send telegram ", "telegram message "):
        if lowered.startswith(prefix):
            return text[len(prefix):].strip()

    if lowered.startswith("telegram to "):
        remainder = text[len("telegram to "):].strip()
        if " message " in remainder.lower():
            return remainder.split(" message ", 1)[1].strip()
        if " say " in remainder.lower():
            return remainder.split(" say ", 1)[1].strip()
        return remainder

    return None


def _clean_prompt(prompt):
    return prompt.strip().rstrip(".?!…")


def _extract_file_path(prompt):
    text = _clean_prompt(prompt)
    lowered = text.lower()

    patterns = (
        r"^(?:.*?\b)?(?:telegram\s+)?send(?:ing)?\s+file\s+(?P<path>.+?)(?:\s+to\s+telegram)?$",
        r"^(?:.*?\b)?(?:telegram\s+)?send(?:ing)?\s+document\s+(?P<path>.+?)(?:\s+to\s+telegram)?$",
        r"^(?:.*?\b)?(?:telegram\s+)?send(?:ing)?\s+(?P<path>.+?)\s+file(?:\s+code)?\s+to\s+telegram$",
        r"^(?:.*?\b)?(?:telegram\s+)?send(?:ing)?\s+(?P<path>.+?)\s+document\s+to\s+telegram$",
    )

    for pattern in patterns:
        match = re.match(pattern, text, flags=re.IGNORECASE | re.DOTALL)

        if match:
            path = match.group("path").strip()

            if path:
                return path

    match_phrases = (
        " file to telegram",
        " file code to telegram",
        " document to telegram",
    )

    if lowered.startswith("send "):
        remainder = text[len("send "):].strip()
        for phrase in match_phrases:
            if phrase in remainder.lower():
                candidate = remainder[: remainder.lower().rfind(phrase)].strip()
                if candidate:
                    return candidate

    return None


def _resolve_document_path(raw_file_path):
    try:
        path = resolve_project_path(raw_file_path)

        if path.exists():
            return path

        if raw_file_path.lower().startswith(("backend/", "backend\\")):
            return path

        backend_candidate = resolve_project_path(str(Path("backend") / raw_file_path))

        if backend_candidate.exists():
            return backend_candidate

        return path
    except Exception:
        return resolve_project_path(raw_file_path)


def telegram_tool(prompt):
    raw_file_path = _extract_file_path(prompt)

    if raw_file_path:
        token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        chat_id = os.getenv("TELEGRAM_CHAT_ID", "")

        if not token or not chat_id:
            return _response(
                "Telegram is not configured yet. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in your environment."
            )

        try:
            file_path = _resolve_document_path(raw_file_path)

            if not file_path.exists():
                return _response(f"{file_path} does not exist.")

            if not file_path.is_file():
                return _response(f"{file_path} is a folder. Ask me to send a file instead.")

            with file_path.open("rb") as document:
                response = requests.post(
                    f"https://api.telegram.org/bot{token}/sendDocument",
                    data={
                        "chat_id": chat_id,
                        "caption": f"{Path(raw_file_path).as_posix()}",
                    },
                    files={"document": document},
                    timeout=30,
                )
                response.raise_for_status()

            return _response(f"Sent {Path(raw_file_path).as_posix()} to Telegram.")
        except Exception as e:
            return _response(str(e))

    body = _extract_message(prompt)

    if body is None:
        return None

    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "")

    if not token or not chat_id:
        return _response(
            "Telegram is not configured yet. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in your environment."
        )

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": body,
            },
            timeout=30,
        )
        response.raise_for_status()

        return _response("Telegram message sent successfully.")
    except Exception as e:
        return _response(str(e))
