"""Packet capture via scapy (localhost-focused, short bursts)."""
from __future__ import annotations

from collections import Counter

from ..runtime_settings import get_offline_mode


def capture_packets(seconds: int = 5, interface: str | None = None, max_packets: int = 200) -> dict:
    if get_offline_mode():
        return {"blocked": True, "reason": "Packet capture disabled in offline mode (Npcap/driver)."}

    seconds = min(max(int(seconds), 1), 15)
    max_packets = min(max(int(max_packets), 10), 500)

    try:
        from scapy.all import IP, TCP, UDP, sniff  # type: ignore
    except ImportError as exc:
        raise RuntimeError("scapy not installed") from exc

    packets = sniff(timeout=seconds, count=max_packets, iface=interface or None, store=True)
    protos: Counter[str] = Counter()
    endpoints: Counter[str] = Counter()
    suspicious: list[str] = []

    for pkt in packets:
        if IP in pkt:
            src = pkt[IP].src
            dst = pkt[IP].dst
            endpoints[f"{src} -> {dst}"] += 1
            if TCP in pkt:
                protos["TCP"] += 1
                dport = int(pkt[TCP].dport)
                if dport in {4444, 1337, 31337, 6667, 9001}:
                    suspicious.append(f"TCP {src}:{pkt[TCP].sport} -> {dst}:{dport}")
            elif UDP in pkt:
                protos["UDP"] += 1
        else:
            protos["OTHER"] += 1

    return {
        "seconds": seconds,
        "interface": interface or "default",
        "packet_count": len(packets),
        "protocols": dict(protos),
        "top_flows": [{"flow": k, "count": v} for k, v in endpoints.most_common(10)],
        "suspicious": suspicious[:20],
    }
