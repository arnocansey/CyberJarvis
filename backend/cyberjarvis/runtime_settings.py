"""Mutable UI/runtime settings (persisted under the data dir)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .config import settings

_FILE = settings.data_dir / "ui_settings.json"
_DEFAULTS = {
    "confirm_launch": False,
    "offline_mode": False,
    "background_monitor": False,
    "wake_word": False,
    "use_piper_tts": True,
    "incident_mode": False,
    "compact_mode": False,
}


def _load() -> dict:
    state = dict(_DEFAULTS)
    if _FILE.exists():
        try:
            data = json.loads(_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                state.update(data)
                return state
        except Exception:
            pass
    for env_key, field in (
        ("CYBERJARVIS_CONFIRM_LAUNCH", "confirm_launch"),
        ("CYBERJARVIS_OFFLINE_MODE", "offline_mode"),
        ("CYBERJARVIS_BACKGROUND_MONITOR", "background_monitor"),
    ):
        raw = os.getenv(env_key)
        if raw is not None:
            state[field] = raw.strip().lower() in {"1", "true", "yes", "on"}
    return state


_state = _load()


def snapshot() -> dict:
    out = dict(_state)
    out["agent_mode"] = settings.agent_mode
    return out


def get_confirm_launch() -> bool:
    return bool(_state.get("confirm_launch", False))


def get_offline_mode() -> bool:
    return bool(_state.get("offline_mode", False))


def get_background_monitor() -> bool:
    return bool(_state.get("background_monitor", False))


def get_wake_word() -> bool:
    return bool(_state.get("wake_word", False))


def get_use_piper_tts() -> bool:
    return bool(_state.get("use_piper_tts", True))


def get_incident_mode() -> bool:
    return bool(_state.get("incident_mode", False))


def get_compact_mode() -> bool:
    return bool(_state.get("compact_mode", False))


def set_confirm_launch(value: bool) -> None:
    _state["confirm_launch"] = bool(value)
    _save()


def set_offline_mode(value: bool) -> None:
    _state["offline_mode"] = bool(value)
    _save()


def set_background_monitor(value: bool) -> None:
    _state["background_monitor"] = bool(value)
    _save()


def set_wake_word(value: bool) -> None:
    _state["wake_word"] = bool(value)
    _save()


def set_use_piper_tts(value: bool) -> None:
    _state["use_piper_tts"] = bool(value)
    _save()


def set_incident_mode(value: bool) -> None:
    _state["incident_mode"] = bool(value)
    _save()


def set_compact_mode(value: bool) -> None:
    _state["compact_mode"] = bool(value)
    _save()


def apply_patch(patch: dict) -> dict:
    if "confirm_launch" in patch:
        set_confirm_launch(bool(patch["confirm_launch"]))
    if "offline_mode" in patch:
        set_offline_mode(bool(patch["offline_mode"]))
    if "background_monitor" in patch:
        set_background_monitor(bool(patch["background_monitor"]))
    if "wake_word" in patch:
        set_wake_word(bool(patch["wake_word"]))
    if "use_piper_tts" in patch:
        set_use_piper_tts(bool(patch["use_piper_tts"]))
    if "incident_mode" in patch:
        set_incident_mode(bool(patch["incident_mode"]))
    if "compact_mode" in patch:
        set_compact_mode(bool(patch["compact_mode"]))
    return snapshot()


def _save() -> None:
    Path(_FILE).parent.mkdir(parents=True, exist_ok=True)
    _FILE.write_text(json.dumps(_state, indent=2), encoding="utf-8")
