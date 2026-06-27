"""Security inspection tools (read-only): processes, network, ports, events."""
from __future__ import annotations

import ipaddress
import json
import os
import platform
import shutil
import socket
import subprocess
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from .. import demo
from ..agent.scoring import score_factors
from ..runtime_settings import get_offline_mode

try:
    import psutil

    HAS_PSUTIL = True
except Exception:
    HAS_PSUTIL = False

# Ports commonly abused by backdoors / RATs / scanners.
SUSPICIOUS_PORTS = {4444, 1337, 31337, 5555, 6667, 9001}


def _check_signatures(paths: list[str]) -> dict[str, bool]:
    """Return {path: is_validly_signed} using Windows Authenticode.

    Uses one batched PowerShell call (Get-AuthenticodeSignature). A status of
    'Valid' means a trusted signature; anything else (NotSigned, NotTrusted,
    HashMismatch, ...) is treated as not validly signed.
    """
    paths = [p for p in dict.fromkeys(paths) if p]
    if not paths or platform.system() != "Windows":
        return {}

    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write("\n".join(paths))
            tmp = fh.name
        ps = (
            "$ErrorActionPreference='SilentlyContinue';"
            f"$out = foreach($p in (Get-Content -LiteralPath '{tmp}')){{"
            "  if($p){ $st=(Get-AuthenticodeSignature -LiteralPath $p).Status;"
            "    [pscustomobject]@{ path=[string]$p; valid=($st -eq 'Valid') } } };"
            "ConvertTo-Json -InputObject @($out) -Compress"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True, text=True, timeout=25,
        )
        out = (proc.stdout or "").strip()
        if not out:
            return {}
        data = json.loads(out)
        if isinstance(data, dict):
            data = [data]
        return {d["path"]: bool(d.get("valid")) for d in data if isinstance(d, dict) and "path" in d}
    except Exception:
        return {}
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except Exception:
                pass


def _connection_counts() -> dict[int, int]:
    counts: dict[int, int] = defaultdict(int)
    if not HAS_PSUTIL:
        return counts
    try:
        for c in psutil.net_connections(kind="inet"):
            if c.pid and c.raddr:
                counts[c.pid] += 1
    except Exception:
        pass
    return counts


def analyze_processes(top_n: int = 50, min_score: int = 0) -> dict:
    processes: list[dict] = []

    if HAS_PSUTIL:
        conn_counts = _connection_counts()
        candidates: list[dict] = []
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                pid = proc.info["pid"]
                name = proc.info.get("name") or "unknown"
                cpu = proc.cpu_percent(interval=None)
                factors: list[str] = []
                if cpu >= 80:
                    factors.append("high_cpu")
                if conn_counts.get(pid, 0) >= 5:
                    factors.append("many_connections")
                if not factors:
                    continue  # keep real-scan noise low; only surface notable procs
                try:
                    exe = proc.exe()
                except Exception:
                    exe = ""
                candidates.append({"pid": pid, "name": name, "cpu": cpu, "factors": factors, "exe": exe})
            except Exception:
                continue

        # Batch Authenticode check for the (few) candidate executables.
        sig_map = _check_signatures([c["exe"] for c in candidates if c["exe"]])
        for c in candidates:
            signed = sig_map.get(c["exe"], True)  # unknown -> assume signed (avoid false alarms)
            if c["exe"] and not signed:
                c["factors"].append("unsigned_binary")
            sc = score_factors(c["factors"])
            if sc.score < min_score:
                continue
            processes.append({
                "name": c["name"],
                "pid": c["pid"],
                "cpu_percent": round(c["cpu"], 1),
                "signed": signed,
                "score": sc.score,
                "band": sc.band,
                "factors": sc.factors,
            })

    if demo.enabled():
        sp = demo.seeded_process()
        sc = score_factors(sp["active_factors"])
        processes.append({
            "name": sp["name"],
            "pid": sp["pid"],
            "cpu_percent": sp["cpu_percent"],
            "signed": sp["signed"],
            "score": sc.score,
            "band": sc.band,
            "factors": sc.factors,
        })

    processes.sort(key=lambda p: p["score"], reverse=True)
    processes = processes[:top_n]
    suspicious = any(p["band"] in {"medium", "high"} for p in processes)
    return {"suspicious": suspicious, "processes": processes}


def network_connections(only_external: bool = True) -> dict:
    connections: list[dict] = []

    if HAS_PSUTIL:
        try:
            pid_names = {p.pid: (p.info.get("name") or "unknown") for p in psutil.process_iter(["name"])}
        except Exception:
            pid_names = {}
        try:
            for c in psutil.net_connections(kind="inet"):
                if not c.raddr:
                    continue
                raddr_ip = c.raddr.ip
                if only_external and (raddr_ip.startswith("127.") or raddr_ip == "::1"):
                    continue
                port = c.raddr.port
                connections.append({
                    "pid": c.pid,
                    "process": pid_names.get(c.pid, "unknown"),
                    "laddr": f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else "",
                    "raddr": f"{raddr_ip}:{port}",
                    "status": c.status,
                    "unseen_ip": False,
                    "suspicious_port": port in SUSPICIOUS_PORTS,
                })
        except Exception:
            pass

    if demo.enabled():
        connections.append(demo.seeded_connection())

    return {"connections": connections}


def list_listening_ports() -> dict:
    listening: list[dict] = []
    if HAS_PSUTIL:
        try:
            pid_names = {p.pid: (p.info.get("name") or "unknown") for p in psutil.process_iter(["name"])}
        except Exception:
            pid_names = {}
        try:
            for c in psutil.net_connections(kind="inet"):
                if c.status == psutil.CONN_LISTEN and c.laddr:
                    exposure = "all_interfaces" if c.laddr.ip in {"0.0.0.0", "::"} else "local"
                    listening.append({
                        "port": c.laddr.port,
                        "process": pid_names.get(c.pid, "unknown"),
                        "pid": c.pid,
                        "exposure": exposure,
                    })
        except Exception:
            pass
    listening.sort(key=lambda x: x["port"])
    return {"listening": listening}


def _read_windows_failed_logins(hours: int) -> list[dict] | dict | None:
    """Read failed logon events (Security log, Event ID 4625) via PowerShell.

    Returns a list of {time, account} on success, {"error": msg} on failure
    (e.g. access denied without admin), or None when not on Windows.
    Reading the Security log normally requires Administrator privileges.
    """
    if platform.system() != "Windows":
        return None

    ps = (
        "$ErrorActionPreference='Stop';"
        "try {"
        f"  $ev = Get-WinEvent -FilterHashtable @{{LogName='Security';Id=4625;StartTime=(Get-Date).AddHours(-{int(hours)})}} -MaxEvents 50 -ErrorAction Stop;"
        "  $out = foreach($e in $ev){"
        "    $acct = if($e.Properties.Count -gt 5){ $e.Properties[5].Value } else { '' };"
        "    [pscustomobject]@{ time=$e.TimeCreated.ToString('s'); account=$acct }"
        "  };"
        "  ConvertTo-Json -InputObject @($out) -Compress"
        "} catch {"
        "  $m=$_.Exception.Message;"
        "  if($m -match 'No events were found'){ '[]' } else { ConvertTo-Json -InputObject @{error=$m} -Compress }"
        "}"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True, text=True, timeout=25,
        )
    except Exception as exc:
        return {"error": str(exc)}

    out = (proc.stdout or "").strip()
    if not out:
        return [] if proc.returncode == 0 else {"error": (proc.stderr or "unknown error").strip()[:200]}
    try:
        data = json.loads(out)
    except Exception:
        return {"error": "could not parse event output"}
    if isinstance(data, dict) and "error" not in data:
        return [data]  # single event -> ConvertTo-Json emits an object
    return data


def recent_security_events(hours: int = 24, types: list[str] | None = None) -> dict:
    events: list[dict] = []
    source = None
    needs_admin = False

    win = _read_windows_failed_logins(hours)
    if isinstance(win, list):
        source = "windows_security_log"
        for e in win:
            acct = e.get("account") or "unknown"
            events.append({"type": "failed_login", "time": e.get("time", ""), "detail": f"account={acct}"})
    elif isinstance(win, dict) and win.get("error"):
        msg = str(win["error"]).lower()
        needs_admin = any(k in msg for k in ["unauthorized", "access is denied", "administrator", "no events"])
        source = "unavailable_needs_admin" if needs_admin else "unavailable"

    if demo.enabled():
        events.extend(demo.seeded_events())
        source = f"{source}+demo" if source else "demo"

    if types:
        events = [e for e in events if e["type"] in types]

    failed_logins = sum(1 for e in events if e["type"] == "failed_login")
    return {
        "failed_logins": failed_logins,
        "events": events,
        "platform": platform.system(),
        "source": source or "none",
        "needs_admin": needs_admin,
    }


# --------------------------------------------------------------------------- #
# Port scanning (nmap with a safe pure-python fallback)
# --------------------------------------------------------------------------- #
COMMON_PORTS = [21, 22, 23, 25, 53, 80, 110, 135, 139, 143, 443, 445, 587,
                993, 995, 1433, 1521, 3306, 3389, 5432, 5900, 8080, 8443]


def _is_local_or_private(target: str) -> bool:
    if target in {"localhost", "127.0.0.1", "::1"}:
        return True
    try:
        ip = ipaddress.ip_address(socket.gethostbyname(target))
        return ip.is_private or ip.is_loopback
    except Exception:
        return False


def _parse_ports(ports: str | None) -> list[int]:
    if not ports:
        return COMMON_PORTS
    out: set[int] = set()
    for part in str(ports).split(","):
        part = part.strip()
        if "-" in part:
            a, _, b = part.partition("-")
            try:
                out.update(range(int(a), int(b) + 1))
            except ValueError:
                continue
        elif part.isdigit():
            out.add(int(part))
    return sorted(p for p in out if 0 < p <= 65535)


def _socket_scan(target: str, ports: list[int], timeout: float = 0.4) -> list[dict]:
    def probe(port: int) -> dict | None:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(timeout)
                if s.connect_ex((target, port)) == 0:
                    return {"port": port, "state": "open"}
        except Exception:
            return None
        return None

    open_ports: list[dict] = []
    with ThreadPoolExecutor(max_workers=64) as pool:
        for r in pool.map(probe, ports):
            if r:
                open_ports.append(r)
    return open_ports


def _nmap_scan(target: str, ports: list[int]) -> list[dict] | None:
    if shutil.which("nmap") is None:
        return None
    try:
        import nmap  # python-nmap

        scanner = nmap.PortScanner()
        port_arg = ",".join(str(p) for p in ports)
        scanner.scan(target, port_arg, arguments="-Pn -T4")
        results: list[dict] = []
        for host in scanner.all_hosts():
            for proto in scanner[host].all_protocols():
                for port, data in scanner[host][proto].items():
                    if data.get("state") == "open":
                        results.append({
                            "port": int(port),
                            "state": data.get("state", "open"),
                            "service": data.get("name", ""),
                            "product": data.get("product", ""),
                        })
        return sorted(results, key=lambda x: x["port"])
    except Exception:
        return None


def port_scan(target: str = "127.0.0.1", ports: str | None = None, authorized: bool = False) -> dict:
    """Scan TCP ports on a host. Defaults to localhost.

    Scanning non-local/non-private targets is gated: `authorized` must be true
    (the user must explicitly approve scanning an external host) per the project
    threat model. Uses nmap if installed, otherwise a pure-python connect scan.
    """
    target = (target or "127.0.0.1").strip()
    if get_offline_mode() and not _is_local_or_private(target):
        return {
            "target": target,
            "blocked": True,
            "reason": "External scans disabled while offline mode is on.",
            "open_ports": [],
        }
    if not _is_local_or_private(target) and not authorized:
        return {
            "target": target,
            "blocked": True,
            "reason": "External target requires explicit authorization (scanning ethics).",
            "open_ports": [],
        }

    port_list = _parse_ports(ports)
    engine = "nmap"
    results = _nmap_scan(target, port_list)
    if results is None:
        engine = "socket"
        results = _socket_scan(target, port_list)

    for r in results:
        r["risky"] = r["port"] in SUSPICIOUS_PORTS
    return {
        "target": target,
        "engine": engine,
        "scanned": len(port_list),
        "open_ports": results,
        "blocked": False,
    }
