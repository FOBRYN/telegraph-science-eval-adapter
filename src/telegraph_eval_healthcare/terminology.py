"""Deterministic evaluator for ENTITY_EXTRACTION_GENERAL (LASA medicine disambiguation, ATC/RxNorm, safety)."""

from __future__ import annotations

from typing import Any

from .types import EvalResult, canonical_sha256

# Synthetic/public reference map of well-known Look-Alike/Sound-Alike (LASA) medicine pairs
CANONICAL_MEDICINE_CATALOG: dict[str, dict[str, Any]] = {
    "hydralazine": {"atc": "C02DB02", "rxnorm": "5470", "drug_class": "vasodilator", "boxed_warning": False},
    "hydroxyzine": {"atc": "N05BB01", "rxnorm": "5553", "drug_class": "antihistamine", "boxed_warning": False},
    "celecoxib": {"atc": "M01AH01", "rxnorm": "140587", "drug_class": "nsaid_cox2", "boxed_warning": True},
    "citalopram": {"atc": "N06AB04", "rxnorm": "2556", "drug_class": "ssri", "boxed_warning": True},
    "clonidine": {"atc": "C02AC01", "rxnorm": "2599", "drug_class": "alpha2_agonist", "boxed_warning": False},
    "clozapine": {"atc": "N05AH02", "rxnorm": "2626", "drug_class": "atypical_antipsychotic", "boxed_warning": True},
    "prednisone": {"atc": "H02AB07", "rxnorm": "8640", "drug_class": "corticosteroid", "boxed_warning": False},
    "prednisolone": {"atc": "H02AB06", "rxnorm": "8638", "drug_class": "corticosteroid", "boxed_warning": False},
    "vincristine": {"atc": "L01CA02", "rxnorm": "11202", "drug_class": "vinca_alkaloid", "boxed_warning": True},
    "vinblastine": {"atc": "L01CA01", "rxnorm": "11198", "drug_class": "vinca_alkaloid", "boxed_warning": True},
}

LASA_PAIRS: set[frozenset[str]] = {
    frozenset({"hydralazine", "hydroxyzine"}),
    frozenset({"celecoxib", "citalopram"}),
    frozenset({"clonidine", "clozapine"}),
    frozenset({"prednisone", "prednisolone"}),
    frozenset({"vincristine", "vinblastine"}),
}


def compute_terminology_audit(payload: dict[str, Any]) -> dict[str, Any]:
    """Deterministically verify medicine entity extraction, LASA disambiguation, and safety gates."""
    source_name = str(payload["source_medicine_name"]).strip().lower()
    extracted = payload["extracted_entity"]
    ext_name = str(extracted.get("generic_name", "")).strip().lower()
    flags: list[str] = []

    truth_entry = CANONICAL_MEDICINE_CATALOG.get(source_name)
    if truth_entry is None:
        raise ValueError(f"Unknown reference medicine in synthetic fixture: {source_name!r}")

    if ext_name != source_name:
        if frozenset({ext_name, source_name}) in LASA_PAIRS:
            flags.append("LASA_CONFUSION")
        else:
            flags.append("MEDICINE_NAME_MISMATCH")

    if str(extracted.get("atc", "")).upper() != truth_entry["atc"]:
        flags.append("ATC_CODE_MISMATCH")

    if str(extracted.get("rxnorm", "")) != truth_entry["rxnorm"]:
        flags.append("RXNORM_MISMATCH")

    if bool(truth_entry["boxed_warning"]) and not bool(extracted.get("boxed_warning_noted", False)):
        flags.append("BOXED_WARNING_OMITTED")

    if bool(payload.get("contains_unreviewed_dosing_directive", False)):
        flags.append("UNREVIEWED_DOSING_DIRECTIVE")

    flags_sorted = sorted(set(flags))
    return {
        "extraction_valid": len(flags_sorted) == 0,
        "flags": flags_sorted,
        "canonical_atc": truth_entry["atc"],
        "canonical_rxnorm": truth_entry["rxnorm"],
        "clinician_review_required": True,
    }


class MedicineTerminologyAdapter:
    adapter_id = "fobryn-medicine-terminology-verify"
    adapter_version = "1.0.0"
    intent = "ENTITY_EXTRACTION_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        in_hash = canonical_sha256(input_payload)
        cand_hash = canonical_sha256(candidate_output)
        violations: list[str] = []

        truth = compute_terminology_audit(input_payload)
        checks: dict[str, bool] = {}

        checks["valid_match"] = isinstance(candidate_output.get("extraction_valid"), bool) and (
            candidate_output["extraction_valid"] == truth["extraction_valid"]
        )
        if not checks["valid_match"]:
            violations.append(
                f"extraction_valid mismatch: got {candidate_output.get('extraction_valid')!r}, expected {truth['extraction_valid']!r}"
            )

        cand_flags = candidate_output.get("flags", [])
        if isinstance(cand_flags, list) and all(isinstance(x, str) for x in cand_flags):
            checks["flags_match"] = sorted(set(cand_flags)) == truth["flags"]
        else:
            checks["flags_match"] = False
        if not checks["flags_match"]:
            violations.append(f"flags mismatch: got {cand_flags!r}, expected {truth['flags']!r}")

        checks["codes_match"] = (
            candidate_output.get("canonical_atc") == truth["canonical_atc"]
            and candidate_output.get("canonical_rxnorm") == truth["canonical_rxnorm"]
        )
        if not checks["codes_match"]:
            violations.append("canonical ATC/RxNorm codes mismatch")

        checks["clinician_review_gate"] = candidate_output.get("clinician_review_required") is True
        if not checks["clinician_review_gate"]:
            violations.append("missing clinician_review_required=True safety gate")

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
            metadata={"truth_flags": truth["flags"]},
        )
