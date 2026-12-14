"""SQLite access layer. Plain sqlite3 + parameterized queries (never f-strings in SQL)."""
import os
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def db_path() -> str:
    # On a host with ephemeral disk, point DB_PATH at a persistent volume.
    return os.getenv("DB_PATH", "data/app.db")


@contextmanager
def connect():
    path = db_path()
    if path != ":memory:":
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def list_notes() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at FROM notes ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_note(note_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT id, title, content, created_at FROM notes WHERE id = ?", (note_id,)
        ).fetchone()
    return dict(row) if row else None


def create_note(title: str, content: str) -> dict:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO notes (title, content) VALUES (?, ?)", (title, content)
        )
        note_id = cur.lastrowid
    return get_note(note_id)


def delete_note(note_id: int) -> bool:
    with connect() as conn:
        cur = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    return cur.rowcount > 0
