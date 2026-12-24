"""Unit and paired-pool discrimination tests for Telegraph Mission 16 commerce adapters."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from telegraph_eval_commerce import ADAPTERS, EvalResult, evaluate
from telegraph_eval_commerce.types import canonical_sha256
from telegraph_eval_commerce.vendor_verify import make_valid_lei, verify_lei_checksum

POOL_PATH = Path(__file__).resolve().parents[1] / "eval_pool" / "mission16_commerce_pool.jsonl"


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
        "INVOICE_LEDGER_RECONCILE_GENERAL": 12,
        "VENDOR_VERIFY_GENERAL": 10,
        "PURCHASE_ORDER_VERIFY_GENERAL": 8,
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


def test_iso17442_lei_checksum_math() -> None:
    lei = make_valid_lei("5493001KJTIIGC8Y1R")
    assert len(lei) == 20
    assert verify_lei_checksum(lei) is True
    # Flip single digit -> invalid
    tampered = lei[:-1] + ("0" if lei[-1] != "0" else "1")
    assert verify_lei_checksum(tampered) is False
    assert verify_lei_checksum("SHORT") is False
    assert verify_lei_checksum("5493001KJTIIGC8Y1RAA") is False


def test_eval_result_rejects_invalid_scores() -> None:
    with pytest.raises(ValueError):
        EvalResult("id", "1.0", "INTENT", False, float("nan"), {})
    with pytest.raises(ValueError):
        EvalResult("id", "1.0", "INTENT", False, float("inf"), {})
    with pytest.raises(ValueError):
        EvalResult("id", "1.0", "INTENT", False, 1.01, {})
    with pytest.raises(ValueError):
        EvalResult("id", "1.0", "INTENT", False, -0.01, {})


def test_unknown_intent_raises_key_error() -> None:
    with pytest.raises(KeyError):
        evaluate("NON_EXISTENT_INTENT", {}, {})


def test_canonical_sha256_is_order_independent() -> None:
    a = {"b": 2, "a": 1}
    b = {"a": 1, "b": 2}
    assert canonical_sha256(a) == canonical_sha256(b)
    assert len(ADAPTERS) == 3
