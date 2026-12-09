"""SQLite storage for users, in-progress questionnaires and generated programmes.

Questionnaire progress is saved after every answer, so a restart of the bot
or of the web server never loses a user's place.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_key     TEXT PRIMARY KEY,
    platform     TEXT NOT NULL,
    display_name TEXT,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sessions (
    user_key   TEXT PRIMARY KEY REFERENCES users(user_key) ON DELETE CASCADE,
    step       TEXT,
    responses  TEXT NOT NULL DEFAULT '{}',
    selection  TEXT NOT NULL DEFAULT '[]',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS programmes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_key   TEXT NOT NULL REFERENCES users(user_key) ON DELETE CASCADE,
    responses  TEXT NOT NULL,
    zone       TEXT NOT NULL,
    programme  TEXT NOT NULL,
    nutrition  TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_programmes_user ON programmes(user_key, id);
"""


class Database:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(self.path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    # ------------------------------------------------------------- users
    def ensure_user(self, user_key: str, platform: str, display_name: str = "") -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO users (user_key, platform, display_name) VALUES (?, ?, ?) "
                "ON CONFLICT(user_key) DO UPDATE SET display_name = excluded.display_name",
                (user_key, platform, display_name),
            )

    @staticmethod
    def _touch_user(conn: sqlite3.Connection, user_key: str) -> None:
        platform = user_key.split(":", 1)[0] if ":" in user_key else "unknown"
        conn.execute("INSERT OR IGNORE INTO users (user_key, platform) VALUES (?, ?)",
                     (user_key, platform))

    # ---------------------------------------------------------- sessions
    def get_session(self, user_key: str) -> dict:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE user_key = ?", (user_key,)).fetchone()
        if not row:
            return {"step": None, "responses": {}, "selection": []}
        return {
            "step": row["step"],
            "responses": json.loads(row["responses"]),
            "selection": json.loads(row["selection"]),
        }

    def save_session(self, user_key: str, step: Optional[str], responses: dict,
                     selection: Optional[list] = None) -> None:
        with self._connect() as conn:
            self._touch_user(conn, user_key)
            conn.execute(
                "INSERT INTO sessions (user_key, step, responses, selection, updated_at) "
                "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP) "
                "ON CONFLICT(user_key) DO UPDATE SET step = excluded.step, "
                "responses = excluded.responses, selection = excluded.selection, "
                "updated_at = CURRENT_TIMESTAMP",
                (user_key, step, json.dumps(responses, ensure_ascii=False),
                 json.dumps(selection or [], ensure_ascii=False)),
            )

    def clear_session(self, user_key: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM sessions WHERE user_key = ?", (user_key,))

    # -------------------------------------------------------- programmes
    def save_programme(self, user_key: str, responses: dict, programme: dict,
                       nutrition: dict) -> int:
        with self._connect() as conn:
            self._touch_user(conn, user_key)
            cur = conn.execute(
                "INSERT INTO programmes (user_key, responses, zone, programme, nutrition) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_key, json.dumps(responses, ensure_ascii=False), programme["zone"],
                 json.dumps(programme, ensure_ascii=False),
                 json.dumps(nutrition, ensure_ascii=False)),
            )
            return cur.lastrowid

    def latest_programme(self, user_key: str) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM programmes WHERE user_key = ? ORDER BY id DESC LIMIT 1", (user_key,)
            ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "responses": json.loads(row["responses"]),
            "programme": json.loads(row["programme"]),
            "nutrition": json.loads(row["nutrition"]),
        }

    def delete_user(self, user_key: str) -> None:
        """Remove every record of a user (GDPR-style erase)."""
        with self._connect() as conn:
            conn.execute("DELETE FROM users WHERE user_key = ?", (user_key,))

    def stats(self) -> dict:
        with self._connect() as conn:
            users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            programmes = conn.execute("SELECT COUNT(*) FROM programmes").fetchone()[0]
            zones = dict(conn.execute(
                "SELECT zone, COUNT(*) FROM programmes GROUP BY zone").fetchall())
        return {"users": users, "programmes": programmes, "zones": zones}
