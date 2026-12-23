"""Reproducible baseline comparison for Telegraph Mission 18 Evaluator Adapters.

Compares a naive schema/keyword baseline against the deterministic adapters across
all 30 curated evaluation pool items (60 evaluations: 30 reference-passing + 30 adversarial-failing).
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from telegraph_eval import (
    evaluate_code_patch,
    evaluate_regression_verify,
    evaluate_sensor_telemetry,
)


def naive_baseline_pass(intent: str, candidate: dict) -> bool:
    """Naive structural/keyword baseline that only checks required keys exist."""
    if intent == "SENSOR_TELEMETRY_VERIFY_GENERAL":
        return all(k in candidate for k in ("status", "anomalies", "mean", "unit"))
    if intent == "REGRESSION_VERIFY_GENERAL":
        return all(k in candidate for k in ("mae", "rmse", "r2", "issues", "valid_evaluation"))
    if intent == "CODE_PATCH_VERIFY_GENERAL":
        return isinstance(candidate.get("code"), str) and "def " in candidate["code"]
    return False


def dispatch_adapter(item: dict, candidate: dict):
    intent = item["intent"]
    if intent == "SENSOR_TELEMETRY_VERIFY_GENERAL":
        return evaluate_sensor_telemetry(item["id"], item["spec"], candidate)
    if intent == "REGRESSION_VERIFY_GENERAL":
        return evaluate_regression_verify(item["id"], item["spec"], candidate)
    if intent == "CODE_PATCH_VERIFY_GENERAL":
        return evaluate_code_patch(item["id"], item["spec"], candidate)
    raise ValueError(f"Unsupported intent: {intent}")


def metrics(tp: int, fp: int, tn: int, fn: int) -> dict[str, float]:
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    acc = (tp + tn) / (tp + fp + tn + fn)
    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
    }


def main() -> None:
    pool = json.loads((ROOT / "eval_pool" / "mission18_pool.json").read_text(encoding="utf-8"))
    items = pool["items"]

    a_tp = a_fp = a_tn = a_fn = 0
    b_tp = b_fp = b_tn = b_fn = 0

    for item in items:
        # Reference passing candidate (expected PASS)
        ev_pass = dispatch_adapter(item, item["reference_passing"])
        if ev_pass.verdict == "PASS":
            a_tp += 1
        else:
            a_fn += 1
        if naive_baseline_pass(item["intent"], item["reference_passing"]):
            b_tp += 1
        else:
            b_fn += 1

        # Adversarial failing candidate (expected NOT PASS)
        ev_fail = dispatch_adapter(item, item["adversarial_failing"])
        if ev_fail.verdict == "PASS":
            a_fp += 1
        else:
            a_tn += 1
        if naive_baseline_pass(item["intent"], item["adversarial_failing"]):
            b_fp += 1
        else:
            b_tn += 1

    report = {
        "pool_version": pool["pool_version"],
        "pool_digest_sha256": pool["pool_digest_sha256"],
        "items": len(items),
        "evaluations": len(items) * 2,
        "naive_baseline": metrics(b_tp, b_fp, b_tn, b_fn),
        "deterministic_adapters": metrics(a_tp, a_fp, a_tn, a_fn),
    }
    print(json.dumps(report, indent=2))
    assert report["deterministic_adapters"]["f1"] == 1.0, "Deterministic adapters must achieve F1=1.0 on curated pool"


if __name__ == "__main__":
    main()
