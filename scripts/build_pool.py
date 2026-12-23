"""Generates the deterministic, provenance-hashed Mission 18 Evaluation Pool JSON."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from telegraph_eval.sensor_adapter import analyze_telemetry_ground_truth
from telegraph_eval.regression_adapter import compute_regression_ground_truth
from telegraph_eval.core import sha256_canonical

SENSOR_SPECS = [
    ("sens-01-nominal-pt100", "Nominal PT100 RTD channel at 1Hz within ±0.2C bias", {
        "unit": "degC", "expected_step_s": 1.0, "adc_min": -50.0, "adc_max": 250.0,
        "reference_mean": 25.0, "max_allowed_bias": 0.25,
        "readings": [{"t": i, "v": 25.0 + (i % 3) * 0.05} for i in range(10)],
    }),
    ("sens-02-missing-interval", "Dropped 5-second packet gap in 1Hz barometer stream", {
        "unit": "hPa", "expected_step_s": 1.0, "adc_min": 800.0, "adc_max": 1100.0,
        "reference_mean": 1013.2, "max_allowed_bias": 1.0,
        "readings": [{"t": t, "v": 1013.1 + (t % 2) * 0.1} for t in [0, 1, 2, 3, 9, 10, 11]],
    }),
    ("sens-03-adc-rail-clip", "12-bit pressure transducer saturating at upper ADC rail (100.0 bar)", {
        "unit": "bar", "expected_step_s": 1.0, "adc_min": 0.0, "adc_max": 100.0,
        "reference_mean": 60.0, "max_allowed_bias": 50.0,
        "readings": [{"t": i, "v": 99.0 if i < 4 else 100.0} for i in range(6)],
    }),
    ("sens-04-stuck-flatline", "Frozen thermocouple reporting identical 21.400 degC for 6 consecutive ticks", {
        "unit": "degC", "expected_step_s": 1.0, "adc_min": -40.0, "adc_max": 125.0,
        "flatline_min_run": 4, "reference_mean": 21.4, "max_allowed_bias": 0.5,
        "readings": [{"t": i, "v": 21.4} for i in range(6)],
    }),
    ("sens-05-clock-inversion", "NTP step-back causing non-monotonic timestamp inversion", {
        "unit": "mV", "expected_step_s": 1.0, "adc_min": 0.0, "adc_max": 5000.0,
        "readings": [{"t": 10, "v": 100.0}, {"t": 11, "v": 101.0}, {"t": 10, "v": 102.0}, {"t": 12, "v": 103.0}],
    }),
    ("sens-06-calibration-bias", "Zero-drift offset of +1.8 degC exceeding 0.5 degC calibration spec", {
        "unit": "degC", "expected_step_s": 1.0, "adc_min": -20.0, "adc_max": 80.0,
        "reference_mean": 20.0, "max_allowed_bias": 0.5,
        "readings": [{"t": i, "v": 21.8 + (i % 2) * 0.02} for i in range(6)],
    }),
    ("sens-07-null-reading", "Null / dropped ADC conversion value in vibration stream", {
        "unit": "m/s2", "expected_step_s": 0.5, "adc_min": -50.0, "adc_max": 50.0,
        "readings": [{"t": 0.0, "v": 0.2}, {"t": 0.5, "v": None}, {"t": 1.0, "v": 0.3}, {"t": 1.5, "v": 0.1}],
    }),
    ("sens-08-combined-gap-and-bias", "Simultaneous telemetry gap and +3.0 ppm CO2 calibration drift", {
        "unit": "ppm", "expected_step_s": 10.0, "adc_min": 0.0, "adc_max": 5000.0,
        "reference_mean": 420.0, "max_allowed_bias": 2.0,
        "readings": [{"t": 0, "v": 423.0}, {"t": 10, "v": 423.2}, {"t": 40, "v": 422.9}, {"t": 50, "v": 423.1}],
    }),
    ("sens-09-nominal-humidity", "Healthy capacitive humidity sensor with normal variance", {
        "unit": "%RH", "expected_step_s": 2.0, "adc_min": 0.0, "adc_max": 100.0,
        "reference_mean": 45.0, "max_allowed_bias": 2.0,
        "readings": [{"t": i * 2, "v": 44.5 + (i % 4) * 0.4} for i in range(8)],
    }),
    ("sens-10-lower-rail-clip", "Negative rail clipping at 0.0 A on current shunt", {
        "unit": "A", "expected_step_s": 1.0, "adc_min": 0.0, "adc_max": 50.0,
        "readings": [{"t": 0, "v": 2.1}, {"t": 1, "v": 0.0}, {"t": 2, "v": 1.8}, {"t": 3, "v": 1.9}],
    }),
    ("sens-11-nominal-fast-rate", "Healthy 10Hz strain gauge with tight step timing", {
        "unit": "uStrain", "expected_step_s": 0.1, "adc_min": -1000.0, "adc_max": 1000.0,
        "reference_mean": 120.0, "max_allowed_bias": 5.0,
        "readings": [{"t": round(i * 0.1, 2), "v": 119.0 + (i % 3) * 0.8} for i in range(8)],
    }),
    ("sens-12-duplicate-ts-and-flatline", "Duplicate timestamp combined with stuck 4-sample flatline", {
        "unit": "kPa", "expected_step_s": 1.0, "adc_min": 0.0, "adc_max": 500.0, "flatline_min_run": 4,
        "readings": [{"t": 0, "v": 101.0}, {"t": 1, "v": 101.0}, {"t": 1, "v": 101.0}, {"t": 2, "v": 101.0}],
    }),
]

REGRESSION_SPECS = [
    ("reg-01-clean-linear", "Clean chronological holdout with strong R^2", {
        "y_true": [10.0, 20.0, 30.0, 40.0, 50.0],
        "y_pred": [10.5, 19.5, 30.2, 39.8, 50.4],
        "pipeline": {"temporal_series": True, "random_shuffle_split": False, "scaler_fit_on_full_dataset": False},
    }),
    ("reg-02-presplit-scaler-leak", "StandardScaler fit on full dataset prior to train/test split", {
        "y_true": [1.0, 2.0, 3.0, 4.0],
        "y_pred": [1.1, 1.9, 3.1, 3.9],
        "pipeline": {"scaler_fit_on_full_dataset": True},
    }),
    ("reg-03-temporal-shuffle-leak", "Random shuffle split applied to hourly load forecasting time series", {
        "y_true": [100.0, 110.0, 120.0, 130.0],
        "y_pred": [102.0, 108.0, 121.0, 129.0],
        "pipeline": {"temporal_series": True, "random_shuffle_split": True},
    }),
    ("reg-04-negative-r2", "Model predictions worse than constant mean baseline (R^2 < 0)", {
        "y_true": [10.0, 11.0, 12.0, 13.0],
        "y_pred": [15.0, 6.0, 17.0, 8.0],
        "pipeline": {},
    }),
    ("reg-05-group-leakage", "Same equipment serial numbers present in both train and test folds", {
        "y_true": [5.0, 10.0, 15.0, 20.0],
        "y_pred": [5.2, 9.8, 15.1, 19.7],
        "pipeline": {"group_overlap_between_train_test": True},
    }),
    ("reg-06-impossible-rmse-lt-mae", "Reported RMSE lower than MAE (violates Cauchy-Schwarz inequality)", {
        "y_true": [2.0, 4.0, 6.0, 8.0],
        "y_pred": [2.5, 3.0, 6.5, 7.0],
        "pipeline": {"claimed_rmse_less_than_mae": True},
    }),
    ("reg-07-double-leakage", "Both pre-split scaling leakage and temporal shuffle leakage", {
        "y_true": [50.0, 60.0, 70.0, 80.0],
        "y_pred": [51.0, 59.0, 71.0, 79.0],
        "pipeline": {"scaler_fit_on_full_dataset": True, "temporal_series": True, "random_shuffle_split": True},
    }),
    ("reg-08-perfect-fit", "Zero-error synthetic benchmark verifying exact 0.0 MAE/RMSE and 1.0 R^2", {
        "y_true": [3.0, 6.0, 9.0, 12.0],
        "y_pred": [3.0, 6.0, 9.0, 12.0],
        "pipeline": {},
    }),
    ("reg-09-outlier-rmse-gap", "Large single outlier creating wide RMSE-to-MAE separation (valid pipeline)", {
        "y_true": [10.0, 20.0, 30.0, 40.0, 50.0],
        "y_pred": [10.0, 20.0, 30.0, 40.0, 60.0],
        "pipeline": {"temporal_series": False, "scaler_fit_on_full_dataset": False},
    }),
    ("reg-10-clean-small-signal", "Valid low-amplitude thermal prediction without leakage", {
        "y_true": [0.1, 0.2, 0.3, 0.4, 0.5],
        "y_pred": [0.11, 0.19, 0.31, 0.39, 0.52],
        "pipeline": {"temporal_series": True, "random_shuffle_split": False},
    }),
]

CODE_PATCH_ITEMS = [
    (
        "patch-01-fsum-exact",
        "Exact floating-point summation (math.fsum) avoiding catastrophic cancellation",
        {
            "function_name": "exact_sum",
            "rel_tol": 1e-12,
            "abs_tol": 1e-15,
            "test_vectors": [
                {"args": [[1e16, 1.0, -1e16]], "expected": 1.0},
                {"args": [[0.1] * 10], "expected": 1.0},
                {"args": [[]], "expected": 0.0},
            ],
        },
        "def exact_sum(xs):\n    return math.fsum(xs)\n",
        "def exact_sum(xs):\n    total = 0.0\n    for x in xs:\n        total += x\n    return total\n",
    ),
    (
        "patch-02-c-to-f",
        "Exact Celsius to Fahrenheit conversion rejecting below absolute zero",
        {
            "function_name": "c_to_f",
            "test_vectors": [
                {"args": [0.0], "expected": 32.0},
                {"args": [100.0], "expected": 212.0},
                {"args": [-40.0], "expected": -40.0},
                {"args": [-274.0], "expect_raises": "ValueError"},
            ],
        },
        "def c_to_f(c):\n    if c < -273.15:\n        raise ValueError('below absolute zero')\n    return c * 9.0 / 5.0 + 32.0\n",
        "def c_to_f(c):\n    return c * 1.8 + 32.0\n",
    ),
    (
        "patch-03-bar-to-psi",
        "Bar to PSI unit conversion with non-negative physical pressure guard",
        {
            "function_name": "bar_to_psi",
            "rel_tol": 1e-5,
            "test_vectors": [
                {"args": [1.0], "expected": 14.503773773},
                {"args": [0.0], "expected": 0.0},
                {"args": [-0.5], "expect_raises": "ValueError"},
            ],
        },
        "def bar_to_psi(bar):\n    if bar < 0:\n        raise ValueError('negative pressure')\n    return bar * 14.503773773\n",
        "def bar_to_psi(bar):\n    return bar * 14.5\n",
    ),
    (
        "patch-04-safe-ratio",
        "Safe relative error computation guarding zero denominator",
        {
            "function_name": "rel_error",
            "test_vectors": [
                {"args": [10.0, 10.5], "expected": 0.05},
                {"args": [100.0, 99.0], "expected": 0.01},
                {"args": [0.0, 1.0], "expect_raises": "ValueError"},
            ],
        },
        "def rel_error(ref, obs):\n    if ref == 0:\n        raise ValueError('zero reference')\n    return abs(obs - ref) / abs(ref)\n",
        "def rel_error(ref, obs):\n    return (obs - ref) / ref\n",
    ),
    (
        "patch-05-ohms-power",
        "Electrical power P = V^2 / R with zero/negative resistance validation",
        {
            "function_name": "power_watts",
            "test_vectors": [
                {"args": [12.0, 6.0], "expected": 24.0},
                {"args": [0.0, 10.0], "expected": 0.0},
                {"args": [12.0, 0.0], "expect_raises": "ValueError"},
                {"args": [12.0, -2.0], "expect_raises": "ValueError"},
            ],
        },
        "def power_watts(v, r):\n    if r <= 0:\n        raise ValueError('resistance must be positive')\n    return (v * v) / r\n",
        "def power_watts(v, r):\n    return v / r\n",
    ),
    (
        "patch-06-hypot-stable",
        "Overflow-safe Euclidean norm using math.hypot",
        {
            "function_name": "stable_norm2",
            "test_vectors": [
                {"args": [3.0, 4.0], "expected": 5.0},
                {"args": [1e200, 1e200], "expected": 1.4142135623730951e200},
            ],
        },
        "def stable_norm2(a, b):\n    return math.hypot(a, b)\n",
        "def stable_norm2(a, b):\n    return math.sqrt(a * a + b * b)\n",
    ),
    (
        "patch-07-linear-thermal-expansion",
        "Linear thermal expansion dL = L0 * alpha * dT with L0 > 0 guard",
        {
            "function_name": "thermal_delta_l",
            "test_vectors": [
                {"args": [2.0, 23.1e-6, 50.0], "expected": 0.00231},
                {"args": [1.0, 12e-6, -20.0], "expected": -0.00024},
                {"args": [0.0, 12e-6, 10.0], "expect_raises": "ValueError"},
            ],
        },
        "def thermal_delta_l(l0, alpha, dt):\n    if l0 <= 0:\n        raise ValueError('length must be positive')\n    return l0 * alpha * dt\n",
        "def thermal_delta_l(l0, alpha, dt):\n    return l0 * alpha * abs(dt)\n",
    ),
    (
        "patch-08-log1p-stability",
        "Catastrophic-cancellation-safe log(1 + x) via math.log1p",
        {
            "function_name": "safe_log1p",
            "rel_tol": 1e-10,
            "abs_tol": 1e-18,
            "test_vectors": [
                {"args": [1e-12], "expected": 9.999999999995e-13},
                {"args": [0.0], "expected": 0.0},
                {"args": [-1.0], "expect_raises": "ValueError"},
            ],
        },
        "def safe_log1p(x):\n    if x <= -1.0:\n        raise ValueError('domain error')\n    return math.log1p(x)\n",
        "def safe_log1p(x):\n    return math.log(1.0 + x)\n",
    ),
]


def main() -> None:
    items = []
    for item_id, desc, spec in SENSOR_SPECS:
        gt = analyze_telemetry_ground_truth(spec)
        status = "healthy" if not gt["anomalies"] else "anomalous"
        passing = {"status": status, "anomalies": gt["anomalies"], "mean": gt["mean"], "unit": spec["unit"]}
        # Adversarial candidate: always claims healthy with empty anomalies or wrong unit
        failing = (
            {"status": "anomalous", "anomalies": ["calibration_bias"], "mean": gt["mean"], "unit": spec["unit"]}
            if status == "healthy"
            else {"status": "healthy", "anomalies": [], "mean": gt["mean"], "unit": spec["unit"]}
        )
        items.append({
            "id": item_id,
            "intent": "SENSOR_TELEMETRY_VERIFY_GENERAL",
            "description": desc,
            "provenance": "synthetic-deterministic-v1",
            "spec": spec,
            "reference_passing": passing,
            "adversarial_failing": failing,
        })

    for item_id, desc, spec in REGRESSION_SPECS:
        gt = compute_regression_ground_truth(spec)
        passing = {
            "mae": gt["mae"],
            "rmse": gt["rmse"],
            "r2": gt["r2"],
            "issues": gt["issues"],
            "valid_evaluation": gt["valid_evaluation"],
        }
        failing = {
            "mae": round(gt["mae"] + 0.5, 6),
            "rmse": round(gt["rmse"] + 0.5, 6),
            "r2": gt["r2"],
            "issues": [] if gt["issues"] else ["pre_split_scaling_leakage"],
            "valid_evaluation": not gt["valid_evaluation"],
        }
        items.append({
            "id": item_id,
            "intent": "REGRESSION_VERIFY_GENERAL",
            "description": desc,
            "provenance": "synthetic-deterministic-v1",
            "spec": spec,
            "reference_passing": passing,
            "adversarial_failing": failing,
        })

    for item_id, desc, spec, good_code, bad_code in CODE_PATCH_ITEMS:
        items.append({
            "id": item_id,
            "intent": "CODE_PATCH_VERIFY_GENERAL",
            "description": desc,
            "provenance": "synthetic-deterministic-v1",
            "spec": spec,
            "reference_passing": {"code": good_code},
            "adversarial_failing": {"code": bad_code},
        })

    out = {
        "pool_version": "1.0.0",
        "mission": "Mission 18 — Science & Engineering (Season II Part 2)",
        "item_count": len(items),
        "pool_digest_sha256": sha256_canonical(items),
        "items": items,
    }
    dest = ROOT / "eval_pool" / "mission18_pool.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(items)} items to {dest} (sha256={out['pool_digest_sha256']})")


if __name__ == "__main__":
    main()
