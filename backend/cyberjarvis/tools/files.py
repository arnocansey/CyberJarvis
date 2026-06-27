"""File analysis tool (read-only, offline-first): hash + entropy, optional VT."""
from __future__ import annotations

import hashlib
import math
import os
from collections import Counter

from ..config import settings
from ..runtime_settings import get_offline_mode

ENTROPY_PACKING_THRESHOLD = 7.2
MAX_BYTES = 50 * 1024 * 1024  # cap to avoid freezing on huge files


def _shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    length = len(data)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def analyze_file(path: str, use_virustotal: bool = False) -> dict:
    if not os.path.isfile(path):
        raise FileNotFoundError(path)

    size = os.path.getsize(path)
    sha256 = hashlib.sha256()
    sample = bytearray()
    read = 0
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            sha256.update(chunk)
            read += len(chunk)
            if len(sample) < MAX_BYTES:
                sample.extend(chunk[: MAX_BYTES - len(sample)])
            if read >= MAX_BYTES and len(sample) >= MAX_BYTES:
                # keep hashing the rest but stop growing the entropy sample
                pass

    entropy = round(_shannon_entropy(bytes(sample)), 2)
    digest = sha256.hexdigest()

    vt = {"available": False, "reason": "disabled"}
    if use_virustotal:
        if get_offline_mode():
            vt = {"available": False, "reason": "offline_mode"}
        elif not settings.virustotal_enabled:
            vt = {"available": False, "reason": "no_api_key"}
        else:
            vt = _virustotal_lookup(digest)

    return {
        "path": path,
        "sha256": digest,
        "size_bytes": size,
        "entropy": entropy,
        "packing_suspected": entropy > ENTROPY_PACKING_THRESHOLD,
        "virustotal": vt,
    }


def _virustotal_lookup(sha256: str) -> dict:
    """Hash-only VirusTotal lookup. Never uploads file contents."""
    try:
        import httpx

        resp = httpx.get(
            f"https://www.virustotal.com/api/v3/files/{sha256}",
            headers={"x-apikey": settings.virustotal_api_key},
            timeout=8.0,
        )
        if resp.status_code == 404:
            return {"available": True, "found": False}
        resp.raise_for_status()
        stats = resp.json()["data"]["attributes"]["last_analysis_stats"]
        return {
            "available": True,
            "found": True,
            "malicious": stats.get("malicious", 0),
            "suspicious": stats.get("suspicious", 0),
            "harmless": stats.get("harmless", 0),
        }
    except Exception as exc:  # offline or API error -> degrade gracefully
        return {"available": False, "reason": "unavailable_offline", "detail": str(exc)[:120]}
