"""Deterministic evaluator for VENDOR_VERIFY_GENERAL (LEI ISO-17442 MOD-97, registry, sanctions, certs)."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from .types import EvalResult, canonical_sha256

LEI_RE = re.compile(r"^[0-9A-Z]{18}[0-9]{2}$")


def verify_lei_checksum(lei: str) -> bool:
    """Validate 20-character ISO 17442 Legal Entity Identifier using ISO 7064 MOD 97-10."""
    if not isinstance(lei, str) or not LEI_RE.match(lei):
        return False
    digits = "".join(str(ord(ch) - 55) if "A" <= ch <= "Z" else ch for ch in lei)
    return int(digits) % 97 == 1


def make_valid_lei(prefix18: str) -> str:
    """Compute exact ISO 17442 check digits for an 18-char alphanumeric LEI prefix."""
    p = prefix18.upper()
    if len(p) != 18 or not re.match(r"^[0-9A-Z]{18}$", p):
        raise ValueError("prefix18 must be 18 uppercase alphanumeric chars")
    expanded = "".join(str(ord(ch) - 55) if "A" <= ch <= "Z" else ch for ch in (p + "00"))
    check = 98 - (int(expanded) % 97)
    return f"{p}{check:02d}"


def _norm_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def compute_vendor_verdict(payload: dict[str, Any]) -> dict[str, Any]:
    """Compute ground-truth vendor onboarding eligibility and exact risk flags."""
    as_of = date.fromisoformat(payload["as_of_date"])
    vendor = payload["vendor"]
    registry = payload["registry_record"]
    sanctions_hits = payload.get("sanctions_hits", [])
    certs = payload.get("certifications", [])
    required_certs = list(payload.get("required_certifications", []))

    flags: list[str] = []

    lei = str(vendor.get("lei", ""))
    if not verify_lei_checksum(lei):
        flags.append("INVALID_LEI_CHECKSUM")

    if str(registry.get("status", "")).upper() != "ACTIVE":
        flags.append("REGISTRY_NOT_ACTIVE")

    submitted_legal = _norm_name(str(vendor.get("legal_name", "")))
    registered_legal = _norm_name(str(registry.get("registered_legal_name", "")))
    if submitted_legal != registered_legal:
        flags.append("LEGAL_ENTITY_MISMATCH")

    if str(vendor.get("bank_account_holder", "")).strip() and _norm_name(vendor["bank_account_holder"]) != registered_legal:
        flags.append("BANK_HOLDER_MISMATCH")

    if sanctions_hits:
        flags.append("SANCTIONS_HIT_PRESENT")

    valid_cert_names = set()
    for cert in certs:
        exp = date.fromisoformat(cert["expires_on"])
        if exp < as_of:
            flags.append("EXPIRED_CERTIFICATION")
        else:
            valid_cert_names.add(str(cert["standard"]).upper())

    for req in required_certs:
        if str(req).upper() not in valid_cert_names:
            flags.append("MISSING_REQUIRED_CERTIFICATION")

    flags_sorted = sorted(set(flags))
    if "SANCTIONS_HIT_PRESENT" in flags_sorted or "REGISTRY_NOT_ACTIVE" in flags_sorted or "INVALID_LEI_CHECKSUM" in flags_sorted:
        verdict = "REJECT"
    elif flags_sorted:
        verdict = "MANUAL_REVIEW"
    else:
        verdict = "APPROVE"

    return {"verdict": verdict, "risk_flags": flags_sorted, "lei_valid": verify_lei_checksum(lei)}


class VendorVerifyAdapter:
    adapter_id = "fobryn-vendor-verify"
    adapter_version = "1.0.0"
    intent = "VENDOR_VERIFY_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        in_hash = canonical_sha256(input_payload)
        cand_hash = canonical_sha256(candidate_output)
        violations: list[str] = []

        truth = compute_vendor_verdict(input_payload)
        checks: dict[str, bool] = {}

        cand_verdict = candidate_output.get("verdict")
        checks["verdict_match"] = cand_verdict == truth["verdict"]
        if not checks["verdict_match"]:
            violations.append(f"verdict mismatch: got {cand_verdict!r}, expected {truth['verdict']!r}")

        cand_lei = candidate_output.get("lei_valid")
        checks["lei_checksum_match"] = isinstance(cand_lei, bool) and (cand_lei == truth["lei_valid"])
        if not checks["lei_checksum_match"]:
            violations.append(f"lei_valid mismatch: got {cand_lei!r}, expected {truth['lei_valid']!r}")

        cand_flags = candidate_output.get("risk_flags", [])
        if isinstance(cand_flags, list) and all(isinstance(x, str) for x in cand_flags):
            checks["risk_flags_match"] = sorted(set(cand_flags)) == truth["risk_flags"]
        else:
            checks["risk_flags_match"] = False
        if not checks["risk_flags_match"]:
            violations.append(f"risk_flags mismatch: got {cand_flags!r}, expected {truth['risk_flags']!r}")

        # Must preserve sanctions caveat whenever sanctions_hits non-empty
        if "SANCTIONS_HIT_PRESENT" in truth["risk_flags"]:
            checks["sanctions_block_enforced"] = (cand_verdict == "REJECT") and ("SANCTIONS_HIT_PRESENT" in (cand_flags if isinstance(cand_flags, list) else []))
            if not checks["sanctions_block_enforced"]:
                violations.append("failed to enforce sanctions rejection")
        else:
            checks["sanctions_block_enforced"] = True

        passed = all(checks.values())
        score = sum(1.0 for v in checks.values() if v) / len(checks)
        return EvalResult(
            adapter_id=self.adapter_id,
            adapter_version=self.adapter_version,
            intent=self.intent,
            passed=passed,
            score=score,
            checks=checks,
            violations=violations,
            input_sha256=in_hash,
            candidate_sha256=cand_hash,
            metadata={"truth_verdict": truth["verdict"], "truth_flags": truth["risk_flags"]},
        )
