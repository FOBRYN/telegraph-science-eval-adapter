"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 13 (Asset Management).

Covers three portfolio & fund management verification intents:
1. nav_return       — fund gross/net return, management + high-water-mark performance fee, ending NAV per share.
2. risk_metrics     — annualized volatility, annualized Sharpe ratio, and maximum peak-to-trough drawdown.
3. rebalance_drift  — portfolio weight drift in bps, rebalance trigger boolean, and exact buy/sell trade notionals.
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


def verify_nav_return(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify fund NAV per share after management fee and high-water-mark performance fee."""
    start_nav = float(payload["start_nav"])
    gross_return_pct = float(payload["gross_return_pct"])
    mgmt_fee_bps = float(payload["mgmt_fee_bps"])
    perf_fee_pct = float(payload["perf_fee_pct"])
    high_water_mark = float(payload["high_water_mark"])

    gross_nav = start_nav * (1.0 + gross_return_pct / 100.0)
    mgmt_fee = gross_nav * (mgmt_fee_bps / 10_000.0)
    after_mgmt = gross_nav - mgmt_fee
    perf_fee = max(0.0, after_mgmt - high_water_mark) * (perf_fee_pct / 100.0)
    net_nav = after_mgmt - perf_fee
    net_return_pct = ((net_nav - start_nav) / start_nav) * 100.0

    expected = {
        "gross_nav": round(gross_nav, 6),
        "mgmt_fee": round(mgmt_fee, 6),
        "perf_fee": round(perf_fee, 6),
        "net_nav": round(net_nav, 6),
        "net_return_pct": round(net_return_pct, 4),
    }

    errors: list[str] = []
    for k, tol in (("gross_nav", 1e-4), ("mgmt_fee", 1e-4), ("perf_fee", 1e-4), ("net_nav", 1e-4), ("net_return_pct", 0.01)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch: got {candidate.get(k)}, expected {expected[k]}")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_risk_metrics(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify periodic equity curve cumulative return, annualized vol, Sharpe ratio, and max drawdown."""
    period_returns: list[float] = [float(r) for r in payload["period_returns"]]
    periods_per_year = int(payload["periods_per_year"])
    rf_annual = float(payload["rf_annual"])

    n = len(period_returns)
    mean_r = sum(period_returns) / n
    var = sum((r - mean_r) ** 2 for r in period_returns) / (n - 1)
    std_p = math.sqrt(var)
    ann_vol = std_p * math.sqrt(periods_per_year)
    rf_period = rf_annual / periods_per_year
    sharpe = ((mean_r - rf_period) / std_p) * math.sqrt(periods_per_year) if std_p > 0 else 0.0

    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    for r in period_returns:
        equity *= 1.0 + r
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak
        if dd > max_dd:
            max_dd = dd

    expected = {
        "cumulative_return_pct": round((equity - 1.0) * 100.0, 4),
        "annualized_vol_pct": round(ann_vol * 100.0, 4),
        "sharpe_ratio": round(sharpe, 4),
        "max_drawdown_pct": round(max_dd * 100.0, 4),
    }

    errors: list[str] = []
    for k, tol in (("cumulative_return_pct", 0.02), ("annualized_vol_pct", 0.02), ("sharpe_ratio", 0.02), ("max_drawdown_pct", 0.02)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch: got {candidate.get(k)}, expected {expected[k]}")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_rebalance_drift(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify multi-asset portfolio drift bps, rebalance trigger, and exact dollar trade deltas."""
    holdings: dict[str, float] = {k: float(v) for k, v in payload["holdings_usd"].items()}
    targets: dict[str, float] = {k: float(v) for k, v in payload["target_weights"].items()}
    threshold_bps = float(payload["drift_threshold_bps"])

    total_nav = sum(holdings.values())
    max_drift_bps = 0.0
    trades: dict[str, float] = {}
    for asset, target_w in sorted(targets.items()):
        cur_val = holdings.get(asset, 0.0)
        cur_w = cur_val / total_nav
        drift_bps = abs(cur_w - target_w) * 10_000.0
        if drift_bps > max_drift_bps:
            max_drift_bps = drift_bps
        trades[asset] = round(total_nav * target_w - cur_val, 2)

    needs_rebalance = max_drift_bps >= threshold_bps
    turnover_usd = round(sum(abs(v) for v in trades.values()) / 2.0, 2)

    expected = {
        "total_nav_usd": round(total_nav, 2),
        "max_drift_bps": round(max_drift_bps, 2),
        "needs_rebalance": needs_rebalance,
        "turnover_usd": turnover_usd,
        "trades_usd": trades,
    }

    errors: list[str] = []
    if not _close(candidate.get("total_nav_usd"), expected["total_nav_usd"], 0.05):
        errors.append("total_nav_usd mismatch")
    if not _close(candidate.get("max_drift_bps"), expected["max_drift_bps"], 0.1):
        errors.append("max_drift_bps mismatch")
    if candidate.get("needs_rebalance") is not expected["needs_rebalance"]:
        errors.append("needs_rebalance mismatch")
    if not _close(candidate.get("turnover_usd"), expected["turnover_usd"], 0.1):
        errors.append("turnover_usd mismatch")
    cand_trades = candidate.get("trades_usd")
    if not isinstance(cand_trades, dict) or set(cand_trades.keys()) != set(trades.keys()):
        errors.append("trades_usd keys mismatch")
    else:
        for asset, exp_trade in trades.items():
            if not _close(cand_trades.get(asset), exp_trade, 0.1):
                errors.append(f"trade mismatch for {asset}")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "nav_return": verify_nav_return,
    "risk_metrics": verify_risk_metrics,
    "rebalance_drift": verify_rebalance_drift,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported asset management eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
