"""Local document search via SQLite FTS5 (offline, no cloud embeddings)."""
from __future__ import annotations

import hashlib
import sqlite3
import threading
import time
from pathlib import Path

from ..config import settings

_DB = settings.data_dir / "rag_index.db"
_lock = threading.Lock()
_TEXT_EXTS = {".txt", ".md", ".py", ".js", ".jsx", ".ts", ".tsx", ".json", ".csv", ".html", ".css", ".yaml", ".yml", ".xml", ".rst", ".log"}


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB)
    conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(path, content, tokenize='porter')")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS doc_meta (path TEXT PRIMARY KEY, mtime REAL, sha256 TEXT, indexed_at TEXT)"
    )
    return conn


def _read_text(path: Path, max_chars: int = 120_000) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            parts = []
            for page in reader.pages[:30]:
                parts.append(page.extract_text() or "")
            return "\n".join(parts)[:max_chars]
        except Exception:
            return ""
    if ext == ".docx":
        try:
            from docx import Document

            doc = Document(str(path))
            return "\n".join(p.text for p in doc.paragraphs)[:max_chars]
        except Exception:
            return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:max_chars]
    except Exception:
        return ""


def index_folder(path: str, max_files: int = 200) -> dict:
    root = Path(path).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(str(root))

    indexed = 0
    skipped = 0
    with _lock:
        conn = _conn()
        try:
            for fp in root.rglob("*"):
                if indexed >= max_files:
                    break
                if not fp.is_file() or fp.suffix.lower() not in _TEXT_EXTS:
                    continue
                try:
                    mtime = fp.stat().st_mtime
                    rel = str(fp)
                    cur = conn.execute("SELECT mtime FROM doc_meta WHERE path=?", (rel,)).fetchone()
                    if cur and float(cur[0]) >= mtime:
                        skipped += 1
                        continue
                    text = _read_text(fp)
                    if not text.strip():
                        skipped += 1
                        continue
                    sha = hashlib.sha256(text.encode()).hexdigest()
                    conn.execute("DELETE FROM docs WHERE path=?", (rel,))
                    conn.execute("INSERT INTO docs(path, content) VALUES (?, ?)", (rel, text))
                    conn.execute(
                        "INSERT OR REPLACE INTO doc_meta(path, mtime, sha256, indexed_at) VALUES (?, ?, ?, ?)",
                        (rel, mtime, sha, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
                    )
                    indexed += 1
                except Exception:
                    skipped += 1
            conn.commit()
        finally:
            conn.close()
    return {"folder": str(root), "indexed": indexed, "skipped": skipped}


def search_documents(query: str, limit: int = 8) -> dict:
    q = (query or "").strip()
    if not q:
        raise ValueError("query is required")
    limit = max(1, min(int(limit), 20))
    with _lock:
        conn = _conn()
        try:
            cur = conn.execute(
                "SELECT path, snippet(docs, 1, '>>>', '<<<', '...', 40) AS excerpt "
                "FROM docs WHERE docs MATCH ? LIMIT ?",
                (q, limit),
            )
            hits = [{"path": row[0], "excerpt": row[1]} for row in cur.fetchall()]
        finally:
            conn.close()
    return {"query": q, "hits": hits, "count": len(hits)}
