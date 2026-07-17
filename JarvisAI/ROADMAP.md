# Jarvis AI Roadmap

## Phase 1 - Foundation

- NVIDIA AI fallback to Ollama
- Chat history
- SQLite memory

Status: implemented.

## Phase 2 - Voice

- Speech recognition input
- Fish Audio voice output
- Long-term memory

Status: frontend speech recognition exists; backend voice/TTS integrations still need product keys and a provider choice.

## Phase 3 - UI

- Beautiful React UI
- Animated JARVIS orb
- Particle effects
- Dark theme

Status: mostly scaffolded in the frontend; can be refined further without breaking the API.

## Phase 4 - Local Tools

- Open apps
- Read files
- Write code
- Execute terminal commands with confirmation
- Browser automation

Status: implemented.

## Phase 5 - Integrations

- Gmail
- Google Calendar
- WhatsApp
- Telegram
- GitHub

Status: needs external APIs and auth decisions.

## Phase 6 - Vision

- Screen vision
- Camera vision
- OCR
- PDF reading

Status: needs model/provider selection and upload flows.

## Phase 7 - Personal Assistant Layer

- Habit learning
- Daily planner
- Reminders
- Productivity tracking

Status: needs a product spec and persistence design.# Jarvis Roadmap Review

## Phase 4: Local Computer Control

Status: mostly implemented.

- Open apps: implemented in `backend/tools/apps.py`.
- Read files: implemented in `backend/tools/files.py` with project-root safety.
- Write code/files: implemented in `backend/tools/files.py` with project-root safety.
- Execute terminal commands: implemented in `backend/tools/terminal.py` with confirmation IDs.
- Browser automation: implemented through Playwright in `backend/browser/`.

Recommended next hardening:

- Add per-tool permissions in settings.
- Add command history and audit logs.
- Add tests for file path safety and terminal confirmation.

## Phase 5: Connected Apps

Status: not implemented.

Recommended order:

1. GitHub, because it is easiest to test with tokens and this project already has coding goals.
2. Telegram, because bot APIs are simpler than full mobile automation.
3. Google Calendar, because OAuth and reminders connect well with planner features.
4. Gmail, after OAuth storage and consent screens are stable.
5. WhatsApp last, because reliable automation usually needs WhatsApp Business API or browser-session handling.

## Phase 6: Vision And Documents

Status: not implemented.

Recommended order:

1. PDF reading with `pypdf`.
2. OCR with `pytesseract` or EasyOCR.
3. Screen vision with screenshot capture plus OCR/vision model.
4. Camera vision after privacy and permission controls exist.

## Phase 7: Personal Assistant

Status: partially started through conversation memory and lessons.

Recommended order:

1. Reminders table and reminder checker.
2. Daily planner from calendar, reminders, and user goals.
3. Habit learning from repeated interactions.
4. Productivity tracking with explicit user opt-in.
