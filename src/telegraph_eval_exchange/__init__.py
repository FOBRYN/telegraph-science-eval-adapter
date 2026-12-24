"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 01 (Exchange).

Covers three exchange intelligence verification intents:
1. execution_cost   — order book VWAP fill, slippage in bps, taker fee, and all-in cost.
2. listing_risk     — token venue listing risk scoring (liquidity depth, holder concentration, wash ratio).
3. solvency_proof   — exchange proof-of-reserves coverage ratio, excess/deficit USD, and solvency verdict.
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


def verify_execution_cost(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify multi-level order book VWAP execution price, slippage bps, fee USD, and total cost."""
    levels: list[dict[str, float]] = payload["levels"]  # [{"price": ..., "qty": ...}] sorted best->worst
    order_qty = float(payload["order_qty"])
    mid_price = float(payload["mid_price"])
    fee_bps = float(payload["fee_bps"])
    side = str(payload["side"]).lower()

    remaining = order_qty
    notional = 0.0
    for lvl in levels:
        if remaining <= 0:
            break
        take = min(remaining, float(lvl["qty"]))
        notional += take * float(lvl["price"])
        remaining -= take

    if remaining > 1e-9:
        raise ValueError("Insufficient orderbook depth for order_qty")

    vwap = notional / order_qty
    if side == "buy":
        slippage_bps = ((vwap - mid_price) / mid_price) * 10_000.0
    else:
        slippage_bps = ((mid_price - vwap) / mid_price) * 10_000.0
    fee_usd = notional * (fee_bps / 10_000.0)
    all_in_bps = slippage_bps + fee_bps

    expected = {
        "vwap": round(vwap, 6),
        "slippage_bps": round(slippage_bps, 4),
        "fee_usd": round(fee_usd, 4),
        "all_in_bps": round(all_in_bps, 4),
    }

    errors: list[str] = []
    if not _close(candidate.get("vwap"), expected["vwap"], 1e-4):
        errors.append(f"vwap mismatch: got {candidate.get('vwap')}, expected {expected['vwap']}")
    if not _close(candidate.get("slippage_bps"), expected["slippage_bps"], 0.05):
        errors.append(f"slippage_bps mismatch: got {candidate.get('slippage_bps')}, expected {expected['slippage_bps']}")
    if not _close(candidate.get("fee_usd"), expected["fee_usd"], 0.05):
        errors.append(f"fee_usd mismatch: got {candidate.get('fee_usd')}, expected {expected['fee_usd']}")
    if not _close(candidate.get("all_in_bps"), expected["all_in_bps"], 0.05):
        errors.append(f"all_in_bps mismatch: got {candidate.get('all_in_bps')}, expected {expected['all_in_bps']}")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=score, errors=tuple(errors), expected=expected)


def verify_listing_risk(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify deterministic token listing risk flags, composite risk score (0-100), and tier."""
    depth_2pct_usd = float(payload["depth_2pct_usd"])
    top10_holder_pct = float(payload["top10_holder_pct"])
    wash_volume_ratio = float(payload["wash_volume_ratio"])
    contract_verified = bool(payload["contract_verified"])
    has_mint_authority = bool(payload["has_mint_authority"])

    risk_points = 0
    flags: list[str] = []
    if depth_2pct_usd < 50_000.0:
        risk_points += 25
        flags.append("thin_depth")
    if top10_holder_pct > 50.0:
        risk_points += 25
        flags.append("high_concentration")
    if wash_volume_ratio > 0.35:
        risk_points += 25
        flags.append("wash_trading_signal")
    if not contract_verified:
        risk_points += 15
        flags.append("unverified_contract")
    if has_mint_authority:
        risk_points += 10
        flags.append("active_mint_authority")

    if risk_points >= 60:
        tier = "reject"
    elif risk_points >= 30:
        tier = "caution"
    else:
        tier = "approve"

    expected = {
        "risk_score": risk_points,
        "tier": tier,
        "flags": sorted(flags),
    }

    errors: list[str] = []
    if candidate.get("risk_score") != expected["risk_score"]:
        errors.append(f"risk_score mismatch: got {candidate.get('risk_score')}, expected {expected['risk_score']}")
    if candidate.get("tier") != expected["tier"]:
        errors.append(f"tier mismatch: got {candidate.get('tier')}, expected {expected['tier']}")
    cand_flags = sorted(candidate.get("flags", [])) if isinstance(candidate.get("flags"), list) else None
    if cand_flags != expected["flags"]:
        errors.append(f"flags mismatch: got {cand_flags}, expected {expected['flags']}")

    score = max(0.0, 1.0 - len(errors) / 3.0)
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_solvency_proof(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify exchange Proof-of-Reserves coverage ratio, net equity USD, and solvency status."""
    wallet_assets: list[dict[str, float]] = payload["wallet_assets"]  # [{"qty": ..., "price_usd": ..., "haircut_bps": ...}]
    customer_liabilities_usd = float(payload["customer_liabilities_usd"])
    min_ratio = float(payload.get("min_coverage_ratio", 1.0))

    gross_assets = sum(float(a["qty"]) * float(a["price_usd"]) for a in wallet_assets)
    haircut_assets = sum(
        float(a["qty"]) * float(a["price_usd"]) * (1.0 - float(a.get("haircut_bps", 0.0)) / 10_000.0)
        for a in wallet_assets
    )
    coverage_ratio = haircut_assets / customer_liabilities_usd
    surplus_usd = haircut_assets - customer_liabilities_usd
    is_solvent = coverage_ratio >= min_ratio

    expected = {
        "gross_assets_usd": round(gross_assets, 2),
        "haircut_assets_usd": round(haircut_assets, 2),
        "coverage_ratio": round(coverage_ratio, 6),
        "surplus_usd": round(surplus_usd, 2),
        "is_solvent": is_solvent,
    }

    errors: list[str] = []
    if not _close(candidate.get("gross_assets_usd"), expected["gross_assets_usd"], 0.05):
        errors.append("gross_assets_usd mismatch")
    if not _close(candidate.get("haircut_assets_usd"), expected["haircut_assets_usd"], 0.05):
        errors.append("haircut_assets_usd mismatch")
    if not _close(candidate.get("coverage_ratio"), expected["coverage_ratio"], 1e-4):
        errors.append("coverage_ratio mismatch")
    if not _close(candidate.get("surplus_usd"), expected["surplus_usd"], 0.05):
        errors.append("surplus_usd mismatch")
    if candidate.get("is_solvent") is not expected["is_solvent"]:
        errors.append("is_solvent mismatch")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "execution_cost": verify_execution_cost,
    "listing_risk": verify_listing_risk,
    "solvency_proof": verify_solvency_proof,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported exchange eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
