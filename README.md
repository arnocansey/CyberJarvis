# CyberJarvis

A local, privacy-preserving **agentic AI assistant** in the style of J.A.R.V.I.S. — cybersecurity expert **and** personal productivity copilot. Talk or type to inspect your machine, open apps, read documents, run sandboxed code, and take **safe, confirmed, audited** actions. Everything runs locally with Ollama + Llama.

> Design docs: [Tool spec](docs/TOOL_SPEC.md) · [Threat model](docs/THREAT_MODEL.md) · [Demo script](docs/DEMO_SCRIPT.md) · [Signing & updates](docs/SIGNING.md)

## Features

### Security (extended)
- Process risk scoring with **real Authenticode** unsigned-binary detection
- Network connections, listening ports, **nmap port scans** (localhost default)
- Real Windows Security log failed logins (Event ID 4625)
- File analysis: SHA256, entropy, optional VirusTotal (hash-only)
- **YARA scan** · **Scapy packet capture** · **Persistence scan** (Run keys, tasks, startup)
- **Windows Defender status** · **Firewall summary** · **Installed software inventory**
- **USB device history** · **Network baseline** drift detection · **IOC blocklist** matching
- Background **threat monitor** with proactive voice/text alerts (~90s, **15s in incident mode**)

### JARVIS assistant
- Open apps, URLs, files/folders · read/write `.txt`/code/`.docx`/`.pdf`
- **Playbooks**: `morning_briefing`, `security_audit`, `incident_response`
- **Local document search (RAG)** via SQLite FTS5 — index a folder, search by keyword
- **Screenshot + OCR** · **Clipboard read** · **Git status/diff** · **Reminders** · **Email drafts**
- **Sandboxed Python runner** · **User plugins** in `data/plugins/`
- **MCP integration** (HTTP bridge, blocked in offline mode)

### AI & voice
- **LangGraph multi-agent** supervisor with **multi-model routing** (security / assistant / chat)
- **Streaming LLM tokens** to the HUD (`assistant_token` events)
- **Custom Ollama persona** via `backend/Modelfile` → `ollama create cyberjarvis`
- Offline STT (faster-whisper) · Piper TTS · **"Hey Jarvis"** wake word (Porcupine)
- **Barge-in**: click ACTIVATE while Jarvis speaks to interrupt

### UI toggles (header bar)
| Toggle | Effect |
|--------|--------|
| **ONLINE / OFFLINE** | Blocks VirusTotal, external scans, MCP, packet capture |
| **MONITOR ON/OFF** | Background anomaly scans + proactive alerts |
| **NORMAL / INCIDENT** | Red alert theme + faster monitor interval |
| **HEY JARVIS** | Porcupine wake-word listening |
| **CONFIRM / AUTO LAUNCH** | Gate app/URL/file opens |
| **VOICE ON/OFF** | TTS for replies |
| **EXPORT** | Conversation report (Markdown) |

### Desktop shell
- **System tray** — hide to tray, compact HUD window, quit from menu
- **Security timeline** — live feed of tools, alerts, and user actions
- Self-contained **`backend.exe`** (PyInstaller) in the Electron installer

## Architecture

```
Electron + React UI  ←WebSocket→  FastAPI backend.exe
                                      ├─ LangGraph supervisor + multi-model Ollama
                                      ├─ Agent loop + tool registry (43 tools)
                                      ├─ faster-whisper / Piper / Porcupine
                                      ├─ SQLite (audit + memory + timeline + RAG + reminders)
                                      └─ Ollama (Llama 3 / custom cyberjarvis model)
```

## Prerequisites

- Python 3.11+ · Node.js 18+ · [Ollama](https://ollama.com)
- Model: `ollama pull llama3.2:3b` (or run `scripts/create-ollama-model.ps1`)
- Optional: nmap, Npcap, Picovoice key, VirusTotal key

## Setup

### Backend
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe run.py
```

Key `.env` settings:
- `CYBERJARVIS_AGENT=langgraph` — multi-agent routing
- `OLLAMA_MODEL_SECURITY=llama3` — heavier model for security route (optional)
- `CYBERJARVIS_STREAM=1` — stream tokens to UI
- `PICOVOICE_ACCESS_KEY=` — wake word

### Custom Ollama model
```powershell
.\scripts\create-ollama-model.ps1
# Then set OLLAMA_MODEL=cyberjarvis in backend/.env
```

### Frontend (dev)
```powershell
cd frontend
npm install
npm run dev
```

### Build installable app
```powershell
cd backend
.\.venv\Scripts\pyinstaller.exe build_backend.spec --noconfirm
cd ..\frontend
npm run dist
```
Output: `frontend/release/CyberJarvis Setup 0.1.0.exe`

## Try the new features

| Command | What it does |
|---------|----------------|
| *"Run morning briefing playbook"* | Multi-step security + system snapshot |
| *"Check persistence and startup entries"* | Registry / tasks / startup scan |
| *"Index C:/Users/me/Documents then search for firewall"* | Local RAG |
| *"Git status for this project"* | Repository branch + changes |
| *"Capture screenshot"* | Screen capture + Windows OCR (confirmed) |
| Toggle **INCIDENT** | Red HUD + 15s monitor scans |

## API highlights

| Endpoint | Purpose |
|----------|---------|
| `GET /api/timeline` | Security/ops event feed |
| `GET /api/playbooks` | List playbooks |
| `GET /api/reminders` | Local reminders |
| `GET /api/plugins` | User plugin list |
| `GET /api/mcp/servers` | MCP server config |
| `WS assistant_token` | Streaming LLM chunks |
| `WS cancel_turn` | Barge-in / interrupt agent |

## Data files (`backend/data/` or `%LOCALAPPDATA%/CyberJarvis/data/`)

| File | Purpose |
|------|---------|
| `ui_settings.json` | UI toggles (incident_mode, offline, etc.) |
| `ioc_blocklist.json` | Local IOC hashes/domains/IPs |
| `network_baseline.json` | Network drift baseline |
| `mcp_servers.json` | MCP HTTP server config |
| `plugins/` | User Python plugins |
| `rag_index.db` | FTS5 document index |

## Safety

- Fixed tool allowlist — no arbitrary shell from LLM output
- Action tools + optional launch gating require explicit approval
- Append-only hash-chained audit log + timeline
- Offline mode blocks cloud/MCP/external scans
- Clipboard/screenshot/plugins/MCP require confirmation

## Project layout

```
backend/     FastAPI + agent + 43 tools + Modelfile + PyInstaller spec
frontend/    Electron + React JARVIS UI (tray, timeline, incident mode)
docs/        Tool spec, threat model, demo script, signing guide
scripts/     Ollama model creation helper
```
