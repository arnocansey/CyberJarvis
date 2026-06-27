"""Local reminders and notes (SQLite)."""
from __future__ import annotations

import sqlite3
import threading
import time
import uuid
from typing import Any

from ..config import settings

_DB = settings.data_dir / "cyberjarvis.db"
_lock = threading.Lock()


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reminders (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            body TEXT NOT NULL DEFAULT '',
            due_at TEXT,
            done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )
    return conn


def add_reminder(title: str, body: str = "", due_at: str | None = None) -> dict:
    title = (title or "").strip()
    if not title:
        raise ValueError("title is required")
    rid = f"r_{uuid.uuid4().hex[:10]}"
    created = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with _lock:
        conn = _conn()
        try:
            conn.execute(
                "INSERT INTO reminders (id, title, body, due_at, done, created_at) VALUES (?, ?, ?, ?, 0, ?)",
                (rid, title, body or "", due_at, created),
            )
            conn.commit()
        finally:
            conn.close()
    return {"id": rid, "title": title, "body": body, "due_at": due_at, "created_at": created}


def list_reminders(include_done: bool = False, limit: int = 30) -> dict:
    with _lock:
        conn = _conn()
        try:
            if include_done:
                cur = conn.execute(
                    "SELECT id, title, body, due_at, done, created_at FROM reminders ORDER BY created_at DESC LIMIT ?",
                    (int(limit),),
                )
            else:
                cur = conn.execute(
                    "SELECT id, title, body, due_at, done, created_at FROM reminders WHERE done=0 "
                    "ORDER BY due_at IS NULL, due_at ASC LIMIT ?",
                    (int(limit),),
                )
            items = [
                {"id": r[0], "title": r[1], "body": r[2], "due_at": r[3], "done": bool(r[4]), "created_at": r[5]}
                for r in cur.fetchall()
            ]
        finally:
            conn.close()
    return {"reminders": items, "count": len(items)}


def complete_reminder(reminder_id: str) -> dict:
    with _lock:
        conn = _conn()
        try:
            conn.execute("UPDATE reminders SET done=1 WHERE id=?", (reminder_id,))
            conn.commit()
            cur = conn.execute("SELECT id, title FROM reminders WHERE id=?", (reminder_id,))
            row = cur.fetchone()
        finally:
            conn.close()
    if not row:
        raise LookupError(f"Reminder not found: {reminder_id}")
    return {"id": row[0], "title": row[1], "done": True}
