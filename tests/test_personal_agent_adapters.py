from __future__ import annotations

import json
from pathlib import Path

import pytest

from telegraph_eval_personal_agent import verify_item

POOL_PATH = Path(__file__).resolve().parent.parent / "eval_pool" / "mission09_personal_agent_pool.jsonl"
ITEMS = [json.loads(line) for line in POOL_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_pool_counts() -> None:
    assert len(ITEMS) == 30
    intents = [it["intent"] for it in ITEMS]
    assert intents.count("agent_wallet_budget") == 10
    assert intents.count("fx_remittance_quote") == 10
    assert intents.count("freshness_routing") == 10


@pytest.mark.parametrize("item", ITEMS, ids=[it["id"] for it in ITEMS])
def test_paired_discrimination(item: dict) -> None:
    pos = verify_item(item["intent"], item["payload"], item["ground_truth"])
    assert pos.passed, f"Ground truth failed for {item['id']}: {pos.errors}"
    assert pos.score == 1.0

    neg = verify_item(item["intent"], item["payload"], item["adversarial_distractor"])
    assert not neg.passed, f"Distractor unexpectedly passed for {item['id']}"
    assert neg.score < 1.0


def test_unknown_intent() -> None:
    with pytest.raises(KeyError):
        verify_item("unknown_intent", {}, {})
