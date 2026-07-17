import os
import sqlite3

# Resolve jarvis.db at the PROJECT ROOT (one level up from this memory/
# folder) regardless of what directory the server is launched from.
# This avoids the classic bug where running uvicorn from inside backend/
# silently creates a second, empty jarvis.db next to it.
_MEMORY_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(_MEMORY_DIR)
DB_PATH = os.path.join(PROJECT_ROOT, "jarvis.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS memory(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user TEXT,
        fact TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS conversations(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        role TEXT,
        content TEXT,
        created_at REAL
    )
    """)

    conn.commit()
    conn.close()


# Self-healing: runs once whenever the memory package is first imported.
init_db()
