# CyberJarvis - Tool Specification & Interface Contract

> Design artifact (pre-M0). Defines every agent tool, its inputs/outputs, permission class, errors, the risk-scoring rubric, and the Electron <-> Python message protocol. Code must conform to these contracts.

## Conventions
- All tool I/O is JSON. All tools return either a success object (schema below) or a standard error object.
- **Permission classes:**
  - `read-only` - inspects the system, no side effects. Auto-runnable by the agent.
  - `action` - changes system state. **Requires explicit user confirmation** via the confirmation gate, and is written to the audit log.
- **Standard error object** (any tool may return this):
```json
{ "ok": false, "error": { "code": "STRING_ENUM", "message": "human readable", "detail": "optional" } }
```
  Error codes: `INVALID_INPUT`, `NOT_FOUND`, `PERMISSION_DENIED`, `UNAVAILABLE_OFFLINE`, `TIMEOUT`, `INTERNAL`.
- Every successful tool result is wrapped: `{ "ok": true, "result": { ...tool-specific... } }`.

---

## Risk-scoring rubric (shared)
Used by `analyze_processes` (and reusable for network/file findings). Score is 0-100; each factor adds its weight when its condition is met.

- Unsigned / unknown-publisher binary: **25**
- Sustained high CPU (> 80% for > 30s): **15**
- Unknown / unrecognized process name (not on allowlist): **20**
- Many outbound connections or connection to unseen IP: **20**
- Persistence (autorun / scheduled task / startup folder): **20**

Bands:
- 0-39 `low`, 40-69 `medium`, 70-100 `high`.
- Findings are returned with `score`, `band`, and `factors[]` (which conditions fired) for explainability.

---

## Read-only tools

### `system_info`
- Permission: read-only
- Input: `{}`
- Output `result`:
```json
{
  "os": "Windows 11",
  "hostname": "PETER-PC",
  "cpu_percent": 23.5,
  "mem_percent": 61.2,
  "uptime_seconds": 8421,
  "logged_in_user": "peter"
}
```

### `analyze_processes`
- Permission: read-only
- Purpose: enumerate processes, compute risk scores, flag anomalies.
- Input:
```json
{ "top_n": 50, "min_score": 0 }
```
- Output `result`:
```json
{
  "suspicious": true,
  "processes": [
    {
      "name": "suspicious.exe",
      "pid": 4567,
      "cpu_percent": 87.0,
      "signed": false,
      "score": 83,
      "band": "high",
      "factors": ["unsigned_binary", "high_cpu", "unknown_process", "unseen_ip"]
    }
  ]
}
```

### `network_connections`
- Permission: read-only
- Purpose: list active connections, highlight unseen/remote IPs and known-bad ports.
- Input: `{ "only_external": true }`
- Output `result`:
```json
{
  "connections": [
    {
      "pid": 4567,
      "process": "suspicious.exe",
      "laddr": "192.168.1.10:51000",
      "raddr": "203.0.113.5:4444",
      "status": "ESTABLISHED",
      "unseen_ip": true,
      "suspicious_port": true
    }
  ]
}
```

### `list_listening_ports`
- Permission: read-only
- Input: `{}`
- Output `result`:
```json
{ "listening": [ { "port": 3389, "process": "svchost.exe", "pid": 920, "exposure": "all_interfaces" } ] }
```

### `recent_security_events`
- Permission: read-only
- Purpose: read failed logins / notable events. Windows Event Log primary; Linux auth.log fallback.
- Input: `{ "hours": 24, "types": ["failed_login", "new_process", "usb_insert"] }`
- Output `result`:
```json
{
  "failed_logins": 5,
  "events": [
    { "type": "failed_login", "time": "2026-06-26T14:23:00", "detail": "user=peter source=10.0.0.9" },
    { "type": "new_process", "time": "2026-06-26T14:23:10", "detail": "suspicious.exe" }
  ]
}
```

### `analyze_file`
- Permission: read-only
- Purpose: **offline-first** file analysis; VirusTotal optional.
- Input:
```json
{ "path": "C:\\Users\\peter\\Downloads\\setup.exe", "use_virustotal": false }
```
- Output `result`:
```json
{
  "path": "C:\\Users\\peter\\Downloads\\setup.exe",
  "sha256": "ab12...ef",
  "size_bytes": 184320,
  "entropy": 7.86,
  "packing_suspected": true,
  "virustotal": { "available": false, "reason": "offline_or_disabled" }
}
```
- Notes: `packing_suspected` true when entropy > ~7.2. If `use_virustotal` true but offline, return `virustotal.available=false` with reason `UNAVAILABLE_OFFLINE` rather than failing the whole tool.

### `explain_port`
- Permission: read-only (knowledge / advisor)
- Input: `{ "port": 3389 }`
- Output `result`:
```json
{ "port": 3389, "service": "RDP", "risk": "high", "summary": "Remote Desktop; frequently targeted; avoid exposing to the internet." }
```

---

## Action tools (gated + audited)

### `terminate_process`
- Permission: **action** (requires confirmation)
- Input: `{ "pid": 4567 }`
- Output `result`:
```json
{ "status": "success", "pid": 4567, "name": "suspicious.exe" }
```
- Errors: `NOT_FOUND` (no such pid), `PERMISSION_DENIED` (needs admin).

### `open_application`
- Permission: **action** (requires confirmation)
- Input: `{ "app": "vscode" }`  (app resolved from an allowlist map, NOT arbitrary paths)
- Output `result`: `{ "status": "launched", "app": "vscode" }`
- Safety: only allowlisted apps; never executes arbitrary commands from LLM output.

---

## Confirmation gate contract
Any `action` tool the agent wants to run is first surfaced to the UI as a proposal; execution only proceeds on explicit user "yes".
```json
{
  "type": "confirm_request",
  "action": "terminate_process",
  "args": { "pid": 4567 },
  "reason": "suspicious.exe scored 83/100 (high) with an unseen outbound connection."
}
```
UI replies:
```json
{ "type": "confirm_response", "approved": true }
```

## Audit log entry (every action)
```json
{ "ts": "2026-06-26T14:25:01Z", "action": "terminate_process", "args": {"pid":4567}, "approved_by": "user", "result": "success" }
```

---

## Electron <-> Python message protocol
- Transport: local **WebSocket** (`ws://127.0.0.1:8765`) for streaming + push; REST for simple one-shot calls.
- All messages share `{ "type": ..., "id": ... }` where `id` correlates request/response.

**Client -> server message types:**
```json
{ "type": "user_message", "id": "u1", "mode": "voice|text", "text": "scan my system" }
{ "type": "confirm_response", "id": "c1", "approved": true }
{ "type": "audio_chunk", "id": "a1", "data": "<base64 pcm>" }   // when STT is server-side
```

**Server -> client message types:**
```json
{ "type": "assistant_token", "id": "u1", "text": "Scanning" }      // streamed text
{ "type": "assistant_final", "id": "u1", "text": "Found 1 high-risk process.", "speak": true }
{ "type": "tool_started", "id": "u1", "tool": "analyze_processes" }
{ "type": "tool_result", "id": "u1", "tool": "analyze_processes", "result": { } }
{ "type": "confirm_request", "id": "c1", "action": "terminate_process", "args": {"pid":4567}, "reason": "..." }
{ "type": "status_update", "cpu": 23.5, "mem": 61.2, "alerts": 2 }  // drives live dashboard
{ "type": "error", "id": "u1", "code": "INTERNAL", "message": "..." }
```

This fixed protocol lets frontend and backend be built in parallel against a stub.
