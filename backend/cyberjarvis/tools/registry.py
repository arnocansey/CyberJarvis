"""Tool registry: schemas, permission classes, and safe dispatch.

Each tool conforms to docs/TOOL_SPEC.md. Successful calls return
{"ok": True, "result": {...}}; failures return the standard error object.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from . import actions, advisor, assistant, clipboard_tool, email_draft, files, git_tools, packet_capture, playbooks, plugins, rag, reminders, sandbox, screenshot, security, security_extended, system, yara_tool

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

# --- Extended security ---
register(Tool(
    "check_persistence", "Scan registry Run keys, scheduled tasks, and startup folder entries.",
    READ_ONLY, {}, lambda: security_extended.check_persistence(),
))
register(Tool(
    "defender_status", "Windows Defender realtime protection and signature status.",
    READ_ONLY, {}, lambda: security_extended.defender_status(),
))
register(Tool(
    "firewall_summary", "Windows Firewall profile settings and risky inbound allow rules.",
    READ_ONLY, {}, lambda: security_extended.firewall_summary(),
))
register(Tool(
    "installed_software", "List installed programs from registry uninstall keys.",
    READ_ONLY, {"limit": "int (optional, default 60)"},
    lambda limit=60: security_extended.installed_software(int(limit)),
))
register(Tool(
    "usb_device_history", "Recent USB plug/unplug events from System log.",
    READ_ONLY, {"hours": "int (optional, default 72)"},
    lambda hours=72: security_extended.usb_device_history(int(hours)),
))
register(Tool(
    "update_network_baseline", "Save current network connections as baseline for drift detection.",
    READ_ONLY, {}, lambda: security_extended.update_network_baseline(),
))
register(Tool(
    "compare_network_baseline", "Compare current connections against saved baseline.",
    READ_ONLY, {}, lambda: security_extended.compare_network_baseline(),
))
register(Tool(
    "scan_against_ioc", "Check active connections against local IOC blocklist (data/ioc_blocklist.json).",
    READ_ONLY, {}, lambda: security_extended.scan_against_ioc(),
))

# --- Playbooks ---
register(Tool(
    "list_playbooks", "List available multi-step playbooks (morning_briefing, security_audit, incident_response).",
    READ_ONLY, {}, lambda: playbooks.list_playbooks(),
))
register(Tool(
    "run_playbook",
    "Run a predefined multi-step playbook by name.",
    READ_ONLY,
    {"name": "str (required: morning_briefing|security_audit|incident_response)"},
    lambda name: playbooks.run_playbook(name),
))

# --- RAG / documents ---
register(Tool(
    "index_folder", "Index text documents in a folder for local full-text search (FTS5).",
    READ_ONLY,
    {"path": "str (required)", "max_files": "int (optional, default 200)"},
    lambda path, max_files=200: rag.index_folder(path, int(max_files)),
))
register(Tool(
    "search_documents", "Search indexed local documents by keyword/phrase.",
    READ_ONLY,
    {"query": "str (required)", "limit": "int (optional, default 8)"},
    lambda query, limit=8: rag.search_documents(query, int(limit)),
))

# --- Productivity ---
register(Tool(
    "capture_screenshot", "Capture the primary screen; optional Windows OCR text. Requires confirmation.",
    ACTION,
    {"include_ocr": "bool (optional, default true)"},
    lambda include_ocr=True: screenshot.capture_screenshot(bool(include_ocr)),
))
register(Tool(
    "read_clipboard", "Read current clipboard text (privacy-sensitive). Requires confirmation.",
    ACTION,
    {"max_chars": "int (optional, default 4000)"},
    lambda max_chars=4000: clipboard_tool.read_clipboard(int(max_chars)),
))
register(Tool(
    "git_status", "Git status for a repository (porcelain + branch).",
    READ_ONLY, {"repo": "str (optional, default .)"},
    lambda repo=".": git_tools.git_status(repo),
))
register(Tool(
    "git_diff_summary", "Git diff --stat summary for a repository.",
    READ_ONLY, {"repo": "str (optional, default .)", "max_files": "int (optional)"},
    lambda repo=".", max_files=15: git_tools.git_diff_summary(repo, int(max_files)),
))
register(Tool(
    "add_reminder", "Add a local reminder/note.",
    READ_ONLY,
    {"title": "str (required)", "body": "str (optional)", "due_at": "str (optional ISO datetime)"},
    lambda title, body="", due_at=None: reminders.add_reminder(title, body, due_at),
))
register(Tool(
    "list_reminders", "List pending reminders.",
    READ_ONLY,
    {"include_done": "bool (optional)", "limit": "int (optional)"},
    lambda include_done=False, limit=30: reminders.list_reminders(bool(include_done), int(limit)),
))
register(Tool(
    "complete_reminder", "Mark a reminder done. Requires confirmation.",
    ACTION, {"reminder_id": "str (required)"},
    lambda reminder_id: reminders.complete_reminder(reminder_id),
))
register(Tool(
    "create_email_draft", "Create a .eml draft file. Requires confirmation.",
    ACTION,
    {"to": "str (required)", "subject": "str (required)", "body": "str (required)", "path": "str (optional)", "open_draft": "bool (optional)"},
    lambda to, subject, body, path=None, open_draft=False: email_draft.create_email_draft(to, subject, body, path, bool(open_draft)),
))

# --- Plugins & MCP ---
register(Tool(
    "list_plugins", "List user Dropped plugins in data/plugins/.",
    READ_ONLY, {}, lambda: plugins.list_plugins(),
))
register(Tool(
    "run_plugin", "Run a user plugin by name. Requires confirmation.",
    ACTION,
    {"name": "str (required)", "args": "dict (optional)"},
    lambda name, args=None: plugins.run_plugin(name, args),
))
register(Tool(
    "list_mcp_servers", "List configured MCP HTTP servers (blocked in offline mode).",
    READ_ONLY, {}, lambda: __import__("cyberjarvis.mcp_client", fromlist=["list_mcp_servers"]).list_mcp_servers(),
))
register(Tool(
    "call_mcp_tool", "Call a tool on a configured MCP server. Requires confirmation; blocked offline.",
    ACTION,
    {"server_name": "str (required)", "tool_name": "str (required)", "arguments": "dict (optional)"},
    lambda server_name, tool_name, arguments=None: __import__(
        "cyberjarvis.mcp_client", fromlist=["call_mcp_tool"]
    ).call_mcp_tool(server_name, tool_name, arguments),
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
