# CyberJarvis — Speaker Notes

Companion to `CyberJarvis_Presentation.pptx` (**24 slides**). Target: 8–10 minute pitch + 5 minute live demo.

**Visual assets:** `docs/presentation_assets/` (PNG diagrams + HUD mockups embedded in deck)

---

## Slide 1 — Title
**Say:** "Good [morning/afternoon]. I'm presenting **CyberJarvis** — a local AI assistant that combines J.A.R.V.I.S.-style voice interaction with real endpoint security tooling. Everything runs on this laptop. No cloud. No API keys required."

---

## Slide 2 — The Problem
**Say:** "Security teams use too many disconnected tools. Meanwhile, cloud AI assistants ask you to send system data to someone else's server. We wanted an agent that can actually *do* things on your machine — but only with your explicit approval and a full audit trail."

---

## Slide 3 — Our Vision
**Say:** "CyberJarvis is one HUD: talk or type, get security analysis *and* everyday productivity — open apps, search documents, run playbooks — all offline with Ollama and Llama 3."

---

## Slide 4 — ARCHITECTURE (section)

---

## Slide 5 — System Architecture Diagram ⭐ NEW
**Say:** "Here's the full stack on one machine. Electron frontend, FastAPI backend frozen as an exe, Ollama for the brain. LangGraph picks the specialist. Forty-three tools, SQLite for audit and timeline. Everything stays on localhost."

---

## Slide 6 — Agentic Tool Loop ⭐ NEW
**Say:** "This is the loop: JSON tool calls, evidence gathering, then a final spoken summary. The red box is the safety gate — terminate_process always hits CONFIRM before anything runs."

---

## Slide 7 — What Makes It Agentic
**Say:** "When I say 'check my security status,' the AI doesn't follow a script — it chooses tools, gathers evidence, and synthesizes a risk score. But terminate a process? That always hits a confirmation modal and gets hash-chained into the audit log."

---

## Slide 8 — USER INTERFACE (section)

---

## Slide 9 — JARVIS HUD Mockup ⭐ NEW
**Say:** "This is the live HUD — threat radar center-left, conversation in the middle, security timeline and findings on the right. INCIDENT mode flips the theme red and speeds up monitoring."

**Tip:** Replace this slide with a real screenshot after your demo rehearsal (Win+Shift+S).

---

## Slide 10 — Confirmation Gate ⭐ NEW
**Say:** "No silent kills. Every dangerous action shows this modal. Approve or deny — both are logged in the hash-chained audit trail."

---

## Slide 11 — SECURITY CAPABILITIES (section)

---

## Slide 12 — Endpoint Security Toolkit
**Say:** "Real Windows data: Authenticode signatures, Event Log failed logins, persistence in Run keys and scheduled tasks, Defender and firewall status, YARA, optional VirusTotal by hash only."

---

## Slide 13 — Threat Radar & Monitoring
**Say:** "Background monitor runs every ninety seconds — fifteen in incident mode — and pushes proactive alerts. The threat radar visualizes anomalies live."

---

## Slide 14 — JARVIS PRODUCTIVITY (section)

---

## Slide 11 — Desktop Copilot
**Say:** "It's not just security. Index a folder for offline document search, check git status, capture screenshots with OCR, set reminders — same voice interface."

---

## Slide 12 — Voice & AI Experience
**Say:** "Wake word, offline speech-to-text, streaming tokens so you see Jarvis think, and barge-in to interrupt mid-sentence."

---

## Slide 13 — LIVE DEMO (section)
**Say:** "Let me show you."

---

## Slide 14 — 5-Minute Demo Script
**Do:** Follow timings on slide. Keep OFFLINE mode on for at least one beat.

---

## Slide 15 — Demo Commands (Backup)
**If voice fails:** Type commands from this slide.

---

## Slide 16 — TRUST & DEPLOYMENT (section)

---

## Slide 17 — Safety by Design
**Say:** "Fixed tool allowlist. No arbitrary shell. Offline mode blocks cloud. This is how you ship agentic AI on an endpoint without handing the keys to the model."

---

## Slide 18 — Tech Stack
**Say:** Brief — "FastAPI, LangGraph, Electron, Ollama, faster-whisper, SQLite for audit and timeline."

---

## Slide 19 — Roadmap & Impact
**Say:** "Signed installer, enterprise playbooks, cross-platform. Goal: endpoint triage for students and SMBs without subscriptions."

---

## Slide 20 — Thank You
**Say:** "Happy to take questions — or I'll run one more command: 'Run morning briefing playbook.'"

---

## Regenerate deck (diagrams + mockups + pptx)
```powershell
cd backend
.\.venv\Scripts\python.exe ..\scripts\build_presentation.py
```
Output: `docs/CyberJarvis_Presentation.pptx`  
Assets only: `.\.venv\Scripts\python.exe ..\scripts\generate_presentation_assets.py`

**Swap mockups for real screenshots:** Save PNGs over files in `docs/presentation_assets/` (same filenames), then rerun build.
