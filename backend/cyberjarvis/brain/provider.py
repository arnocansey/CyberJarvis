"""LLM brain providers. Default: Ollama (local). Fallback: deterministic Mock.

A provider implements `complete(messages) -> str`, returning raw model text.
The agent loop is responsible for parsing the JSON action/final protocol.
"""
from __future__ import annotations

import json
import re
from typing import Protocol

from ..config import settings


class Provider(Protocol):
    name: str

    def complete(self, messages: list[dict]) -> str: ...


class OllamaError(RuntimeError):
    pass


class OllamaProvider:
    name = "ollama"

    def __init__(self, host: str, model: str):
        self.host = host
        self.model = model

    def complete(self, messages: list[dict]) -> str:
        import httpx

        try:
            resp = httpx.post(
                f"{self.host}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "format": "json",
                    "options": {"temperature": 0.2},
                },
                timeout=settings.ollama_timeout,
            )
        except httpx.RequestError as exc:
            raise OllamaError(f"Cannot reach Ollama at {self.host}: {exc}") from exc

        if resp.status_code == 404:
            raise OllamaError(
                f"Model '{self.model}' is not available in Ollama. Run: ollama pull {self.model}"
            )
        resp.raise_for_status()
        return resp.json()["message"]["content"]

    def list_models(self) -> list[str]:
        try:
            import httpx

            r = httpx.get(f"{self.host}/api/tags", timeout=4.0)
            r.raise_for_status()
            return [m.get("name", "") for m in r.json().get("models", [])]
        except Exception:
            return []

    def health(self) -> bool:
        try:
            import httpx

            r = httpx.get(f"{self.host}/api/tags", timeout=3.0)
            return r.status_code == 200
        except Exception:
            return False

    def has_model(self) -> bool:
        models = self.list_models()
        # match exact or family prefix (e.g. "llama3" matches "llama3:latest")
        return any(m == self.model or m.split(":")[0] == self.model.split(":")[0] for m in models)


class MockProvider:
    """Deterministic brain: scripts a believable agentic plan without an LLM.

    It inspects the latest user message and how many tool observations have
    already been returned this turn, then emits the next JSON step.
    """

    name = "mock"

    def complete(self, messages: list[dict]) -> str:
        user_text, observations = self._context(messages)
        text = user_text.lower()

        # Intent: terminate / kill a process
        m = re.search(r"\b(kill|terminate|stop)\b.*?(\d{2,6})?", text)
        if any(k in text for k in ["terminate", "kill the", "kill process", "stop the process"]):
            pid = self._find_pid(text) or 4567
            if not observations:
                return json.dumps({"action": "terminate_process", "args": {"pid": pid}})
            return json.dumps({"final": f"Process {pid} terminated successfully. The action has been logged."})

        # Intent: explain a port
        port = self._find_port(text)
        if port is not None and ("port" in text or "dangerous" in text):
            if not observations:
                return json.dumps({"action": "explain_port", "args": {"port": port}})
            info = observations[-1]
            return json.dumps({"final": self._summarize_port(info)})

        # Intent: analyze a file
        if "analyze" in text and ("file" in text or "\\" in user_text or "/" in user_text or ".exe" in text):
            path = self._find_path(user_text)
            if not observations:
                return json.dumps({"action": "analyze_file", "args": {"path": path, "use_virustotal": False}})
            return json.dumps({"final": self._summarize_file(observations[-1])})

        # Intent: security status / scan (multi-tool plan)
        if any(k in text for k in ["security", "scan", "suspicious", "status", "check my", "anything wrong"]):
            plan = ["analyze_processes", "network_connections", "recent_security_events"]
            if len(observations) < len(plan):
                return json.dumps({"action": plan[len(observations)], "args": {}})
            return json.dumps({"final": self._summarize_scan(observations)})

        # Default conversational reply
        return json.dumps({"final": "Cyber Jarvis online. Ask me to check your security status, "
                                    "explain a port, analyze a file, or scan for suspicious activity."})

    # --- helpers -------------------------------------------------------
    def _context(self, messages: list[dict]) -> tuple[str, list[dict]]:
        user_text = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_text = msg.get("content", "")
                break
        observations: list[dict] = []
        seen_user = False
        for msg in messages:
            if msg.get("role") == "user":
                observations = []  # reset to only this turn's observations
                seen_user = True
            elif seen_user and msg.get("role") == "tool":
                try:
                    observations.append(json.loads(msg.get("content", "{}")))
                except Exception:
                    observations.append({})
        return user_text, observations

    def _find_pid(self, text: str) -> int | None:
        m = re.search(r"\b(\d{2,6})\b", text)
        return int(m.group(1)) if m else None

    def _find_port(self, text: str) -> int | None:
        m = re.search(r"port\s+(\d{1,5})", text)
        if m:
            return int(m.group(1))
        m = re.search(r"\b(\d{2,5})\b", text)
        return int(m.group(1)) if m else None

    def _find_path(self, text: str) -> str:
        m = re.search(r"([A-Za-z]:\\[^\s\"']+|/[^\s\"']+|[^\s\"']+\.exe)", text)
        return m.group(1) if m else "C:\\Users\\Public\\Downloads\\setup.exe"

    def _summarize_port(self, info: dict) -> str:
        r = info.get("result", info)
        return (f"Port {r.get('port')} is used by {r.get('service')} (risk: {r.get('risk')}). "
                f"{r.get('summary')}")

    def _summarize_file(self, info: dict) -> str:
        r = info.get("result", info)
        packed = "indicates possible packing or obfuscation" if r.get("packing_suspected") else "looks normal"
        return (f"SHA256 computed ({str(r.get('sha256'))[:16]}...). Entropy is {r.get('entropy')}, which {packed}. "
                f"VirusTotal: {'enabled' if r.get('virustotal', {}).get('available') else 'offline/disabled'}.")

    def _summarize_scan(self, observations: list[dict]) -> str:
        procs = observations[0].get("result", {}).get("processes", []) if observations else []
        conns = observations[1].get("result", {}).get("connections", []) if len(observations) > 1 else []
        events = observations[2].get("result", {}) if len(observations) > 2 else {}
        top = procs[0] if procs else None
        parts = []
        if top:
            parts.append(f"Process {top['name']} (PID {top['pid']}) scored {top['score']}/100 ({top['band']})")
        bad_conn = next((c for c in conns if c.get("suspicious_port")), None)
        if bad_conn:
            parts.append(f"with an outbound connection to {bad_conn['raddr']}")
        fails = events.get("failed_logins", 0)
        if fails:
            parts.append(f"and {fails} failed logins in the last hour")
        if not parts:
            return "Scan complete. No suspicious activity detected."
        return "Warning. " + ", ".join(parts) + ". Would you like me to terminate the suspicious process?"


_PROVIDER: Provider | None = None
_STATUS: dict = {}


def _build_provider() -> tuple[Provider, dict]:
    if settings.provider == "ollama":
        prov = OllamaProvider(settings.ollama_host, settings.ollama_model)
        if not prov.health():
            return MockProvider(), {
                "active": "mock",
                "requested": "ollama",
                "reason": f"Ollama not reachable at {settings.ollama_host}",
                "model": settings.ollama_model,
            }
        if not prov.has_model():
            return MockProvider(), {
                "active": "mock",
                "requested": "ollama",
                "reason": f"Model '{settings.ollama_model}' not pulled (run: ollama pull {settings.ollama_model})",
                "model": settings.ollama_model,
                "available_models": prov.list_models(),
            }
        return prov, {
            "active": "ollama",
            "requested": "ollama",
            "model": settings.ollama_model,
            "available_models": prov.list_models(),
        }
    return MockProvider(), {"active": "mock", "requested": settings.provider}


def get_provider(refresh: bool = False) -> Provider:
    global _PROVIDER, _STATUS
    if _PROVIDER is None or refresh:
        _PROVIDER, _STATUS = _build_provider()
    return _PROVIDER


def provider_status(refresh: bool = False) -> dict:
    global _STATUS
    if not _STATUS or refresh:
        get_provider(refresh=True)
    return _STATUS
