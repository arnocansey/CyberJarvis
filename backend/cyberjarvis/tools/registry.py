"""Tool registry: schemas, permission classes, and safe dispatch.

Each tool conforms to docs/TOOL_SPEC.md. Successful calls return
{"ok": True, "result": {...}}; failures return the standard error object.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from . import actions, advisor, assistant, files, packet_capture, sandbox, security, system, yara_tool

READ_ONLY = "read-only"
ACTION = "action"

# Launch tools that optionally require confirmation when confirm_launch is enabled.
LAUNCH_TOOLS = frozenset({"open_application", "open_url", "open_path"})


@dataclass
class Tool:
    name: str
    description: str
    permission: str
    parameters: dict[str, Any]  # JSON-schema-ish, for the LLM prompt
    func: Callable[..., dict]

    @property
    def is_action(self) -> bool:
        return self.permission == ACTION


def _err(code: str, message: str, detail: str = "") -> dict:
    out = {"ok": False, "error": {"code": code, "message": message}}
    if detail:
        out["error"]["detail"] = detail
    return out


TOOLS: dict[str, Tool] = {}


def register(tool: Tool) -> None:
    TOOLS[tool.name] = tool


def needs_confirmation(tool: Tool) -> bool:
    """Whether the agent must ask the user before running this tool."""
    if tool.is_action:
        return True
    if tool.name in LAUNCH_TOOLS:
        from ..runtime_settings import get_confirm_launch
        return get_confirm_launch()
    return False


register(Tool(
    "system_info", "Get OS, hostname, CPU%, memory%, uptime, and logged-in user.",
    READ_ONLY, {}, lambda: system.system_info(),
))
register(Tool(
    "analyze_processes",
    "Enumerate processes, compute risk scores, and flag suspicious ones.",
    READ_ONLY,
    {"top_n": "int (optional, default 50)", "min_score": "int (optional, default 0)"},
    lambda top_n=50, min_score=0: security.analyze_processes(int(top_n), int(min_score)),
))
register(Tool(
    "network_connections",
    "List active network connections; flags unseen IPs and suspicious ports.",
    READ_ONLY,
    {"only_external": "bool (optional, default true)"},
    lambda only_external=True: security.network_connections(bool(only_external)),
))
register(Tool(
    "list_listening_ports", "List local listening ports and owning processes.",
    READ_ONLY, {}, lambda: security.list_listening_ports(),
))
register(Tool(
    "recent_security_events",
    "Read recent security events such as failed logins and new processes.",
    READ_ONLY,
    {"hours": "int (optional, default 24)", "types": "list[str] (optional)"},
    lambda hours=24, types=None: security.recent_security_events(int(hours), types),
))
register(Tool(
    "analyze_file",
    "Offline-first file analysis: SHA256 + entropy (+ optional VirusTotal by hash).",
    READ_ONLY,
    {"path": "str (required)", "use_virustotal": "bool (optional, default false)"},
    lambda path, use_virustotal=False: files.analyze_file(path, bool(use_virustotal)),
))
register(Tool(
    "explain_port", "Explain a network port: service, risk level, and summary.",
    READ_ONLY, {"port": "int (required)"}, lambda port: advisor.explain_port(int(port)),
))
register(Tool(
    "port_scan",
    "Scan TCP ports on a host (uses nmap if installed). Defaults to localhost; "
    "scanning external hosts requires authorized=true.",
    READ_ONLY,
    {
        "target": "str (optional, default 127.0.0.1)",
        "ports": "str (optional, e.g. '1-1024' or '22,80,443'; default common ports)",
        "authorized": "bool (optional, required true for non-local targets)",
    },
    lambda target="127.0.0.1", ports=None, authorized=False: security.port_scan(
        target, ports, bool(authorized)
    ),
))
register(Tool(
    "terminate_process", "Terminate a process by PID. Requires user confirmation.",
    ACTION, {"pid": "int (required)"}, lambda pid: actions.terminate_process(int(pid)),
))

# --- Assistant / automation (the JARVIS productivity side) ---
register(Tool(
    "open_application",
    "Launch an app (notepad, calculator, vscode, word, excel, powerpoint, explorer, "
    "paint, edge, chrome, terminal, task manager). Optional 'target' file/url to open with it.",
    READ_ONLY,
    {"app": "str (required)", "target": "str (optional file path or url)"},
    lambda app, target=None: assistant.open_application(app, target),
))
register(Tool(
    "open_url", "Open a website in the default browser.",
    READ_ONLY, {"url": "str (required)"}, lambda url: assistant.open_url(url),
))
register(Tool(
    "open_path", "Open a file or folder with its default application.",
    READ_ONLY, {"path": "str (required)"}, lambda path: assistant.open_path(path),
))
register(Tool(
    "list_directory", "List files and folders in a directory.",
    READ_ONLY,
    {"path": "str (optional, default current dir)", "max_entries": "int (optional)"},
    lambda path=".", max_entries=100: assistant.list_directory(path, int(max_entries)),
))
register(Tool(
    "read_document",
    "Read text from a document: txt/code/markdown/csv/json, .docx, or .pdf.",
    READ_ONLY,
    {"path": "str (required)", "max_chars": "int (optional, default 6000)"},
    lambda path, max_chars=6000: assistant.read_document(path, int(max_chars)),
))
register(Tool(
    "write_text_file",
    "Create or overwrite a text/code file. Requires confirmation.",
    ACTION,
    {"path": "str (required)", "content": "str (required)", "overwrite": "bool (optional)"},
    lambda path, content="", overwrite=False: assistant.write_text_file(path, content, bool(overwrite)),
))
register(Tool(
    "create_word_document",
    "Create a Microsoft Word (.docx) document with optional title. Requires confirmation.",
    ACTION,
    {"path": "str (required)", "content": "str (required)", "title": "str (optional)", "overwrite": "bool (optional)"},
    lambda path, content="", title=None, overwrite=False: assistant.create_word_document(path, content, title, bool(overwrite)),
))
register(Tool(
    "run_code_snippet",
    "Run a short Python snippet in a sandbox (stdlib math/json/re etc.; no os/network/files). "
    "Requires user confirmation. Use to verify code the user asked for.",
    ACTION,
    {"code": "str (required)", "language": "str (optional, default python)", "timeout": "int (optional seconds, max 30)"},
    lambda code, language="python", timeout=12: sandbox.run_code_snippet(code, language, int(timeout)),
))
register(Tool(
    "yara_scan_file",
    "Scan a file with YARA rules (default rules in data/yara_rules). Read-only.",
    READ_ONLY,
    {"path": "str (required)", "rules_path": "str (optional custom .yar file)"},
    lambda path, rules_path=None: yara_tool.yara_scan_file(path, rules_path),
))
register(Tool(
    "capture_packets",
    "Capture live network packets for a few seconds (scapy; requires Npcap on Windows). Read-only.",
    READ_ONLY,
    {"seconds": "int (optional, default 5, max 15)", "interface": "str (optional)", "max_packets": "int (optional)"},
    lambda seconds=5, interface=None, max_packets=200: packet_capture.capture_packets(
        int(seconds), interface, int(max_packets)
    ),
))


def tool_catalog() -> list[dict]:
    """Compact tool list for the LLM system prompt."""
    return [
        {"name": t.name, "description": t.description, "permission": t.permission, "parameters": t.parameters}
        for t in TOOLS.values()
    ]


def call_tool(name: str, args: dict | None) -> dict:
    args = args or {}
    tool = TOOLS.get(name)
    if tool is None:
        return _err("NOT_FOUND", f"Unknown tool: {name}")
    try:
        result = tool.func(**args)
        return {"ok": True, "result": result}
    except FileNotFoundError as exc:
        return _err("NOT_FOUND", f"File not found: {exc}")
    except LookupError as exc:
        return _err("NOT_FOUND", str(exc))
    except PermissionError as exc:
        return _err("PERMISSION_DENIED", str(exc))
    except (ValueError, TypeError) as exc:
        return _err("INVALID_INPUT", str(exc))
    except Exception as exc:
        return _err("INTERNAL", "Tool execution failed", str(exc)[:200])
