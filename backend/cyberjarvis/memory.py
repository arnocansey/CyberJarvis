"""Conversation memory (SQLite) and report export."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from typing import Any

from .config import settings

_DB_PATH = settings.data_dir / "cyberjarvis.db"
_lock = threading.Lock()


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            ts TEXT NOT NULL,
            role TEXT NOT NULL,
            text TEXT NOT NULL,
            meta TEXT NOT NULL DEFAULT '{}'
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_conv_session ON conversations(session_id, id)")
    return conn


def log_message(session_id: str, role: str, text: str, meta: dict | None = None) -> None:
    if not (text or "").strip():
        return
    with _lock:
        conn = _conn()
        try:
            ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            conn.execute(
                "INSERT INTO conversations (session_id, ts, role, text, meta) VALUES (?, ?, ?, ?, ?)",
                (session_id, ts, role, text, json.dumps(meta or {})),
            )
            conn.commit()
        finally:
            conn.close()


def new_session_id() -> str:
    return f"s_{uuid.uuid4().hex[:12]}"


def recent_messages(session_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
    conn = _conn()
    try:
        if session_id:
            cur = conn.execute(
                "SELECT session_id, ts, role, text, meta FROM conversations "
                "WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                (session_id, limit),
            )
        else:
            cur = conn.execute(
                "SELECT session_id, ts, role, text, meta FROM conversations ORDER BY id DESC LIMIT ?",
                (limit,),
            )
        rows = cur.fetchall()
        out = []
        for sid, ts, role, text, meta in reversed(rows):
            out.append({"session_id": sid, "ts": ts, "role": role, "text": text, "meta": json.loads(meta)})
        return out
    finally:
        conn.close()


def export_markdown(session_id: str | None = None, limit: int = 500) -> str:
    msgs = recent_messages(session_id, limit)
    lines = ["# CyberJarvis Session Report", "", f"Generated: {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}", ""]
    if session_id:
        lines.append(f"Session: `{session_id}`")
        lines.append("")
    for m in msgs:
        who = m["role"].upper()
        lines.append(f"## [{m['ts']}] {who}")
        lines.append("")
        lines.append(m["text"])
        lines.append("")
    return "\n".join(lines)


def export_json(session_id: str | None = None, limit: int = 500) -> dict:
    return {"session_id": session_id, "messages": recent_messages(session_id, limit)}
