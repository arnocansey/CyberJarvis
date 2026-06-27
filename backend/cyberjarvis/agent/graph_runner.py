"""LangGraph multi-agent supervisor (optional via CYBERJARVIS_AGENT=langgraph)."""
from __future__ import annotations

import json
from typing import Awaitable, Callable, TypedDict

from langgraph.graph import END, StateGraph

from ..brain.provider import get_provider_for_route
from .. import memory
from .loop import Session, _parse

EmitFn = Callable[[dict], Awaitable[None]]
ConfirmFn = Callable[[str, dict, str], Awaitable[bool]]

ROLE_PROMPTS = {
    "security": (
        "You are the SECURITY specialist. Prioritize analyze_processes, network_connections, "
        "recent_security_events, analyze_file, yara_scan_file, capture_packets, port_scan, explain_port, "
        "check_persistence, defender_status, firewall_summary, scan_against_ioc, run_playbook (security_audit/incident_response)."
    ),
    "assistant": (
        "You are the AUTOMATION specialist. Prioritize open_application, open_url, open_path, "
        "read_document, write_text_file, create_word_document, run_code_snippet, list_directory, "
        "search_documents, git_status, add_reminder, create_email_draft, run_playbook (morning_briefing)."
    ),
    "chat": (
        "You are the CONVERSATION specialist. Answer directly with a final response when no tool is needed."
    ),
}


class RouteState(TypedDict):
    user_text: str
    route: str


def _classify(user_text: str) -> str:
    provider = get_provider_for_route("chat")
    prompt = [
        {"role": "system", "content": (
            "Classify the user message into exactly one category: security, assistant, or chat. "
            'Respond with JSON only: {"route": "security|assistant|chat"}'
        )},
        {"role": "user", "content": user_text},
    ]
    try:
        raw = provider.complete(prompt)
        data = _parse(raw)
        route = str(data.get("route") or data.get("final", "chat")).strip().lower()
        if route not in ROLE_PROMPTS:
            if "security" in route or "scan" in route:
                return "security"
            if "open" in route or "write" in route or "file" in route:
                return "assistant"
            return "chat"
        return route
    except Exception:
        t = user_text.lower()
        if any(k in t for k in ("security", "scan", "port", "virus", "malware", "process", "network")):
            return "security"
        if any(k in t for k in ("open", "write", "notepad", "word", "file", "run print", "code")):
            return "assistant"
        return "chat"


def _build_graph():
    graph = StateGraph(RouteState)

    def router(state: RouteState) -> RouteState:
        return {"user_text": state["user_text"], "route": _classify(state["user_text"])}

    graph.add_node("router", router)
    graph.set_entry_point("router")
    graph.add_edge("router", END)
    return graph.compile()


_GRAPH = _build_graph()


class GraphSession:
    """Routes each turn through LangGraph, then runs a role-tuned hand-rolled session."""

    def __init__(self, session_id: str | None = None) -> None:
        self.session_id = session_id or memory.new_session_id()
        self._inner = Session(self.session_id)

    async def run_turn(self, user_text: str, emit: EmitFn, confirm: ConfirmFn, turn_id: str) -> str:
        state = _GRAPH.invoke({"user_text": user_text, "route": "chat"})
        route = state.get("route", "chat")
        await emit({"type": "agent_route", "id": turn_id, "route": route})
        extra = ROLE_PROMPTS.get(route, ROLE_PROMPTS["chat"])
        self._inner.set_role(extra)
        self._inner.provider = get_provider_for_route(route)
        return await self._inner.run_turn(user_text, emit, confirm, turn_id)
