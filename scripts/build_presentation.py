"""Build CyberJarvis presentation (.pptx) with diagrams and HUD mockups."""
from __future__ import annotations

import html
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "CyberJarvis_Presentation.pptx"
ASSETS = ROOT / "docs" / "presentation_assets"

BG = "03070D"
CYAN = "38E1FF"
TEXT = "CDEEFB"

SLIDES = [
    {"kind": "title", "title": "CYBERJARVIS", "lines": [
        "Local AI Security Copilot + J.A.R.V.I.S. Productivity Assistant",
        "Offline · Agentic · Audited · Voice-First",
    ]},
    {"kind": "content", "title": "The Problem", "lines": [
        "Security tools are fragmented — analysts juggle many consoles",
        "Cloud AI sends sensitive system data to third parties",
        "Most AI security demos are chatbots with no real actions or audit",
        "Users need one trusted local agent: inspect, explain, act — with approval",
    ]},
    {"kind": "content", "title": "Our Vision", "lines": [
        "CyberJarvis: privacy-preserving agentic AI that runs on your machine",
        "Inspired by J.A.R.V.I.S. — calm voice, proactive alerts, desktop automation",
        "Cybersecurity expert + productivity copilot in one HUD",
        "Built for hackathons, demos, and real Windows endpoint triage",
    ]},
    {"kind": "section", "title": "ARCHITECTURE", "lines": []},
    {"kind": "image", "title": "System Architecture Diagram", "image": "architecture_diagram.png", "caption": [
        "Electron HUD ↔ FastAPI ↔ Ollama — all on localhost",
        "LangGraph routes · 43 tools · SQLite audit/RAG/timeline",
    ]},
    {"kind": "image", "title": "Agentic Tool Loop", "image": "agent_flow_diagram.png", "caption": [
        "LLM chooses tools via JSON protocol · results fed back each step",
        "Destructive actions require APPROVE · hash-chained audit log",
    ]},
    {"kind": "content", "title": "What Makes It Agentic", "lines": [
        "User: 'Check my security status' → AI chains analyze_processes, network, events",
        "Playbooks: morning_briefing · security_audit · incident_response",
        "Every destructive action requires APPROVE — hash-chained audit log",
        "Security timeline · offline mode · confirm-launch for apps/URLs/files",
    ]},
    {"kind": "section", "title": "USER INTERFACE", "lines": []},
    {"kind": "image", "title": "JARVIS HUD — Main Dashboard", "image": "hud_mockup.png", "caption": [
        "Threat radar · live agent activity · conversation · timeline · findings",
        "INCIDENT mode turns HUD red and speeds up background monitor",
    ]},
    {"kind": "image", "title": "Safety — Confirmation Gate", "image": "confirm_modal_mockup.png", "caption": [
        "Every action-class tool shows CONFIRM / DENY before execution",
        "User stays in control · full audit trail · no silent destructive ops",
    ]},
    {"kind": "section", "title": "SECURITY CAPABILITIES", "lines": []},
    {"kind": "content", "title": "Endpoint Security Toolkit", "lines": [
        "Process risk scoring + Authenticode unsigned-binary detection",
        "Network, ports, nmap, Windows Security log, YARA, scapy capture",
        "Persistence: Run keys, scheduled tasks, startup folder",
        "Defender · Firewall · Software inventory · USB history",
        "Network baseline drift · IOC blocklist · VirusTotal hash-only (optional)",
    ]},
    {"kind": "content", "title": "Threat Radar & Monitoring", "lines": [
        "Background monitor ~90s (15s in INCIDENT mode)",
        "Proactive voice + WebSocket alerts when anomalies detected",
        "Threat radar HUD: process scores, suspicious ports, failed logins",
        "Demo mode seeds believable findings for reliable presentations",
    ]},
    {"kind": "section", "title": "JARVIS PRODUCTIVITY", "lines": []},
    {"kind": "content", "title": "Desktop Copilot", "lines": [
        "Open apps, URLs, files · read/write .docx, .pdf, code",
        "Local RAG: index folder → keyword search (SQLite FTS5, offline)",
        "Git status/diff · Screenshot + OCR · Clipboard · Reminders · Email drafts",
        "Sandboxed Python · user plugins · MCP when online",
    ]},
    {"kind": "content", "title": "Voice & AI Experience", "lines": [
        "'Hey Jarvis' wake word · faster-whisper STT · Piper/pyttsx3 TTS",
        "Streaming LLM tokens to HUD · barge-in interrupt",
        "Multi-model routing: Llama 3 for security, 3B for fast chat",
        "Custom Ollama persona via Modelfile",
    ]},
    {"kind": "section", "title": "LIVE DEMO", "lines": []},
    {"kind": "content", "title": "5-Minute Demo Script", "lines": [
        "0:00 Boot · 'Cyber Jarvis online' · show OFFLINE toggle",
        "0:30 'Check my security status' → threat radar lights up",
        "1:30 'Why is port 4444 dangerous?' → advisor beat",
        "2:15 Analyze Downloads file → SHA256 + entropy offline",
        "3:00 Terminate process → CONFIRM → audit log",
        "3:45 Morning briefing playbook · INCIDENT mode · EXPORT",
    ]},
    {"kind": "content", "title": "Demo Commands (Backup)", "lines": [
        "Check my security status",
        "Run morning briefing playbook",
        "Check persistence and startup entries",
        "Why is port 4444 a problem?",
        "Open Notepad · Git status · Run print(2+2) in sandbox",
    ]},
    {"kind": "section", "title": "TRUST & DEPLOYMENT", "lines": []},
    {"kind": "content", "title": "Safety by Design", "lines": [
        "Fixed tool allowlist — LLM cannot run arbitrary commands",
        "Action tools gated · sandbox AST blocklist · offline = no cloud",
        "VirusTotal: hashes only, never file contents",
        "PyInstaller + Electron NSIS installer · system tray · compact HUD",
    ]},
    {"kind": "content", "title": "Tech Stack", "lines": [
        "Electron · React · Vite · JARVIS HUD",
        "FastAPI · LangGraph · 43 tools · WebSocket",
        "Ollama · Llama 3 · faster-whisper · Piper · Porcupine",
        "psutil · nmap · yara · scapy · Authenticode · SQLite",
    ]},
    {"kind": "content", "title": "Roadmap & Impact", "lines": [
        "Signed installer · auto-update · vision for screenshots",
        "Enterprise playbooks · Linux/macOS ports",
        "Democratizes endpoint triage — no subscription, no cloud lock-in",
        "Your machine. Your rules.",
    ]},
    {"kind": "title", "title": "Thank You", "lines": [
        "Questions?",
        "CyberJarvis — Local. Agentic. Audited.",
    ]},
]


def esc(s: str) -> str:
    return html.escape(s)


def ensure_assets() -> None:
    script = ROOT / "scripts" / "generate_presentation_assets.py"
    subprocess.run([sys.executable, str(script)], check=True, cwd=ROOT)


def bullet_paragraphs(items: list[str], size: int = 1600, color: str = TEXT) -> str:
    parts = []
    for item in items:
        parts.append(
            f'<a:p><a:pPr lvl="0"/><a:r>'
            f'<a:rPr lang="en-US" sz="{size}" dirty="0"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="Segoe UI"/></a:rPr>'
            f'<a:t>{esc(item)}</a:t></a:r></a:p>'
        )
    return "".join(parts)


def title_block(title: str, subtitle: str = "", size_title: int = 4400, size_sub: int = 2200) -> str:
    paras = [
        f'<a:p><a:r><a:rPr lang="en-US" sz="{size_title}" b="1" dirty="0">'
        f'<a:solidFill><a:srgbClr val="{CYAN}"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr>'
        f'<a:t>{esc(title)}</a:t></a:r></a:p>'
    ]
    if subtitle:
        for line in subtitle.split("\n"):
            paras.append(
                f'<a:p><a:r><a:rPr lang="en-US" sz="{size_sub}" dirty="0">'
                f'<a:solidFill><a:srgbClr val="{TEXT}"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr>'
                f'<a:t>{esc(line)}</a:t></a:r></a:p>'
            )
    return "".join(paras)


def text_shape(shape_id: int, x: int, y: int, cx: int, cy: int, body: str) -> str:
    return f"""
      <p:sp>
        <p:nvSpPr><p:cNvPr id="{shape_id}" name="Text{shape_id}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
        <p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
          <a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>
        <p:txBody><a:bodyPr wrap="square" rtlCol="0" anchor="t"/><a:lstStyle/>{body}</p:txBody>
      </p:sp>"""


def pic_shape(shape_id: int, rid: str, x: int, y: int, cx: int, cy: int) -> str:
    return f"""
      <p:pic>
        <p:nvPicPr><p:cNvPr id="{shape_id}" name="Picture{shape_id}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>
        <p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>
        <p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
          <a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>
      </p:pic>"""


def slide_xml_text(idx: int, kind: str, title: str, bullets: list[str]) -> str:
    if kind == "section":
        body = title_block(title, size_title=3600)
        y, cy = 2000000, 2500000
    elif kind == "title":
        sub = "\n".join(bullets[1:]) if len(bullets) > 1 else ""
        body = title_block(bullets[0], sub)
        y, cy = 1400000, 3200000
    else:
        body = (
            f'<a:p><a:r><a:rPr lang="en-US" sz="2800" b="1" dirty="0">'
            f'<a:solidFill><a:srgbClr val="{CYAN}"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr>'
            f'<a:t>{esc(title)}</a:t></a:r></a:p>'
            + bullet_paragraphs(bullets)
        )
        y, cy = 900000, 5200000
    inner = text_shape(2, 457200, y, 8229600, cy, body)
    return _slide_wrapper(idx, inner)


def slide_xml_image(idx: int, title: str, caption: list[str], image_rid: str) -> str:
    title_body = (
        f'<a:p><a:r><a:rPr lang="en-US" sz="2600" b="1" dirty="0">'
        f'<a:solidFill><a:srgbClr val="{CYAN}"/></a:solidFill><a:latin typeface="Segoe UI"/></a:rPr>'
        f'<a:t>{esc(title)}</a:t></a:r></a:p>'
        + bullet_paragraphs(caption, size=1400)
    )
    inner = (
        text_shape(2, 457200, 200000, 8229600, 700000, title_body)
        + pic_shape(3, image_rid, 457200, 950000, 8229600, 3800000)
    )
    return _slide_wrapper(idx, inner)


def _slide_wrapper(idx: int, sp_tree_inner: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
 xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld name="Slide {idx}">
    <p:bg><p:bgPr><a:solidFill><a:srgbClr val="{BG}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
      {sp_tree_inner}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>"""


def build() -> Path:
    ensure_assets()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    n = len(SLIDES)

    # Collect media files used
    media_files: list[tuple[str, Path]] = []
    media_index: dict[str, str] = {}
    for slide in SLIDES:
        if slide.get("kind") == "image":
            fname = slide["image"]
            if fname not in media_index:
                media_index[fname] = f"image{len(media_files) + 1}.png"
                media_files.append((media_index[fname], ASSETS / fname))

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
""" + "".join(
        f'  <Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>\n'
        for i in range(1, n + 1)
    ) + "".join(
        f'  <Override PartName="/ppt/media/{name}" ContentType="image/png"/>\n'
        for name, _ in media_files
    ) + "</Types>"

    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
</Relationships>"""

    pres_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
""" + "".join(
        f'  <Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>\n'
        for i in range(1, n + 1)
    ) + "</Relationships>"

    sld_ids = "".join(f'<p:sldId id="{256+i}" r:id="rId{i+1}"/>' for i in range(1, n + 1))
    presentation = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
 xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" saveSubsetFonts="1">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
  <p:sldIdLst>{sld_ids}</p:sldIdLst>
  <p:sldSz cx="9144000" cy="5143500" type="screen16x9"/>
  <p:notesSz cx="6858000" cy="9144000"/>
</p:presentation>"""

    theme = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="CyberJarvis">
  <a:themeElements>
    <a:clrScheme name="CJ"><a:dk1><a:srgbClr val="03070D"/></a:dk1><a:lt1><a:srgbClr val="CDEEFB"/></a:lt1>
    <a:dk2><a:srgbClr val="38E1FF"/></a:dk2><a:lt2><a:srgbClr val="FFFFFF"/></a:lt2>
    <a:accent1><a:srgbClr val="38E1FF"/></a:accent1><a:accent2><a:srgbClr val="3BFF9E"/></a:accent2>
    <a:accent3><a:srgbClr val="FF4D5E"/></a:accent3><a:accent4><a:srgbClr val="FFCF6B"/></a:accent4>
    <a:accent5><a:srgbClr val="061018"/></a:accent5><a:accent6><a:srgbClr val="1B6B86"/></a:accent6>
    <a:hlink><a:srgbClr val="38E1FF"/></a:hlink><a:folHlink><a:srgbClr val="5D7D8F"/></a:folHlink></a:clrScheme>
    <a:fontScheme name="CJ"><a:majorFont><a:latin typeface="Segoe UI"/></a:majorFont><a:minorFont><a:latin typeface="Segoe UI"/></a:minorFont></a:fontScheme>
    <a:fmtScheme name="CJ"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
    <a:lnStyleLst><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
    <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
    <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme>
  </a:themeElements><a:objectDefaults/></a:theme>"""

    slide_master = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
 xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>
    <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
    <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
  </p:spTree></p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>"""

    sm_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

    slide_layout = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
 xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank"><p:spTree>
    <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
    <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
  </p:spTree></p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>"""

    sl_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("ppt/presentation.xml", presentation)
        z.writestr("ppt/_rels/presentation.xml.rels", pres_rels)
        z.writestr("ppt/theme/theme1.xml", theme)
        z.writestr("ppt/slideMasters/slideMaster1.xml", slide_master)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", sm_rels)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", sl_rels)

        for media_name, media_path in media_files:
            z.writestr(f"ppt/media/{media_name}", media_path.read_bytes())

        for i, slide in enumerate(SLIDES, 1):
            kind = slide["kind"]
            if kind == "image":
                media_name = media_index[slide["image"]]
                xml = slide_xml_image(i, slide["title"], slide.get("caption", []), "rId1")
                rels_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                    f'  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                    f'Target="../media/{media_name}"/>\n'
                    "</Relationships>"
                )
            elif kind == "title":
                xml = slide_xml_text(i, "title", slide["title"], [slide["title"]] + slide["lines"])
                rels_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
            elif kind == "section":
                xml = slide_xml_text(i, "section", slide["title"], [])
                rels_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
            else:
                xml = slide_xml_text(i, "content", slide["title"], slide["lines"])
                rels_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'

            z.writestr(f"ppt/slides/slide{i}.xml", xml)
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", rels_xml)

    return OUT


if __name__ == "__main__":
    path = build()
    print(f"Created {path} ({len(SLIDES)} slides)")
    print(f"Assets in {ASSETS}")
