"""Porcupine wake-word detection ('jarvis' built-in keyword)."""
from __future__ import annotations

import struct

from .config import settings

_porcupine = None
_error: str | None = None


def _get_porcupine():
    global _porcupine, _error
    if _porcupine is not None or _error is not None:
        return _porcupine
    if not settings.picovoice_access_key:
        _error = "no PICOVOICE_ACCESS_KEY configured"
        return None
    try:
        import pvporcupine

        _porcupine = pvporcupine.create(
            access_key=settings.picovoice_access_key,
            keywords=["jarvis"],
        )
    except Exception as exc:  # noqa: BLE001
        _error = str(exc)
    return _porcupine


def detect_pcm16(pcm: bytes, sample_rate: int = 16000) -> dict:
    """Detect 'Jarvis' in mono PCM16LE audio. Returns {detected, keyword_index}."""
    porcupine = _get_porcupine()
    if porcupine is None:
        return {"ok": False, "error": _error or "porcupine unavailable"}
    if sample_rate != porcupine.sample_rate:
        return {"ok": False, "error": f"expected sample_rate {porcupine.sample_rate}, got {sample_rate}"}

    frame_len = porcupine.frame_length * 2
    if len(pcm) < frame_len:
        return {"ok": True, "detected": False, "reason": "audio too short"}

    samples = struct.unpack("<" + "h" * (len(pcm) // 2), pcm[: len(pcm) - (len(pcm) % 2)])
    detected = False
    idx = -1
    for start in range(0, len(samples) - porcupine.frame_length + 1, porcupine.frame_length):
        frame = samples[start : start + porcupine.frame_length]
        result = porcupine.process(frame)
        if result >= 0:
            detected = True
            idx = result
            break
    return {"ok": True, "detected": detected, "keyword_index": idx}


def status() -> dict:
    p = _get_porcupine()
    return {
        "available": p is not None,
        "keyword": "jarvis",
        "error": _error,
        "has_access_key": bool(settings.picovoice_access_key),
    }
