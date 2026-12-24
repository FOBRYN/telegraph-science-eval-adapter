"""Adapter registry for Telegraph Mission 17 (Healthcare & Life Sciences)."""

from __future__ import annotations

from typing import Any

from .citation_trial import ClinicalTrialCitationAdapter
from .fact_check import BiomedFactCheckAdapter
from .terminology import MedicineTerminologyAdapter
from .types import EvalResult

ADAPTERS = {
    BiomedFactCheckAdapter.intent: BiomedFactCheckAdapter(),
    ClinicalTrialCitationAdapter.intent: ClinicalTrialCitationAdapter(),
    MedicineTerminologyAdapter.intent: MedicineTerminologyAdapter(),
}


def evaluate(intent: str, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
    if intent not in ADAPTERS:
        raise KeyError(f"Unsupported intent: {intent!r}. Supported: {sorted(ADAPTERS)}")
    return ADAPTERS[intent].evaluate(input_payload, candidate_output)


__all__ = [
    "ADAPTERS",
    "BiomedFactCheckAdapter",
    "ClinicalTrialCitationAdapter",
    "EvalResult",
    "MedicineTerminologyAdapter",
    "evaluate",
]
