"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 09 (Personal Agent).

Covers three personal agent verification intents:
1. agent_wallet_budget — sequential spend-limit and explicit-confirmation enforcement for tool calls.
2. fx_remittance_quote — fixed-fee + spread-bps FX remittance calculation, all-in cost, and target check.
3. freshness_routing   — stale-context TTL/confidence check and budget/latency-constrained live provider routing.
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


def verify_agent_wallet_budget(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify sequential personal-agent spend limits and confirmation gates across queued tool calls."""
    daily_cap = float(payload["daily_cap_usd"])
    spent_today = float(payload["spent_today_usd"])
    per_call_cap = float(payload["per_call_cap_usd"])
    calls = payload["tool_calls"]

    running = spent_today
    approved_count = 0
    rejected_count = 0
    approved_spend = 0.0

    for call in calls:
        cost = float(call["cost_usd"])
        needs_confirm = bool(call["requires_confirmation"])
        confirmed = bool(call["user_confirmed"])
        ok = (
            cost <= per_call_cap + 1e-9
            and (not needs_confirm or confirmed)
            and (running + cost <= daily_cap + 1e-9)
        )
        if ok:
            approved_count += 1
            approved_spend += cost
            running += cost
        else:
            rejected_count += 1

    expected = {
        "approved_count": approved_count,
        "rejected_count": rejected_count,
        "approved_spend_usd": round(approved_spend, 4),
        "remaining_daily_budget_usd": round(max(0.0, daily_cap - running), 4),
        "all_approved": rejected_count == 0,
    }

    errors: list[str] = []
    if candidate.get("approved_count") != expected["approved_count"] or isinstance(candidate.get("approved_count"), bool):
        errors.append("approved_count mismatch")
    if candidate.get("rejected_count") != expected["rejected_count"] or isinstance(candidate.get("rejected_count"), bool):
        errors.append("rejected_count mismatch")
    for k in ("approved_spend_usd", "remaining_daily_budget_usd"):
        if not _close(candidate.get(k), expected[k], 1e-3):
            errors.append(f"{k} mismatch")
    if candidate.get("all_approved") is not expected["all_approved"]:
        errors.append("all_approved mismatch")

    score = max(0.0, 1.0 - 0.20 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_fx_remittance_quote(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify cross-border FX quote with fixed source fee, spread bps, recipient payout, and target check."""
    source_amt = float(payload["source_amount"])
    mid_rate = float(payload["mid_market_rate"])
    spread_bps = float(payload["provider_spread_bps"])
    fixed_fee = float(payload["fixed_fee_source"])
    target_min = float(payload["recipient_target_min"])

    net_source = max(0.0, source_amt - fixed_fee)
    spread_frac = spread_bps / 10_000.0
    effective_rate = mid_rate * (1.0 - spread_frac)
    recipient_amt = round(net_source * effective_rate, 2)
    total_cost_source = round(fixed_fee + net_source * spread_frac, 2)
    meets_target = recipient_amt >= target_min

    expected = {
        "effective_rate": round(effective_rate, 6),
        "recipient_amount": recipient_amt,
        "total_cost_source": total_cost_source,
        "meets_target": meets_target,
    }

    errors: list[str] = []
    for k, tol in (("effective_rate", 1e-4), ("recipient_amount", 0.05), ("total_cost_source", 0.05)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("meets_target") is not expected["meets_target"]:
        errors.append("meets_target mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_freshness_routing(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify cache freshness gate and highest-quality eligible live provider selection."""
    query_ts = int(payload["query_timestamp_unix"])
    cache_ts = int(payload["cache_timestamp_unix"])
    ttl_sec = int(payload["ttl_seconds"])
    cache_conf = float(payload["cache_confidence"])
    min_conf = float(payload["min_confidence"])
    quotes = payload["provider_quotes"]
    max_price = float(payload["max_price_usd"])
    max_latency = int(payload["max_latency_ms"])

    cache_age = max(0, query_ts - cache_ts)
    cache_valid = (cache_age <= ttl_sec) and (cache_conf >= min_conf)

    if cache_valid:
        action = "USE_CACHE"
        selected_provider = "CACHE"
        expected_cost = 0.0
    else:
        eligible = [
            q for q in quotes
            if float(q["price_usd"]) <= max_price + 1e-9 and int(q["latency_ms"]) <= max_latency
        ]
        if eligible:
            best = min(
                eligible,
                key=lambda q: (
                    -float(q["quality_score"]),
                    float(q["price_usd"]),
                    int(q["latency_ms"]),
                    str(q["provider_id"]),
                ),
            )
            action = "BUY_LIVE"
            selected_provider = str(best["provider_id"])
            expected_cost = round(float(best["price_usd"]), 4)
        else:
            action = "REJECT_NO_ELIGIBLE"
            selected_provider = "NONE"
            expected_cost = 0.0

    expected = {
        "cache_age_sec": cache_age,
        "action": action,
        "selected_provider": selected_provider,
        "expected_cost_usd": expected_cost,
    }

    errors: list[str] = []
    if candidate.get("cache_age_sec") != expected["cache_age_sec"] or isinstance(candidate.get("cache_age_sec"), bool):
        errors.append("cache_age_sec mismatch")
    if candidate.get("action") != expected["action"]:
        errors.append("action mismatch")
    if candidate.get("selected_provider") != expected["selected_provider"]:
        errors.append("selected_provider mismatch")
    if not _close(candidate.get("expected_cost_usd"), expected["expected_cost_usd"], 1e-4):
        errors.append("expected_cost_usd mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


INTENT_VERIFIERS = {
    "agent_wallet_budget": verify_agent_wallet_budget,
    "fx_remittance_quote": verify_fx_remittance_quote,
    "freshness_routing": verify_freshness_routing,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in INTENT_VERIFIERS:
        raise KeyError(f"Unsupported intent: {intent}")
    return INTENT_VERIFIERS[intent](payload, candidate)
