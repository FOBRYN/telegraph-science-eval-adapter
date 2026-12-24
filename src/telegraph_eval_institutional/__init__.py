"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 03 (Institutional Markets).

Covers three institutional fixed-income, FX, and risk verification intents:
1. bond_pricing   — accrued interest (ACT/365), dirty price, current yield, modified duration & DV01.
2. fx_forward     — covered interest rate parity outright forward rate, forward points (pips), and annualized carry bps.
3. var_margin     — parametric 1-day 99% VaR, stressed VaR, and initial margin shortfall/excess call.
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


def verify_bond_pricing(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify bond accrued interest (ACT/365), dirty price, current yield %, modified duration, and DV01 per $1M face."""
    face = float(payload["face_value"])
    clean_pct = float(payload["clean_price_pct"])  # e.g. 98.50
    coupon_pct = float(payload["coupon_rate_pct"])  # e.g. 5.0
    ytm_pct = float(payload["ytm_pct"])
    freq = int(payload["payments_per_year"])
    days_accrued = int(payload["days_since_coupon"])
    macaulay_dur = float(payload["macaulay_duration"])

    accrued_pct = coupon_pct * (days_accrued / 365.0)
    dirty_pct = clean_pct + accrued_pct
    current_yield_pct = (coupon_pct / clean_pct) * 100.0
    mod_dur = macaulay_dur / (1.0 + (ytm_pct / 100.0) / freq)
    dv01_usd = (dirty_pct / 100.0) * face * mod_dur * 0.0001

    expected = {
        "accrued_pct": round(accrued_pct, 6),
        "dirty_price_pct": round(dirty_pct, 6),
        "current_yield_pct": round(current_yield_pct, 4),
        "modified_duration": round(mod_dur, 4),
        "dv01_usd": round(dv01_usd, 2),
    }

    errors: list[str] = []
    for k, tol in (("accrued_pct", 1e-4), ("dirty_price_pct", 1e-4), ("current_yield_pct", 0.01), ("modified_duration", 0.005), ("dv01_usd", 0.5)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch: got {candidate.get(k)}, expected {expected[k]}")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_fx_forward(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify CIP FX forward outright rate, forward points (pips), and annualized forward discount/premium bps."""
    spot = float(payload["spot_rate"])
    r_quote = float(payload["quote_rate_pct"]) / 100.0
    r_base = float(payload["base_rate_pct"]) / 100.0
    days = int(payload["tenor_days"])
    day_count = int(payload.get("day_count", 360))
    pip_scale = float(payload.get("pip_scale", 10_000.0))

    t = days / float(day_count)
    forward = spot * (1.0 + r_quote * t) / (1.0 + r_base * t)
    fwd_points = (forward - spot) * pip_scale
    ann_carry_bps = ((forward - spot) / spot) * (float(day_count) / days) * 10_000.0

    expected = {
        "forward_rate": round(forward, 6),
        "forward_points_pips": round(fwd_points, 2),
        "annualized_carry_bps": round(ann_carry_bps, 2),
    }

    errors: list[str] = []
    if not _close(candidate.get("forward_rate"), expected["forward_rate"], 1e-4):
        errors.append("forward_rate mismatch")
    if not _close(candidate.get("forward_points_pips"), expected["forward_points_pips"], 0.1):
        errors.append("forward_points_pips mismatch")
    if not _close(candidate.get("annualized_carry_bps"), expected["annualized_carry_bps"], 0.2):
        errors.append("annualized_carry_bps mismatch")

    score = max(0.0, 1.0 - len(errors) / 3.0)
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_var_margin(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify parametric 1-day VaR, stressed VaR, required initial margin, and margin call status."""
    notional_usd = float(payload["notional_usd"])
    daily_vol = float(payload["daily_vol"])
    z_score = float(payload["z_score"])  # e.g. 2.3263 for 99%
    stress_mult = float(payload["stress_multiplier"])
    posted_collateral_usd = float(payload["posted_collateral_usd"])

    var_1d = notional_usd * daily_vol * z_score
    stressed_var = var_1d * stress_mult
    req_margin = max(var_1d, stressed_var)
    margin_deficit = max(0.0, req_margin - posted_collateral_usd)
    margin_call = margin_deficit > 0.0

    expected = {
        "var_1d_usd": round(var_1d, 2),
        "stressed_var_usd": round(stressed_var, 2),
        "required_margin_usd": round(req_margin, 2),
        "margin_deficit_usd": round(margin_deficit, 2),
        "margin_call": margin_call,
    }

    errors: list[str] = []
    for k in ("var_1d_usd", "stressed_var_usd", "required_margin_usd", "margin_deficit_usd"):
        if not _close(candidate.get(k), expected[k], 0.5):
            errors.append(f"{k} mismatch")
    if candidate.get("margin_call") is not expected["margin_call"]:
        errors.append("margin_call mismatch")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "bond_pricing": verify_bond_pricing,
    "fx_forward": verify_fx_forward,
    "var_margin": verify_var_margin,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported institutional eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
