"""Git repository inspection (read-only)."""
from __future__ import annotations

import subprocess
from pathlib import Path


def _run_git(repo: str, *args: str, timeout: float = 20) -> tuple[int, str, str]:
    root = Path(repo).expanduser().resolve()
    if not (root / ".git").exists() and not root.is_dir():
        raise FileNotFoundError(f"Not a git repository: {root}")
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, timeout=timeout,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def git_status(repo: str = ".") -> dict:
    code, out, err = _run_git(repo, "status", "--porcelain", "-b")
    if code != 0:
        raise RuntimeError(err or "git status failed")
    branch = "unknown"
    lines = out.splitlines()
    files: list[dict] = []
    for line in lines:
        if line.startswith("##"):
            branch = line[3:].split("...")[0]
            continue
        if len(line) >= 3:
            files.append({"status": line[:2].strip(), "path": line[3:]})
    return {"branch": branch, "changed_files": files, "change_count": len(files), "repo": str(Path(repo).resolve())}


def git_diff_summary(repo: str = ".", max_files: int = 15) -> dict:
    code, out, err = _run_git(repo, "diff", "--stat", f"--stat-count={int(max_files)}")
    if code != 0:
        raise RuntimeError(err or "git diff failed")
    code2, names, _ = _run_git(repo, "diff", "--name-only")
    files = [f for f in names.splitlines() if f.strip()]
    return {"stat_summary": out, "files_changed": files[:max_files], "file_count": len(files)}
