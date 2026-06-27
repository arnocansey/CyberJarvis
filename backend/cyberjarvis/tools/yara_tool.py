"""YARA rule-based file scanning (with regex fallback when yara-python unavailable)."""
from __future__ import annotations

import os
import re
from pathlib import Path

from ..config import settings

_RULES_DIR = settings.data_dir / "yara_rules"
_FALLBACK_PATTERNS = [
    (re.compile(r"powershell", re.I), "suspicious_strings"),
    (re.compile(r"cmd\.exe", re.I), "suspicious_strings"),
    (re.compile(r"Invoke-", re.I), "suspicious_strings"),
    (re.compile(r"base64", re.I), "suspicious_strings"),
]


def _default_rules() -> Path:
    _RULES_DIR.mkdir(parents=True, exist_ok=True)
    path = _RULES_DIR / "default.yar"
    if not path.exists():
        path.write_text(
            'rule suspicious_strings {\n'
            '  meta:\n'
            '    description = "Generic suspicious indicators"\n'
            '  strings:\n'
            '    $a = "powershell" nocase\n'
            '    $b = "cmd.exe" nocase\n'
            '    $c = "Invoke-" nocase\n'
            '    $d = "base64" nocase\n'
            '  condition:\n'
            '    uint16(0) == 0x5A4D and 2 of them\n'
            '}\n',
            encoding="utf-8",
        )
    return path


def _fallback_scan(path: str) -> dict:
    data = Path(path).read_bytes()[:512 * 1024]
    is_pe = len(data) >= 2 and data[0:2] == b"MZ"
    hits: list[dict] = []
    text = data.decode("latin-1", errors="ignore")
    matched = 0
    for rx, rule in _FALLBACK_PATTERNS:
        if rx.search(text):
            matched += 1
            hits.append({"rule": rule, "tags": [], "meta": {"fallback": True, "pattern": rx.pattern}})
    if is_pe and matched >= 2:
        pass  # mirror YARA condition
    elif not is_pe:
        hits = [h for h in hits if False]  # PE-only rule
    return {
        "path": path,
        "rules": "builtin-fallback",
        "engine": "regex-fallback",
        "match_count": len(hits) if is_pe and matched >= 2 else 0,
        "matches": hits if is_pe and matched >= 2 else [],
    }


def yara_scan_file(path: str, rules_path: str | None = None) -> dict:
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    try:
        import yara
    except ImportError:
        return _fallback_scan(path)

    rp = rules_path or str(_default_rules())
    if not os.path.isfile(rp):
        rp = str(_default_rules())
    rules = yara.compile(filepath=rp)
    matches = rules.match(path, timeout=30)
    return {
        "path": path,
        "rules": rp,
        "engine": "yara",
        "match_count": len(matches),
        "matches": [{"rule": m.rule, "tags": list(m.tags), "meta": dict(m.meta)} for m in matches],
    }
