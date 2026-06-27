"""Create email draft files (.eml) or open mailto links."""
from __future__ import annotations

import platform
import subprocess
import urllib.parse
from email.message import EmailMessage
from pathlib import Path


def create_email_draft(
    to: str,
    subject: str,
    body: str,
    path: str | None = None,
    open_draft: bool = False,
) -> dict:
    to = (to or "").strip()
    subject = (subject or "").strip()
    body = body or ""
    if not to:
        raise ValueError("'to' is required")

    out_path = Path(path) if path else Path.home() / "Documents" / f"jarvis_draft_{subject[:30].replace(' ', '_') or 'email'}.eml"
    out_path = out_path.expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    msg = EmailMessage()
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    out_path.write_bytes(msg.as_bytes())

    opened = False
    if open_draft:
        if platform.system() == "Windows":
            subprocess.Popen(["start", "", str(out_path)], shell=True)
            opened = True
        else:
            mailto = f"mailto:{urllib.parse.quote(to)}?subject={urllib.parse.quote(subject)}&body={urllib.parse.quote(body[:2000])}"
            subprocess.Popen(["xdg-open", mailto] if platform.system() == "Linux" else ["open", mailto])
            opened = True

    return {"path": str(out_path), "to": to, "subject": subject, "opened": opened}
