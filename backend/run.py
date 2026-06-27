"""Entry point: python run.py

When frozen by PyInstaller in windowed mode, sys.stdout/sys.stderr are None,
which breaks libraries (e.g. uvicorn logging) that write to them. Redirect to a
log file under the data dir so the app starts cleanly and we still get logs.
"""
import os
import sys


def _ensure_stdio() -> None:
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        base = os.getenv("LOCALAPPDATA") or os.path.expanduser("~")
        log_dir = os.path.join(base, "CyberJarvis")
        os.makedirs(log_dir, exist_ok=True)
        log = open(os.path.join(log_dir, "backend.log"), "a", buffering=1, encoding="utf-8")
    except Exception:
        log = open(os.devnull, "w")
    if sys.stdout is None:
        sys.stdout = log
    if sys.stderr is None:
        sys.stderr = log


_ensure_stdio()

from cyberjarvis.server import main  # noqa: E402

if __name__ == "__main__":
    main()
