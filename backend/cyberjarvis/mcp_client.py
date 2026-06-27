"""Minimal MCP HTTP client — call configured remote MCP tool servers when online."""
from __future__ import annotations

import json
from typing import Any

import httpx

from cyberjarvis.config import settings
from cyberjarvis.runtime_settings import get_offline_mode

_CONFIG = settings.data_dir / "mcp_servers.json"


def _load_servers() -> list[dict]:
    if not _CONFIG.exists():
        sample = {
            "servers": [
                {
                    "name": "example",
                    "url": "http://127.0.0.1:3000/mcp",
                    "enabled": False,
                    "note": "Set enabled:true and url to your MCP HTTP bridge",
                }
            ]
        }
        _CONFIG.parent.mkdir(parents=True, exist_ok=True)
        _CONFIG.write_text(json.dumps(sample, indent=2), encoding="utf-8")
        return sample.get("servers", [])
    try:
        data = json.loads(_CONFIG.read_text(encoding="utf-8"))
        return data.get("servers", []) if isinstance(data, dict) else []
    except Exception:
        return []


def list_mcp_servers() -> dict:
    servers = _load_servers()
    return {
        "servers": [{"name": s.get("name"), "url": s.get("url"), "enabled": bool(s.get("enabled"))} for s in servers],
        "config": str(_CONFIG),
        "offline_mode": get_offline_mode(),
    }


def call_mcp_tool(server_name: str, tool_name: str, arguments: dict | None = None) -> dict:
    if get_offline_mode():
        return {"ok": False, "error": "MCP calls blocked in offline mode"}
    servers = _load_servers()
    srv = next((s for s in servers if s.get("name") == server_name and s.get("enabled")), None)
    if not srv:
        raise LookupError(f"MCP server not found or disabled: {server_name}")
    url = str(srv.get("url", "")).rstrip("/")
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments or {}}}
    try:
        resp = httpx.post(url, json=payload, timeout=30.0)
        resp.raise_for_status()
        data = resp.json()
        return {"server": server_name, "tool": tool_name, "response": data}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "server": server_name, "tool": tool_name}
