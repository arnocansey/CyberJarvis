# CyberJarvis - Demo Script (3-5 minutes)

> Design artifact (pre-M0). Write the demo first, then build exactly what it needs. This script defines the seeded incident, the exact spoken lines, what each step proves, timings, and fallbacks.

## Goals for the demo
- Show it is **agentic** (it decides which tools to run), **real** (actual system data), **safe** (confirmation + audit), and **local** (works offline).
- Always find something compelling (seeded incident), and never die on stage (fallbacks).

## Setup before presenting (the seeded incident)
Prepare a benign but suspicious-looking scenario so the scan always returns a strong finding:
- A dummy process `suspicious.exe` (a harmless script renamed) running, ideally unsigned + some CPU.
- A listening/connecting socket on **port 4444** to a local stand-in IP (a netcat/loopback listener) so a "beacon to 203.0.113.5:4444" appears.
- A few seeded `failed_login` entries and a `new_process` event in the events source.
- A test file in Downloads with high entropy (packed) for the file-analysis beat.
- Confirm: Ollama running with Llama 3 8B on the AI-host laptop; backend + Electron app launched; offline mode ON (prove privacy).

## Roles
- **Presenter** (speaks to Jarvis).
- **Driver** (optional, watches dashboard / handles fallback).

## Timed script

**0:00-0:30 - Hook & intro**
- Presenter (to audience): "This is CyberJarvis - a local AI security copilot. No cloud, no API keys. Everything you'll see runs offline on this laptop."
- Click **Activate Jarvis** (button).
- Jarvis (TTS): "Hello. Cyber Jarvis online."
- *Proves:* persona + local/offline.

**0:30-1:30 - Hero scan**
- Presenter: "Check my security status."
- Jarvis: "Scanning." (dashboard threat radar animates; `tool_started` for analyze_processes, network_connections, recent_security_events appear live)
- Jarvis: "Warning. Process suspicious.exe, PID 4567, is unsigned and using high CPU, with an outbound connection to 203.0.113.5 on port 4444. I also see 5 failed logins in the last hour. Risk score 83 out of 100 - high confidence anomaly."
- *Proves:* agentic multi-tool reasoning + real data + scoring.

**1:30-2:15 - Advisor beat**
- Presenter: "Why is port 4444 a problem?"
- Jarvis: "Port 4444 is commonly used by remote-access backdoors and Metasploit payloads. An unsigned process beaconing out on it is a classic indicator of compromise."
- *Proves:* security knowledge / explanation value.

**2:15-3:00 - File analysis (offline)**
- Presenter: "Analyze the installer in my Downloads."
- Jarvis: "SHA256 computed. Entropy is 7.86, which indicates possible packing or obfuscation. VirusTotal is disabled because we're offline, but the local indicators are already suspicious."
- *Proves:* offline-first analysis; VT is enhancement not dependency.

**3:00-3:45 - Safe action with confirmation**
- Presenter: "Terminate the suspicious process."
- Jarvis: "I'm about to terminate suspicious.exe, PID 4567, because it scored 83 out of 100 with an unseen outbound connection. Confirm?" (UI shows confirm_request)
- Presenter: "Confirmed."
- Jarvis: "Process terminated successfully. Action logged."
- Driver shows the **audit log panel** updating.
- *Proves:* safety model (gate + audit), real action.

**3:45-4:30 - Close**
- Presenter: "Everything ran locally, the AI chose the tools, and every dangerous action required my approval and was logged."
- Optional one-liner on roadmap: continuous monitoring, YARA, USB history.
- *Proves:* maturity + vision.

## Fallback plan (rehearse these)
- **Wake word flaky / not built:** use the **Activate Jarvis button** (MVP default anyway).
- **STT mishears:** type the command in the text box (same `user_message`, `mode:"text"`).
- **Ollama slow/crashes:** switch to the lighter model (Phi-3 Mini) or the pre-warmed AI-host laptop; have a recorded backup video as last resort.
- **No internet:** fine by design - VT is off; everything else is local.
- **Seeded incident missing:** a "replay last scan" / canned result toggle that returns the same finding object (clearly for demo).
- **Action fails (admin needed):** show the `PERMISSION_DENIED` handling gracefully and explain least-privilege design.

## What the demo dictates we MUST build (and nothing more for M-demo)
- Button activation, STT in, TTS out.
- Tools: analyze_processes, network_connections, recent_security_events, analyze_file, explain_port, terminate_process (gated).
- Risk scoring + factors.
- Dashboard: live status + threat radar + transcript + audit log panel.
- Seeded-incident harness + canned-result fallback.
