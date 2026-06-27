"""Offline voice: faster-whisper STT + Piper TTS (pyttsx3 fallback).

Piper gives a more natural JARVIS voice; pyttsx3 remains the fallback when Piper
is disabled or the voice model is not yet downloaded.
"""
from __future__ import annotations

import os
import tempfile
import threading

import httpx

from .config import settings
from .runtime_settings import get_use_piper_tts

_whisper_model = None
_whisper_lock = threading.Lock()
_whisper_error: str | None = None

_tts_lock = threading.Lock()
_tts_error: str | None = None
_piper_voice = None
_piper_error: str | None = None

_PIPER_BASE = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium"
)


def _get_whisper():
    global _whisper_model, _whisper_error
    if _whisper_model is not None or _whisper_error is not None:
        return _whisper_model
    with _whisper_lock:
        if _whisper_model is None and _whisper_error is None:
            try:
                from faster_whisper import WhisperModel

                _whisper_model = WhisperModel(
                    settings.whisper_model,
                    device=settings.whisper_device,
                    compute_type=settings.whisper_compute,
                )
            except Exception as exc:  # noqa: BLE001
                _whisper_error = str(exc)
    return _whisper_model


def transcribe(audio_bytes: bytes, suffix: str = ".webm") -> dict:
    if not audio_bytes:
        return {"ok": False, "error": "empty audio"}
    model = _get_whisper()
    if model is None:
        return {"ok": False, "error": f"stt unavailable: {_whisper_error or 'not loaded'}"}

    tmp = None
    try:
        with tempfile.NamedTemporaryFile("wb", suffix=suffix, delete=False) as fh:
            fh.write(audio_bytes)
            tmp = fh.name
        segments, info = model.transcribe(tmp, beam_size=1, language="en", vad_filter=True)
        text = "".join(seg.text for seg in segments).strip()
        return {"ok": True, "text": text, "language": getattr(info, "language", "en")}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:200]}
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except Exception:
                pass


def _ensure_piper_model() -> None:
    settings.piper_model_path.parent.mkdir(parents=True, exist_ok=True)
    if settings.piper_model_path.exists() and settings.piper_config_path.exists():
        return
    name = settings.piper_model
    for suffix in (".onnx", ".onnx.json"):
        dest = settings.data_dir / "voices" / f"{name}{suffix}"
        if dest.exists():
            continue
        url = f"{_PIPER_BASE}/{name}{suffix}"
        resp = httpx.get(url, follow_redirects=True, timeout=120)
        resp.raise_for_status()
        dest.write_bytes(resp.content)


def _get_piper():
    global _piper_voice, _piper_error
    if _piper_voice is not None or _piper_error is not None:
        return _piper_voice
    try:
        _ensure_piper_model()
        from piper.voice import PiperVoice

        _piper_voice = PiperVoice.load(
            str(settings.piper_model_path),
            config_path=str(settings.piper_config_path),
        )
    except Exception as exc:  # noqa: BLE001
        _piper_error = str(exc)
    return _piper_voice


def _synthesize_piper(text: str) -> dict:
    voice = _get_piper()
    if voice is None:
        return {"ok": False, "error": _piper_error or "piper unavailable"}
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    with open(path, "wb") as fh:
        voice.synthesize(text, fh)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return {"ok": True, "path": path, "engine": "piper"}
    return {"ok": False, "error": "piper produced no audio"}


def _pick_voice(engine) -> None:
    try:
        voices = engine.getProperty("voices")
        preferred = None
        for v in voices:
            name = f"{getattr(v, 'name', '')} {getattr(v, 'id', '')}".lower()
            if any(k in name for k in ("david", "george", "james", "male", "guy")):
                preferred = v.id
                break
        if preferred is None:
            for v in voices:
                if "en" in f"{getattr(v, 'id', '')}".lower():
                    preferred = v.id
                    break
        if preferred:
            engine.setProperty("voice", preferred)
    except Exception:
        pass


def _synthesize_pyttsx3(text: str) -> dict:
    global _tts_error
    try:
        import pyttsx3

        engine = pyttsx3.init()
        engine.setProperty("rate", settings.tts_rate)
        engine.setProperty("volume", 1.0)
        _pick_voice(engine)
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        engine.save_to_file(text, path)
        engine.runAndWait()
        try:
            engine.stop()
        except Exception:
            pass
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return {"ok": True, "path": path, "engine": "pyttsx3"}
        return {"ok": False, "error": "tts produced no audio"}
    except Exception as exc:  # noqa: BLE001
        _tts_error = str(exc)
        return {"ok": False, "error": str(exc)[:200]}


def synthesize(text: str) -> dict:
    text = (text or "").strip()
    if not text:
        return {"ok": False, "error": "empty text"}
    with _tts_lock:
        if get_use_piper_tts():
            result = _synthesize_piper(text)
            if result.get("ok"):
                return result
        return _synthesize_pyttsx3(text)


def status() -> dict:
    stt_ready = _whisper_model is not None
    piper_ready = _piper_voice is not None or (
        settings.piper_model_path.exists() and get_use_piper_tts()
    )
    pyttsx3_ready = False
    try:
        import pyttsx3  # noqa: F401

        pyttsx3_ready = True
    except Exception:
        pass
    engine = "piper" if get_use_piper_tts() and piper_ready else "pyttsx3"
    return {
        "stt": {"engine": "faster-whisper", "model": settings.whisper_model, "loaded": stt_ready, "error": _whisper_error},
        "tts": {
            "engine": engine,
            "piper_available": piper_ready,
            "pyttsx3_available": pyttsx3_ready,
            "error": _piper_error or _tts_error,
        },
    }
