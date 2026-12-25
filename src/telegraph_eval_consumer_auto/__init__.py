"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 15 (Consumer Automation).

Covers three consumer automation verification intents:
1. travel_compensation — EU261 statutory compensation tiering (incl. Art. 7(2) 50% reduction), capped receipted expenses, and claim eligibility.
2. checkout_budget     — post-discount landed cost (subtotal + shipping threshold + tax) and consent/freshness/stock checkout gate.
3. sla_credit          — maintenance-adjusted SLA uptime percentage, tiered service credit percentage, credit USD, and breach boolean.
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


def verify_travel_compensation(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify EU261 flight disruption statutory payout, receipted expenses, and eligibility."""
    distance_km = float(payload["flight_distance_km"])
    delay_min = int(payload["arrival_delay_min"])
    extraordinary = bool(payload["extraordinary_circumstance"])
    claimed_exp = float(payload["claimed_expenses_eur"])
    expense_cap = float(payload["expense_cap_eur"])
    receipt_verified = bool(payload["receipt_verified"])

    if extraordinary or delay_min < 180:
        statutory = 0.0
    elif distance_km <= 1500.0:
        statutory = 250.0
    elif distance_km <= 3500.0:
        statutory = 400.0
    else:
        # EU261 Art. 7(2)(c): 50% reduction for >3500 km flights delayed 3h to <4h.
        statutory = 300.0 if delay_min < 240 else 600.0

    approved_exp = round(min(claimed_exp, expense_cap), 2) if (receipt_verified and delay_min >= 120) else 0.0
    total_payout = round(statutory + approved_exp, 2)
    claim_eligible = total_payout > 0.0

    expected = {
        "statutory_comp_eur": round(statutory, 2),
        "approved_expenses_eur": approved_exp,
        "total_payout_eur": total_payout,
        "claim_eligible": claim_eligible,
    }

    errors: list[str] = []
    for k in ("statutory_comp_eur", "approved_expenses_eur", "total_payout_eur"):
        if not _close(candidate.get(k), expected[k], 0.05):
            errors.append(f"{k} mismatch")
    if candidate.get("claim_eligible") is not expected["claim_eligible"]:
        errors.append("claim_eligible mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_checkout_budget(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify permissioned purchase total landed cost, stock, quote freshness, and consent gate."""
    unit_price = float(payload["unit_price_usd"])
    qty = int(payload["quantity"])
    stock = int(payload["available_stock"])
    discount_pct = float(payload["discount_pct"])
    shipping = float(payload["shipping_usd"])
    free_ship_threshold = float(payload["free_shipping_threshold_usd"])
    tax_rate = float(payload["tax_rate"])
    max_budget = float(payload["max_budget_usd"])
    quote_age = int(payload["quote_age_sec"])
    max_quote_age = int(payload["max_quote_age_sec"])
    user_consent = bool(payload["user_consent"])

    subtotal = round(unit_price * qty * (1.0 - discount_pct / 100.0), 2)
    eff_shipping = 0.0 if subtotal >= free_ship_threshold else round(shipping, 2)
    tax = round(subtotal * tax_rate, 2)
    total_landed = round(subtotal + eff_shipping + tax, 2)
    approved = bool(
        user_consent
        and stock >= qty
        and quote_age <= max_quote_age
        and total_landed <= max_budget
    )

    expected = {
        "discounted_subtotal_usd": subtotal,
        "effective_shipping_usd": eff_shipping,
        "tax_usd": tax,
        "total_landed_usd": total_landed,
        "checkout_approved": approved,
    }

    errors: list[str] = []
    for k in ("discounted_subtotal_usd", "effective_shipping_usd", "tax_usd", "total_landed_usd"):
        if not _close(candidate.get(k), expected[k], 0.05):
            errors.append(f"{k} mismatch")
    if candidate.get("checkout_approved") is not expected["checkout_approved"]:
        errors.append("checkout_approved mismatch")

    score = max(0.0, 1.0 - 0.20 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_sla_credit(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify SLA uptime percentage after excluded maintenance and tiered service credit claim."""
    period_min = float(payload["period_minutes"])
    downtime_min = float(payload["unplanned_downtime_min"])
    excluded_min = float(payload["excluded_maintenance_min"])
    monthly_fee = float(payload["monthly_fee_usd"])
    tiers = payload["tiers"]

    countable_down = max(0.0, downtime_min - excluded_min)
    uptime_pct = round(100.0 * (period_min - countable_down) / period_min, 4)
    credit_pct = max(
        (float(t["credit_pct"]) for t in tiers if uptime_pct < float(t["min_uptime_pct"])),
        default=0.0,
    )
    credit_usd = round(monthly_fee * (credit_pct / 100.0), 2)
    breached = credit_pct > 0.0

    expected = {
        "countable_downtime_min": round(countable_down, 2),
        "uptime_pct": uptime_pct,
        "credit_pct": round(credit_pct, 2),
        "credit_amount_usd": credit_usd,
        "sla_breached": breached,
    }

    errors: list[str] = []
    for k, tol in (
        ("countable_downtime_min", 0.1),
        ("uptime_pct", 1e-3),
        ("credit_pct", 0.05),
        ("credit_amount_usd", 0.05),
    ):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("sla_breached") is not expected["sla_breached"]:
        errors.append("sla_breached mismatch")

    score = max(0.0, 1.0 - 0.20 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


INTENT_VERIFIERS = {
    "travel_compensation": verify_travel_compensation,
    "checkout_budget": verify_checkout_budget,
    "sla_credit": verify_sla_credit,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in INTENT_VERIFIERS:
        raise KeyError(f"Unsupported intent: {intent}")
    return INTENT_VERIFIERS[intent](payload, candidate)
