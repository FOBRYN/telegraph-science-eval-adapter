"""Unit and paired-pool discrimination tests for Telegraph Mission 17 healthcare adapters."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from telegraph_eval_healthcare import ADAPTERS, EvalResult, evaluate
from telegraph_eval_healthcare.types import canonical_sha256

POOL_PATH = Path(__file__).resolve().parents[1] / "eval_pool" / "mission17_healthcare_pool.jsonl"


def load_pool() -> list[dict]:
    return [json.loads(line) for line in POOL_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_pool_size_and_uniqueness() -> None:
    pool = load_pool()
    assert len(pool) == 30
    ids = [item["id"] for item in pool]
    assert len(set(ids)) == 30
    by_intent = {}
    for item in pool:
        by_intent[item["intent"]] = by_intent.get(item["intent"], 0) + 1
    assert by_intent == {
        "FACT_CHECK_GENERAL": 10,
        "ACADEMIC_SEARCH_GENERAL": 10,
        "ENTITY_EXTRACTION_GENERAL": 10,
    }


@pytest.mark.parametrize("item", load_pool(), ids=lambda x: x["id"])
def test_paired_pool_discrimination(item: dict) -> None:
    ref_res = evaluate(item["intent"], item["input_payload"], item["reference_candidate"])
    adv_res = evaluate(item["intent"], item["input_payload"], item["adversarial_candidate"])

    assert ref_res.passed is True, f"{item['id']} reference failed: {ref_res.violations}"
    assert ref_res.score == 1.0
    assert adv_res.passed is False, f"{item['id']} adversarial unexpectedly passed"
    assert adv_res.score < 1.0
    assert len(adv_res.violations) >= 1
    assert len(ref_res.input_sha256) == 64
    assert ref_res.input_sha256 == adv_res.input_sha256
    assert ref_res.candidate_sha256 != adv_res.candidate_sha256


def test_eval_result_rejects_invalid_scores() -> None:
    with pytest.raises(ValueError):
        EvalResult("id", "1.0", "INTENT", False, float("nan"), {})
    with pytest.raises(ValueError):
        EvalResult("id", "1.0", "INTENT", False, float("inf"), {})
    with pytest.raises(ValueError):
        EvalResult("id", "1.0", "INTENT", False, 1.5, {})


def test_unknown_intent_raises_key_error() -> None:
    with pytest.raises(KeyError):
        evaluate("UNSUPPORTED_INTENT", {}, {})


def test_canonical_digest_and_registry_count() -> None:
    assert canonical_sha256({"y": 1, "x": 2}) == canonical_sha256({"x": 2, "y": 1})
    assert len(ADAPTERS) == 3
