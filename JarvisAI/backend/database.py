import sqlite3

from project_paths import PROJECT_ROOT


DB_PATH = PROJECT_ROOT / "jarvis.db"


def init_db():
	conn = sqlite3.connect(DB_PATH)
	cursor = conn.cursor()

	cursor.execute("""
	CREATE TABLE IF NOT EXISTS memory(
	id INTEGER PRIMARY KEY AUTOINCREMENT,
	user TEXT,
	fact TEXT
	)
	""")

	conn.commit()
	conn.close()


init_db()