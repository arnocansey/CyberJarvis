"""Assistant / automation tools: the 'JARVIS' productivity side.

Open apps, websites, and files; read documents (txt/code/docx/pdf); list
folders; and create text or Word files. Launch/read tools are low-friction
(read-only class). File-creation tools are state-changing (action class) so they
pass through the confirmation gate and audit log.
"""
from __future__ import annotations

import os
import platform
import subprocess
import webbrowser
from pathlib import Path

# Friendly app name -> executable token usable with Windows `start`.
APP_ALLOWLIST: dict[str, str] = {
    "notepad": "notepad",
    "calculator": "calc",
    "calc": "calc",
    "vscode": "code",
    "code": "code",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
    "explorer": "explorer",
    "files": "explorer",
    "file explorer": "explorer",
    "paint": "mspaint",
    "edge": "msedge",
    "chrome": "chrome",
    "terminal": "wt",
    "cmd": "cmd",
    "task manager": "taskmgr",
    "taskmgr": "taskmgr",
}

# Extensions we refuse to "open" with the default handler (would execute code).
_DANGEROUS_EXT = {".exe", ".bat", ".cmd", ".com", ".scr", ".msi", ".ps1",
                  ".vbs", ".js", ".jse", ".wsf", ".pif", ".reg", ".lnk"}

_TEXT_EXT = {".txt", ".md", ".markdown", ".rst", ".log", ".csv", ".tsv",
             ".json", ".yaml", ".yml", ".xml", ".html", ".htm", ".css",
             ".ini", ".cfg", ".conf", ".toml", ".env",
             ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".h",
             ".cpp", ".hpp", ".cs", ".go", ".rs", ".rb", ".php", ".swift",
             ".kt", ".sh", ".bat", ".ps1", ".sql", ".r", ".m"}


def _expand(path: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(str(path)))).resolve()


# --------------------------------------------------------------------------- #
# Launch / open (read-only class: low-friction)
# --------------------------------------------------------------------------- #
def open_application(app: str, target: str | None = None) -> dict:
    key = (app or "").strip().lower()
    if key not in APP_ALLOWLIST:
        raise ValueError(f"App '{app}' is not allowlisted. Allowed: {sorted(set(APP_ALLOWLIST))}")
    exe = APP_ALLOWLIST[key]

    if platform.system() != "Windows":
        cmd = [exe] + ([target] if target else [])
        subprocess.Popen(cmd, shell=False)
        return {"status": "launched", "app": key, "target": target}

    # Windows: use `start` so PATH/registry app resolution works (Office, etc.).
    args = ["cmd", "/c", "start", "", exe]
    if target:
        args.append(str(target))
    subprocess.Popen(args, shell=False)
    return {"status": "launched", "app": key, "target": target}


def open_url(url: str) -> dict:
    u = (url or "").strip()
    if not u:
        raise ValueError("No URL provided")
    if not u.lower().startswith(("http://", "https://")):
        u = "https://" + u
    webbrowser.open(u)
    return {"status": "opened", "url": u}


def open_path(path: str) -> dict:
    p = _expand(path)
    if not p.exists():
        raise FileNotFoundError(str(p))
    if p.is_file() and p.suffix.lower() in _DANGEROUS_EXT:
        raise PermissionError(f"Refusing to open executable/script: {p.suffix}")
    if platform.system() == "Windows":
        os.startfile(str(p))  # noqa: S606 - opens with the registered handler
    else:
        subprocess.Popen(["xdg-open", str(p)], shell=False)
    return {"status": "opened", "path": str(p), "kind": "folder" if p.is_dir() else "file"}


def list_directory(path: str = ".", max_entries: int = 100) -> dict:
    p = _expand(path)
    if not p.exists() or not p.is_dir():
        raise FileNotFoundError(f"Not a directory: {p}")
    entries: list[dict] = []
    for child in sorted(p.iterdir(), key=lambda c: (c.is_file(), c.name.lower())):
        try:
            entries.append({
                "name": child.name,
                "type": "dir" if child.is_dir() else "file",
                "size": child.stat().st_size if child.is_file() else None,
            })
        except Exception:
            continue
        if len(entries) >= max_entries:
            break
    return {"path": str(p), "count": len(entries), "entries": entries}


# --------------------------------------------------------------------------- #
# Read documents (read-only class)
# --------------------------------------------------------------------------- #
def read_document(path: str, max_chars: int = 6000) -> dict:
    p = _expand(path)
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(str(p))
    ext = p.suffix.lower()

    if ext == ".docx":
        from docx import Document

        doc = Document(str(p))
        text = "\n".join(par.text for par in doc.paragraphs)
        kind = "docx"
    elif ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(p))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
        kind = "pdf"
    elif ext in _TEXT_EXT or ext == "":
        text = p.read_text(encoding="utf-8", errors="replace")
        kind = "text"
    else:
        raise ValueError(f"Unsupported document type: {ext}")

    truncated = len(text) > max_chars
    return {
        "path": str(p),
        "kind": kind,
        "chars": len(text),
        "truncated": truncated,
        "content": text[:max_chars],
    }


# --------------------------------------------------------------------------- #
# Create files (action class: gated + audited)
# --------------------------------------------------------------------------- #
def write_text_file(path: str, content: str = "", overwrite: bool = False) -> dict:
    p = _expand(path)
    if p.exists() and not overwrite:
        raise FileExistsError(f"{p} exists. Set overwrite=true to replace it.")
    if p.suffix.lower() in _DANGEROUS_EXT:
        raise PermissionError(f"Refusing to write executable/script type: {p.suffix}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content or "", encoding="utf-8")
    return {"status": "written", "path": str(p), "bytes": len((content or "").encode("utf-8"))}


def create_word_document(path: str, content: str = "", title: str | None = None,
                         overwrite: bool = False) -> dict:
    p = _expand(path)
    if p.suffix.lower() != ".docx":
        p = p.with_suffix(".docx")
    if p.exists() and not overwrite:
        raise FileExistsError(f"{p} exists. Set overwrite=true to replace it.")
    from docx import Document

    doc = Document()
    if title:
        doc.add_heading(title, level=0)
    for block in (content or "").split("\n"):
        doc.add_paragraph(block)
    p.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(p))
    return {"status": "created", "path": str(p), "paragraphs": (content or "").count("\n") + 1}
