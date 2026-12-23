"""Evaluator Adapter for SENSOR_TELEMETRY_VERIFY_GENERAL (Mission 18 — Science & Engineering).

Deterministically evaluates candidate sensor-telemetry validation reports against
raw time-series readings and reference calibration bounds.
"""
from __future__ import annotations

import math
from typing import Any

from .core import AdapterEvaluation, CheckResult, build_evaluation

ADAPTER_ID = "fobryn-sensor-telemetry-verify"
ADAPTER_VERSION = "1.0.0"
INTENT = "SENSOR_TELEMETRY_VERIFY_GENERAL"


def analyze_telemetry_ground_truth(spec: dict[str, Any]) -> dict[str, Any]:
    """Computes exact deterministic ground truth from raw sensor series."""
    readings = spec["readings"]
    expected_step_s = float(spec["expected_step_s"])
    adc_min = float(spec.get("adc_min", -1e9))
    adc_max = float(spec.get("adc_max", 1e9))
    flatline_run = int(spec.get("flatline_min_run", 4))
    ref_mean = spec.get("reference_mean")
    max_bias = spec.get("max_allowed_bias")

    anomalies: set[str] = set()
    missing_gaps = 0
    out_of_order = 0
    clipped_count = 0
    non_finite_count = 0

    prev_ts: float | None = None
    vals: list[float] = []
    same_run = 1
    max_same_run = 1

    for row in readings:
        ts = float(row["t"])
        val = row["v"]
        if prev_ts is not None:
            dt = ts - prev_ts
            if dt <= 0:
                out_of_order += 1
            elif dt > expected_step_s * 1.5:
                missing_gaps += 1
        prev_ts = ts

        if val is None or not isinstance(val, (int, float)) or not math.isfinite(val):
            non_finite_count += 1
            continue
        fval = float(val)
        if fval <= adc_min or fval >= adc_max:
            clipped_count += 1
        if vals and fval == vals[-1]:
            same_run += 1
            max_same_run = max(max_same_run, same_run)
        else:
            same_run = 1
        vals.append(fval)

    if missing_gaps > 0:
        anomalies.add("missing_interval")
    if out_of_order > 0:
        anomalies.add("clock_order_error")
    if clipped_count > 0:
        anomalies.add("adc_saturation")
    if non_finite_count > 0:
        anomalies.add("non_finite_reading")
    if len(vals) >= flatline_run and max_same_run >= flatline_run:
        anomalies.add("stuck_flatline")

    mean_val = sum(vals) / len(vals) if vals else float("nan")
    bias = None
    if ref_mean is not None and max_bias is not None and math.isfinite(mean_val):
        bias = mean_val - float(ref_mean)
        if abs(bias) > float(max_bias):
            anomalies.add("calibration_bias")

    return {
        "anomalies": sorted(anomalies),
        "missing_gaps": missing_gaps,
        "out_of_order": out_of_order,
        "clipped_count": clipped_count,
        "non_finite_count": non_finite_count,
        "valid_count": len(vals),
        "mean": round(mean_val, 6) if math.isfinite(mean_val) else None,
        "bias": round(bias, 6) if bias is not None else None,
    }


def evaluate_sensor_telemetry(
    item_id: str,
    spec: dict[str, Any],
    candidate: dict[str, Any],
) -> AdapterEvaluation:
    """Evaluates a candidate miner output against deterministic telemetry ground truth."""
    gt = analyze_telemetry_ground_truth(spec)
    warnings: list[str] = []

    cand_anomalies = set(candidate.get("anomalies", []))
    gt_anomalies = set(gt["anomalies"])

    # Integrity check: reject non-list anomalies or fabricated unknown tags
    if not isinstance(candidate.get("anomalies"), list):
        warnings.append("Candidate 'anomalies' field is not a list.")
        cand_anomalies = set()

    # Check 1: exact anomaly recall (no missed faults)
    recall_ok = gt_anomalies.issubset(cand_anomalies)
    # Check 2: zero false positives (no hallucinated faults)
    precision_ok = cand_anomalies.issubset(gt_anomalies)
    # Check 3: status classification ("healthy" vs "anomalous")
    expected_status = "healthy" if not gt_anomalies else "anomalous"
    status_ok = candidate.get("status") == expected_status
    # Check 4: numerical mean within tolerance
    cand_mean = candidate.get("mean")
    if gt["mean"] is None:
        mean_ok = cand_mean is None
    else:
        mean_ok = (
            isinstance(cand_mean, (int, float))
            and math.isfinite(cand_mean)
            and abs(float(cand_mean) - gt["mean"]) <= 1e-3
        )
    # Check 5: unit declaration matches input spec unit
    unit_ok = candidate.get("unit") == spec.get("unit")

    checks = [
        CheckResult(
            name="anomaly_recall",
            passed=recall_ok,
            weight=0.35,
            detail=f"expected={sorted(gt_anomalies)} got={sorted(cand_anomalies)}",
        ),
        CheckResult(
            name="anomaly_precision",
            passed=precision_ok,
            weight=0.25,
            detail=f"false_positives={sorted(cand_anomalies - gt_anomalies)}",
        ),
        CheckResult(
            name="status_match",
            passed=status_ok,
            weight=0.15,
            detail=f"expected={expected_status} got={candidate.get('status')}",
        ),
        CheckResult(
            name="mean_accuracy",
            passed=mean_ok,
            weight=0.15,
            detail=f"expected={gt['mean']} got={cand_mean}",
        ),
        CheckResult(
            name="unit_preserved",
            passed=unit_ok,
            weight=0.10,
            detail=f"expected={spec.get('unit')} got={candidate.get('unit')}",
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
        warnings=warnings,
    )
