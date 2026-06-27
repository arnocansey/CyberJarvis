"""Sandboxed code execution (Python only, confirmation-gated at the agent layer).

Runs snippets in an isolated subprocess with a short timeout and an AST
blocklist for imports/calls that could touch the OS, network, or filesystem
outside the temp working directory.
"""
from __future__ import annotations

import ast
import os
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_CODE_LEN = 8000
MAX_OUTPUT = 12000
MAX_TIMEOUT = 30

_FORBIDDEN_MODULES = frozenset({
    "os", "sys", "subprocess", "shutil", "pathlib", "glob", "socket",
    "ctypes", "multiprocessing", "threading", "asyncio", "signal",
    "pickle", "marshal", "builtins", "importlib", "runpy", "code",
    "codeop", "pty", "fcntl", "mmap", "tempfile", "webbrowser",
    "http", "urllib", "ftplib", "smtplib", "telnetlib", "ssl",
    "requests", "httpx", "winreg", "msilib", "wmi", "psutil",
})

_FORBIDDEN_CALLS = frozenset({
    "exec", "eval", "compile", "__import__", "open", "input",
    "breakpoint", "exit", "quit", "help", "license", "credits",
    "getattr", "setattr", "delattr", "globals", "locals", "vars",
    "memoryview", "bytearray",
})


def _module_root(name: str | None) -> str | None:
    if not name:
        return None
    return name.split(".")[0]


def _validate_python(code: str) -> None:
    if not (code or "").strip():
        raise ValueError("No code provided")
    if len(code) > MAX_CODE_LEN:
        raise ValueError(f"Code exceeds {MAX_CODE_LEN} characters")
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise ValueError(f"Syntax error: {exc.msg}") from exc

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = _module_root(alias.name)
                if root in _FORBIDDEN_MODULES:
                    raise PermissionError(f"Import '{alias.name}' is not allowed in the sandbox")
        elif isinstance(node, ast.ImportFrom):
            root = _module_root(node.module)
            if root in _FORBIDDEN_MODULES:
                raise PermissionError(f"Import from '{node.module}' is not allowed in the sandbox")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in _FORBIDDEN_CALLS:
                raise PermissionError(f"Call to '{node.func.id}()' is not allowed in the sandbox")
            if isinstance(node.func, ast.Attribute) and node.func.attr in _FORBIDDEN_CALLS:
                raise PermissionError(f"Call to '.{node.func.attr}()' is not allowed in the sandbox")


def run_code_snippet(code: str, language: str = "python", timeout: int = 12) -> dict:
    lang = (language or "python").strip().lower()
    if lang not in {"python", "py"}:
        raise ValueError("Only Python is supported in the sandbox (language='python')")
    timeout = min(max(int(timeout), 1), MAX_TIMEOUT)
    _validate_python(code)

    env = {
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
    }

    with tempfile.TemporaryDirectory(prefix="cj_sandbox_") as td:
        script = Path(td) / "snippet.py"
        script.write_text(code, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-S", str(script)],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=td,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return {
                "status": "timeout",
                "language": "python",
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Execution timed out after {timeout}s",
                "truncated": False,
            }

    out = (proc.stdout or "")
    err = (proc.stderr or "")
    return {
        "status": "ok" if proc.returncode == 0 else "error",
        "language": "python",
        "exit_code": proc.returncode,
        "stdout": out[:MAX_OUTPUT],
        "stderr": err[:MAX_OUTPUT],
        "truncated": len(out) > MAX_OUTPUT or len(err) > MAX_OUTPUT,
    }
