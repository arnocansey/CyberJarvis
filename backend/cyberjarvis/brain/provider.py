"""LLM brain providers. Default: Ollama (local). Fallback: deterministic Mock."""
from __future__ import annotations

import json
import re
from typing import Iterator, Protocol

from ..config import settings


class Provider(Protocol):
    name: str
    model: str

    def complete(self, messages: list[dict]) -> str: ...

    def complete_stream(self, messages: list[dict]) -> Iterator[str]: ...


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

    def complete_stream(self, messages: list[dict]) -> Iterator[str]:
        import httpx

        try:
            with httpx.stream(
                "POST",
                f"{self.host}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": True,
                    "format": "json",
                    "options": {"temperature": 0.2},
                },
                timeout=settings.ollama_timeout,
            ) as resp:
                if resp.status_code == 404:
                    raise OllamaError(f"Model '{self.model}' not available")
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line)
                        content = chunk.get("message", {}).get("content") or ""
                        if content:
                            yield content
                        if chunk.get("done"):
                            break
                    except Exception:
                        continue
        except httpx.RequestError as exc:
            raise OllamaError(f"Cannot reach Ollama at {self.host}: {exc}") from exc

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
        return any(m == self.model or m.split(":")[0] == self.model.split(":")[0] for m in models)


class MockProvider:
    name = "mock"
    model = "mock"

    def complete(self, messages: list[dict]) -> str:
        user_text, observations = self._context(messages)
        text = user_text.lower()

        if any(k in text for k in ["terminate", "kill the", "kill process", "stop the process"]):
            pid = self._find_pid(text) or 4567
            if not observations:
                return json.dumps({"action": "terminate_process", "args": {"pid": pid}})
            return json.dumps({"final": f"Process {pid} terminated successfully. The action has been logged."})

        port = self._find_port(text)
        if port is not None and ("port" in text or "dangerous" in text):
            if not observations:
                return json.dumps({"action": "explain_port", "args": {"port": port}})
            info = observations[-1]
            return json.dumps({"final": self._summarize_port(info)})

        if "analyze" in text and ("file" in text or "\\" in user_text or "/" in user_text or ".exe" in text):
            path = self._find_path(user_text)
            if not observations:
                return json.dumps({"action": "analyze_file", "args": {"path": path, "use_virustotal": False}})
            return json.dumps({"final": self._summarize_file(observations[-1])})

        if any(k in text for k in ["security", "scan", "suspicious", "status", "check my", "anything wrong", "briefing", "playbook"]):
            plan = ["analyze_processes", "network_connections", "recent_security_events"]
            if len(observations) < len(plan):
                return json.dumps({"action": plan[len(observations)], "args": {}})
            return json.dumps({"final": self._summarize_scan(observations)})

        return json.dumps({"final": "Cyber Jarvis online. Ask me to check your security status, "
                                    "explain a port, analyze a file, or scan for suspicious activity."})

    def complete_stream(self, messages: list[dict]) -> Iterator[str]:
        full = self.complete(messages)
        try:
            data = json.loads(full)
            text = data.get("final") or full
        except Exception:
            text = full
        for i in range(0, len(text), 3):
            yield text[i : i + 3]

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
                observations = []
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
        return (f"SHA256 computed ({str(r.get('sha256'))[:16]}...). Entropy is {r.get('entropy')}, which {packed}.")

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
_ROUTE_PROVIDERS: dict[str, Provider] = {}


def _build_ollama(model: str) -> tuple[Provider | None, dict | None]:
    prov = OllamaProvider(settings.ollama_host, model)
    if not prov.health():
        return None, {"reason": f"Ollama not reachable at {settings.ollama_host}"}
    if not prov.has_model():
        return None, {"reason": f"Model '{model}' not pulled", "model": model}
    return prov, {"model": model}


def _build_provider() -> tuple[Provider, dict]:
    if settings.provider == "ollama":
        prov, meta = _build_ollama(settings.ollama_model)
        if prov:
            return prov, {
                "active": "ollama",
                "requested": "ollama",
                "model": settings.ollama_model,
                "models": {
                    "default": settings.ollama_model,
                    "security": settings.ollama_model_security,
                    "assistant": settings.ollama_model_assistant,
                    "chat": settings.ollama_model_chat,
                },
                "stream": settings.stream_tokens,
            }
        return MockProvider(), {
            "active": "mock",
            "requested": "ollama",
            "reason": (meta or {}).get("reason"),
            "model": settings.ollama_model,
        }
    return MockProvider(), {"active": "mock", "requested": settings.provider}


def get_provider(refresh: bool = False) -> Provider:
    global _PROVIDER, _STATUS, _ROUTE_PROVIDERS
    if _PROVIDER is None or refresh:
        _PROVIDER, _STATUS = _build_provider()
        _ROUTE_PROVIDERS = {}
    return _PROVIDER


def get_provider_for_route(route: str, refresh: bool = False) -> Provider:
    """Multi-model routing: security/assistant/chat can use different Ollama models."""
    global _ROUTE_PROVIDERS
    get_provider(refresh=refresh)
    if settings.provider != "ollama":
        return _PROVIDER or MockProvider()
    model_map = {
        "security": settings.ollama_model_security,
        "assistant": settings.ollama_model_assistant,
        "chat": settings.ollama_model_chat,
    }
    model = model_map.get(route, settings.ollama_model)
    if model in _ROUTE_PROVIDERS:
        return _ROUTE_PROVIDERS[model]
    prov, _ = _build_ollama(model)
    chosen = prov or (_PROVIDER or MockProvider())
    _ROUTE_PROVIDERS[model] = chosen
    return chosen


def provider_status(refresh: bool = False) -> dict:
    global _STATUS
    if not _STATUS or refresh:
        get_provider(refresh=True)
    return _STATUS
