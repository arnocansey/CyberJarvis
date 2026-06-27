# Generate CyberJarvis demo deck (requires Microsoft PowerPoint)
$ErrorActionPreference = "Stop"
$OutPath = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) "..\docs\CyberJarvis_Presentation.pptx"
$OutPath = [System.IO.Path]::GetFullPath($OutPath)

$pp = New-Object -ComObject PowerPoint.Application
$pp.Visible = [Microsoft.Office.Core.MsoTriState]::msoTrue

$pres = $pp.Presentations.Add()

# Slide size 16:9
$pres.PageSetup.SlideWidth = 960
$pres.PageSetup.SlideHeight = 540

function Set-SlideBackground($slide, $r, $g, $b) {
    $slide.FollowMasterBackground = [Microsoft.Office.Core.MsoTriState]::msoFalse
    $slide.Background.Fill.ForeColor.RGB = ($b -shl 16) -bor ($g -shl 8) -bor $r
    $slide.Background.Fill.Solid()
}

function Add-TitleSlide($title, $subtitle) {
    $slide = $pres.Slides.Add($pres.Slides.Count + 1, 12) # ppLayoutBlank
    Set-SlideBackground $slide 3 7 13
    $box = $slide.Shapes.AddTextbox(1, 60, 140, 840, 120)
    $box.TextFrame.TextRange.Text = $title
    $box.TextFrame.TextRange.Font.Name = "Segoe UI"
    $box.TextFrame.TextRange.Font.Size = 44
    $box.TextFrame.TextRange.Font.Bold = $true
    $box.TextFrame.TextRange.Font.Color.RGB = 0xFFE138  # cyan BGR
    $sub = $slide.Shapes.AddTextbox(1, 60, 270, 840, 80)
    $sub.TextFrame.TextRange.Text = $subtitle
    $sub.TextFrame.TextRange.Font.Name = "Segoe UI"
    $sub.TextFrame.TextRange.Font.Size = 22
    $sub.TextFrame.TextRange.Font.Color.RGB = 0xEFCD  # light text
    $line = $slide.Shapes.AddLine(60, 260, 420, 260)
    $line.Line.ForeColor.RGB = 0xFFE138
    $line.Line.Weight = 2
}

function Add-SectionSlide($title) {
    $slide = $pres.Slides.Add($pres.Slides.Count + 1, 12)
    Set-SlideBackground $slide 5 16 24
    $box = $slide.Shapes.AddTextbox(1, 60, 220, 840, 100)
    $box.TextFrame.TextRange.Text = $title
    $box.TextFrame.TextRange.Font.Name = "Segoe UI"
    $box.TextFrame.TextRange.Font.Size = 36
    $box.TextFrame.TextRange.Font.Bold = $true
    $box.TextFrame.TextRange.Font.Color.RGB = 0xFFE138
}

function Add-ContentSlide($title, $bullets) {
    $slide = $pres.Slides.Add($pres.Slides.Count + 1, 12)
    Set-SlideBackground $slide 3 7 13
    $t = $slide.Shapes.AddTextbox(1, 40, 30, 880, 50)
    $t.TextFrame.TextRange.Text = $title
    $t.TextFrame.TextRange.Font.Name = "Segoe UI"
    $t.TextFrame.TextRange.Font.Size = 28
    $t.TextFrame.TextRange.Font.Bold = $true
    $t.TextFrame.TextRange.Font.Color.RGB = 0xFFE138
    $b = $slide.Shapes.AddTextbox(1, 50, 95, 860, 400)
    $tr = $b.TextFrame.TextRange
    $tr.Text = $bullets[0]
    $tr.Font.Name = "Segoe UI"
    $tr.Font.Size = 18
    $tr.Font.Color.RGB = 0xEFCD
    for ($i = 1; $i -lt $bullets.Count; $i++) {
        $p = $b.TextFrame.TextRange.InsertAfter("`r`n")
        $p = $b.TextFrame.TextRange.Paragraphs($i + 1).TextRange
        $p.Text = $bullets[$i]
        $p.Font.Name = "Segoe UI"
        $p.Font.Size = 18
        $p.Font.Color.RGB = 0xEFCD
        $b.TextFrame.TextRange.Paragraphs($i + 1).ParagraphFormat.Bullet.Visible = [Microsoft.Office.Core.MsoTriState]::msoTrue
    }
    $b.TextFrame.TextRange.Paragraphs(1).ParagraphFormat.Bullet.Visible = [Microsoft.Office.Core.MsoTriState]::msoTrue
}

function Add-TwoColumnSlide($title, $leftTitle, $leftItems, $rightTitle, $rightItems) {
    $slide = $pres.Slides.Add($pres.Slides.Count + 1, 12)
    Set-SlideBackground $slide 3 7 13
    $t = $slide.Shapes.AddTextbox(1, 40, 25, 880, 45)
    $t.TextFrame.TextRange.Text = $title
    $t.TextFrame.TextRange.Font.Name = "Segoe UI"
    $t.TextFrame.TextRange.Font.Size = 26
    $t.TextFrame.TextRange.Font.Bold = $true
    $t.TextFrame.TextRange.Font.Color.RGB = 0xFFE138

    $lt = $slide.Shapes.AddTextbox(1, 45, 80, 420, 30)
    $lt.TextFrame.TextRange.Text = $leftTitle
    $lt.TextFrame.TextRange.Font.Bold = $true
    $lt.TextFrame.TextRange.Font.Size = 16
    $lt.TextFrame.TextRange.Font.Color.RGB = 0x6BFF3B
    $lb = $slide.Shapes.AddTextbox(1, 45, 115, 420, 380)
    $lb.TextFrame.TextRange.Text = ($leftItems -join "`r`n")
    $lb.TextFrame.TextRange.Font.Size = 15
    $lb.TextFrame.TextRange.Font.Color.RGB = 0xEFCD

    $rt = $slide.Shapes.AddTextbox(1, 495, 80, 420, 30)
    $rt.TextFrame.TextRange.Text = $rightTitle
    $rt.TextFrame.TextRange.Font.Bold = $true
    $rt.TextFrame.TextRange.Font.Size = 16
    $rt.TextFrame.TextRange.Font.Color.RGB = 0x4747FF
    $rb = $slide.Shapes.AddTextbox(1, 495, 115, 420, 380)
    $rb.TextFrame.TextRange.Text = ($rightItems -join "`r`n")
    $rb.TextFrame.TextRange.Font.Size = 15
    $rb.TextFrame.TextRange.Font.Color.RGB = 0xEFCD
}

# --- SLIDES ---
Add-TitleSlide "CYBERJARVIS" "Local AI Security Copilot + J.A.R.V.I.S. Productivity Assistant`r`nOffline · Agentic · Audited · Voice-First"

Add-ContentSlide "The Problem" @(
    "Security tools are fragmented — SOC analysts juggle a dozen consoles"
    "Cloud AI assistants send sensitive system data to third parties"
    "Most 'AI security' demos are chatbots with no real actions or audit trails"
    "Users need one trusted local agent: inspect, explain, act — with approval"
)

Add-ContentSlide "Our Vision" @(
    "CyberJarvis: a privacy-preserving agentic AI that runs 100% on your machine"
    "Inspired by J.A.R.V.I.S. — calm voice, proactive alerts, desktop automation"
    "Combines cybersecurity expertise with everyday productivity in one HUD"
    "Built for hackathons, demos, and real Windows endpoint triage"
)

Add-SectionSlide "ARCHITECTURE"

Add-ContentSlide "System Architecture" @(
    "Electron + React JARVIS HUD  ←WebSocket→  FastAPI backend (PyInstaller exe)"
    "LangGraph multi-agent supervisor routes: Security · Automation · Chat"
    "43-tool registry — fixed allowlist, no arbitrary shell from LLM output"
    "Ollama + Llama 3 locally · SQLite audit chain · offline STT/TTS"
    "Single installer: CyberJarvis Setup 0.1.0.exe (~189 MB, no Python required)"
)

Add-TwoColumnSlide "What Makes It Agentic" "The AI decides" @(
    "User: 'Check my security status'"
    "→ analyze_processes"
    "→ network_connections"
    "→ recent_security_events"
    "→ synthesizes risk score + spoken summary"
    "Multi-step playbooks: morning_briefing, security_audit, incident_response"
) "You stay in control" @(
    "Every destructive action requires explicit APPROVE in the UI"
    "Append-only hash-chained audit log — tamper-evident"
    "Security timeline — live feed of tools, alerts, actions"
    "Offline mode blocks VirusTotal, MCP, external scans"
    "Confirm-launch toggle for opening apps/URLs/files"
)

Add-SectionSlide "SECURITY CAPABILITIES"

Add-ContentSlide "Endpoint Security Toolkit (43 Tools)" @(
    "Process risk scoring + Authenticode signature detection"
    "Network connections, listening ports, nmap port scans"
    "Windows Security log (failed logins), YARA, scapy packet capture"
    "Persistence scan: Run keys, scheduled tasks, startup folder"
    "Defender status · Firewall summary · Installed software · USB history"
    "Network baseline drift · IOC blocklist matching · VirusTotal (hash-only, optional)"
)

Add-ContentSlide "Threat Radar & Proactive Monitoring" @(
    "Background monitor scans every ~90s (15s in INCIDENT mode)"
    "Proactive voice + text alerts via WebSocket when anomalies detected"
    "Threat radar HUD visualizes process scores, suspicious ports, failed logins"
    "INCIDENT mode: red alert theme + faster scans + auto-enable monitor"
    "Demo mode seeds believable findings for reliable live presentations"
)

Add-SectionSlide "JARVIS PRODUCTIVITY"

Add-ContentSlide "Beyond Security — Your Desktop Copilot" @(
    "Voice or text: open apps, URLs, files · read/write documents (.docx, .pdf)"
    "Local document search (RAG): index folder → keyword search, fully offline"
    "Git status/diff · Screenshot + OCR · Clipboard · Reminders · Email drafts"
    "Sandboxed Python runner for safe code verification"
    "User plugins (data/plugins/) · MCP integration when online"
)

Add-ContentSlide "Voice & AI Experience" @(
    "'Hey Jarvis' wake word (Porcupine) · faster-whisper STT · Piper/pyttsx3 TTS"
    "Streaming LLM tokens to the HUD — watch Jarvis think in real time"
    "Barge-in: interrupt Jarvis mid-speech by clicking ACTIVATE"
    "Multi-model routing: heavier Llama for security, fast 3B for chat"
    "Custom Ollama persona via Modelfile (scripts/create-ollama-model.ps1)"
)

Add-SectionSlide "LIVE DEMO"

Add-ContentSlide "5-Minute Demo Script" @(
    "0:00 — Boot animation · 'Cyber Jarvis online' · show OFFLINE toggle"
    "0:30 — 'Check my security status' → multi-tool scan → threat radar lights up"
    "1:30 — 'Why is port 4444 dangerous?' → advisor explanation"
    "2:15 — 'Analyze file in Downloads' → SHA256 + entropy (offline)"
    "3:00 — 'Terminate suspicious process' → CONFIRM modal → audit log entry"
    "3:45 — 'Run morning briefing playbook' · toggle INCIDENT · EXPORT report"
)

Add-ContentSlide "Demo Commands (Copy-Paste Backup)" @(
    "Check my security status"
    "Run morning briefing playbook"
    "Check persistence and startup entries"
    "Why is port 4444 a problem?"
    "Open Notepad"
    "Git status for this project"
    "Run print(2+2) in the sandbox"
)

Add-SectionSlide "TRUST & DEPLOYMENT"

Add-TwoColumnSlide "Safety by Design" "Threat model" @(
    "Fixed tool allowlist — LLM cannot run arbitrary commands"
    "Action tools gated behind user confirmation"
    "Sandbox AST blocklist for code execution"
    "Offline mode = zero cloud exfiltration"
    "VT sends hashes only, never file contents"
) "Shipped artifact" @(
    "PyInstaller backend.exe bundled in Electron"
    "NSIS installer: frontend/release/CyberJarvis Setup 0.1.0.exe"
    "System tray + compact HUD mode"
    "Dev: python run.py + npm run dev"
    "Docs: TOOL_SPEC · THREAT_MODEL · DEMO_SCRIPT"
)

Add-ContentSlide "Tech Stack" @(
    "Frontend: Electron 33 · React 18 · Vite · JARVIS HUD (CSS animations)"
    "Backend: FastAPI · LangGraph · 43 Python tools · WebSocket protocol"
    "AI: Ollama · Llama 3.2 3B / Llama 3 8B · JSON tool-calling loop"
    "Voice: faster-whisper · Piper TTS · Porcupine wake word"
    "Security: psutil · nmap · yara · scapy · Authenticode · Windows Event Log"
    "Data: SQLite (audit, memory, timeline, RAG FTS5, reminders)"
)

Add-ContentSlide "Roadmap & Impact" @(
    "Signed installer · auto-update via electron-updater"
    "Vision model for screenshot analysis · enterprise policy packs"
    "Linux/macOS ports · SOC playbook marketplace"
    "Impact: democratizes endpoint triage for students, SMBs, and privacy-conscious users"
    "No subscription · no cloud lock-in · your machine, your rules"
)

Add-TitleSlide "Thank You" "Questions?`r`n`r`nCyberJarvis — Local. Agentic. Audited.`r`nDemo: Activate Jarvis → 'Check my security status'"

if (Test-Path $OutPath) { Remove-Item $OutPath -Force }
$pres.SaveAs($OutPath)
Write-Host "Saved: $OutPath ($($pres.Slides.Count) slides)"
# Leave PowerPoint open for review; comment next line to auto-close
# $pres.Close(); $pp.Quit()
