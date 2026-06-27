"""Generate PNG assets for CyberJarvis presentation (Pillow)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "presentation_assets"
OUT.mkdir(parents=True, exist_ok=True)

BG = (3, 7, 13)
PANEL = (8, 22, 33)
CYAN = (56, 225, 255)
TEXT = (205, 238, 251)
MUTED = (93, 125, 143)
GREEN = (59, 255, 158)
RED = (255, 77, 94)
AMBER = (255, 179, 71)
GOLD = (255, 207, 107)


def _font(size: int, bold: bool = False):
    for name in ("segoeui.ttf", "Segoe UI Bold.ttf" if bold else "Segoe UI.ttf", "arial.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _rounded_rect(draw, xy, radius, fill, outline=None, width=2):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_architecture_diagram() -> Path:
    w, h = 1600, 900
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    ft = _font(28, True)
    fb = _font(20)
    fs = _font(16)

    d.text((40, 24), "CyberJarvis — System Architecture", fill=CYAN, font=ft)

    boxes = [
        (80, 120, 360, 220, "Electron + React", "JARVIS HUD · Voice · Timeline"),
        (620, 120, 900, 220, "FastAPI Backend", "WebSocket · REST · PyInstaller exe"),
        (1160, 120, 1440, 220, "Ollama", "Llama 3 · Local LLM"),
        (80, 320, 420, 480, "LangGraph Router", "Security · Assistant · Chat"),
        (500, 320, 900, 480, "Agent Loop + 43 Tools", "Registry · Confirm gate · Audit"),
        (980, 320, 1440, 480, "Voice Stack", "Whisper STT · Piper TTS · Porcupine"),
        (80, 560, 520, 720, "SQLite", "Audit chain · Memory · Timeline · RAG"),
        (580, 560, 1020, 720, "Security Engine", "psutil · nmap · YARA · Authenticode"),
        (1080, 560, 1520, 720, "Windows OS", "Processes · Event Log · Firewall"),
    ]
    for x1, y1, x2, y2, title, sub in boxes:
        _rounded_rect(d, (x1, y1, x2, y2), 12, PANEL, CYAN, 2)
        d.text((x1 + 16, y1 + 16), title, fill=CYAN, font=fb)
        d.text((x1 + 16, y1 + 52), sub, fill=TEXT, font=fs)

    def arrow(x1, y1, x2, y2, label=""):
        d.line([(x1, y1), (x2, y2)], fill=CYAN, width=3)
        if label:
            d.text(((x1 + x2) // 2 - 40, (y1 + y2) // 2 - 28), label, fill=MUTED, font=fs)

    arrow(440, 170, 620, 170, "WebSocket")
    arrow(900, 170, 1160, 170, "HTTP API")
    arrow(250, 220, 250, 320)
    arrow(760, 220, 760, 320)
    arrow(250, 480, 250, 560)
    arrow(760, 480, 760, 560)
    arrow(1200, 220, 1200, 320)
    arrow(300, 640, 580, 640)
    arrow(1020, 640, 1080, 640)

    d.text((40, 820), "All traffic localhost-only · Offline mode blocks cloud/MCP", fill=MUTED, font=fs)
    path = OUT / "architecture_diagram.png"
    img.save(path, "PNG")
    return path


def draw_agent_flow() -> Path:
    w, h = 1600, 900
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    ft, fb, fs = _font(28, True), _font(20), _font(16)
    d.text((40, 24), "Agentic Tool Loop", fill=CYAN, font=ft)

    steps = [
        (60, 100, "User voice/text", TEXT),
        (60, 180, "LangGraph classifies route", CYAN),
        (60, 260, "LLM returns JSON step", CYAN),
        (60, 340, '{"action": "analyze_processes"}', GOLD),
        (60, 420, "Tool executes → result fed back", GREEN),
        (60, 500, "Repeat until evidence gathered", TEXT),
        (60, 580, '{"final": "Warning. PID 4567..."}', GOLD),
        (60, 660, "TTS speaks + timeline logs", CYAN),
    ]
    for x, y, txt, col in steps:
        _rounded_rect(d, (x, y, 780, y + 56), 8, PANEL, col, 1)
        d.text((x + 16, y + 16), txt, fill=col, font=fb)

    for y in range(156, 660, 80):
        d.polygon([(400, y), (420, y + 10), (400, y + 20)], fill=CYAN)

    _rounded_rect(d, (860, 120, 1540, 380), 12, (20, 10, 10), RED, 2)
    d.text((880, 140), "Action: terminate_process", fill=RED, font=fb)
    d.text((880, 180), "→ confirm_request modal", fill=TEXT, font=fs)
    d.text((880, 210), "→ user APPROVE / DENY", fill=TEXT, font=fs)
    d.text((880, 240), "→ audit_log hash chain", fill=TEXT, font=fs)
    d.text((880, 280), "Safety: fixed allowlist only", fill=AMBER, font=fs)

    _rounded_rect(d, (860, 420, 1540, 720), 12, PANEL, GREEN, 2)
    d.text((880, 440), "Read-only tools (auto-run)", fill=GREEN, font=fb)
    for i, t in enumerate([
        "analyze_processes · network_connections",
        "check_persistence · defender_status",
        "yara_scan_file · port_scan",
        "search_documents · git_status",
    ]):
        d.text((880, 480 + i * 32), t, fill=TEXT, font=fs)

    path = OUT / "agent_flow_diagram.png"
    img.save(path, "PNG")
    return path


def draw_hud_mockup() -> Path:
    w, h = 1600, 900
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    fb, fs, fx = _font(22, True), _font(14), _font(12)

    # top bar
    _rounded_rect(d, (0, 0, w, 64), 0, (6, 16, 24), CYAN, 1)
    d.text((24, 18), "CYBERJARVIS", fill=CYAN, font=fb)
    for i, pill in enumerate(["OLLAMA", "ONLINE", "MONITOR ON", "INCIDENT", "VOICE ON"]):
        x = 320 + i * 130
        col = RED if pill == "INCIDENT" else (0, 80, 60)
        _rounded_rect(d, (x, 16, x + 118, 48), 6, col, CYAN if pill != "INCIDENT" else RED, 1)
        d.text((x + 10, 24), pill, fill=TEXT if pill != "INCIDENT" else RED, font=fx)

    # left column - telemetry + radar
    _rounded_rect(d, (20, 80, 380, 280), 8, PANEL, CYAN, 1)
    d.text((36, 92), "SYSTEM TELEMETRY", fill=CYAN, font=fx)
    d.text((50, 140), "CPU  34%", fill=TEXT, font=fs)
    d.text((50, 170), "MEM  61%", fill=TEXT, font=fs)
    _rounded_rect(d, (200, 130, 350, 150), 4, (20, 40, 50), GREEN, 0)
    _rounded_rect(d, (200, 130, 250, 150), 4, GREEN, None, 0)
    _rounded_rect(d, (200, 170, 350, 190), 4, (20, 40, 50), AMBER, 0)
    _rounded_rect(d, (200, 170, 290, 190), 4, AMBER, None, 0)

    _rounded_rect(d, (20, 300, 380, 560), 8, PANEL, RED, 2)
    d.text((36, 312), "THREAT RADAR", fill=CYAN, font=fx)
    cx, cy, r = 200, 430, 90
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CYAN, width=2)
    d.ellipse([cx - r // 2, cy - r // 2, cx + r // 2, cy + r // 2], outline=(27, 107, 134), width=1)
    d.text((cx - 28, cy - 30), "3", fill=RED, font=_font(48, True))
    d.text((cx - 52, cy + 10), "ANOMALIES", fill=RED, font=fx)

    _rounded_rect(d, (20, 580, 380, 880), 8, PANEL, CYAN, 1)
    d.text((36, 592), "AGENT ACTIVITY", fill=CYAN, font=fx)
    for i, line in enumerate(["analyze_processes done", "network_connections done", "route:security done"]):
        d.text((40, 630 + i * 28), line, fill=GREEN, font=fs)

    # center - conversation
    _rounded_rect(d, (400, 80, 1180, 880), 8, PANEL, CYAN, 1)
    d.text((416, 92), "CONVERSATION", fill=CYAN, font=fx)
    _rounded_rect(d, (420, 130, 720, 200), 8, (12, 30, 40), CYAN, 1)
    d.text((436, 148), "YOU", fill=MUTED, font=fx)
    d.text((436, 168), "Check my security status", fill=TEXT, font=fs)
    _rounded_rect(d, (420, 220, 900, 340), 8, (10, 35, 45), CYAN, 1)
    d.text((436, 238), "JARVIS", fill=CYAN, font=fx)
    d.text((436, 260), "Warning. Process suspicious.exe PID 4567 scored", fill=TEXT, font=fs)
    d.text((436, 282), "83/100 with outbound connection to port 4444.", fill=TEXT, font=fs)
    d.text((436, 304), "5 failed logins detected. Recommend termination.", fill=AMBER, font=fs)

    # voice orb area
    d.ellipse([720, 420, 860, 560], fill=(15, 50, 65), outline=CYAN, width=2)
    d.text((755, 475), "ACTIVATE", fill=CYAN, font=fx)

    # right column
    _rounded_rect(d, (1200, 80, 1580, 420), 8, PANEL, CYAN, 1)
    d.text((1216, 92), "SECURITY TIMELINE", fill=CYAN, font=fx)
    events = [
        ("tool_result", "analyze_processes", "warn"),
        ("proactive_alert", "3 anomalies detected", "warn"),
        ("user_message", "Check security status", "info"),
    ]
    for i, (k, t, sev) in enumerate(events):
        col = AMBER if sev == "warn" else TEXT
        d.text((1216, 130 + i * 36), k, fill=CYAN, font=fx)
        d.text((1380, 130 + i * 36), t[:28], fill=col, font=fs)

    _rounded_rect(d, (1200, 440, 1580, 720), 8, PANEL, RED, 1)
    d.text((1216, 452), "FINDINGS", fill=CYAN, font=fx)
    _rounded_rect(d, (1216, 490, 1560, 560), 6, (30, 15, 18), RED, 1)
    d.text((1230, 502), "suspicious.exe", fill=TEXT, font=fs)
    d.text((1430, 502), "83/100 HIGH", fill=RED, font=fx)
    _rounded_rect(d, (1230, 530, 1550, 544), 2, (40, 20, 25), None, 0)
    _rounded_rect(d, (1230, 530, 1520, 544), 2, RED, None, 0)

    _rounded_rect(d, (1200, 740, 1580, 880), 8, PANEL, GREEN, 1)
    d.text((1216, 752), "AUDIT LOG", fill=CYAN, font=fx)
    d.text((1216, 790), "terminate_process · success", fill=GREEN, font=fs)

    path = OUT / "hud_mockup.png"
    img.save(path, "PNG")
    return path


def draw_confirm_modal() -> Path:
    w, h = 1600, 900
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    # dim background mock
    d.rectangle([0, 0, w, h], fill=(2, 5, 8))
    _rounded_rect(d, (400, 80, 1180, 820), 8, PANEL, CYAN, 1)
    draw_hud_mockup()  # not used directly; redraw simplified bg
    img2 = Image.open(OUT / "hud_mockup.png").resize((w, h))
    img2 = img2.convert("RGBA")
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 180))
    img = Image.alpha_composite(img2, overlay).convert("RGB")
    d = ImageDraw.Draw(img)

    _rounded_rect(d, (480, 260, 1120, 640), 16, (8, 22, 33), RED, 3)
    d.text((520, 290), "// CONFIRM ACTION", fill=RED, font=_font(32, True))
    d.text((520, 350), "terminate_process", fill=CYAN, font=_font(24, True))
    d.text((520, 390), '{"pid": 4567}', fill=GOLD, font=_font(18))
    d.text((520, 440), "Requested action with high-risk process.", fill=TEXT, font=_font(18))
    _rounded_rect(d, (520, 520, 640, 580), 8, (40, 15, 20), RED, 2)
    d.text((545, 540), "DENY", fill=RED, font=_font(20, True))
    _rounded_rect(d, (880, 520, 1080, 580), 8, (15, 50, 30), GREEN, 2)
    d.text((920, 540), "APPROVE", fill=GREEN, font=_font(20, True))

    path = OUT / "confirm_modal_mockup.png"
    img.save(path, "PNG")
    return path


def main() -> None:
    paths = [
        draw_architecture_diagram(),
        draw_agent_flow(),
        draw_hud_mockup(),
        draw_confirm_modal(),
    ]
    for p in paths:
        print(f"  {p.name} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
