"""Seeded "incident" data so demos always surface a compelling finding.

Everything here is benign fake data, only merged into tool output when
CYBERJARVIS_DEMO is enabled. See docs/DEMO_SCRIPT.md.
"""
from __future__ import annotations

from .config import settings

SEEDED_PID = 4567
SEEDED_PROCESS_NAME = "suspicious.exe"
SEEDED_REMOTE_IP = "203.0.113.5"  # reserved TEST-NET-3, safe placeholder
SEEDED_PORT = 4444


def enabled() -> bool:
    return settings.demo_mode


def seeded_process() -> dict:
    return {
        "name": SEEDED_PROCESS_NAME,
        "pid": SEEDED_PID,
        "cpu_percent": 87.0,
        "signed": False,
        "active_factors": [
            "unsigned_binary",
            "high_cpu",
            "unknown_process",
            "many_connections",
        ],
    }


def seeded_connection() -> dict:
    return {
        "pid": SEEDED_PID,
        "process": SEEDED_PROCESS_NAME,
        "laddr": "192.168.1.10:51000",
        "raddr": f"{SEEDED_REMOTE_IP}:{SEEDED_PORT}",
        "status": "ESTABLISHED",
        "unseen_ip": True,
        "suspicious_port": True,
    }


def seeded_events() -> list[dict]:
    return [
        {"type": "failed_login", "time": "14:23:00", "detail": "user=peter source=10.0.0.9"},
        {"type": "failed_login", "time": "14:23:04", "detail": "user=peter source=10.0.0.9"},
        {"type": "failed_login", "time": "14:23:09", "detail": "user=peter source=10.0.0.9"},
        {"type": "failed_login", "time": "14:23:14", "detail": "user=peter source=10.0.0.9"},
        {"type": "failed_login", "time": "14:23:18", "detail": "user=peter source=10.0.0.9"},
        {"type": "new_process", "time": "14:23:10", "detail": f"{SEEDED_PROCESS_NAME} launched"},
    ]
