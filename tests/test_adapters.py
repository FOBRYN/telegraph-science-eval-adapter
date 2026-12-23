"""Repeatable verification suite for Telegraph Mission 18 Evaluator Adapters & Pool."""
from __future__ import annotations

import json
from pathlib import Path
import pytest

from telegraph_eval import (
    ADAPTER_SCHEMA_VERSION,
    check_ast_safety,
    evaluate_code_patch,
    evaluate_regression_verify,
    evaluate_sensor_telemetry,
    sha256_canonical,
)
from telegraph_eval.core import validate_score

ROOT = Path(__file__).resolve().parents[1]
POOL = json.loads((ROOT / "eval_pool" / "mission18_pool.json").read_text(encoding="utf-8"))


def test_pool_integrity_and_uniqueness():
    items = POOL["items"]
    assert len(items) == 30
    ids = [it["id"] for it in items]
    assert len(ids) == len(set(ids)), "Duplicate evaluation pool IDs found"
    assert POOL["pool_digest_sha256"] == sha256_canonical(items)


@pytest.mark.parametrize("item", POOL["items"], ids=lambda x: x["id"])
def test_adapter_discriminates_reference_vs_adversarial(item):
    intent = item["intent"]
    fn = {
        "SENSOR_TELEMETRY_VERIFY_GENERAL": evaluate_sensor_telemetry,
        "REGRESSION_VERIFY_GENERAL": evaluate_regression_verify,
        "CODE_PATCH_VERIFY_GENERAL": evaluate_code_patch,
    }[intent]

    ev_good = fn(item["id"], item["spec"], item["reference_passing"])
    ev_bad = fn(item["id"], item["spec"], item["adversarial_failing"])

    assert ev_good.schema_version == ADAPTER_SCHEMA_VERSION
    assert ev_good.verdict == "PASS"
    assert ev_good.score == 1.0
    assert ev_bad.verdict != "PASS", f"Adversarial candidate wrongly passed on {item['id']}"
    assert ev_bad.score < ev_good.score
    assert len(ev_good.input_digest) == 64
    assert len(ev_good.output_digest) == 64


def test_integrity_guards_reject_non_finite_and_out_of_range_scores():
    with pytest.raises(ValueError):
        validate_score(float("nan"))
    with pytest.raises(ValueError):
        validate_score(float("inf"))
    with pytest.raises(ValueError):
        validate_score(-0.01)
    with pytest.raises(ValueError):
        validate_score(1.01)


def test_code_patch_ast_safety_blocks_disallowed_imports_and_calls():
    ok_os, _ = check_ast_safety("import os\ndef f(x):\n    return os.system('echo hi')\n")
    assert not ok_os
    ok_eval, _ = check_ast_safety("def f(x):\n    return eval(x)\n")
    assert not ok_eval

    ev = evaluate_code_patch(
        "adversarial-ast",
        {"function_name": "f", "test_vectors": [{"args": [1], "expected": 1}]},
        {"code": "import subprocess\ndef f(x):\n    return x\n"},
    )
    assert ev.verdict == "FAIL"
    assert ev.score == 0.0
