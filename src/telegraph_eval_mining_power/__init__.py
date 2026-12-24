"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 12 (Mining & Power).

Covers three Bitcoin mining & grid power economics verification intents:
1. hashprice_margin  — daily mining revenue, electricity cost, gross margin %, and breakeven power price ($/kWh).
2. grid_curtailment  — demand-response curtailment payout vs foregone mining profit and optimal dispatch decision.
3. fleet_efficiency  — multi-model ASIC fleet total hashrate (PH/s), weighted J/TH, IT load MW, and PUE-adjusted MW.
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


def verify_hashprice_margin(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify miner daily revenue, power cost, gross profit, margin %, and breakeven power cost ($/kWh)."""
    hashrate_th = float(payload["hashrate_th"])
    hashprice_usd_per_th_day = float(payload["hashprice_usd_per_th_day"])
    efficiency_j_per_th = float(payload["efficiency_j_per_th"])
    power_usd_per_kwh = float(payload["power_usd_per_kwh"])
    pue = float(payload.get("pue", 1.0))

    daily_rev = hashrate_th * hashprice_usd_per_th_day
    # Watts = TH * J/TH * PUE; kWh/day = (Watts / 1000) * 24
    daily_kwh = (hashrate_th * efficiency_j_per_th * pue / 1000.0) * 24.0
    daily_power_cost = daily_kwh * power_usd_per_kwh
    gross_profit = daily_rev - daily_power_cost
    gross_margin_pct = (gross_profit / daily_rev) * 100.0
    breakeven_kwh = daily_rev / daily_kwh

    expected = {
        "daily_revenue_usd": round(daily_rev, 2),
        "daily_power_cost_usd": round(daily_power_cost, 2),
        "gross_profit_usd": round(gross_profit, 2),
        "gross_margin_pct": round(gross_margin_pct, 4),
        "breakeven_usd_per_kwh": round(breakeven_kwh, 5),
    }

    errors: list[str] = []
    for k, tol in (
        ("daily_revenue_usd", 0.5),
        ("daily_power_cost_usd", 0.5),
        ("gross_profit_usd", 0.5),
        ("gross_margin_pct", 0.05),
        ("breakeven_usd_per_kwh", 1e-4),
    ):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_grid_curtailment(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify mining vs grid curtailment dispatch economics over a peak-price window."""
    load_mw = float(payload["load_mw"])
    hours = float(payload["window_hours"])
    mining_rev_per_mwh = float(payload["mining_revenue_usd_per_mwh"])
    ppa_cost_per_mwh = float(payload["ppa_cost_usd_per_mwh"])
    spot_resale_per_mwh = float(payload["grid_spot_usd_per_mwh"])
    dr_credit_per_mwh = float(payload.get("dr_credit_usd_per_mwh", 0.0))

    mwh = load_mw * hours
    mine_net_usd = (mining_rev_per_mwh - ppa_cost_per_mwh) * mwh
    curtail_net_usd = (spot_resale_per_mwh - ppa_cost_per_mwh + dr_credit_per_mwh) * mwh
    curtail_advantage_usd = curtail_net_usd - mine_net_usd
    should_curtail = curtail_advantage_usd > 0.0

    expected = {
        "mine_net_usd": round(mine_net_usd, 2),
        "curtail_net_usd": round(curtail_net_usd, 2),
        "curtail_advantage_usd": round(curtail_advantage_usd, 2),
        "should_curtail": should_curtail,
    }

    errors: list[str] = []
    for k in ("mine_net_usd", "curtail_net_usd", "curtail_advantage_usd"):
        if not _close(candidate.get(k), expected[k], 1.0):
            errors.append(f"{k} mismatch")
    if candidate.get("should_curtail") is not expected["should_curtail"]:
        errors.append("should_curtail mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_fleet_efficiency(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify multi-model ASIC fleet total PH/s, weighted J/TH, IT load MW, and PUE-adjusted facility MW."""
    units: list[dict[str, float]] = payload["units"]  # [{"count": ..., "th_per_unit": ..., "watts_per_unit": ...}]
    pue = float(payload["pue"])

    total_th = sum(float(u["count"]) * float(u["th_per_unit"]) for u in units)
    total_watts = sum(float(u["count"]) * float(u["watts_per_unit"]) for u in units)
    weighted_j_per_th = total_watts / total_th
    it_mw = total_watts / 1_000_000.0
    facility_mw = it_mw * pue

    expected = {
        "total_ph_s": round(total_th / 1000.0, 4),
        "weighted_j_per_th": round(weighted_j_per_th, 4),
        "it_load_mw": round(it_mw, 4),
        "facility_load_mw": round(facility_mw, 4),
    }

    errors: list[str] = []
    for k, tol in (("total_ph_s", 0.01), ("weighted_j_per_th", 0.02), ("it_load_mw", 0.01), ("facility_load_mw", 0.01)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "hashprice_margin": verify_hashprice_margin,
    "grid_curtailment": verify_grid_curtailment,
    "fleet_efficiency": verify_fleet_efficiency,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported mining & power eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
