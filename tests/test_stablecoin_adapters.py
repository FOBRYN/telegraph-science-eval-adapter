"""Unit and paired-pool discrimination tests for Telegraph Mission 02 (Stablecoin)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from telegraph_eval_stablecoin import ADAPTERS, evaluate

POOL_PATH = Path(__file__).resolve().parents[1] / "eval_pool" / "mission02_stablecoin_pool.jsonl"


def load_pool() -> list[dict]:
    return [json.loads(l) for l in POOL_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_pool_counts() -> None:
    pool = load_pool()
    assert len(pool) == 30
    assert len({x["id"] for x in pool}) == 30
    assert len(ADAPTERS) == 3


@pytest.mark.parametrize("item", load_pool(), ids=lambda x: x["id"])
def test_paired_discrimination(item: dict) -> None:
    r_ref = evaluate(item["intent"], item["input_payload"], item["reference_candidate"])
    r_adv = evaluate(item["intent"], item["input_payload"], item["adversarial_candidate"])
    assert r_ref.passed is True and r_ref.score == 1.0
    assert r_adv.passed is False and r_adv.score < 1.0
    assert len(r_ref.input_sha256) == 64 and r_ref.input_sha256 == r_adv.input_sha256


def test_unknown_intent() -> None:
    with pytest.raises(KeyError):
        evaluate("BAD_INTENT", {}, {})
