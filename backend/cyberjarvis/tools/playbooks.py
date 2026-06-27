"""Predefined playbooks: multi-step routines executed sequentially."""
from __future__ import annotations

from typing import Any

from cyberjarvis import timeline
from . import registry

PLAYBOOKS: dict[str, dict] = {
    "morning_briefing": {
        "description": "Security snapshot, failed logins, system info, and summary",
        "steps": [
            {"tool": "system_info", "args": {}},
            {"tool": "analyze_processes", "args": {"min_score": 40}},
            {"tool": "recent_security_events", "args": {"hours": 24}},
            {"tool": "network_connections", "args": {"only_external": True}},
        ],
    },
    "security_audit": {
        "description": "Deep security audit: processes, persistence, firewall, defender",
        "steps": [
            {"tool": "analyze_processes", "args": {}},
            {"tool": "check_persistence", "args": {}},
            {"tool": "defender_status", "args": {}},
            {"tool": "firewall_summary", "args": {}},
            {"tool": "list_listening_ports", "args": {}},
        ],
    },
    "incident_response": {
        "description": "Incident triage: processes, network, IOC scan, events",
        "steps": [
            {"tool": "analyze_processes", "args": {"min_score": 30}},
            {"tool": "network_connections", "args": {"only_external": True}},
            {"tool": "scan_against_ioc", "args": {}},
            {"tool": "recent_security_events", "args": {"hours": 48}},
            {"tool": "compare_network_baseline", "args": {}},
        ],
    },
}


def list_playbooks() -> dict:
    return {
        "playbooks": [
            {"name": k, "description": v["description"], "steps": len(v["steps"])}
            for k, v in PLAYBOOKS.items()
        ]
    }


def run_playbook(name: str) -> dict:
    pb = PLAYBOOKS.get(name.strip().lower())
    if not pb:
        raise ValueError(f"Unknown playbook: {name}. Available: {', '.join(PLAYBOOKS)}")

    results: list[dict[str, Any]] = []
    for step in pb["steps"]:
        tool_name = step["tool"]
        args = step.get("args") or {}
        obs = registry.call_tool(tool_name, args)
        results.append({"tool": tool_name, "args": args, "result": obs})
        timeline.record("playbook_step", tool_name, {"playbook": name, "ok": obs.get("ok")})

    timeline.record("playbook_complete", name, {"steps": len(results)})
    return {
        "playbook": name,
        "description": pb["description"],
        "steps_run": len(results),
        "results": results,
    }
