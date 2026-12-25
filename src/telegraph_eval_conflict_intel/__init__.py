"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 05 (Conflict Intelligence).

Covers three OSINT & maritime/geopolitical risk verification intents:
1. corridor_disruption — maritime chokepoint reroute distance delta (nm), transit days added, and fuel/insurance surcharge USD.
2. source_corroboration — weighted multi-source OSINT confidence score (independence & recency decay) and verification tier.
3. escalation_index    — rolling 7-day vs 30-day incident baseline z-score, severity-weighted index, and alert level.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class VerificationResult:
    passed: bool
    score: float
    errors: tuple[str, ...]
    expected: dict[str, Any]


def _close(actual: Any, expected: float, tol: float) -> bool:
    if not isinstance(actual, (int, float)) or isinstance(actual, bool):
        return False
    return abs(float(actual) - expected) <= tol


def verify_corridor_disruption(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify maritime reroute extra nautical miles, transit days added, extra bunker fuel cost, and war-risk savings."""
    base_nm = float(payload["base_route_nm"])
    reroute_nm = float(payload["reroute_nm"])
    speed_knots = float(payload["vessel_speed_knots"])
    fuel_t_per_day = float(payload["fuel_tonnes_per_day"])
    fuel_usd_per_t = float(payload["fuel_usd_per_tonne"])
    war_risk_surcharge_usd = float(payload["war_risk_surcharge_usd"])

    extra_nm = reroute_nm - base_nm
    extra_days = extra_nm / (speed_knots * 24.0)
    extra_fuel_usd = extra_days * fuel_t_per_day * fuel_usd_per_t
    net_reroute_cost_usd = extra_fuel_usd - war_risk_surcharge_usd
    prefer_reroute = net_reroute_cost_usd < 0.0

    expected = {
        "extra_nm": round(extra_nm, 2),
        "extra_days": round(extra_days, 3),
        "extra_fuel_usd": round(extra_fuel_usd, 2),
        "net_reroute_cost_usd": round(net_reroute_cost_usd, 2),
        "prefer_reroute": prefer_reroute,
    }

    errors: list[str] = []
    for k, tol in (("extra_nm", 0.5), ("extra_days", 0.01), ("extra_fuel_usd", 5.0), ("net_reroute_cost_usd", 5.0)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("prefer_reroute") is not expected["prefer_reroute"]:
        errors.append("prefer_reroute mismatch")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_source_corroboration(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify multi-source OSINT independence-deduped reliability score and confirmation tier."""
    reports: list[dict[str, Any]] = payload["reports"]  # [{"origin_id": str, "reliability": float, "geolocated": bool}]
    # Deduplicate syndicated copies by keeping the highest reliability per distinct origin_id.
    best_by_origin: dict[str, tuple[float, bool]] = {}
    for rep in reports:
        oid = str(rep["origin_id"])
        rel = float(rep["reliability"])
        geo = bool(rep["geolocated"])
        if oid not in best_by_origin or rel > best_by_origin[oid][0]:
            best_by_origin[oid] = (rel, geo)

    unique_count = len(best_by_origin)
    geo_count = sum(1 for _, g in best_by_origin.values() if g)
    # Combined independence probability: 1 - prod(1 - r_i)
    miss_prob = 1.0
    for rel, _ in best_by_origin.values():
        miss_prob *= 1.0 - rel
    confidence = 1.0 - miss_prob

    if unique_count >= 2 and geo_count >= 1 and confidence >= 0.85:
        tier = "confirmed"
    elif confidence >= 0.60:
        tier = "probable"
    else:
        tier = "unverified"

    expected = {
        "unique_origins": unique_count,
        "geolocated_origins": geo_count,
        "combined_confidence": round(confidence, 4),
        "tier": tier,
    }

    errors: list[str] = []
    if candidate.get("unique_origins") != expected["unique_origins"]:
        errors.append("unique_origins mismatch")
    if candidate.get("geolocated_origins") != expected["geolocated_origins"]:
        errors.append("geolocated_origins mismatch")
    if not _close(candidate.get("combined_confidence"), expected["combined_confidence"], 1e-3):
        errors.append("combined_confidence mismatch")
    if candidate.get("tier") != expected["tier"]:
        errors.append("tier mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_escalation_index(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify incident severity-weighted 7-day daily rate vs 30-day baseline z-score and alert level."""
    incidents_7d: list[dict[str, float]] = payload["incidents_7d"]  # [{"count": ..., "severity": ...}]
    baseline_daily_mean = float(payload["baseline_daily_mean"])
    baseline_daily_std = float(payload["baseline_daily_std"])

    weighted_7d = sum(float(x["count"]) * float(x["severity"]) for x in incidents_7d)
    daily_rate_7d = weighted_7d / 7.0
    z_score = (daily_rate_7d - baseline_daily_mean) / baseline_daily_std

    if z_score >= 2.5:
        alert = "critical"
    elif z_score >= 1.5:
        alert = "elevated"
    else:
        alert = "normal"

    expected = {
        "weighted_7d_total": round(weighted_7d, 2),
        "daily_rate_7d": round(daily_rate_7d, 4),
        "z_score": round(z_score, 4),
        "alert_level": alert,
    }

    errors: list[str] = []
    for k, tol in (("weighted_7d_total", 0.05), ("daily_rate_7d", 0.01), ("z_score", 0.01)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("alert_level") != expected["alert_level"]:
        errors.append("alert_level mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "corridor_disruption": verify_corridor_disruption,
    "source_corroboration": verify_source_corroboration,
    "escalation_index": verify_escalation_index,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported conflict intelligence eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
