"""Weighted risk-scoring rubric (see docs/TOOL_SPEC.md)."""
from __future__ import annotations

from dataclasses import dataclass

# factor key -> (human label, weight)
FACTOR_WEIGHTS: dict[str, tuple[str, int]] = {
    "unsigned_binary": ("Unsigned / unknown-publisher binary", 25),
    "high_cpu": ("Sustained high CPU usage", 15),
    "unknown_process": ("Unknown / unrecognized process name", 20),
    "many_connections": ("Many outbound / unseen-IP connections", 20),
    "persistence": ("Persistence (autorun / scheduled task / startup)", 20),
}


@dataclass
class ScoreResult:
    score: int
    band: str
    factors: list[str]

    def as_dict(self) -> dict:
        return {"score": self.score, "band": self.band, "factors": self.factors}


def band_for(score: int) -> str:
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def score_factors(active_factors: list[str]) -> ScoreResult:
    """Sum weights for every active factor, clamp to 100, assign a band."""
    total = 0
    valid: list[str] = []
    for f in active_factors:
        if f in FACTOR_WEIGHTS:
            total += FACTOR_WEIGHTS[f][1]
            valid.append(f)
    total = min(total, 100)
    return ScoreResult(score=total, band=band_for(total), factors=valid)
