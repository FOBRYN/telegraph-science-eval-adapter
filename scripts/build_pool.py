"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 10 (Model Economy)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_model_economy import verify_item


def _make_inference_items() -> list[dict[str, Any]]:
    cases = [
        (200_000, 800_000, 150_000, 3.0, 0.75, 15.0, 0.0),
        (500_000, 1_500_000, 300_000, 2.5, 0.90, 10.0, 0.50),
        (100_000, 400_000, 50_000, 0.30, 0.75, 1.20, 0.0),
        (1_000_000, 3_000_000, 500_000, 5.0, 0.80, 25.0, 0.50),
        (50_000, 250_000, 80_000, 1.25, 0.75, 5.0, 0.0),
        (300_000, 700_000, 100_000, 2.0, 0.50, 8.0, 0.25),
        (400_000, 600_000, 200_000, 0.60, 0.75, 2.40, 0.0),
        (150_000, 850_000, 120_000, 3.0, 0.90, 15.0, 0.50),
        (250_000, 750_000, 250_000, 1.50, 0.80, 6.0, 0.0),
        (600_000, 1_400_000, 400_000, 4.0, 0.75, 20.0, 0.25),
    ]
    items: list[dict[str, Any]] = []
    for idx, (unc, cac, out_t, in_p, c_disc, out_p, b_disc) in enumerate(cases, start=1):
        payload = {
            "uncached_input_tokens": unc,
            "cached_input_tokens": cac,
            "output_tokens": out_t,
            "input_usd_per_1m": in_p,
            "cache_discount_ratio": c_disc,
            "output_usd_per_1m": out_p,
            "batch_discount_ratio": b_disc,
        }
        truth = verify_item("inference_cost", payload, {}).expected
        # Adversarial near-miss: charges full uncached price on cached input tokens.
        full_in = ((unc + cac) / 1_000_000.0) * in_p
        wrong_total = (full_in + truth["output_cost_usd"]) * (1.0 - b_disc)
        distractor = {
            "input_cost_usd": round(full_in, 6),
            "output_cost_usd": truth["output_cost_usd"],
            "total_cost_usd": round(wrong_total, 6),
            "blended_usd_per_1m": round((wrong_total / (unc + cac + out_t)) * 1_000_000.0, 4),
        }
        items.append(
            {
                "id": f"M10-INF-{idx:02d}",
                "mission": "mission-10-model-economy",
                "intent": "inference_cost",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_cluster_items() -> list[dict[str, Any]]:
    cases = [
        (8, 2.50, 120.0, 0.65, 1.20),
        (8, 3.20, 80.0, 0.25, 1.50),
        (16, 2.10, 150.0, 0.70, 0.80),
        (4, 1.80, 90.0, 0.40, 1.00),
        (32, 2.80, 200.0, 0.60, 0.90),
        (8, 4.00, 60.0, 0.30, 2.50),
        (16, 1.50, 110.0, 0.55, 0.70),
        (8, 2.20, 140.0, 0.80, 0.50),
        (4, 3.50, 75.0, 0.20, 4.00),
        (64, 2.40, 180.0, 0.75, 0.60),
    ]
    items: list[dict[str, Any]] = []
    for idx, (gpus, hr, tps, util, bench) in enumerate(cases, start=1):
        payload = {
            "num_gpus": gpus,
            "usd_per_gpu_hour": hr,
            "peak_output_tps_per_gpu": tps,
            "utilization_ratio": util,
            "api_benchmark_usd_per_1m": bench,
        }
        truth = verify_item("gpu_cluster_econ", payload, {}).expected
        # Adversarial near-miss: uses peak TPS (100% utilization) instead of actual utilization.
        peak_per_1m = (truth["hourly_cluster_usd"] / (gpus * tps * 3600.0)) * 1_000_000.0
        distractor = {
            "hourly_cluster_usd": truth["hourly_cluster_usd"],
            "effective_output_tps": round(gpus * tps, 2),
            "self_hosted_usd_per_1m": round(peak_per_1m, 4),
            "savings_vs_api_pct": round(((bench - peak_per_1m) / bench) * 100.0, 2),
            "cheaper_self_hosted": peak_per_1m < bench,
        }
        items.append(
            {
                "id": f"M10-GPU-{idx:02d}",
                "mission": "mission-10-model-economy",
                "intent": "gpu_cluster_econ",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_router_items() -> list[dict[str, Any]]:
    cases = [
        (0.75, 0.001, 0.015, 0.86, 0.96, 220.0, 1400.0, 0.005, 0.88, 550.0),
        (0.85, 0.001, 0.018, 0.82, 0.96, 180.0, 1500.0, 0.004, 0.87, 450.0),
        (0.60, 0.002, 0.012, 0.88, 0.95, 250.0, 1100.0, 0.0065, 0.90, 620.0),
        (0.50, 0.0015, 0.020, 0.84, 0.97, 200.0, 1600.0, 0.009, 0.90, 800.0),
        (0.80, 0.0005, 0.010, 0.85, 0.95, 150.0, 1200.0, 0.003, 0.86, 400.0),
        (0.70, 0.001, 0.014, 0.80, 0.94, 190.0, 1300.0, 0.005, 0.86, 550.0),
        (0.65, 0.002, 0.016, 0.87, 0.97, 210.0, 1250.0, 0.007, 0.90, 600.0),
        (0.90, 0.0008, 0.025, 0.83, 0.98, 160.0, 1800.0, 0.004, 0.84, 350.0),
        (0.40, 0.001, 0.010, 0.86, 0.96, 200.0, 1000.0, 0.007, 0.91, 700.0),
        (0.55, 0.0012, 0.018, 0.85, 0.95, 240.0, 1450.0, 0.008, 0.89, 750.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (fs, fc, sc, fa, sa, fm, sm, mc, ma, mm) in enumerate(cases, start=1):
        payload = {
            "fast_tier_share": fs,
            "fast_cost_per_req": fc,
            "strong_cost_per_req": sc,
            "fast_accuracy": fa,
            "strong_accuracy": sa,
            "fast_latency_ms": fm,
            "strong_latency_ms": sm,
            "sla_max_cost_per_req": mc,
            "sla_min_accuracy": ma,
            "sla_max_avg_latency_ms": mm,
        }
        truth = verify_item("router_sla", payload, {}).expected
        # Adversarial near-miss: unweighted 50/50 average ignoring fast_tier_share.
        w_cost = 0.5 * (fc + sc)
        w_acc = 0.5 * (fa + sa)
        w_ms = 0.5 * (fm + sm)
        distractor = {
            "blended_cost_per_req": round(w_cost, 6),
            "blended_accuracy": round(w_acc, 4),
            "blended_latency_ms": round(w_ms, 2),
            "meets_sla": (w_cost <= mc) and (w_acc >= ma) and (w_ms <= mm),
        }
        if distractor == truth:
            distractor["blended_cost_per_req"] = round(truth["blended_cost_per_req"] + 0.002, 6)
            distractor["meets_sla"] = not truth["meets_sla"]
        items.append(
            {
                "id": f"M10-RTR-{idx:02d}",
                "mission": "mission-10-model-economy",
                "intent": "router_sla",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission10_model_economy_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_inference_items() + _make_cluster_items() + _make_router_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
