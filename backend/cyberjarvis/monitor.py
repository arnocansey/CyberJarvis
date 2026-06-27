"""Background threat monitoring with proactive WebSocket alerts."""
from __future__ import annotations

import asyncio
import time

from . import hub, timeline
from .runtime_settings import get_background_monitor, get_incident_mode
from .tools import registry

_last_alert_sig: str | None = None
_last_alert_ts: float = 0


def _scan_once() -> dict | None:
    global _last_alert_sig, _last_alert_ts
    procs = registry.call_tool("analyze_processes", {"min_score": 60})
    conns = registry.call_tool("network_connections", {"only_external": True})
    ioc = registry.call_tool("scan_against_ioc", {})
    baseline = registry.call_tool("compare_network_baseline", {})
    alerts: list[str] = []

    if procs.get("ok"):
        for p in procs["result"].get("processes", []):
            if p.get("band") in ("high", "medium"):
                alerts.append(f"Process {p.get('name')} pid {p.get('pid')} score {p.get('score')}")

    if conns.get("ok"):
        for c in conns["result"].get("connections", []):
            if c.get("suspicious_port"):
                alerts.append(f"Suspicious connection {c.get('process')} -> {c.get('raddr')}")

    if ioc.get("ok"):
        for hit in ioc["result"].get("hits", []):
            alerts.append(f"IOC match ({hit.get('type')}): {hit.get('value')}")

    if baseline.get("ok") and baseline["result"].get("new_count", 0) > 0:
        alerts.append(f"{baseline['result']['new_count']} new network connections vs baseline")

    if not alerts:
        return None

    sig = "|".join(sorted(alerts))[:500]
    now = time.time()
    cooldown = 120 if get_incident_mode() else 300
    if sig == _last_alert_sig and (now - _last_alert_ts) < cooldown:
        return None
    _last_alert_sig = sig
    _last_alert_ts = now
    return {"alerts": alerts, "count": len(alerts)}


async def monitor_loop(interval: float = 90.0) -> None:
    while True:
        try:
            inc = get_incident_mode()
            await asyncio.sleep(15.0 if inc else interval)
            if not get_background_monitor():
                continue
            payload = await asyncio.to_thread(_scan_once)
            if payload:
                text = f"Sir, I detected {payload['count']} anomal{'y' if payload['count'] == 1 else 'ies'}. " + "; ".join(payload["alerts"][:3])
                timeline.record("proactive_alert", text[:80], {"alerts": payload["alerts"][:5]}, severity="warn")
                await hub.broadcast({
                    "type": "proactive_alert",
                    "text": text,
                    "alerts": payload["alerts"],
                    "incident_mode": inc,
                })
        except asyncio.CancelledError:
            break
        except Exception:
            continue
