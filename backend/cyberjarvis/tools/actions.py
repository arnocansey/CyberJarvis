"""Action tools (state-changing, gated + audited)."""
from __future__ import annotations

from .. import demo

try:
    import psutil

    HAS_PSUTIL = True
except Exception:
    HAS_PSUTIL = False

# Allowlist for open_application: never execute arbitrary paths from the LLM.
APP_ALLOWLIST: dict[str, list[str]] = {
    "vscode": ["code"],
    "notepad": ["notepad"],
    "calculator": ["calc"],
    "browser": ["cmd", "/c", "start", "https://"],
}


def terminate_process(pid: int) -> dict:
    pid = int(pid)

    # In demo mode, the seeded process isn't a real OS process; simulate success.
    if demo.enabled() and pid == demo.SEEDED_PID:
        return {"status": "success", "pid": pid, "name": demo.SEEDED_PROCESS_NAME, "simulated": True}

    if not HAS_PSUTIL:
        raise RuntimeError("psutil unavailable; cannot terminate process")

    try:
        proc = psutil.Process(pid)
    except psutil.NoSuchProcess:
        raise LookupError(f"No process with pid {pid}")

    name = proc.name()
    try:
        proc.terminate()
        proc.wait(timeout=3)
    except psutil.AccessDenied:
        raise PermissionError(f"Access denied terminating pid {pid} (try running as administrator)")
    return {"status": "success", "pid": pid, "name": name}


def open_application(app: str) -> dict:
    import subprocess

    key = (app or "").strip().lower()
    if key not in APP_ALLOWLIST:
        raise ValueError(f"App '{app}' is not in the allowlist: {sorted(APP_ALLOWLIST)}")
    cmd = APP_ALLOWLIST[key]
    try:
        subprocess.Popen(cmd, shell=False)
    except Exception as exc:
        raise RuntimeError(f"Failed to launch {app}: {exc}")
    return {"status": "launched", "app": key}
