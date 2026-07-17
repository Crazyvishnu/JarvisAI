# Backend Setup

This backend is designed to run from the project tree, not from an arbitrary working directory.

## Current Status

Implemented locally:

- NVIDIA / Ollama LLM routing
- Chat history in SQLite
- Project-root memory storage
- File, terminal, app, and browser tools
- GET and POST `/chat`
- Backend TTS endpoint at `/voice/speak`
- SMTP mail tool for Gmail-style sending
- Google Calendar tool for event creation and listing
- Telegram bot messaging tool

Scaffolded in the frontend:

- Voice page and speech recognition UI
- 3D orb and dark-themed layout

Still requires external credentials / product decisions:

- Fish Audio TTS
- WhatsApp, GitHub integrations
- Camera / screen vision, OCR, PDF ingestion
- Reminder and productivity tracking backends

For Gmail sending, set `MAIL_ADDRESS` and `MAIL_APP_PASSWORD` in the backend environment. The mail tool uses SMTP and works with Gmail app passwords.

For Google Calendar, set `GOOGLE_CALENDAR_CREDENTIALS_FILE` to a Google service account JSON file, `GOOGLE_CALENDAR_ID` to the calendar you want to write to, and optionally `GOOGLE_CALENDAR_TIMEZONE`.

For Telegram, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.

Voice output is controlled by the `voice` setting in `backend/settings.json` and is also mirrored in the frontend voice toggle.

Example calendar prompts:

- `calendar add team meeting on July 8 at 3 pm for 1 hour`
- `calendar schedule dentist appointment tomorrow at 10 am`
- `calendar show upcoming events`

Example Telegram prompt:

- `telegram send remember to review the demo at 4 pm`

If you are continuing feature work, implement the phases in order and keep the backend API backward compatible with the existing frontend.

## Dependencies

Install the Python packages listed in [requirements.txt](requirements.txt):

```bash
pip install -r requirements.txt
```

Install the Playwright browser runtime used by the browser tools:

```bash
python -m playwright install chromium
```

## Run

Start the API from the `backend/` folder:

```bash
python server.py
```

The API exposes both `GET /chat` and `POST /chat` so the frontend can keep using the current contract while newer clients use JSON POST requests.

## Project Files

- Settings are stored in `backend/settings.json`.
- Conversation and memory data are stored in `jarvis.db` at the project root.

## Environment

Optional environment variables:

- `HOST` and `PORT` for the API server
- `CORS_ORIGINS` for allowed frontend origins
- `NVIDIA_API_KEY`, `NVIDIA_MODEL`, `OLLAMA_URL`, `OLLAMA_MODEL` for model selection
- `MAIL_ADDRESS`, `MAIL_APP_PASSWORD`, `MAIL_SMTP_HOST`, `MAIL_SMTP_PORT` for SMTP email sending
- `GOOGLE_CALENDAR_CREDENTIALS_FILE`, `GOOGLE_CALENDAR_ID`, `GOOGLE_CALENDAR_TIMEZONE` for Calendar API access