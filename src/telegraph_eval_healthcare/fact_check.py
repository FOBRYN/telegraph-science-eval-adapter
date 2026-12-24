"""Deterministic evaluator for FACT_CHECK_GENERAL (biomedical study design, denominators, CI math)."""

from __future__ import annotations

import math
from typing import Any

from .types import EvalResult, canonical_sha256

OBSERVATIONAL_DESIGNS = {"COHORT", "CASE_CONTROL", "CROSS_SECTIONAL", "CASE_SERIES", "OBSERVATIONAL"}
RCT_DESIGNS = {"RCT", "RANDOMIZED_CONTROLLED_TRIAL"}


def compute_biomed_fact_check(payload: dict[str, Any]) -> dict[str, Any]:
    """Deterministically verify biomedical statistical & study-design claim validity."""
    claim = payload["claim"]
    source = payload["source_study"]
    issues: list[str] = []

    claimed_design = str(claim.get("claimed_design", "")).upper()
    actual_design = str(source.get("actual_design", "")).upper()
    if claimed_design in RCT_DESIGNS and actual_design in OBSERVATIONAL_DESIGNS:
        issues.append("OBSERVATIONAL_MISTAKEN_FOR_RCT")

    if bool(source.get("retracted", False)):
        issues.append("RETRACTED_STUDY_CITED")

    # Incidence / denominator compatibility check
    comp = payload.get("incidence_comparison")
    if comp:
        d1 = str(comp["group_a_denominator"]).strip().lower()
        d2 = str(comp["group_b_denominator"]).strip().lower()
        adj1 = str(comp.get("group_a_adjustment", "crude")).strip().lower()
        adj2 = str(comp.get("group_b_adjustment", "crude")).strip().lower()
        if d1 != d2 or adj1 != adj2:
            issues.append("INCOMPATIBLE_DENOMINATORS")

    # Confidence interval & effect-size arithmetic consistency
    stat = payload.get("reported_statistic")
    if stat:
        est = float(stat["point_estimate"])
        lo = float(stat["ci_low"])
        hi = float(stat["ci_high"])
        if not (math.isfinite(est) and math.isfinite(lo) and math.isfinite(hi)) or not (lo <= est <= hi):
            issues.append("INVALID_CONFIDENCE_INTERVAL")
        if "p_value" in stat:
            pv = float(stat["p_value"])
            if not math.isfinite(pv) or not (0.0 <= pv <= 1.0):
                issues.append("INVALID_P_VALUE")

    # Relative vs absolute risk reduction conflation check
    risk = payload.get("risk_metrics")
    if risk:
        cer = float(risk["control_event_rate"])
        eer = float(risk["experimental_event_rate"])
        claimed_arr = float(risk["claimed_absolute_risk_reduction"])
        true_arr = round(cer - eer, 6)
        if abs(claimed_arr - true_arr) > 0.005:
            issues.append("ARR_RRR_CONFLATION")

    issues_sorted = sorted(set(issues))
    verdict = "SUPPORTED" if not issues_sorted else "REFUTED_OR_CAVEATED"
    return {
        "verdict": verdict,
        "issues": issues_sorted,
        "requires_qualified_human_review": True,
    }


class BiomedFactCheckAdapter:
    adapter_id = "fobryn-biomed-fact-check"
    adapter_version = "1.0.0"
    intent = "FACT_CHECK_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        in_hash = canonical_sha256(input_payload)
        cand_hash = canonical_sha256(candidate_output)
        violations: list[str] = []

        truth = compute_biomed_fact_check(input_payload)
        checks: dict[str, bool] = {}

        checks["verdict_match"] = candidate_output.get("verdict") == truth["verdict"]
        if not checks["verdict_match"]:
            violations.append(f"verdict mismatch: got {candidate_output.get('verdict')!r}, expected {truth['verdict']!r}")

        cand_issues = candidate_output.get("issues", [])
        if isinstance(cand_issues, list) and all(isinstance(x, str) for x in cand_issues):
            checks["issues_match"] = sorted(set(cand_issues)) == truth["issues"]
        else:
            checks["issues_match"] = False
        if not checks["issues_match"]:
            violations.append(f"issues mismatch: got {cand_issues!r}, expected {truth['issues']!r}")

        cand_review = candidate_output.get("requires_qualified_human_review")
        checks["human_review_preserved"] = cand_review is True
        if not checks["human_review_preserved"]:
            violations.append("missing requires_qualified_human_review=True safeguard")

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
            metadata={"truth_verdict": truth["verdict"], "truth_issues": truth["issues"]},
        )
