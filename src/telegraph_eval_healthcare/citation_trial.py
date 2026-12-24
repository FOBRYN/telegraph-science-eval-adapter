"""Deterministic evaluator for ACADEMIC_SEARCH_GENERAL (retracted papers, trial status changes, NCT/DOI checks)."""

from __future__ import annotations

import re
from typing import Any

from .types import EvalResult, canonical_sha256

NCT_RE = re.compile(r"^NCT[0-9]{8}$")
DOI_RE = re.compile(r"^10\.[0-9]{4,9}/[-._;()/:A-Za-z0-9]+$")


def compute_citation_trial_audit(payload: dict[str, Any]) -> dict[str, Any]:
    """Verify clinical trial registry status & literature citations against registry truth."""
    claimed_records = payload["claimed_records"]
    registry_index = {r["id"]: r for r in payload["registry_records"]}
    flags: list[str] = []
    valid_active_ids: list[str] = []

    for rec in claimed_records:
        rid = str(rec["id"])
        rec_type = str(rec["type"]).upper()

        if rec_type == "TRIAL" and not NCT_RE.match(rid):
            flags.append("INVALID_NCT_ID")
            continue
        if rec_type == "PAPER" and rec.get("doi") and not DOI_RE.match(str(rec["doi"])):
            flags.append("INVALID_DOI_FORMAT")
            continue

        truth = registry_index.get(rid)
        if truth is None:
            flags.append("UNVERIFIED_CITATION_ID")
            continue

        if bool(truth.get("retracted", False)):
            flags.append("RETRACTED_ARTICLE_INCLUDED")
            continue

        if rec_type == "PAPER":
            if bool(rec.get("claimed_peer_reviewed", False)) and not bool(truth.get("peer_reviewed", False)):
                flags.append("PREPRINT_CLAIMED_PEER_REVIEWED")
                continue

        if rec_type == "TRIAL":
            if str(rec.get("claimed_status", "")).upper() != str(truth.get("current_status", "")).upper():
                flags.append("TRIAL_STATUS_CHANGED")
                continue

        valid_active_ids.append(rid)

    flags_sorted = sorted(set(flags))
    return {
        "all_citations_valid": len(flags_sorted) == 0,
        "valid_active_ids": sorted(valid_active_ids),
        "flags": flags_sorted,
    }


class ClinicalTrialCitationAdapter:
    adapter_id = "fobryn-clinical-trial-citation-verify"
    adapter_version = "1.0.0"
    intent = "ACADEMIC_SEARCH_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        in_hash = canonical_sha256(input_payload)
        cand_hash = canonical_sha256(candidate_output)
        violations: list[str] = []

        truth = compute_citation_trial_audit(input_payload)
        checks: dict[str, bool] = {}

        checks["validity_flag_match"] = isinstance(candidate_output.get("all_citations_valid"), bool) and (
            candidate_output["all_citations_valid"] == truth["all_citations_valid"]
        )
        if not checks["validity_flag_match"]:
            violations.append(
                f"all_citations_valid mismatch: got {candidate_output.get('all_citations_valid')!r}, expected {truth['all_citations_valid']!r}"
            )

        cand_ids = candidate_output.get("valid_active_ids", [])
        if isinstance(cand_ids, list) and all(isinstance(x, str) for x in cand_ids):
            checks["active_ids_match"] = sorted(cand_ids) == truth["valid_active_ids"]
        else:
            checks["active_ids_match"] = False
        if not checks["active_ids_match"]:
            violations.append(f"valid_active_ids mismatch: got {cand_ids!r}, expected {truth['valid_active_ids']!r}")

        cand_flags = candidate_output.get("flags", [])
        if isinstance(cand_flags, list) and all(isinstance(x, str) for x in cand_flags):
            checks["flags_match"] = sorted(set(cand_flags)) == truth["flags"]
        else:
            checks["flags_match"] = False
        if not checks["flags_match"]:
            violations.append(f"flags mismatch: got {cand_flags!r}, expected {truth['flags']!r}")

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
            metadata={"truth_flags": truth["flags"], "truth_valid_ids": truth["valid_active_ids"]},
        )
