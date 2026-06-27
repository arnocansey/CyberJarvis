"""Read system clipboard (requires confirmation at registry level)."""
from __future__ import annotations

import platform
import subprocess


def read_clipboard(max_chars: int = 4000) -> dict:
    text = ""
    if platform.system() == "Windows":
        ps = "Get-Clipboard -Format Text -ErrorAction SilentlyContinue"
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                capture_output=True, text=True, timeout=10,
            )
            text = (proc.stdout or "").strip()
        except Exception:
            pass
    else:
        for cmd in (["xclip", "-o", "-selection", "clipboard"], ["pbpaste"]):
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                if proc.returncode == 0:
                    text = (proc.stdout or "").strip()
                    break
            except Exception:
                continue

    truncated = len(text) > max_chars
    preview = text[:max_chars]
    looks_like_hash = len(text) == 64 and all(c in "0123456789abcdefABCDEF" for c in text)
    looks_like_url = text.startswith(("http://", "https://"))
    return {
        "text": preview,
        "length": len(text),
        "truncated": truncated,
        "looks_like_hash": looks_like_hash,
        "looks_like_url": looks_like_url,
    }
