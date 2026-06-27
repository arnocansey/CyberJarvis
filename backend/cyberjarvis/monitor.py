"""Background threat monitoring with proactive WebSocket alerts."""
from __future__ import annotations

import asyncio
import time

from . import hub
from .runtime_settings import get_background_monitor
from .tools import registry

_last_alert_sig: str | None = None
_last_alert_ts: float = 0


def _scan_once() -> dict | None:
    global _last_alert_sig, _last_alert_ts
    procs = registry.call_tool("analyze_processes", {"min_score": 60})
    conns = registry.call_tool("network_connections", {"only_external": True})
    alerts: list[str] = []

    if procs.get("ok"):
        for p in procs["result"].get("processes", []):
            if p.get("band") in ("high", "medium"):
                alerts.append(f"Process {p.get('name')} pid {p.get('pid')} score {p.get('score')}")

    if conns.get("ok"):
        for c in conns["result"].get("connections", []):
            if c.get("suspicious_port"):
                alerts.append(f"Suspicious connection {c.get('process')} -> {c.get('raddr')}")

    if not alerts:
        return None

    sig = "|".join(sorted(alerts))[:500]
    now = time.time()
    if sig == _last_alert_sig and (now - _last_alert_ts) < 300:
        return None
    _last_alert_sig = sig
    _last_alert_ts = now
    return {"alerts": alerts, "count": len(alerts)}


async def monitor_loop(interval: float = 90.0) -> None:
    while True:
        try:
            await asyncio.sleep(interval)
            if not get_background_monitor():
                continue
            payload = await asyncio.to_thread(_scan_once)
            if payload:
                await hub.broadcast({
                    "type": "proactive_alert",
                    "text": f"Sir, I detected {payload['count']} anomal{'y' if payload['count'] == 1 else 'ies'}. "
                            + "; ".join(payload["alerts"][:3]),
                    "alerts": payload["alerts"],
                })
        except asyncio.CancelledError:
            break
        except Exception:
            continue
