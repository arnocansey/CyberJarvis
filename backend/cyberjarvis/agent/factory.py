"""Factory for agent sessions (hand-rolled or LangGraph)."""
from __future__ import annotations

from ..config import settings
from .graph_runner import GraphSession
from .loop import Session


def make_session(session_id: str | None = None):
    if settings.agent_mode == "langgraph":
        return GraphSession(session_id)
    return Session(session_id)
