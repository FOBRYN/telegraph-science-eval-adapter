"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 04 (Legal).

Covers three legal computation & corporate finance verification intents:
1. deadline_computation  — FRCP Rule 6(a) style calendar/business deadline with weekend & court holiday roll-forward.
2. damages_interest      — breach principal minus mitigation offset + simple statutory prejudgment interest (ACT/365).
3. cap_table_waterfall   — 1x non-participating preferred vs pro-rata common conversion optimal exit waterfall.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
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


def verify_deadline_computation(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify statutory filing deadline rolling forward off weekends and court holidays."""
    trigger = date.fromisoformat(payload["trigger_date"])
    days = int(payload["period_days"])
    holidays = {date.fromisoformat(h) for h in payload.get("court_holidays", [])}
    filed = date.fromisoformat(payload["filed_date"])

    raw_due = trigger + timedelta(days=days)
    due = raw_due
    while due.weekday() >= 5 or due in holidays:
        due += timedelta(days=1)

    timely = filed <= due
    days_delta = (due - filed).days

    expected = {
        "effective_deadline": due.isoformat(),
        "timely": timely,
        "days_before_deadline": days_delta,
    }

    errors: list[str] = []
    if candidate.get("effective_deadline") != expected["effective_deadline"]:
        errors.append("effective_deadline mismatch")
    if candidate.get("timely") is not expected["timely"]:
        errors.append("timely mismatch")
    if candidate.get("days_before_deadline") != expected["days_before_deadline"]:
        errors.append("days_before_deadline mismatch")

    score = max(0.0, 1.0 - len(errors) / 3.0)
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_damages_interest(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify net contract damages after mitigation plus ACT/365 simple statutory prejudgment interest."""
    gross_damages = float(payload["gross_damages_usd"])
    mitigation = float(payload["mitigation_offset_usd"])
    rate_pct = float(payload["statutory_interest_pct"]) / 100.0
    breach_date = date.fromisoformat(payload["breach_date"])
    judgment_date = date.fromisoformat(payload["judgment_date"])

    net_principal = max(0.0, gross_damages - mitigation)
    elapsed_days = (judgment_date - breach_date).days
    prejudgment_interest = net_principal * rate_pct * (elapsed_days / 365.0)
    total_award = net_principal + prejudgment_interest

    expected = {
        "net_principal_usd": round(net_principal, 2),
        "elapsed_days": elapsed_days,
        "prejudgment_interest_usd": round(prejudgment_interest, 2),
        "total_award_usd": round(total_award, 2),
    }

    errors: list[str] = []
    if not _close(candidate.get("net_principal_usd"), expected["net_principal_usd"], 0.05):
        errors.append("net_principal_usd mismatch")
    if candidate.get("elapsed_days") != expected["elapsed_days"]:
        errors.append("elapsed_days mismatch")
    if not _close(candidate.get("prejudgment_interest_usd"), expected["prejudgment_interest_usd"], 0.5):
        errors.append("prejudgment_interest_usd mismatch")
    if not _close(candidate.get("total_award_usd"), expected["total_award_usd"], 0.5):
        errors.append("total_award_usd mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_cap_table_waterfall(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify 1x non-participating preferred vs pro-rata common conversion exit payout waterfall."""
    exit_proceeds = float(payload["exit_proceeds_usd"])
    pref_invested = float(payload["preferred_invested_usd"])
    pref_mult = float(payload.get("liq_pref_multiple", 1.0))
    pref_ownership = float(payload["preferred_ownership_ratio"])

    liq_pref_claim = min(exit_proceeds, pref_invested * pref_mult)
    as_converted_payout = exit_proceeds * pref_ownership
    if as_converted_payout > liq_pref_claim:
        election = "convert"
        pref_payout = as_converted_payout
    else:
        election = "preference"
        pref_payout = liq_pref_claim
    common_payout = exit_proceeds - pref_payout

    expected = {
        "preferred_election": election,
        "preferred_payout_usd": round(pref_payout, 2),
        "common_payout_usd": round(common_payout, 2),
    }

    errors: list[str] = []
    if candidate.get("preferred_election") != expected["preferred_election"]:
        errors.append("preferred_election mismatch")
    if not _close(candidate.get("preferred_payout_usd"), expected["preferred_payout_usd"], 1.0):
        errors.append("preferred_payout_usd mismatch")
    if not _close(candidate.get("common_payout_usd"), expected["common_payout_usd"], 1.0):
        errors.append("common_payout_usd mismatch")

    score = max(0.0, 1.0 - len(errors) / 3.0)
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "deadline_computation": verify_deadline_computation,
    "damages_interest": verify_damages_interest,
    "cap_table_waterfall": verify_cap_table_waterfall,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported legal eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
