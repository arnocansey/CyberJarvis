"""Extended security tools: persistence, defender, firewall, software, USB, baseline, IOC."""
from __future__ import annotations

import json
import platform
import re
import subprocess
import time
from pathlib import Path

from ..config import settings
from ..runtime_settings import get_offline_mode

_DATA = settings.data_dir
_BASELINE_FILE = _DATA / "network_baseline.json"
_IOC_FILE = _DATA / "ioc_blocklist.json"


def _ps(script: str, timeout: float = 30) -> str:
    if platform.system() != "Windows":
        return ""
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, timeout=timeout,
        )
        return (proc.stdout or "").strip()
    except Exception:
        return ""


def check_persistence() -> dict:
    """Scan autorun locations, scheduled tasks, and startup folders."""
    entries: list[dict] = []
    if platform.system() == "Windows":
        ps = (
            "$ErrorActionPreference='SilentlyContinue';"
            "$out=@();"
            "Get-ItemProperty 'HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run' -EA 0 | "
            "Get-Member -MemberType NoteProperty | Where-Object {$_.Name -notmatch '^PS'} | "
            "ForEach-Object { $n=$_.Name; $v=(Get-ItemProperty 'HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run').$n; "
            "$out += [pscustomobject]@{type='registry_run'; location='HKLM\\\\Run'; name=$n; command=$v} };"
            "Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run' -EA 0 | "
            "Get-Member -MemberType NoteProperty | Where-Object {$_.Name -notmatch '^PS'} | "
            "ForEach-Object { $n=$_.Name; $v=(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run').$n; "
            "$out += [pscustomobject]@{type='registry_run'; location='HKCU\\\\Run'; name=$n; command=$v} };"
            "Get-ScheduledTask -EA 0 | Where-Object {$_.TaskPath -notmatch '\\\\Microsoft\\\\'} | "
            "Select-Object -First 40 | ForEach-Object { "
            "$out += [pscustomobject]@{type='scheduled_task'; location=$_.TaskPath; name=$_.TaskName; command=$_.Actions[0].Execute} };"
            "$startup=[Environment]::GetFolderPath('Startup');"
            "Get-ChildItem $startup -EA 0 | ForEach-Object { "
            "$out += [pscustomobject]@{type='startup_folder'; location=$startup; name=$_.Name; command=$_.FullName} };"
            "ConvertTo-Json -InputObject @($out) -Compress"
        )
        raw = _ps(ps, timeout=45)
        if raw:
            try:
                data = json.loads(raw)
                if isinstance(data, dict):
                    data = [data]
                for item in data:
                    cmd = str(item.get("command") or "")
                    suspicious = any(
                        x in cmd.lower()
                        for x in ("powershell -enc", "cmd /c", "rundll32", "wscript", "mshta", "temp\\", "appdata\\local\\temp")
                    )
                    entries.append({
                        "type": item.get("type"),
                        "location": item.get("location"),
                        "name": item.get("name"),
                        "command": cmd[:300],
                        "suspicious": suspicious,
                    })
            except Exception:
                pass
    else:
        for p in (Path.home() / ".config/autostart", Path("/etc/cron.d")):
            if p.exists():
                entries.append({"type": "path", "location": str(p), "name": p.name, "command": "", "suspicious": False})

    suspicious_count = sum(1 for e in entries if e.get("suspicious"))
    return {
        "entries": entries[:80],
        "count": len(entries),
        "suspicious_count": suspicious_count,
        "platform": platform.system(),
    }


def defender_status() -> dict:
    if platform.system() != "Windows":
        return {"available": False, "reason": "Windows Defender status is Windows-only"}
    ps = (
        "$ErrorActionPreference='SilentlyContinue';"
        "$s=Get-MpComputerStatus -EA 0;"
        "if(-not $s){'{}'} else {"
        "@{"
        "realtime=$s.RealTimeProtectionEnabled;"
        "signatures=$s.AntivirusSignatureLastUpdated.ToString('o');"
        "sig_age_days=[math]::Round(((Get-Date)-$s.AntivirusSignatureLastUpdated).TotalDays,1);"
        "tamper=$s.IsTamperProtected;"
        "engine=$s.AMEngineVersion;"
        "quick_scan=$s.QuickScanStartTime.ToString('o')"
        "} | ConvertTo-Json -Compress"
        "}"
    )
    raw = _ps(ps)
    if not raw or raw == "{}":
        return {"available": False, "reason": "Get-MpComputerStatus unavailable (Defender disabled or access denied)"}
    try:
        data = json.loads(raw)
        return {
            "available": True,
            "realtime_protection": bool(data.get("realtime")),
            "signatures_updated": data.get("signatures"),
            "signature_age_days": data.get("sig_age_days"),
            "tamper_protection": bool(data.get("tamper")),
            "engine_version": data.get("engine"),
            "last_quick_scan": data.get("quick_scan"),
        }
    except Exception as exc:
        return {"available": False, "reason": str(exc)}


def firewall_summary() -> dict:
    if platform.system() != "Windows":
        return {"available": False, "reason": "Windows Firewall summary is Windows-only"}
    ps = (
        "$ErrorActionPreference='SilentlyContinue';"
        "$profiles=Get-NetFirewallProfile -EA 0 | Select-Object Name,Enabled,DefaultInboundAction,DefaultOutboundAction;"
        "$rules=Get-NetFirewallRule -Enabled True -Direction Inbound -EA 0 | "
        "Where-Object {$_.Action -eq 'Allow'} | Select-Object -First 30 DisplayName,Profile,Direction,Action;"
        "@{profiles=@($profiles); inbound_allow=@($rules)} | ConvertTo-Json -Depth 4 -Compress"
    )
    raw = _ps(ps, timeout=40)
    if not raw:
        return {"available": False, "reason": "Could not read firewall (admin may be required)"}
    try:
        data = json.loads(raw)
        profiles = data.get("profiles") or []
        if isinstance(profiles, dict):
            profiles = [profiles]
        risky = []
        for p in profiles:
            if str(p.get("DefaultInboundAction", "")).lower() == "allow":
                risky.append(f"Profile {p.get('Name')} allows inbound by default")
        rules = data.get("inbound_allow") or []
        if isinstance(rules, dict):
            rules = [rules]
        exposed = [r.get("DisplayName") for r in rules if r and any(
            k in str(r.get("DisplayName", "")).lower() for k in ("remote desktop", "rdp", "3389", "ssh", "ftp", "smb")
        )]
        return {
            "available": True,
            "profiles": profiles,
            "inbound_allow_rules_sample": rules[:15],
            "warnings": risky + [f"Rule may expose service: {n}" for n in exposed[:5]],
        }
    except Exception as exc:
        return {"available": False, "reason": str(exc)}


def installed_software(limit: int = 60) -> dict:
    programs: list[dict] = []
    if platform.system() == "Windows":
        ps = (
            "$ErrorActionPreference='SilentlyContinue';"
            "$keys=@('HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*',"
            "'HKLM:\\Software\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*',"
            "'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*');"
            "$out=@();"
            "foreach($k in $keys){ Get-ItemProperty $k -EA 0 | Where-Object {$_.DisplayName} | "
            "ForEach-Object { $out += [pscustomobject]@{name=$_.DisplayName; version=$_.DisplayVersion; publisher=$_.Publisher} } };"
            "$out | Sort-Object name -Unique | Select-Object -First " + str(int(limit)) + " | ConvertTo-Json -Compress"
        )
        raw = _ps(ps, timeout=50)
        if raw:
            try:
                data = json.loads(raw)
                if isinstance(data, dict):
                    data = [data]
                for item in data:
                    name = str(item.get("name") or "")
                    suspicious = any(
                        k in name.lower()
                        for k in ("crack", "keygen", "miner", "remote admin", "anydesk", "teamviewer")
                    )
                    programs.append({
                        "name": name,
                        "version": item.get("version"),
                        "publisher": item.get("publisher"),
                        "suspicious_name": suspicious,
                    })
            except Exception:
                pass
    return {"programs": programs, "count": len(programs)}


def usb_device_history(hours: int = 72) -> dict:
    devices: list[dict] = []
    if platform.system() == "Windows":
        ps = (
            "$ErrorActionPreference='SilentlyContinue';"
            "Get-WinEvent -FilterHashtable @{LogName='System'; Id=20001,20003; StartTime=(Get-Date).AddHours(-"
            + str(int(hours))
            + ")} -MaxEvents 40 -EA 0 | "
            "ForEach-Object { [pscustomobject]@{time=$_.TimeCreated.ToString('o'); id=$_.Id; message=($_.Message -replace '\\s+',' ').Substring(0,[Math]::Min(180,$_.Message.Length))} } | "
            "ConvertTo-Json -Compress"
        )
        raw = _ps(ps)
        if raw:
            try:
                data = json.loads(raw)
                if isinstance(data, dict):
                    data = [data]
                devices = list(data)
            except Exception:
                pass
    return {"devices": devices, "count": len(devices), "hours": hours}


def _load_ioc() -> dict:
    default = {"hashes": [], "domains": [], "ips": []}
    if not _IOC_FILE.exists():
        _IOC_FILE.parent.mkdir(parents=True, exist_ok=True)
        sample = {
            "hashes": [],
            "domains": ["evil.example.com"],
            "ips": [],
            "note": "Add SHA256 hashes, domains, or IPs to flag during scans",
        }
        _IOC_FILE.write_text(json.dumps(sample, indent=2), encoding="utf-8")
        return sample
    try:
        data = json.loads(_IOC_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return default


def check_ioc(hashes: list[str] | None = None, domains: list[str] | None = None, ips: list[str] | None = None) -> dict:
    ioc = _load_ioc()
    hits: list[dict] = []
    for h in (hashes or []):
        h = h.lower().strip()
        if h in [x.lower() for x in ioc.get("hashes", [])]:
            hits.append({"type": "hash", "value": h})
    for d in (domains or []):
        d = d.lower().strip()
        if d in [x.lower() for x in ioc.get("domains", [])]:
            hits.append({"type": "domain", "value": d})
    for ip in (ips or []):
        if ip in ioc.get("ips", []):
            hits.append({"type": "ip", "value": ip})
    return {"hits": hits, "ioc_counts": {k: len(ioc.get(k, [])) for k in ("hashes", "domains", "ips")}}


def scan_against_ioc() -> dict:
    """Cross-check active connections and recent file hashes against local IOC list."""
    from . import security

    ioc = _load_ioc()
    hits: list[dict] = []
    conns = security.network_connections(only_external=True)
    for c in conns.get("connections", []):
        raddr = str(c.get("raddr") or "")
        ip = raddr.split(":")[0] if raddr else ""
        if ip and ip in ioc.get("ips", []):
            hits.append({"type": "connection_ip", "value": ip, "process": c.get("process")})
        for dom in ioc.get("domains", []):
            if dom and dom in raddr.lower():
                hits.append({"type": "connection_domain", "value": dom, "process": c.get("process")})
    return {"hits": hits, "checked_connections": len(conns.get("connections", [])), "ioc_file": str(_IOC_FILE)}


def update_network_baseline() -> dict:
    from . import security

    conns = security.network_connections(only_external=False)
    sigs = sorted({
        f"{c.get('process')}|{c.get('laddr')}|{c.get('raddr')}|{c.get('status')}"
        for c in conns.get("connections", [])
    })
    payload = {"updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "signatures": sigs}
    _BASELINE_FILE.parent.mkdir(parents=True, exist_ok=True)
    _BASELINE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {"baseline_count": len(sigs), "file": str(_BASELINE_FILE)}


def compare_network_baseline() -> dict:
    from . import security

    if not _BASELINE_FILE.exists():
        return {"available": False, "reason": "No baseline saved. Run update_network_baseline first."}
    try:
        baseline = set(json.loads(_BASELINE_FILE.read_text(encoding="utf-8")).get("signatures", []))
    except Exception:
        return {"available": False, "reason": "Baseline file corrupt"}
    conns = security.network_connections(only_external=False)
    current = {
        f"{c.get('process')}|{c.get('laddr')}|{c.get('raddr')}|{c.get('status')}"
        for c in conns.get("connections", [])
    }
    new_connections = sorted(current - baseline)
    missing = sorted(baseline - current)
    return {
        "available": True,
        "new_connections": new_connections[:40],
        "new_count": len(new_connections),
        "baseline_size": len(baseline),
        "current_size": len(current),
        "missing_from_current_sample": missing[:10],
    }
