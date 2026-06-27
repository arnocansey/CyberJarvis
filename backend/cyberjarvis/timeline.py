"""Security & ops timeline (SQLite event feed for UI)."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any

from cyberjarvis.config import settings

_DB = settings.data_dir / "cyberjarvis.db"
_lock = threading.Lock()


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS timeline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT '{}',
            severity TEXT NOT NULL DEFAULT 'info'
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_timeline_ts ON timeline(id DESC)")
    return conn


def record(kind: str, title: str, detail: dict | None = None, severity: str = "info") -> None:
    with _lock:
        conn = _conn()
        try:
            ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            conn.execute(
                "INSERT INTO timeline (ts, kind, title, detail, severity) VALUES (?, ?, ?, ?, ?)",
                (ts, kind, title, json.dumps(detail or {}), severity),
            )
            conn.commit()
        finally:
            conn.close()


def recent(limit: int = 80) -> list[dict[str, Any]]:
    conn = _conn()
    try:
        cur = conn.execute(
            "SELECT ts, kind, title, detail, severity FROM timeline ORDER BY id DESC LIMIT ?",
            (int(limit),),
        )
        out = []
        for ts, kind, title, detail, severity in cur.fetchall():
            out.append({
                "ts": ts, "kind": kind, "title": title,
                "detail": json.loads(detail or "{}"), "severity": severity,
            })
        return out
    finally:
        conn.close()
