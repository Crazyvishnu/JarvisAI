import sqlite3
import json
import time
from memory.db import DB_PATH

DB = DB_PATH


def _init():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS lessons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        keywords TEXT,
        prompt TEXT,
        plan TEXT,
        mistake TEXT,
        fix TEXT,
        created_at REAL
    )
    """)

    conn.commit()
    conn.close()


_init()


# Ignore filler words so keyword matching stays meaningful
_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your",
    "you", "are", "was", "were", "have", "has", "had", "then",
    "open", "search", "click", "type", "please", "want", "need",
}


def _extract_keywords(text):
    words = [w.strip(".,!?'\"").lower() for w in text.split()]
    return [w for w in words if len(w) > 3 and w not in _STOPWORDS]


def log_mistake(prompt, plan, error):
    """Called automatically whenever a planned/executed action fails."""

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    keywords = ",".join(_extract_keywords(prompt))

    cur.execute(
        "INSERT INTO lessons(keywords, prompt, plan, mistake, fix, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            keywords,
            prompt,
            json.dumps(plan) if plan else None,
            str(error)[:500],
            None,
            time.time(),
        ),
    )

    conn.commit()
    conn.close()


def log_lesson(text):
    """
    Called when the user explicitly teaches something, e.g.
    "remember: on flipkart click 'Price -- Low to High' to sort by price"
    """

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    keywords = ",".join(_extract_keywords(text))

    cur.execute(
        "INSERT INTO lessons(keywords, prompt, plan, mistake, fix, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (keywords, text, None, None, text, time.time()),
    )

    conn.commit()
    conn.close()


def get_relevant_lessons(prompt, limit=4):
    """
    Returns past lessons (fixes and known mistakes) whose keywords
    overlap with the current prompt, most recent first.
    """

    words = _extract_keywords(prompt)

    if not words:
        return []

    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    conditions = " OR ".join(["keywords LIKE ?"] * len(words))
    params = [f"%{w}%" for w in words]

    cur.execute(
        f"""
        SELECT prompt, mistake, fix FROM lessons
        WHERE {conditions}
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (*params, limit),
    )

    rows = cur.fetchall()
    conn.close()

    return rows


def format_lessons_for_prompt(prompt):
    """Builds a short text block to inject into the planner's system prompt."""

    lessons = get_relevant_lessons(prompt)

    if not lessons:
        return ""

    lines = []

    for past_prompt, mistake, fix in lessons:
        if fix:
            lines.append(f'- For requests like "{past_prompt}": {fix}')
        elif mistake:
            lines.append(
                f'- A past attempt at "{past_prompt}" failed with: {mistake}. '
                f"Try a different approach this time."
            )

    if not lines:
        return ""

    return (
        "\n\nLESSONS FROM PAST ATTEMPTS (apply these if relevant to the "
        "current request, ignore if not):\n" + "\n".join(lines)
    )
