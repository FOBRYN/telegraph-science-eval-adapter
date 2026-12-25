"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 07 (Consumer Platform).

Covers three consumer-platform trust & safety verification intents:
1. claim_consensus      — reliability-weighted tri-state fact-check verdict (SUPPORTED/REFUTED/UNKNOWN) preventing forced binary calls.
2. listing_authenticity — counterfeit & phishing risk scoring from MSRP discount, domain match, seller age, and perceptual hash distance.
3. bot_campaign         — coordinated social bot detection from burst velocity, duplicate ratio, and fresh-account network share.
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


def verify_claim_consensus(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify reliability-weighted tri-state claim consensus with explicit UNKNOWN on conflict or sparse evidence."""
    sources = payload["evidence_sources"]
    min_sources = int(payload["min_independent_sources"])
    support_threshold = float(payload["support_threshold"])
    conflict_margin = float(payload["conflict_margin"])

    support_w = 0.0
    refute_w = 0.0
    directional_count = 0

    for src in sources:
        stance = str(src["stance"]).upper()
        w = float(src["reliability_weight"])
        if w <= 0.0:
            continue
        if stance == "SUPPORT":
            support_w += w
            directional_count += 1
        elif stance == "REFUTE":
            refute_w += w
            directional_count += 1

    total_dir = support_w + refute_w
    support_ratio = round(support_w / total_dir, 4) if total_dir > 0.0 else 0.0

    if directional_count < min_sources or total_dir <= 0.0:
        verdict = "UNKNOWN"
    elif abs(support_ratio - 0.5) * 2.0 < conflict_margin:
        verdict = "UNKNOWN"
    elif support_ratio >= support_threshold:
        verdict = "SUPPORTED"
    elif (1.0 - support_ratio) >= support_threshold:
        verdict = "REFUTED"
    else:
        verdict = "UNKNOWN"

    expected = {
        "support_weight": round(support_w, 4),
        "refute_weight": round(refute_w, 4),
        "support_ratio": support_ratio,
        "verdict": verdict,
    }

    errors: list[str] = []
    for k, tol in (("support_weight", 1e-3), ("refute_weight", 1e-3), ("support_ratio", 1e-3)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("verdict") != expected["verdict"]:
        errors.append("verdict mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_listing_authenticity(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify counterfeit/phishing risk score, tier, and block decision for a consumer marketplace listing."""
    msrp = float(payload["msrp_usd"])
    listed = float(payload["listed_price_usd"])
    disc_thresh = float(payload["discount_anomaly_threshold_pct"])
    seller_age = int(payload["seller_age_days"])
    verified_brand = bool(payload["verified_brand_seller"])
    domain_match = bool(payload["domain_matches_brand"])
    hamming = int(payload["image_phash_hamming_dist"])
    max_hamming = int(payload["max_hamming_dist"])

    discount_pct = round(100.0 * (msrp - listed) / msrp, 2)
    points = 0
    if discount_pct > disc_thresh and not verified_brand:
        points += 35
    if not domain_match:
        points += 30
    if seller_age < 30 and not verified_brand:
        points += 20
    if hamming > max_hamming:
        points += 25

    risk_score = min(100, points)
    if risk_score >= 55:
        tier = "HIGH"
    elif risk_score >= 25:
        tier = "MEDIUM"
    else:
        tier = "LOW"
    block = risk_score >= 55

    expected = {
        "discount_pct": discount_pct,
        "risk_score": risk_score,
        "risk_tier": tier,
        "block_listing": block,
    }

    errors: list[str] = []
    if not _close(candidate.get("discount_pct"), expected["discount_pct"], 0.05):
        errors.append("discount_pct mismatch")
    if candidate.get("risk_score") != expected["risk_score"] or isinstance(candidate.get("risk_score"), bool):
        errors.append("risk_score mismatch")
    if candidate.get("risk_tier") != expected["risk_tier"]:
        errors.append("risk_tier mismatch")
    if candidate.get("block_listing") is not expected["block_listing"]:
        errors.append("block_listing mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_bot_campaign(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify coordinated social bot cluster share and campaign flag."""
    accounts = payload["accounts"]
    burst_thresh = float(payload["burst_post_threshold"])
    dup_thresh = float(payload["dup_threshold"])
    min_share = float(payload["min_coordinated_share"])

    suspicious = 0
    dup_sum = 0.0
    for acc in accounts:
        age = int(acc["account_age_days"])
        pph = float(acc["posts_per_hour"])
        dup = float(acc["duplicate_ratio"])
        ffr = float(acc["follower_following_ratio"])
        dup_sum += dup
        burst_bot = pph >= burst_thresh and dup >= dup_thresh
        fresh_bot = age <= 7 and dup >= dup_thresh and ffr < 0.10
        if burst_bot or fresh_bot:
            suspicious += 1

    total = len(accounts)
    susp_share = round(suspicious / total, 4) if total > 0 else 0.0
    mean_dup = round(dup_sum / total, 4) if total > 0 else 0.0
    coordinated = susp_share >= min_share

    expected = {
        "suspicious_count": suspicious,
        "suspicious_share": susp_share,
        "mean_duplicate_ratio": mean_dup,
        "coordinated_campaign": coordinated,
    }

    errors: list[str] = []
    if candidate.get("suspicious_count") != expected["suspicious_count"] or isinstance(candidate.get("suspicious_count"), bool):
        errors.append("suspicious_count mismatch")
    for k in ("suspicious_share", "mean_duplicate_ratio"):
        if not _close(candidate.get(k), expected[k], 1e-3):
            errors.append(f"{k} mismatch")
    if candidate.get("coordinated_campaign") is not expected["coordinated_campaign"]:
        errors.append("coordinated_campaign mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


INTENT_VERIFIERS = {
    "claim_consensus": verify_claim_consensus,
    "listing_authenticity": verify_listing_authenticity,
    "bot_campaign": verify_bot_campaign,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in INTENT_VERIFIERS:
        raise KeyError(f"Unsupported intent: {intent}")
    return INTENT_VERIFIERS[intent](payload, candidate)
