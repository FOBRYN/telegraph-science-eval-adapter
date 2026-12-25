"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 06 (Resources & Agriculture).

Covers three natural resources & agronomy verification intents:
1. crop_margin       — moisture-adjusted marketable grain tonnage, gross revenue/ha, and net operating margin/ha.
2. ore_recovery      — ore tonnage × head grade (g/t) × metallurgical recovery -> troy oz recovered & net profit USD.
3. water_allocation  — reservoir inflow/evaporation/ecological floor balance and deliverable irrigation allocation (m3).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

GRAMS_PER_TROY_OZ = 31.1034768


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


def verify_crop_margin(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify moisture-adjusted marketable crop yield, drying fee, and net margin per hectare."""
    wet_yield_t_ha = float(payload["wet_yield_t_per_ha"])
    harvest_moisture = float(payload["harvest_moisture_pct"]) / 100.0
    std_moisture = float(payload["standard_moisture_pct"]) / 100.0
    price_usd_t = float(payload["price_usd_per_t"])
    input_cost_ha = float(payload["input_cost_usd_per_ha"])
    drying_usd_per_pt_t = float(payload["drying_cost_usd_per_pt_t"])

    marketable_t_ha = wet_yield_t_ha * (1.0 - harvest_moisture) / (1.0 - std_moisture)
    excess_pts = max(0.0, (harvest_moisture - std_moisture) * 100.0)
    drying_cost_ha = wet_yield_t_ha * excess_pts * drying_usd_per_pt_t
    gross_rev_ha = marketable_t_ha * price_usd_t
    net_margin_ha = gross_rev_ha - input_cost_ha - drying_cost_ha

    expected = {
        "marketable_t_per_ha": round(marketable_t_ha, 4),
        "drying_cost_usd_per_ha": round(drying_cost_ha, 2),
        "gross_revenue_usd_per_ha": round(gross_rev_ha, 2),
        "net_margin_usd_per_ha": round(net_margin_ha, 2),
    }

    errors: list[str] = []
    for k, tol in (("marketable_t_per_ha", 1e-3), ("drying_cost_usd_per_ha", 0.5), ("gross_revenue_usd_per_ha", 0.5), ("net_margin_usd_per_ha", 0.5)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_ore_recovery(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify precious-metal ore processing: recovered troy oz, gross revenue, and AISC net margin."""
    ore_tonnes = float(payload["ore_tonnes"])
    grade_gpt = float(payload["head_grade_g_per_t"])
    recovery = float(payload["recovery_ratio"])
    spot_usd_oz = float(payload["metal_price_usd_per_oz"])
    aisc_usd_oz = float(payload["aisc_usd_per_oz"])

    recovered_grams = ore_tonnes * grade_gpt * recovery
    recovered_oz = recovered_grams / GRAMS_PER_TROY_OZ
    gross_rev = recovered_oz * spot_usd_oz
    net_profit = recovered_oz * (spot_usd_oz - aisc_usd_oz)

    expected = {
        "recovered_troy_oz": round(recovered_oz, 3),
        "gross_revenue_usd": round(gross_rev, 2),
        "net_profit_usd": round(net_profit, 2),
    }

    errors: list[str] = []
    if not _close(candidate.get("recovered_troy_oz"), expected["recovered_troy_oz"], 0.05):
        errors.append("recovered_troy_oz mismatch")
    if not _close(candidate.get("gross_revenue_usd"), expected["gross_revenue_usd"], 5.0):
        errors.append("gross_revenue_usd mismatch")
    if not _close(candidate.get("net_profit_usd"), expected["net_profit_usd"], 5.0):
        errors.append("net_profit_usd mismatch")

    score = max(0.0, 1.0 - len(errors) / 3.0)
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_water_allocation(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify irrigation reservoir mass balance, available deliverable volume, and fulfillment ratio."""
    start_m3 = float(payload["start_storage_m3"])
    inflow_m3 = float(payload["inflow_m3"])
    evap_ratio = float(payload["evaporation_loss_ratio"])
    eco_floor_m3 = float(payload["ecological_reserve_m3"])
    demand_m3 = float(payload["irrigation_demand_m3"])

    gross_avail = (start_m3 + inflow_m3) * (1.0 - evap_ratio)
    deliverable = max(0.0, gross_avail - eco_floor_m3)
    allocated = min(deliverable, demand_m3)
    fulfillment = allocated / demand_m3 if demand_m3 > 0 else 1.0
    drought_rationing = allocated < demand_m3

    expected = {
        "net_available_m3": round(gross_avail, 2),
        "allocated_m3": round(allocated, 2),
        "fulfillment_ratio": round(fulfillment, 4),
        "drought_rationing": drought_rationing,
    }

    errors: list[str] = []
    for k, tol in (("net_available_m3", 1.0), ("allocated_m3", 1.0), ("fulfillment_ratio", 1e-3)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("drought_rationing") is not expected["drought_rationing"]:
        errors.append("drought_rationing mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "crop_margin": verify_crop_margin,
    "ore_recovery": verify_ore_recovery,
    "water_allocation": verify_water_allocation,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported resources & agriculture eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
