"""Load user plugins from data/plugins/*.py (safe allowlist pattern)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any, Callable

from ..config import settings

_PLUGIN_DIR = settings.data_dir / "plugins"
_LOADED: dict[str, Callable[..., dict]] = {}


def _load_plugins() -> None:
    global _LOADED
    _LOADED = {}
    _PLUGIN_DIR.mkdir(parents=True, exist_ok=True)
    readme = _PLUGIN_DIR / "README.txt"
    if not readme.exists():
        readme.write_text(
            "Drop .py plugins here. Each must define:\n"
            "  PLUGIN_NAME = 'my_tool'\n"
            "  PLUGIN_DESCRIPTION = '...'\n"
            "  def run(**kwargs) -> dict: ...\n",
            encoding="utf-8",
        )
    for fp in _PLUGIN_DIR.glob("*.py"):
        try:
            spec = importlib.util.spec_from_file_location(f"cj_plugin_{fp.stem}", fp)
            if not spec or not spec.loader:
                continue
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            name = getattr(mod, "PLUGIN_NAME", fp.stem)
            func = getattr(mod, "run", None)
            if callable(func):
                _LOADED[str(name)] = func
        except Exception:
            continue


def list_plugins() -> dict:
    _load_plugins()
    return {"plugins": sorted(_LOADED.keys()), "dir": str(_PLUGIN_DIR)}


def run_plugin(name: str, args: dict | None = None) -> dict:
    _load_plugins()
    func = _LOADED.get(name)
    if not func:
        raise LookupError(f"Plugin not found: {name}. Available: {', '.join(_LOADED) or 'none'}")
    args = args or {}
    result = func(**args)
    if not isinstance(result, dict):
        return {"output": str(result)}
    return result
