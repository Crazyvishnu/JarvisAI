from .db import get_connection


def save_memory(user, fact):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO memory(user, fact) VALUES (?, ?)",
        (user, fact)
    )
    conn.commit()
    conn.close()


def get_memory(user):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT fact FROM memory WHERE user=?",
        (user,)
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]
