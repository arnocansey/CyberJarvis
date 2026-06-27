"""Runtime configuration loaded from environment / .env."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass


def _default_data_dir() -> str:
    """Writable data dir. When frozen (PyInstaller) the program folder may be
    read-only, so use a per-user location instead of one next to the binary."""
    if getattr(sys, "frozen", False):
        base = os.getenv("LOCALAPPDATA") or os.path.expanduser("~")
        return str(Path(base) / "CyberJarvis" / "data")
    return str(Path(__file__).resolve().parent.parent / "data")


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    provider: str = os.getenv("CYBERJARVIS_PROVIDER", "ollama").strip().lower()
    ollama_host: str = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3")
    ollama_model_security: str = os.getenv("OLLAMA_MODEL_SECURITY", os.getenv("OLLAMA_MODEL", "llama3"))
    ollama_model_assistant: str = os.getenv("OLLAMA_MODEL_ASSISTANT", os.getenv("OLLAMA_MODEL", "llama3"))
    ollama_model_chat: str = os.getenv("OLLAMA_MODEL_CHAT", os.getenv("OLLAMA_MODEL", "llama3.2:3b"))
    ollama_timeout: float = float(os.getenv("OLLAMA_TIMEOUT", "600"))
    stream_tokens: bool = _bool("CYBERJARVIS_STREAM", True)
    demo_mode: bool = _bool("CYBERJARVIS_DEMO", True)
    virustotal_api_key: str = os.getenv("VIRUSTOTAL_API_KEY", "").strip()
    host: str = os.getenv("CYBERJARVIS_HOST", "127.0.0.1")
    port: int = int(os.getenv("CYBERJARVIS_PORT", "8765"))
    # Offline voice
    whisper_model: str = os.getenv("CYBERJARVIS_WHISPER_MODEL", "base.en")
    whisper_device: str = os.getenv("CYBERJARVIS_WHISPER_DEVICE", "cpu")
    whisper_compute: str = os.getenv("CYBERJARVIS_WHISPER_COMPUTE", "int8")
    tts_rate: int = int(os.getenv("CYBERJARVIS_TTS_RATE", "170"))
    picovoice_access_key: str = os.getenv("PICOVOICE_ACCESS_KEY", "").strip()
    agent_mode: str = os.getenv("CYBERJARVIS_AGENT", "langgraph").strip().lower()
    piper_model: str = os.getenv("CYBERJARVIS_PIPER_MODEL", "en_US-lessac-medium")
    data_dir: Path = Path(os.getenv("CYBERJARVIS_DATA_DIR", _default_data_dir()))

    @property
    def piper_model_path(self) -> Path:
        return self.data_dir / "voices" / f"{self.piper_model}.onnx"

    @property
    def piper_config_path(self) -> Path:
        return self.data_dir / "voices" / f"{self.piper_model}.onnx.json"

    @property
    def virustotal_enabled(self) -> bool:
        return bool(self.virustotal_api_key)


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
