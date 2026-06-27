# CyberJarvis

A local, privacy-preserving **agentic AI assistant** in the style of J.A.R.V.I.S. — cybersecurity expert **and** personal productivity copilot. Talk or type to inspect your machine, open apps, read documents, run sandboxed code, and take **safe, confirmed, audited** actions. Everything runs locally with Ollama + Llama.

> Design docs: [Tool spec](docs/TOOL_SPEC.md) · [Threat model](docs/THREAT_MODEL.md) · [Demo script](docs/DEMO_SCRIPT.md)

## Features

### Security
- Process risk scoring with **real Authenticode** unsigned-binary detection
- Network connections, listening ports, **nmap port scans** (localhost default)
- Real Windows Security log failed logins (Event ID 4625)
- File analysis: SHA256, entropy, optional VirusTotal (hash-only)
- **YARA scan** (native `yara-python` when available; built-in regex fallback otherwise)
- **Scapy packet capture** (short bursts; requires Npcap on Windows)
- Background **threat monitor** with proactive voice/text alerts (~90s interval)

### JARVIS assistant
- Open apps (Notepad, Word, Chrome, VS Code, Explorer, …), URLs, files/folders
- Read `.txt`/code, **`.docx`**, **`.pdf`**
- Write text/code files and Word documents (confirmed + audited)
- **Sandboxed Python runner** (`run_code_snippet`) — always confirmed
- Coding help via conversation + file tools

### AI & voice
- **LangGraph multi-agent** supervisor (security / automation / chat routes) — default orchestrator
- Hand-rolled loop fallback: `CYBERJARVIS_AGENT=handrolled`
- **Offline STT:** faster-whisper (`base.en` default)
- **Offline TTS:** **Piper** (natural voice; model auto-downloads) with pyttsx3 fallback
- **"Hey Jarvis" wake word** via Porcupine (`PICOVOICE_ACCESS_KEY` required)
- Button activate → record → transcribe → respond → speak

### UI toggles (header bar)
| Toggle | Effect |
|--------|--------|
| **ONLINE MODE / OFFLINE** | Blocks VirusTotal, external port scans, packet capture |
| **MONITOR ON/OFF** | Background anomaly scans + proactive alerts |
| **HEY JARVIS / WAKE OFF** | Porcupine wake-word listening |
| **AUTO / CONFIRM LAUNCH** | Gate app/URL/file opens behind approval modal |
| **VOICE ON/OFF** | TTS for Jarvis replies |
| **EXPORT** | Download conversation report (Markdown) |

### Packaging
- Self-contained **`backend.exe`** (PyInstaller) bundled inside the Electron installer
- No Python install required on the target machine
- Ollama remains a separate install for the local LLM brain

## Architecture

```
Electron + React UI  ←WebSocket→  FastAPI backend.exe
                                      ├─ LangGraph supervisor (optional)
                                      ├─ Agent loop + tool registry (17 tools)
                                      ├─ faster-whisper / Piper / Porcupine
                                      ├─ SQLite (audit log + conversation memory)
                                      └─ Ollama (Llama 3)
```

## Prerequisites (development)

- Python 3.11+ (tested on 3.14; some wheels e.g. `yara-python` may require 3.11–3.12)
- Node.js 18+
- [Ollama](https://ollama.com) + model: `ollama pull llama3.2:3b`
- Optional: [nmap](https://nmap.org) — `winget install Insecure.Nmap`
- Optional: [Npcap](https://npcap.com/) — for scapy packet capture on Windows
- Optional: [Picovoice access key](https://console.picovoice.ai/) — for "Hey Jarvis"

## Setup

### Backend
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env   # add PICOVOICE_ACCESS_KEY, VIRUSTOTAL_API_KEY if desired
.\.venv\Scripts\python.exe run.py
```
Listens on `http://127.0.0.1:8765` (REST + WebSocket).

Key `.env` settings:
- `CYBERJARVIS_AGENT=langgraph` — multi-agent routing (default)
- `CYBERJARVIS_DEMO=1` — seeds a demo incident for presentations
- `PICOVOICE_ACCESS_KEY=` — enables wake word
- `CYBERJARVIS_WHISPER_MODEL=base.en` — STT model (downloads on first use)
- `CYBERJARVIS_PIPER_MODEL=en_US-lessac-medium` — TTS voice (downloads on first use)

### Frontend (dev)
```powershell
cd frontend
npm install
npm run dev
```

### Build installable app
```powershell
# 1) Freeze Python backend
cd backend
.\.venv\Scripts\pyinstaller.exe build_backend.spec --noconfirm

# 2) Build Electron + NSIS installer (bundles dist/backend)
cd ..\frontend
npm run dist
```
Output: `frontend/release/CyberJarvis Setup 0.1.0.exe`

> Builds are unsigned — Windows SmartScreen may warn on first run.

## Demo flow

See [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

Quick path:
1. Launch app → boot animation → **Cyber Jarvis online**
2. Enable **MONITOR ON** → wait for proactive alert (demo seeded incident)
3. Say **"Jarvis"** (with wake word on) or click **ACTIVATE** → *"Check my security status"*
4. Review threat radar + findings → *"Terminate the suspicious process"* → **APPROVE**
5. Toggle **OFFLINE** → confirm VirusTotal disabled
6. *"Open Notepad"* / *"Run print(2+2) in the sandbox"* → assistant tools
7. Click **EXPORT** → conversation report

## API highlights

| Endpoint | Purpose |
|----------|---------|
| `GET /api/health` | Provider, voice, wakeword, settings |
| `PATCH /api/settings` | Toggle offline/monitor/wake/confirm_launch |
| `POST /api/stt` | Speech-to-text (raw audio) |
| `POST /api/tts` | Text-to-speech (WAV) |
| `POST /api/wakeword/detect` | Porcupine PCM16 detection |
| `GET /api/export/report.md` | Conversation export |
| `WS /ws` | Agent protocol + proactive alerts |

## Safety

- Fixed tool allowlist — no arbitrary shell from LLM output
- Action tools + optional launch gating require explicit approval
- Append-only hash-chained audit log
- Sandbox AST blocklist for code execution
- External scans blocked unless authorized; offline mode blocks cloud lookups
- VirusTotal sends **hashes only**, never file contents

## Project layout

```
backend/     FastAPI + agent + tools + PyInstaller spec
frontend/    Electron + React JARVIS UI
docs/        Tool spec, threat model, demo script
```
