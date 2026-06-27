"""Append-only audit log with a tamper-evident hash chain (SQLite)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
from typing import Any

from .config import settings

_DB_PATH = settings.data_dir / "cyberjarvis.db"
_lock = threading.Lock()


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            action TEXT NOT NULL,
            args TEXT NOT NULL,
            approved_by TEXT NOT NULL,
            result TEXT NOT NULL,
            prev_hash TEXT NOT NULL,
            entry_hash TEXT NOT NULL
        )
        """
    )
    return conn


def record(action: str, args: dict, approved_by: str, result: str) -> dict:
    """Append an action to the audit log, chaining each entry's hash."""
    with _lock:
        conn = _conn()
        try:
            cur = conn.execute("SELECT entry_hash FROM audit_log ORDER BY id DESC LIMIT 1")
            row = cur.fetchone()
            prev_hash = row[0] if row else "GENESIS"
            ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            payload = json.dumps({
                "ts": ts, "action": action, "args": args,
                "approved_by": approved_by, "result": result, "prev_hash": prev_hash,
            }, sort_keys=True)
            entry_hash = hashlib.sha256(payload.encode()).hexdigest()
            conn.execute(
                "INSERT INTO audit_log (ts, action, args, approved_by, result, prev_hash, entry_hash) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (ts, action, json.dumps(args), approved_by, result, prev_hash, entry_hash),
            )
            conn.commit()
            return {"ts": ts, "action": action, "args": args, "approved_by": approved_by,
                    "result": result, "entry_hash": entry_hash}
        finally:
            conn.close()


def recent(limit: int = 50) -> list[dict[str, Any]]:
    conn = _conn()
    try:
        cur = conn.execute(
            "SELECT ts, action, args, approved_by, result, entry_hash FROM audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        )
        out = []
        for ts, action, args, approved_by, result, entry_hash in cur.fetchall():
            out.append({
                "ts": ts, "action": action, "args": json.loads(args),
                "approved_by": approved_by, "result": result, "entry_hash": entry_hash,
            })
        return out
    finally:
        conn.close()
