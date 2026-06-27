"""System information tool (read-only)."""
from __future__ import annotations

import platform
import time

try:
    import psutil

    HAS_PSUTIL = True
except Exception:  # pragma: no cover - psutil should be installed
    HAS_PSUTIL = False

_BOOT_FALLBACK = time.time()


def system_info() -> dict:
    if not HAS_PSUTIL:
        return {
            "os": platform.platform(),
            "hostname": platform.node(),
            "cpu_percent": 0.0,
            "mem_percent": 0.0,
            "uptime_seconds": int(time.time() - _BOOT_FALLBACK),
            "logged_in_user": "unknown",
            "note": "psutil unavailable; limited info",
        }

    try:
        users = psutil.users()
        user = users[0].name if users else "unknown"
    except Exception:
        user = "unknown"

    return {
        "os": platform.platform(),
        "hostname": platform.node(),
        "cpu_percent": round(psutil.cpu_percent(interval=0.2), 1),
        "mem_percent": round(psutil.virtual_memory().percent, 1),
        "uptime_seconds": int(time.time() - psutil.boot_time()),
        "logged_in_user": user,
    }
