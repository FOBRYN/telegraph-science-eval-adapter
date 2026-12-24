"""Deterministic Evaluator Adapters for Telegraph Mission 02 (Stablecoin)."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from datetime import date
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


def compute_reserve_attestation(payload: dict[str, Any]) -> dict[str, Any]:
    as_of = date.fromisoformat(payload["as_of_date"])
    att_date = date.fromisoformat(payload["attestation_date"])
    flags: list[str] = []

    if (as_of - att_date).days > int(payload.get("max_attestation_age_days", 30)):
        flags.append("STALE_ATTESTATION")

    supply_by_chain = [Decimal(str(v)) for v in payload["chain_supplies"].values()]
    total_supply = sum(supply_by_chain, Decimal("0"))
    claimed_supply = Decimal(str(payload["claimed_total_supply"]))
    if total_supply != claimed_supply:
        flags.append("SUPPLY_SUM_MISMATCH")

    unencumbered_reserves = sum(
        (Decimal(str(b["usd_value"])) for b in payload["reserve_buckets"] if not bool(b.get("encumbered", False))),
        Decimal("0"),
    )
    ratio = (unencumbered_reserves / total_supply).quantize(Q4, rounding=ROUND_HALF_UP) if total_supply > 0 else Decimal("0.0000")
    if ratio < Decimal("1.0000"):
        flags.append("UNDERCOLLATERALIZED_RESERVES")

    if not bool(payload.get("auditor_signed", True)):
        flags.append("UNSIGNED_ATTESTATION")

    flags_sorted = sorted(set(flags))
    return {
        "fully_backed": len(flags_sorted) == 0,
        "reserve_ratio": f"{ratio:.4f}",
        "flags": flags_sorted,
    }


def compute_crypto_transfer_verify(payload: dict[str, Any]) -> dict[str, Any]:
    exp = payload["expected"]
    tx = payload.get("receipt")
    seen_hashes = {h.lower() for h in payload.get("already_settled_tx_hashes", [])}
    flags: list[str] = []

    if not tx:
        return {"settled": False, "flags": ["TX_NOT_FOUND"]}

    if str(tx["tx_hash"]).lower() in seen_hashes:
        flags.append("REPLAYED_TX_HASH")
    if str(tx["status"]).lower() not in ("0x1", "1", "success", "true"):
        flags.append("TX_REVERTED")
    if str(tx["chain"]).lower() != str(exp["chain"]).lower():
        flags.append("CHAIN_MISMATCH")
    if str(tx["token_contract"]).lower() != str(exp["token_contract"]).lower():
        flags.append("TOKEN_CONTRACT_MISMATCH")
    if str(tx["recipient"]).lower() != str(exp["recipient"]).lower():
        flags.append("RECIPIENT_MISMATCH")
    if int(tx["amount_atomic"]) < int(exp["min_amount_atomic"]):
        flags.append("INSUFFICIENT_AMOUNT")
    if int(tx["confirmations"]) < int(exp.get("min_confirmations", 1)):
        flags.append("INSUFFICIENT_CONFIRMATIONS")

    flags_sorted = sorted(set(flags))
    return {"settled": len(flags_sorted) == 0, "flags": flags_sorted}


def compute_sanctions_match(payload: dict[str, Any]) -> dict[str, Any]:
    addr = str(payload["target_address"]).strip().lower()
    entity = str(payload.get("target_entity", "")).strip().lower()
    sanctioned_addrs = {str(a).strip().lower() for a in payload["sanctioned_addresses"]}
    sanctioned_entities = {str(e).strip().lower() for e in payload.get("sanctioned_entities", [])}

    flags: list[str] = []
    if addr in sanctioned_addrs:
        flags.append("EXACT_ADDRESS_SANCTIONED")
    if entity and entity in sanctioned_entities:
        flags.append("EXACT_ENTITY_SANCTIONED")

    flags_sorted = sorted(set(flags))
    action = "BLOCK" if flags_sorted else "ALLOW"
    return {"action": action, "matched": len(flags_sorted) > 0, "flags": flags_sorted}


class AssetReserveAttestationAdapter:
    adapter_id = "fobryn-asset-reserve-attestation"
    adapter_version = "1.0.0"
    intent = "ASSET_RESERVE_ATTESTATION_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        truth = compute_reserve_attestation(input_payload)
        try:
            ratio_ok = Decimal(str(candidate_output.get("reserve_ratio"))).quantize(Q4) == Decimal(truth["reserve_ratio"])
        except Exception:
            ratio_ok = False
        checks = {
            "backed_match": isinstance(candidate_output.get("fully_backed"), bool) and candidate_output["fully_backed"] == truth["fully_backed"],
            "ratio_exact": ratio_ok,
            "flags_match": isinstance(candidate_output.get("flags"), list) and sorted(set(candidate_output["flags"])) == truth["flags"],
        }
        violations = [f"{k} failed" for k, v in checks.items() if not v]
        score = sum(1.0 for v in checks.values() if v) / len(checks)
        return EvalResult(self.adapter_id, self.adapter_version, self.intent, all(checks.values()), score, checks, violations, canonical_sha256(input_payload), canonical_sha256(candidate_output))


class CryptoTransferVerifyAdapter:
    adapter_id = "fobryn-crypto-transfer-verify"
    adapter_version = "1.0.0"
    intent = "CRYPTO_TRANSFER_VERIFY_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        truth = compute_crypto_transfer_verify(input_payload)
        checks = {
            "settled_match": isinstance(candidate_output.get("settled"), bool) and candidate_output["settled"] == truth["settled"],
            "flags_match": isinstance(candidate_output.get("flags"), list) and sorted(set(candidate_output["flags"])) == truth["flags"],
        }
        violations = [f"{k} failed" for k, v in checks.items() if not v]
        score = sum(1.0 for v in checks.values() if v) / len(checks)
        return EvalResult(self.adapter_id, self.adapter_version, self.intent, all(checks.values()), score, checks, violations, canonical_sha256(input_payload), canonical_sha256(candidate_output))


class SanctionsScreeningAdapter:
    adapter_id = "fobryn-sanctions-screening-match"
    adapter_version = "1.0.0"
    intent = "SANCTIONS_SCREENING_MATCH_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        truth = compute_sanctions_match(input_payload)
        checks = {
            "action_match": candidate_output.get("action") == truth["action"],
            "matched_bool": isinstance(candidate_output.get("matched"), bool) and candidate_output["matched"] == truth["matched"],
            "flags_match": isinstance(candidate_output.get("flags"), list) and sorted(set(candidate_output["flags"])) == truth["flags"],
        }
        violations = [f"{k} failed" for k, v in checks.items() if not v]
        score = sum(1.0 for v in checks.values() if v) / len(checks)
        return EvalResult(self.adapter_id, self.adapter_version, self.intent, all(checks.values()), score, checks, violations, canonical_sha256(input_payload), canonical_sha256(candidate_output))


ADAPTERS = {
    AssetReserveAttestationAdapter.intent: AssetReserveAttestationAdapter(),
    CryptoTransferVerifyAdapter.intent: CryptoTransferVerifyAdapter(),
    SanctionsScreeningAdapter.intent: SanctionsScreeningAdapter(),
}


def evaluate(intent: str, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
    if intent not in ADAPTERS:
        raise KeyError(f"Unsupported intent: {intent!r}")
    res = ADAPTERS[intent].evaluate(input_payload, candidate_output)
    assert math.isfinite(res.score) and 0.0 <= res.score <= 1.0
    return res
