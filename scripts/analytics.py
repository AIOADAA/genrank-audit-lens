"""Pure analytical metrics for GenRank AI Trust & Bias Lens (zero external deps)."""

from __future__ import annotations

import math


def compute_hhi(shares: list[float]) -> float:
    """Herfindahl-Hirschman Index on a 0..10,000 scale.

    Accepts either fractions (sum ~= 1.0) or percentages (sum ~= 100.0).
    """
    vals = [float(x) for x in shares if x is not None and float(x) > 0]
    if not vals:
        return 0.0
    total = sum(vals)
    norm_pct = [(v / total) * 100.0 for v in vals]
    return round(sum(p * p for p in norm_pct), 1)


def hhi_level(hhi: float) -> tuple[str, str]:
    if hhi >= 2500:
        return "high", "고집중 (소수 출처 의존)"
    if hhi >= 1500:
        return "moderate", "중간 집중"
    return "low", "분산 양호"


def compute_spread_stats(scores: list[float]) -> dict[str, float]:
    """Compute mean, range spread, and std deviation across AI model scores for a brand."""
    vals = [float(v) for v in scores if v is not None]
    if not vals:
        return {"mean": 0.0, "min": 0.0, "max": 0.0, "spread": 0.0, "std": 0.0}
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    return {
        "mean": round(mean, 2),
        "min": round(min(vals), 2),
        "max": round(max(vals), 2),
        "spread": round(max(vals) - min(vals), 2),
        "std": round(math.sqrt(var), 2),
    }


def compute_divergence_index(brand_score_rows: list[list[float]]) -> float:
    """Compute a 0..100 category Model Divergence Index.

    Scales average per-brand standard deviation (assuming 0..100 score scale,
    capped at 100) so higher values mean AI models disagree more sharply.
    """
    stds = []
    for row in brand_score_rows:
        vals = [float(v) for v in row if v is not None]
        if len(vals) >= 2:
            stds.append(compute_spread_stats(vals)["std"])
    if not stds:
        return 0.0
    avg_std = sum(stds) / len(stds)
    # Empirical scaling: avg std of 25 points corresponds to ~100 divergence index
    return round(min(100.0, avg_std * 4.0), 1)


def sanitize_no_key(obj: object) -> bool:
    """Return True if serialized payload contains zero GenRank key prefixes."""
    import json
    text = json.dumps(obj, ensure_ascii=False)
    return "grk_" not in text
