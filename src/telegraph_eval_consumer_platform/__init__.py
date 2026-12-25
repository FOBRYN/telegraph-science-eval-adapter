"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 07 (Consumer Platform).

Covers three consumer marketplace & subscription platform verification intents:
1. cohort_ltv_cac   — gross-margin-adjusted LTV, LTV:CAC ratio, CAC payback months, and unit-economics health tier.
2. take_rate_econ   — marketplace GMV, platform take-rate revenue, payment processing fee, promo subsidy, and contribution margin.
3. ab_lift_test     — two-proportion conversion lift (relative %), pooled z-statistic, and significance verdict (|z| >= 1.96).
"""

from __future__ import annotations

import math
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


def verify_cohort_ltv_cac(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify gross-margin-adjusted subscription LTV, LTV:CAC ratio, and CAC payback months."""
    arpu_monthly = float(payload["arpu_monthly_usd"])
    gross_margin = float(payload["gross_margin_ratio"])
    monthly_churn = float(payload["monthly_churn_ratio"])
    cac_usd = float(payload["cac_usd"])

    gross_profit_per_month = arpu_monthly * gross_margin
    ltv_usd = gross_profit_per_month / monthly_churn
    ltv_cac_ratio = ltv_usd / cac_usd
    payback_months = cac_usd / gross_profit_per_month
    healthy = (ltv_cac_ratio >= 3.0) and (payback_months <= 12.0)

    expected = {
        "ltv_usd": round(ltv_usd, 2),
        "ltv_cac_ratio": round(ltv_cac_ratio, 4),
        "payback_months": round(payback_months, 2),
        "healthy": healthy,
    }

    errors: list[str] = []
    for k, tol in (("ltv_usd", 0.5), ("ltv_cac_ratio", 0.01), ("payback_months", 0.05)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("healthy") is not expected["healthy"]:
        errors.append("healthy mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_take_rate_econ(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify marketplace net take rate, payment processing deduction, promo subsidy, and contribution margin."""
    gmv_usd = float(payload["gmv_usd"])
    gross_take_rate = float(payload["gross_take_rate_ratio"])
    payment_fee_ratio = float(payload["payment_fee_ratio"])
    promo_subsidy_usd = float(payload["promo_subsidy_usd"])
    support_cost_usd = float(payload["support_cost_usd"])

    gross_rev = gmv_usd * gross_take_rate
    net_rev = gross_rev - promo_subsidy_usd
    payment_cost = gmv_usd * payment_fee_ratio
    contribution_usd = net_rev - payment_cost - support_cost_usd
    net_take_rate_pct = (net_rev / gmv_usd) * 100.0

    expected = {
        "gross_revenue_usd": round(gross_rev, 2),
        "net_revenue_usd": round(net_rev, 2),
        "contribution_usd": round(contribution_usd, 2),
        "net_take_rate_pct": round(net_take_rate_pct, 4),
    }

    errors: list[str] = []
    for k, tol in (("gross_revenue_usd", 0.5), ("net_revenue_usd", 0.5), ("contribution_usd", 0.5), ("net_take_rate_pct", 0.01)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_ab_lift_test(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify two-proportion conversion A/B test relative lift %, pooled z-score, and 95% significance."""
    n_ctrl = int(payload["control_users"])
    c_ctrl = int(payload["control_conversions"])
    n_trt = int(payload["treatment_users"])
    c_trt = int(payload["treatment_conversions"])

    p_ctrl = c_ctrl / n_ctrl
    p_trt = c_trt / n_trt
    rel_lift_pct = ((p_trt - p_ctrl) / p_ctrl) * 100.0
    p_pool = (c_ctrl + c_trt) / (n_ctrl + n_trt)
    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_ctrl + 1.0 / n_trt))
    z_stat = (p_trt - p_ctrl) / se if se > 0 else 0.0
    significant = abs(z_stat) >= 1.96

    expected = {
        "control_rate": round(p_ctrl, 6),
        "treatment_rate": round(p_trt, 6),
        "relative_lift_pct": round(rel_lift_pct, 4),
        "z_stat": round(z_stat, 4),
        "significant_95": significant,
    }

    errors: list[str] = []
    for k, tol in (("control_rate", 1e-4), ("treatment_rate", 1e-4), ("relative_lift_pct", 0.05), ("z_stat", 0.02)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("significant_95") is not expected["significant_95"]:
        errors.append("significant_95 mismatch")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "cohort_ltv_cac": verify_cohort_ltv_cac,
    "take_rate_econ": verify_take_rate_econ,
    "ab_lift_test": verify_ab_lift_test,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported consumer platform eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
