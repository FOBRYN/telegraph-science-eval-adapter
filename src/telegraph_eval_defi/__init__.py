"""Deterministic Evaluator Adapters for Telegraph Mission 14 (Web3 Native & DeFi)."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

Q4 = Decimal("0.0001")


def canonical_sha256(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class EvalResult:
    adapter_id: str
    adapter_version: str
    intent: str
    passed: bool
    score: float
    checks: dict[str, bool]
    violations: list[str] = field(default_factory=list)
    input_sha256: str = ""
    candidate_sha256: str = ""


def compute_contract_audit(payload: dict[str, Any]) -> dict[str, Any]:
    flags: list[str] = []
    if bool(payload.get("has_selfdestruct", False)):
        flags.append("SELFDESTRUCT_PRESENT")
    if bool(payload.get("has_unchecked_delegatecall", False)):
        flags.append("UNCHECKED_DELEGATECALL")
    if bool(payload.get("owner_can_mint_unlimited", False)):
        flags.append("UNLIMITED_MINT_AUTHORITY")
    if bool(payload.get("owner_can_blacklist_or_freeze", False)):
        flags.append("FREEZE_OR_BLACKLIST_PRIVILEGE")
    if bool(payload.get("is_upgradeable_proxy", False)) and int(payload.get("timelock_delay_seconds", 0)) < 86400:
        flags.append("UNPROTECTED_PROXY_UPGRADE")
    if not bool(payload.get("source_verified", True)):
        flags.append("UNVERIFIED_SOURCE")
    if bool(payload.get("reentrancy_external_call_before_state", False)):
        flags.append("REENTRANCY_RISK")

    flags_sorted = sorted(set(flags))
    critical = {"SELFDESTRUCT_PRESENT", "UNCHECKED_DELEGATECALL", "REENTRANCY_RISK", "UNLIMITED_MINT_AUTHORITY"}
    if any(f in critical for f in flags_sorted):
        decision = "REJECT"
    elif flags_sorted:
        decision = "REVIEW"
    else:
        decision = "ALLOW"
    return {"decision": decision, "risk_flags": flags_sorted}


def compute_wash_trading(payload: dict[str, Any]) -> dict[str, Any]:
    trades = payload["trades"]
    total_vol = Decimal("0")
    wash_vol = Decimal("0")
    flags: list[str] = []

    pair_dirs: dict[tuple[str, str], list[int]] = {}
    for tr in trades:
        buyer = str(tr["buyer"]).lower()
        seller = str(tr["seller"]).lower()
        vol = Decimal(str(tr["volume_usd"]))
        ts = int(tr["timestamp"])
        total_vol += vol
        if buyer == seller:
            wash_vol += vol
            flags.append("SELF_TRADE")
            continue
        pair_dirs.setdefault((buyer, seller), []).append(ts)
        # Check reciprocal trade within 60s window
        rev = pair_dirs.get((seller, buyer), [])
        if any(abs(ts - prev_ts) <= 60 for prev_ts in rev):
            wash_vol += vol
            flags.append("RECIPROCAL_PING_PONG")

    ratio = (wash_vol / total_vol).quantize(Q4, rounding=ROUND_HALF_UP) if total_vol > 0 else Decimal("0.0000")
    threshold = Decimal(str(payload.get("wash_threshold_ratio", "0.20")))
    is_wash = ratio >= threshold or ("SELF_TRADE" in flags)
    return {
        "wash_trading_detected": is_wash,
        "wash_volume_ratio": f"{ratio:.4f}",
        "flags": sorted(set(flags)),
    }


def compute_onchain_metric(payload: dict[str, Any]) -> dict[str, Any]:
    flags: list[str] = []
    block_age = int(payload["latest_block"]) - int(payload["snapshot_block"])
    if block_age > int(payload.get("max_block_lag", 100)):
        flags.append("STALE_BLOCK_SNAPSHOT")

    total_supply = Decimal(str(payload["total_supply"]))
    top10_sum = sum((Decimal(str(x)) for x in payload["top10_balances"]), Decimal("0"))
    top10_pct = ((top10_sum / total_supply) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if total_supply > 0 else Decimal("0.00")
    if top10_pct > Decimal(str(payload.get("max_top10_pct", "50.00"))):
        flags.append("HIGH_HOLDER_CONCENTRATION")

    liq_usd = Decimal(str(payload["liquidity_usd"]))
    if liq_usd < Decimal(str(payload.get("min_liquidity_usd", "50000"))):
        flags.append("THIN_LIQUIDITY")

    if not bool(payload.get("lp_locked", True)):
        flags.append("UNLOCKED_LP")

    flags_sorted = sorted(set(flags))
    return {
        "metrics_healthy": len(flags_sorted) == 0,
        "top10_holder_pct": f"{top10_pct:.2f}",
        "flags": flags_sorted,
    }


class SmartContractAuditAdapter:
    adapter_id = "fobryn-smart-contract-audit"
    adapter_version = "1.0.0"
    intent = "SMART_CONTRACT_AUDIT_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        truth = compute_contract_audit(input_payload)
        violations: list[str] = []
        checks = {
            "decision_match": candidate_output.get("decision") == truth["decision"],
            "risk_flags_match": isinstance(candidate_output.get("risk_flags"), list) and sorted(set(candidate_output["risk_flags"])) == truth["risk_flags"],
        }
        if not checks["decision_match"]:
            violations.append(f"decision mismatch: got {candidate_output.get('decision')!r}, expected {truth['decision']!r}")
        if not checks["risk_flags_match"]:
            violations.append(f"risk_flags mismatch: got {candidate_output.get('risk_flags')!r}, expected {truth['risk_flags']!r}")
        score = sum(1.0 for v in checks.values() if v) / len(checks)
        return EvalResult(self.adapter_id, self.adapter_version, self.intent, all(checks.values()), score, checks, violations, canonical_sha256(input_payload), canonical_sha256(candidate_output))


class WashTradingDetectionAdapter:
    adapter_id = "fobryn-wash-trading-detect"
    adapter_version = "1.0.0"
    intent = "WASH_TRADING_DETECTION_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        truth = compute_wash_trading(input_payload)
        violations: list[str] = []
        try:
            ratio_ok = Decimal(str(candidate_output.get("wash_volume_ratio"))).quantize(Q4) == Decimal(truth["wash_volume_ratio"])
        except Exception:
            ratio_ok = False
        checks = {
            "detected_match": isinstance(candidate_output.get("wash_trading_detected"), bool) and candidate_output["wash_trading_detected"] == truth["wash_trading_detected"],
            "ratio_exact": ratio_ok,
            "flags_match": isinstance(candidate_output.get("flags"), list) and sorted(set(candidate_output["flags"])) == truth["flags"],
        }
        for k, v in checks.items():
            if not v:
                violations.append(f"{k} failed")
        score = sum(1.0 for v in checks.values() if v) / len(checks)
        return EvalResult(self.adapter_id, self.adapter_version, self.intent, all(checks.values()), score, checks, violations, canonical_sha256(input_payload), canonical_sha256(candidate_output))


class OnchainMetricVerifyAdapter:
    adapter_id = "fobryn-onchain-metric-verify"
    adapter_version = "1.0.0"
    intent = "ONCHAIN_METRIC_VERIFY_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        truth = compute_onchain_metric(input_payload)
        violations: list[str] = []
        try:
            pct_ok = Decimal(str(candidate_output.get("top10_holder_pct"))).quantize(Decimal("0.01")) == Decimal(truth["top10_holder_pct"])
        except Exception:
            pct_ok = False
        checks = {
            "healthy_match": isinstance(candidate_output.get("metrics_healthy"), bool) and candidate_output["metrics_healthy"] == truth["metrics_healthy"],
            "top10_pct_exact": pct_ok,
            "flags_match": isinstance(candidate_output.get("flags"), list) and sorted(set(candidate_output["flags"])) == truth["flags"],
        }
        for k, v in checks.items():
            if not v:
                violations.append(f"{k} failed")
        score = sum(1.0 for v in checks.values() if v) / len(checks)
        return EvalResult(self.adapter_id, self.adapter_version, self.intent, all(checks.values()), score, checks, violations, canonical_sha256(input_payload), canonical_sha256(candidate_output))


ADAPTERS = {
    SmartContractAuditAdapter.intent: SmartContractAuditAdapter(),
    WashTradingDetectionAdapter.intent: WashTradingDetectionAdapter(),
    OnchainMetricVerifyAdapter.intent: OnchainMetricVerifyAdapter(),
}


def evaluate(intent: str, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
    if intent not in ADAPTERS:
        raise KeyError(f"Unsupported intent: {intent!r}")
    res = ADAPTERS[intent].evaluate(input_payload, candidate_output)
    assert math.isfinite(res.score) and 0.0 <= res.score <= 1.0
    return res
