# src/logging_db.py
import os
import csv
import sqlite3
from datetime import datetime
from typing import Optional

DB_PATH = os.path.join(os.getcwd(), "logs", "medibot.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

DDL = """
CREATE TABLE IF NOT EXISTS interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    user_id INTEGER,
    username TEXT,
    first_name TEXT,
    last_name TEXT,
    message TEXT,
    answer TEXT,
    retrieved_context TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_interactions_created_at ON interactions(created_at);
CREATE INDEX IF NOT EXISTS idx_interactions_chat_id ON interactions(chat_id);
"""

SETTINGS_DDL = """
CREATE TABLE IF NOT EXISTS chat_settings (
    chat_id INTEGER PRIMARY KEY,
    lang TEXT NOT NULL DEFAULT 'en'
);
"""

LOCATIONS_DDL = """
CREATE TABLE IF NOT EXISTS chat_locations (
    chat_id INTEGER PRIMARY KEY,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    updated_at TEXT NOT NULL
);
"""

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with get_conn() as conn:
        cur = conn.cursor()
        for stmt in (DDL + SETTINGS_DDL + LOCATIONS_DDL).strip().split(";"):
            s = stmt.strip()
            if s:
                cur.execute(s)
        conn.commit()

def log_interaction(
    chat_id: int,
    user_id: Optional[int],
    username: Optional[str],
    first_name: Optional[str],
    last_name: Optional[str],
    message: str,
    answer: str,
    retrieved_context: Optional[str] = None,
):
    message = (message or "")[:6000]
    answer = (answer or "")[:6000]
    retrieved_context = (retrieved_context or "")[:6000]
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO interactions (
                chat_id, user_id, username, first_name, last_name, message, answer, retrieved_context, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                chat_id,
                user_id,
                username,
                first_name,
                last_name,
                message,
                answer,
                retrieved_context,
                datetime.utcnow().isoformat(timespec="seconds") + "Z",
            ),
        )
        conn.commit()

def count_interactions(chat_id: Optional[int] = None) -> int:
    with get_conn() as conn:
        cur = conn.cursor()
        if chat_id is None:
            cur.execute("SELECT COUNT(*) FROM interactions")
        else:
            cur.execute("SELECT COUNT(*) FROM interactions WHERE chat_id = ?", (chat_id,))
        (n,) = cur.fetchone()
        return int(n)

def export_csv(path: str, chat_id: Optional[int] = None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with get_conn() as conn, open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "id","created_at","chat_id","user_id","username","first_name","last_name",
            "message","answer","retrieved_context"
        ])
        cur = conn.cursor()
        if chat_id is None:
            cur.execute(
                """SELECT id, created_at, chat_id, user_id, username, first_name, last_name,
                          message, answer, retrieved_context
                   FROM interactions ORDER BY id"""
            )
        else:
            cur.execute(
                """SELECT id, created_at, chat_id, user_id, username, first_name, last_name,
                          message, answer, retrieved_context
                   FROM interactions WHERE chat_id = ? ORDER BY id""",
                (chat_id,),
            )
        for row in cur.fetchall():
            writer.writerow(row)

def get_lang(chat_id: int) -> Optional[str]:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT lang FROM chat_settings WHERE chat_id = ?", (chat_id,))
        row = cur.fetchone()
        return row[0] if row else None

def set_lang(chat_id: int, lang: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO chat_settings(chat_id, lang) VALUES(?, ?) "
            "ON CONFLICT(chat_id) DO UPDATE SET lang = excluded.lang",
            (chat_id, lang),
        )
        conn.commit()


def get_recent_interactions(chat_id: int, limit: int = 10):
    """Return latest (message, answer) pairs for a chat ordered oldest→newest (bounded)."""
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT message, answer FROM interactions
                WHERE chat_id = ? ORDER BY id DESC LIMIT ?""",
            (chat_id, limit),
        )
        rows = cur.fetchall()
    # reverse to chronological order
    return list(reversed(rows))

# -------------------------
# Location helpers
# -------------------------

def set_location(chat_id: int, latitude: float, longitude: float):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO chat_locations(chat_id, latitude, longitude, updated_at)
                VALUES(?,?,?,?)
                ON CONFLICT(chat_id) DO UPDATE SET latitude=excluded.latitude, longitude=excluded.longitude, updated_at=excluded.updated_at""",
            (chat_id, float(latitude), float(longitude), datetime.utcnow().isoformat(timespec="seconds") + "Z"),
        )
        conn.commit()

def get_location(chat_id: int):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT latitude, longitude FROM chat_locations WHERE chat_id = ?", (chat_id,))
        row = cur.fetchone()
        if not row:
            return None
        return float(row[0]), float(row[1])

def clear_location(chat_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM chat_locations WHERE chat_id = ?", (chat_id,))
        conn.commit()
