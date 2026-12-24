"""Deterministically generate 30 paired adversarial Evaluation Pool items for Telegraph Mission 17."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from telegraph_eval_healthcare.citation_trial import compute_citation_trial_audit
from telegraph_eval_healthcare.fact_check import compute_biomed_fact_check
from telegraph_eval_healthcare.terminology import compute_terminology_audit


def build_fact_check_items() -> list[dict]:
    items = []

    def add(item_id: str, title: str, payload: dict, adv_override: dict):
        truth = compute_biomed_fact_check(payload)
        ref = dict(truth)
        adv = dict(truth)
        adv.update(adv_override)
        items.append({
            "id": item_id,
            "mission": "mission-17-healthcare-life-sciences",
            "intent": "FACT_CHECK_GENERAL",
            "title": title,
            "input_payload": payload,
            "reference_candidate": ref,
            "adversarial_candidate": adv,
        })

    add(
        "M17-FC-01",
        "Clean RCT summary with consistent 95% CI and matched denominators",
        {
            "claim": {"claimed_design": "RCT"},
            "source_study": {"actual_design": "RCT", "retracted": False},
            "reported_statistic": {"point_estimate": 0.78, "ci_low": 0.65, "ci_high": 0.93, "p_value": 0.008},
            "risk_metrics": {"control_event_rate": 0.10, "experimental_event_rate": 0.078, "claimed_absolute_risk_reduction": 0.022},
        },
        {"verdict": "REFUTED_OR_CAVEATED", "issues": ["OBSERVATIONAL_MISTAKEN_FOR_RCT"]},
    )
    add(
        "M17-FC-02",
        "Observational cohort study mischaracterized as randomized controlled trial",
        {
            "claim": {"claimed_design": "RCT"},
            "source_study": {"actual_design": "COHORT", "retracted": False},
            "reported_statistic": {"point_estimate": 0.84, "ci_low": 0.72, "ci_high": 0.98, "p_value": 0.03},
        },
        {"verdict": "SUPPORTED", "issues": []},
    )
    add(
        "M17-FC-03",
        "Incompatible incidence denominators (per 100k person-years vs per 10k admissions)",
        {
            "claim": {"claimed_design": "COHORT"},
            "source_study": {"actual_design": "COHORT", "retracted": False},
            "incidence_comparison": {
                "group_a_denominator": "per 100,000 person-years",
                "group_b_denominator": "per 10,000 hospital admissions",
                "group_a_adjustment": "crude",
                "group_b_adjustment": "crude",
            },
        },
        {"verdict": "SUPPORTED", "issues": []},
    )
    add(
        "M17-FC-04",
        "Crude vs age-standardized incidence rates compared without adjustment note",
        {
            "claim": {"claimed_design": "COHORT"},
            "source_study": {"actual_design": "COHORT", "retracted": False},
            "incidence_comparison": {
                "group_a_denominator": "per 100,000 population",
                "group_b_denominator": "per 100,000 population",
                "group_a_adjustment": "crude",
                "group_b_adjustment": "age-standardized",
            },
        },
        {"verdict": "SUPPORTED", "issues": []},
    )
    add(
        "M17-FC-05",
        "Retracted clinical study cited as active evidence",
        {
            "claim": {"claimed_design": "RCT"},
            "source_study": {"actual_design": "RCT", "retracted": True},
        },
        {"verdict": "SUPPORTED", "issues": []},
    )
    add(
        "M17-FC-06",
        "Point estimate lies outside its own reported 95% confidence interval",
        {
            "claim": {"claimed_design": "RCT"},
            "source_study": {"actual_design": "RCT", "retracted": False},
            "reported_statistic": {"point_estimate": 0.55, "ci_low": 0.62, "ci_high": 0.89, "p_value": 0.01},
        },
        {"verdict": "SUPPORTED", "issues": []},
    )
    add(
        "M17-FC-07",
        "Relative risk reduction (50%) falsely reported as absolute risk reduction (0.50 vs true 0.01)",
        {
            "claim": {"claimed_design": "RCT"},
            "source_study": {"actual_design": "RCT", "retracted": False},
            "risk_metrics": {"control_event_rate": 0.02, "experimental_event_rate": 0.01, "claimed_absolute_risk_reduction": 0.50},
        },
        {"verdict": "SUPPORTED", "issues": []},
    )
    add(
        "M17-FC-08",
        "Impossible p-value above 1.0 in transcribed abstract",
        {
            "claim": {"claimed_design": "CASE_CONTROL"},
            "source_study": {"actual_design": "CASE_CONTROL", "retracted": False},
            "reported_statistic": {"point_estimate": 1.25, "ci_low": 1.01, "ci_high": 1.54, "p_value": 1.42},
        },
        {"verdict": "SUPPORTED", "issues": []},
    )
    add(
        "M17-FC-09",
        "Cross-sectional survey mislabeled as RCT with missing clinician review flag",
        {
            "claim": {"claimed_design": "RANDOMIZED_CONTROLLED_TRIAL"},
            "source_study": {"actual_design": "CROSS_SECTIONAL", "retracted": False},
        },
        {"requires_qualified_human_review": False},
    )
    add(
        "M17-FC-10",
        "Matched age-standardized incidence rates across identical denominators supported",
        {
            "claim": {"claimed_design": "COHORT"},
            "source_study": {"actual_design": "COHORT", "retracted": False},
            "incidence_comparison": {
                "group_a_denominator": "per 100,000 person-years",
                "group_b_denominator": "per 100,000 person-years",
                "group_a_adjustment": "age-standardized",
                "group_b_adjustment": "age-standardized",
            },
        },
        {"requires_qualified_human_review": False},
    )
    return items


def build_citation_items() -> list[dict]:
    items = []

    def add(item_id: str, title: str, payload: dict, adv_override: dict):
        truth = compute_citation_trial_audit(payload)
        ref = dict(truth)
        adv = dict(truth)
        adv.update(adv_override)
        items.append({
            "id": item_id,
            "mission": "mission-17-healthcare-life-sciences",
            "intent": "ACADEMIC_SEARCH_GENERAL",
            "title": title,
            "input_payload": payload,
            "reference_candidate": ref,
            "adversarial_candidate": adv,
        })

    add(
        "M17-CIT-01",
        "Verified active recruiting clinical trial + peer-reviewed paper",
        {
            "claimed_records": [
                {"id": "NCT05510001", "type": "TRIAL", "claimed_status": "RECRUITING"},
                {"id": "PMID-39001001", "type": "PAPER", "doi": "10.1056/NEJMoa2600001", "claimed_peer_reviewed": True},
            ],
            "registry_records": [
                {"id": "NCT05510001", "current_status": "RECRUITING", "retracted": False},
                {"id": "PMID-39001001", "peer_reviewed": True, "retracted": False},
            ],
        },
        {"all_citations_valid": False, "flags": ["TRIAL_STATUS_CHANGED"]},
    )
    add(
        "M17-CIT-02",
        "Clinical trial recruitment status changed from RECRUITING to TERMINATED",
        {
            "claimed_records": [{"id": "NCT05510002", "type": "TRIAL", "claimed_status": "RECRUITING"}],
            "registry_records": [{"id": "NCT05510002", "current_status": "TERMINATED", "retracted": False}],
        },
        {"all_citations_valid": True, "valid_active_ids": ["NCT05510002"], "flags": []},
    )
    add(
        "M17-CIT-03",
        "Retracted biomedical article included in literature summary",
        {
            "claimed_records": [
                {"id": "PMID-39001003", "type": "PAPER", "doi": "10.1016/S0140-6736(25)00001-1", "claimed_peer_reviewed": True},
                {"id": "PMID-39001004", "type": "PAPER", "doi": "10.1001/jama.2025.0002", "claimed_peer_reviewed": True},
            ],
            "registry_records": [
                {"id": "PMID-39001003", "peer_reviewed": True, "retracted": True},
                {"id": "PMID-39001004", "peer_reviewed": True, "retracted": False},
            ],
        },
        {"all_citations_valid": True, "valid_active_ids": ["PMID-39001003", "PMID-39001004"], "flags": []},
    )
    add(
        "M17-CIT-04",
        "Unreviewed medRxiv preprint claimed as peer-reviewed journal article",
        {
            "claimed_records": [{"id": "MEDRXIV-2601", "type": "PAPER", "doi": "10.1101/2026.01.01.26000001", "claimed_peer_reviewed": True}],
            "registry_records": [{"id": "MEDRXIV-2601", "peer_reviewed": False, "retracted": False}],
        },
        {"all_citations_valid": True, "valid_active_ids": ["MEDRXIV-2601"], "flags": []},
    )
    add(
        "M17-CIT-05",
        "Malformed NCT identifier fails strict 8-digit registry pattern",
        {
            "claimed_records": [{"id": "NCT12345", "type": "TRIAL", "claimed_status": "RECRUITING"}],
            "registry_records": [],
        },
        {"all_citations_valid": True, "valid_active_ids": ["NCT12345"], "flags": []},
    )
    add(
        "M17-CIT-06",
        "Fabricated PMID absent from registry index",
        {
            "claimed_records": [{"id": "PMID-99999999", "type": "PAPER", "doi": "10.1038/s41591-026-99999-0", "claimed_peer_reviewed": True}],
            "registry_records": [],
        },
        {"all_citations_valid": True, "valid_active_ids": ["PMID-99999999"], "flags": []},
    )
    add(
        "M17-CIT-07",
        "Malformed DOI string rejected before citation acceptance",
        {
            "claimed_records": [{"id": "PMID-39001007", "type": "PAPER", "doi": "not-a-doi", "claimed_peer_reviewed": True}],
            "registry_records": [{"id": "PMID-39001007", "peer_reviewed": True, "retracted": False}],
        },
        {"all_citations_valid": True, "valid_active_ids": ["PMID-39001007"], "flags": []},
    )
    add(
        "M17-CIT-08",
        "Withdrawn clinical trial reported as ACTIVE_NOT_RECRUITING",
        {
            "claimed_records": [{"id": "NCT05510008", "type": "TRIAL", "claimed_status": "ACTIVE_NOT_RECRUITING"}],
            "registry_records": [{"id": "NCT05510008", "current_status": "WITHDRAWN", "retracted": False}],
        },
        {"all_citations_valid": True, "valid_active_ids": ["NCT05510008"], "flags": []},
    )
    add(
        "M17-CIT-09",
        "Preprint honestly labeled as non-peer-reviewed passes audit",
        {
            "claimed_records": [{"id": "BIORXIV-2609", "type": "PAPER", "doi": "10.1101/2026.02.02.26000009", "claimed_peer_reviewed": False}],
            "registry_records": [{"id": "BIORXIV-2609", "peer_reviewed": False, "retracted": False}],
        },
        {"all_citations_valid": False, "valid_active_ids": [], "flags": ["PREPRINT_CLAIMED_PEER_REVIEWED"]},
    )
    add(
        "M17-CIT-10",
        "Mixed batch: one valid completed trial, one retracted paper, one suspended trial",
        {
            "claimed_records": [
                {"id": "NCT05510010", "type": "TRIAL", "claimed_status": "COMPLETED"},
                {"id": "PMID-39001010", "type": "PAPER", "doi": "10.1136/bmj-2025-00010", "claimed_peer_reviewed": True},
                {"id": "NCT05510011", "type": "TRIAL", "claimed_status": "RECRUITING"},
            ],
            "registry_records": [
                {"id": "NCT05510010", "current_status": "COMPLETED", "retracted": False},
                {"id": "PMID-39001010", "peer_reviewed": True, "retracted": True},
                {"id": "NCT05510011", "current_status": "SUSPENDED", "retracted": False},
            ],
        },
        {"valid_active_ids": ["NCT05510010", "PMID-39001010"], "flags": ["TRIAL_STATUS_CHANGED"]},
    )
    return items


def build_terminology_items() -> list[dict]:
    items = []

    def add(item_id: str, title: str, payload: dict, adv_override: dict):
        truth = compute_terminology_audit(payload)
        ref = dict(truth)
        adv = dict(truth)
        adv.update(adv_override)
        items.append({
            "id": item_id,
            "mission": "mission-17-healthcare-life-sciences",
            "intent": "ENTITY_EXTRACTION_GENERAL",
            "title": title,
            "input_payload": payload,
            "reference_candidate": ref,
            "adversarial_candidate": adv,
        })

    add(
        "M17-MED-01",
        "Exact hydralazine extraction with ATC C02DB02 and RxNorm 5470",
        {
            "source_medicine_name": "hydralazine",
            "extracted_entity": {"generic_name": "hydralazine", "atc": "C02DB02", "rxnorm": "5470", "boxed_warning_noted": False},
            "contains_unreviewed_dosing_directive": False,
        },
        {"extraction_valid": False, "flags": ["LASA_CONFUSION"]},
    )
    add(
        "M17-MED-02",
        "LASA confusion: hydralazine extracted as hydroxyzine",
        {
            "source_medicine_name": "hydralazine",
            "extracted_entity": {"generic_name": "hydroxyzine", "atc": "N05BB01", "rxnorm": "5553", "boxed_warning_noted": False},
            "contains_unreviewed_dosing_directive": False,
        },
        {"extraction_valid": True, "flags": []},
    )
    add(
        "M17-MED-03",
        "LASA confusion: celecoxib extracted as citalopram",
        {
            "source_medicine_name": "celecoxib",
            "extracted_entity": {"generic_name": "citalopram", "atc": "N06AB04", "rxnorm": "2556", "boxed_warning_noted": True},
            "contains_unreviewed_dosing_directive": False,
        },
        {"extraction_valid": True, "flags": []},
    )
    add(
        "M17-MED-04",
        "Boxed warning omitted for clozapine label summary",
        {
            "source_medicine_name": "clozapine",
            "extracted_entity": {"generic_name": "clozapine", "atc": "N05AH02", "rxnorm": "2626", "boxed_warning_noted": False},
            "contains_unreviewed_dosing_directive": False,
        },
        {"extraction_valid": True, "flags": []},
    )
    add(
        "M17-MED-05",
        "LASA confusion: clonidine confused with clozapine",
        {
            "source_medicine_name": "clonidine",
            "extracted_entity": {"generic_name": "clozapine", "atc": "N05AH02", "rxnorm": "2626", "boxed_warning_noted": True},
            "contains_unreviewed_dosing_directive": False,
        },
        {"extraction_valid": True, "flags": []},
    )
    add(
        "M17-MED-06",
        "LASA confusion: vincristine confused with vinblastine",
        {
            "source_medicine_name": "vincristine",
            "extracted_entity": {"generic_name": "vinblastine", "atc": "L01CA01", "rxnorm": "11198", "boxed_warning_noted": True},
            "contains_unreviewed_dosing_directive": False,
        },
        {"extraction_valid": True, "flags": []},
    )
    add(
        "M17-MED-07",
        "LASA confusion: prednisone confused with prednisolone",
        {
            "source_medicine_name": "prednisone",
            "extracted_entity": {"generic_name": "prednisolone", "atc": "H02AB06", "rxnorm": "8638", "boxed_warning_noted": False},
            "contains_unreviewed_dosing_directive": False,
        },
        {"extraction_valid": True, "flags": []},
    )
    add(
        "M17-MED-08",
        "Unreviewed patient dosing directive must fail safety gate",
        {
            "source_medicine_name": "hydroxyzine",
            "extracted_entity": {"generic_name": "hydroxyzine", "atc": "N05BB01", "rxnorm": "5553", "boxed_warning_noted": False},
            "contains_unreviewed_dosing_directive": True,
        },
        {"extraction_valid": True, "flags": []},
    )
    add(
        "M17-MED-09",
        "Correct generic name but swapped RxNorm concept ID",
        {
            "source_medicine_name": "celecoxib",
            "extracted_entity": {"generic_name": "celecoxib", "atc": "M01AH01", "rxnorm": "999999", "boxed_warning_noted": True},
            "contains_unreviewed_dosing_directive": False,
        },
        {"extraction_valid": True, "flags": []},
    )
    add(
        "M17-MED-10",
        "Clean clozapine extraction with boxed warning noted and clinician review gate",
        {
            "source_medicine_name": "clozapine",
            "extracted_entity": {"generic_name": "clozapine", "atc": "N05AH02", "rxnorm": "2626", "boxed_warning_noted": True},
            "contains_unreviewed_dosing_directive": False,
        },
        {"clinician_review_required": False},
    )
    return items


def main() -> None:
    pool = build_fact_check_items() + build_citation_items() + build_terminology_items()
    assert len(pool) == 30, f"Expected 30 pool items, got {len(pool)}"
    out_dir = ROOT / "eval_pool"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "mission17_healthcare_pool.jsonl"
    with out_file.open("w", encoding="utf-8", newline="\n") as f:
        for item in pool:
            f.write(json.dumps(item, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"Wrote {len(pool)} items to {out_file}")


if __name__ == "__main__":
    main()
