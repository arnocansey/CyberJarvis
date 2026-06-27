"""Security advisor / knowledge tool (read-only)."""
from __future__ import annotations

_PORTS: dict[int, dict] = {
    21: {"service": "FTP", "risk": "high", "summary": "Plaintext file transfer; credentials sent unencrypted."},
    22: {"service": "SSH", "risk": "medium", "summary": "Secure shell; brute-force target if exposed."},
    23: {"service": "Telnet", "risk": "high", "summary": "Unencrypted remote access; should be disabled."},
    25: {"service": "SMTP", "risk": "medium", "summary": "Mail transfer; abused for spam relay if open."},
    53: {"service": "DNS", "risk": "low", "summary": "Name resolution; can be abused for tunneling/exfiltration."},
    80: {"service": "HTTP", "risk": "medium", "summary": "Unencrypted web traffic; prefer HTTPS."},
    135: {"service": "MS RPC", "risk": "high", "summary": "Windows RPC; common lateral-movement vector."},
    139: {"service": "NetBIOS", "risk": "high", "summary": "Legacy Windows sharing; exposes SMB."},
    443: {"service": "HTTPS", "risk": "low", "summary": "Encrypted web traffic."},
    445: {"service": "SMB", "risk": "high", "summary": "File sharing; targeted by ransomware/worms (e.g., EternalBlue)."},
    1337: {"service": "Common backdoor", "risk": "high", "summary": "Frequently used by malware/backdoors."},
    3306: {"service": "MySQL", "risk": "medium", "summary": "Database; should not be internet-exposed."},
    3389: {"service": "RDP", "risk": "high", "summary": "Remote Desktop; heavily targeted; never expose to internet."},
    4444: {"service": "Metasploit / backdoor", "risk": "high", "summary": "Default Metasploit handler port; classic IoC for reverse shells."},
    5900: {"service": "VNC", "risk": "high", "summary": "Remote desktop; often weak/no auth."},
    8080: {"service": "HTTP-alt", "risk": "medium", "summary": "Alternate web/proxy port."},
}


def explain_port(port: int) -> dict:
    info = _PORTS.get(int(port))
    if info:
        return {"port": int(port), **info}
    return {
        "port": int(port),
        "service": "unknown",
        "risk": "unknown",
        "summary": "No well-known service for this port. Investigate which process owns it and whether it is expected.",
    }
