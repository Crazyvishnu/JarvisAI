import time
from .db import get_connection


def save_message(session_id, role, content):
    """Persist one turn of a conversation. role is 'user' or 'assistant'."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO conversations(session_id, role, content, created_at) "
        "VALUES (?, ?, ?, ?)",
        (session_id, role, content, time.time())
    )
    conn.commit()
    conn.close()


def get_recent_messages(session_id, limit=10):
    """
    Returns the last `limit` messages for a session, oldest first,
    formatted as [{"role": ..., "content": ...}, ...] ready to hand
    straight to an LLM chat API.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT role, content FROM conversations WHERE session_id=? "
        "ORDER BY id DESC LIMIT ?",
        (session_id, limit)
    )
    rows = cur.fetchall()
    conn.close()

    rows.reverse()
    return [{"role": role, "content": content} for role, content in rows]


def clear_history(session_id):
    """Wipes a session's history — useful for a 'New Chat' action."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM conversations WHERE session_id=?", (session_id,))
    conn.commit()
    conn.close()
