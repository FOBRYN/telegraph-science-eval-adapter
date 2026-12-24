"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 08 (Commodities).

Covers three physical & futures commodities verification intents:
1. futures_curve      — contango/backwardation structure, calendar spread, and annualized roll yield %.
2. crack_spread       — 3-2-1 refinery crack spread ($/bbl), net margin after operating cost, and daily profit USD.
3. storage_arbitrage  — cash-and-carry futures vs spot + storage + financing cost net arbitrage and trade signal.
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


def verify_futures_curve(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify futures term structure, front-vs-deferred spread, and annualized roll yield for a long roller."""
    front = float(payload["front_price"])
    deferred = float(payload["deferred_price"])
    days_between = int(payload["days_between_expiries"])

    spread = deferred - front
    if spread > 0:
        structure = "contango"
    elif spread < 0:
        structure = "backwardation"
    else:
        structure = "flat"
    # Long futures roll yield: positive in backwardation (rolling into cheaper deferred), negative in contango.
    roll_yield_ann_pct = ((front - deferred) / deferred) * (365.0 / days_between) * 100.0

    expected = {
        "spread": round(spread, 4),
        "structure": structure,
        "annualized_roll_yield_pct": round(roll_yield_ann_pct, 4),
    }

    errors: list[str] = []
    if not _close(candidate.get("spread"), expected["spread"], 1e-3):
        errors.append("spread mismatch")
    if candidate.get("structure") != expected["structure"]:
        errors.append("structure mismatch")
    if not _close(candidate.get("annualized_roll_yield_pct"), expected["annualized_roll_yield_pct"], 0.02):
        errors.append("annualized_roll_yield_pct mismatch")

    score = max(0.0, 1.0 - len(errors) / 3.0)
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_crack_spread(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify 3-2-1 refinery crack spread ($/bbl), net margin, and daily refinery profit USD."""
    crude_bbl = float(payload["crude_usd_per_bbl"])
    gasoline_gal = float(payload["rbob_usd_per_gal"])
    diesel_gal = float(payload["ulsd_usd_per_gal"])
    opex_bbl = float(payload["refining_cost_per_bbl"])
    throughput_bpd = float(payload["throughput_bpd"])

    # 1 barrel = 42 US gallons; 3-2-1 crack = (2 * RBOB_bbl + 1 * ULSD_bbl - 3 * Crude_bbl) / 3
    gasoline_bbl = gasoline_gal * 42.0
    diesel_bbl = diesel_gal * 42.0
    crack_321 = (2.0 * gasoline_bbl + diesel_bbl - 3.0 * crude_bbl) / 3.0
    net_margin_bbl = crack_321 - opex_bbl
    daily_profit_usd = net_margin_bbl * throughput_bpd

    expected = {
        "crack_321_usd_per_bbl": round(crack_321, 4),
        "net_margin_usd_per_bbl": round(net_margin_bbl, 4),
        "daily_profit_usd": round(daily_profit_usd, 2),
    }

    errors: list[str] = []
    if not _close(candidate.get("crack_321_usd_per_bbl"), expected["crack_321_usd_per_bbl"], 0.01):
        errors.append("crack_321_usd_per_bbl mismatch")
    if not _close(candidate.get("net_margin_usd_per_bbl"), expected["net_margin_usd_per_bbl"], 0.01):
        errors.append("net_margin_usd_per_bbl mismatch")
    if not _close(candidate.get("daily_profit_usd"), expected["daily_profit_usd"], 5.0):
        errors.append("daily_profit_usd mismatch")

    score = max(0.0, 1.0 - len(errors) / 3.0)
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_storage_arbitrage(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify cash-and-carry commodity storage arbitrage fair futures price, net profit/unit, and execution verdict."""
    spot = float(payload["spot_price"])
    futures = float(payload["futures_price"])
    rate_pct = float(payload["financing_rate_pct"]) / 100.0
    storage_per_month = float(payload["storage_cost_per_month"])
    months = float(payload["tenor_months"])
    qty = float(payload["quantity"])

    t = months / 12.0
    financing_cost = spot * rate_pct * t
    storage_cost = storage_per_month * months
    fair_futures = spot + financing_cost + storage_cost
    arb_per_unit = futures - fair_futures
    total_arb_usd = arb_per_unit * qty
    executable = arb_per_unit > 0.0

    expected = {
        "fair_futures_price": round(fair_futures, 4),
        "arb_per_unit": round(arb_per_unit, 4),
        "total_arb_usd": round(total_arb_usd, 2),
        "executable": executable,
    }

    errors: list[str] = []
    if not _close(candidate.get("fair_futures_price"), expected["fair_futures_price"], 0.01):
        errors.append("fair_futures_price mismatch")
    if not _close(candidate.get("arb_per_unit"), expected["arb_per_unit"], 0.01):
        errors.append("arb_per_unit mismatch")
    if not _close(candidate.get("total_arb_usd"), expected["total_arb_usd"], 1.0):
        errors.append("total_arb_usd mismatch")
    if candidate.get("executable") is not expected["executable"]:
        errors.append("executable mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "futures_curve": verify_futures_curve,
    "crack_spread": verify_crack_spread,
    "storage_arbitrage": verify_storage_arbitrage,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported commodities eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
