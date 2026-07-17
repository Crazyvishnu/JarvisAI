import os
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from dateutil import parser as date_parser
from google.oauth2 import service_account
from googleapiclient.discovery import build


SCOPES = ["https://www.googleapis.com/auth/calendar"]


def _response(message):
    return {
        "provider": "Calendar",
        "response": message,
    }


def _calendar_timezone():
    return ZoneInfo(os.getenv("GOOGLE_CALENDAR_TIMEZONE", "Asia/Kolkata"))


def _calendar_id():
    return os.getenv("GOOGLE_CALENDAR_ID", "primary")


def _credentials_file():
    return os.getenv("GOOGLE_CALENDAR_CREDENTIALS_FILE", "")


def _service():
    creds_file = _credentials_file()

    if not creds_file or not os.path.exists(creds_file):
        return None, (
            "Calendar is not configured yet. Set GOOGLE_CALENDAR_CREDENTIALS_FILE "
            "to a Google service account JSON file."
        )

    credentials = service_account.Credentials.from_service_account_file(
        creds_file,
        scopes=SCOPES,
    )

    return build("calendar", "v3", credentials=credentials), None


def _parse_duration_minutes(prompt):
    match = re.search(r"\bfor\s+(?P<hours>\d+(?:\.\d+)?)\s+hours?\b", prompt, flags=re.IGNORECASE)

    if match:
        return max(15, int(float(match.group("hours")) * 60))

    match = re.search(r"\bfor\s+(?P<minutes>\d+)\s+minutes?\b", prompt, flags=re.IGNORECASE)

    if match:
        return max(15, int(match.group("minutes")))

    return 30


def _normalize_calendar_prompt(prompt):
    lowered = prompt.lower().strip()

    if lowered.startswith("calendar "):
        return prompt.strip()[len("calendar "):].strip()

    if lowered.startswith(("schedule ", "add ", "create ")):
        return prompt.strip()

    return prompt.strip()


def _extract_event(prompt):
    text = _normalize_calendar_prompt(prompt)

    patterns = [
        r"^(?:add|create|schedule)\s+(?:a\s+)?(?:calendar\s+)?(?:event\s+)?(?:called|titled|named)?\s*(?P<title>.+?)\s+(?:on|for|at)\s+(?P<when>.+)$",
        r"^(?:add|create|schedule)\s+(?P<title>.+?)\s+(?:on|for|at)\s+(?P<when>.+)$",
        r"^(?P<title>.+?)\s+(?:on|for|at)\s+(?P<when>.+)$",
    ]

    for pattern in patterns:
        match = re.match(pattern, text, flags=re.IGNORECASE | re.DOTALL)

        if match:
            title = match.group("title").strip().strip("'\"“”")
            when = match.group("when").strip().strip("'\"“”")

            if title and when:
                return title, when

    return None, None


def _parse_when(when_text):
    tz = _calendar_timezone()
    now = datetime.now(tz)

    parsed = date_parser.parse(when_text, fuzzy=True, default=now)

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=tz)

    return parsed.astimezone(tz)


def _list_upcoming(service):
    now = datetime.now(_calendar_timezone()).isoformat()

    events_result = (
        service.events()
        .list(
            calendarId=_calendar_id(),
            timeMin=now,
            maxResults=5,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    events = events_result.get("items", [])

    if not events:
        return _response("No upcoming events found.")

    lines = []

    for event in events:
        start = event.get("start", {}).get("dateTime") or event.get("start", {}).get("date")
        summary = event.get("summary", "Untitled event")
        lines.append(f"- {start}: {summary}")

    return _response("Upcoming events:\n" + "\n".join(lines))


def _create_event(service, prompt):
    title, when_text = _extract_event(prompt)

    if not title or not when_text:
        return _response(
            "I could not parse the calendar request. Try: 'add meeting on July 8 at 3 pm for 1 hour'."
        )

    start = _parse_when(when_text)
    duration_minutes = _parse_duration_minutes(prompt)
    end = start + timedelta(minutes=duration_minutes)

    event = {
        "summary": title,
        "start": {
            "dateTime": start.isoformat(),
            "timeZone": str(start.tzinfo),
        },
        "end": {
            "dateTime": end.isoformat(),
            "timeZone": str(end.tzinfo),
        },
    }

    created = (
        service.events()
        .insert(calendarId=_calendar_id(), body=event)
        .execute()
    )

    return _response(
        f"Created calendar event '{created.get('summary', title)}' at {start.strftime('%Y-%m-%d %H:%M')}"
    )


def calendar_tool(prompt):
    lowered = prompt.lower().strip()

    if not any(keyword in lowered for keyword in ("calendar", "schedule", "event", "meeting", "appointment")):
        return None

    service, error = _service()

    if not service:
        return _response(error)

    if any(keyword in lowered for keyword in ("upcoming events", "show calendar", "list events", "what's on my calendar", "what is on my calendar")):
        return _list_upcoming(service)

    if lowered.startswith(("calendar add", "calendar create", "calendar schedule", "add ", "create ", "schedule ")) or any(keyword in lowered for keyword in ("add calendar", "create calendar", "schedule calendar")):
        return _create_event(service, prompt)

    return _response(
        "Calendar is connected, but I need a clearer command. Try: 'add meeting on July 8 at 3 pm for 1 hour'."
    )