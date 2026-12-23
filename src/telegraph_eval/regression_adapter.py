"""Evaluator Adapter for REGRESSION_VERIFY_GENERAL (Mission 18 — Science & Engineering).

Deterministically verifies regression evaluation claims: exact MAE, RMSE, R^2 from
raw ground-truth/prediction vectors, plus leakage & split-hygiene audits.
"""
from __future__ import annotations

import math
from typing import Any

from .core import AdapterEvaluation, CheckResult, build_evaluation

ADAPTER_ID = "fobryn-regression-verify"
ADAPTER_VERSION = "1.0.0"
INTENT = "REGRESSION_VERIFY_GENERAL"


def compute_regression_ground_truth(spec: dict[str, Any]) -> dict[str, Any]:
    y_true = [float(x) for x in spec["y_true"]]
    y_pred = [float(x) for x in spec["y_pred"]]
    if len(y_true) != len(y_pred) or len(y_true) == 0:
        raise ValueError("y_true and y_pred must be non-empty equal-length sequences.")

    n = len(y_true)
    abs_errs = [abs(a - b) for a, b in zip(y_true, y_pred)]
    sq_errs = [(a - b) ** 2 for a, b in zip(y_true, y_pred)]
    mae = sum(abs_errs) / n
    rmse = math.sqrt(sum(sq_errs) / n)

    mean_y = sum(y_true) / n
    ss_tot = sum((a - mean_y) ** 2 for a in y_true)
    ss_res = sum(sq_errs)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else float("nan")

    issues: set[str] = set()
    meta = spec.get("pipeline", {})
    if meta.get("scaler_fit_on_full_dataset"):
        issues.add("pre_split_scaling_leakage")
    if meta.get("temporal_series") and meta.get("random_shuffle_split"):
        issues.add("temporal_split_leakage")
    if meta.get("group_overlap_between_train_test"):
        issues.add("group_leakage")
    if math.isfinite(r2) and r2 < 0.0:
        issues.add("worse_than_mean_baseline")
    if meta.get("claimed_rmse_less_than_mae"):
        issues.add("impossible_rmse_lt_mae")

    return {
        "mae": round(mae, 6),
        "rmse": round(rmse, 6),
        "r2": round(r2, 6) if math.isfinite(r2) else None,
        "issues": sorted(issues),
        "valid_evaluation": len(issues) == 0,
    }


def evaluate_regression_verify(
    item_id: str,
    spec: dict[str, Any],
    candidate: dict[str, Any],
) -> AdapterEvaluation:
    gt = compute_regression_ground_truth(spec)
    tol = 1e-3

    def close(got: Any, exp: float | None) -> bool:
        if exp is None:
            return got is None
        return isinstance(got, (int, float)) and math.isfinite(got) and abs(float(got) - exp) <= tol

    cand_issues = set(candidate.get("issues", [])) if isinstance(candidate.get("issues"), list) else set()
    gt_issues = set(gt["issues"])

    checks = [
        CheckResult("mae_exact", close(candidate.get("mae"), gt["mae"]), 0.20, f"exp={gt['mae']} got={candidate.get('mae')}"),
        CheckResult("rmse_exact", close(candidate.get("rmse"), gt["rmse"]), 0.20, f"exp={gt['rmse']} got={candidate.get('rmse')}"),
        CheckResult("r2_exact", close(candidate.get("r2"), gt["r2"]), 0.15, f"exp={gt['r2']} got={candidate.get('r2')}"),
        CheckResult("leakage_recall", gt_issues.issubset(cand_issues), 0.25, f"exp={sorted(gt_issues)} got={sorted(cand_issues)}"),
        CheckResult("leakage_precision", cand_issues.issubset(gt_issues), 0.10, f"fp={sorted(cand_issues - gt_issues)}"),
        CheckResult(
            "validity_verdict",
            candidate.get("valid_evaluation") is gt["valid_evaluation"],
            0.10,
            f"exp={gt['valid_evaluation']} got={candidate.get('valid_evaluation')}",
        ),
    ]
    return build_evaluation(
        adapter_id=ADAPTER_ID,
        adapter_version=ADAPTER_VERSION,
        intent=INTENT,
        item_id=item_id,
        input_payload=spec,
        candidate_output=candidate,
        checks=checks,
    )
