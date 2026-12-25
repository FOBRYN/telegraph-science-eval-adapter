"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 07 (Consumer Platform)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_consumer_platform import verify_item


def _make_ltv_items() -> list[dict[str, Any]]:
    cases = [
        (25.0, 0.80, 0.05, 100.0),
        (15.0, 0.70, 0.08, 120.0),
        (49.0, 0.85, 0.04, 250.0),
        (12.0, 0.75, 0.10, 60.0),
        (99.0, 0.82, 0.03, 500.0),
        (19.0, 0.65, 0.06, 180.0),
        (35.0, 0.78, 0.05, 150.0),
        (8.0, 0.60, 0.12, 45.0),
        (60.0, 0.80, 0.04, 300.0),
        (29.0, 0.75, 0.07, 210.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (arpu, gm, churn, cac) in enumerate(cases, start=1):
        payload = {
            "arpu_monthly_usd": arpu,
            "gross_margin_ratio": gm,
            "monthly_churn_ratio": churn,
            "cac_usd": cac,
        }
        truth = verify_item("cohort_ltv_cac", payload, {}).expected
        # Adversarial near-miss: omits gross_margin_ratio from LTV and payback calculations.
        wrong_ltv = arpu / churn
        wrong_ratio = wrong_ltv / cac
        wrong_pb = cac / arpu
        distractor = {
            "ltv_usd": round(wrong_ltv, 2),
            "ltv_cac_ratio": round(wrong_ratio, 4),
            "payback_months": round(wrong_pb, 2),
            "healthy": (wrong_ratio >= 3.0) and (wrong_pb <= 12.0),
        }
        items.append(
            {
                "id": f"M07-LTV-{idx:02d}",
                "mission": "mission-07-consumer-platform",
                "intent": "cohort_ltv_cac",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_take_rate_items() -> list[dict[str, Any]]:
    cases = [
        (1_000_000.0, 0.12, 0.029, 15_000.0, 12_000.0),
        (500_000.0, 0.15, 0.025, 10_000.0, 8_000.0),
        (2_500_000.0, 0.08, 0.022, 25_000.0, 30_000.0),
        (750_000.0, 0.18, 0.030, 20_000.0, 15_000.0),
        (4_000_000.0, 0.10, 0.024, 50_000.0, 45_000.0),
        (300_000.0, 0.20, 0.029, 8_000.0, 6_000.0),
        (1_800_000.0, 0.14, 0.026, 30_000.0, 22_000.0),
        (600_000.0, 0.09, 0.028, 12_000.0, 9_000.0),
        (3_200_000.0, 0.11, 0.025, 40_000.0, 35_000.0),
        (900_000.0, 0.16, 0.027, 18_000.0, 14_000.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (gmv, gtr, pfee, promo, supp) in enumerate(cases, start=1):
        payload = {
            "gmv_usd": gmv,
            "gross_take_rate_ratio": gtr,
            "payment_fee_ratio": pfee,
            "promo_subsidy_usd": promo,
            "support_cost_usd": supp,
        }
        truth = verify_item("take_rate_econ", payload, {}).expected
        # Adversarial near-miss: computes payment fee on gross_revenue instead of GMV, inflating contribution.
        wrong_contrib = truth["net_revenue_usd"] - truth["gross_revenue_usd"] * pfee - supp
        distractor = {
            "gross_revenue_usd": truth["gross_revenue_usd"],
            "net_revenue_usd": truth["net_revenue_usd"],
            "contribution_usd": round(wrong_contrib, 2),
            "net_take_rate_pct": truth["net_take_rate_pct"],
        }
        items.append(
            {
                "id": f"M07-MKT-{idx:02d}",
                "mission": "mission-07-consumer-platform",
                "intent": "take_rate_econ",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_ab_items() -> list[dict[str, Any]]:
    cases = [
        (10_000, 420, 10_000, 495),
        (5_000, 250, 5_000, 265),
        (20_000, 1_000, 20_000, 1_120),
        (8_000, 320, 8_000, 280),
        (15_000, 900, 15_000, 915),
        (12_000, 360, 12_000, 432),
        (4_000, 160, 4_000, 172),
        (25_000, 2_000, 25_000, 2_180),
        (6_000, 300, 6_000, 250),
        (18_000, 720, 18_000, 750),
    ]
    items: list[dict[str, Any]] = []
    for idx, (nc, cc, nt, ct) in enumerate(cases, start=1):
        payload = {
            "control_users": nc,
            "control_conversions": cc,
            "treatment_users": nt,
            "treatment_conversions": ct,
        }
        truth = verify_item("ab_lift_test", payload, {}).expected
        # Adversarial near-miss: reports absolute percentage-point difference as relative_lift_pct and flips significance.
        abs_pp = (truth["treatment_rate"] - truth["control_rate"]) * 100.0
        distractor = {
            "control_rate": truth["control_rate"],
            "treatment_rate": truth["treatment_rate"],
            "relative_lift_pct": round(abs_pp, 4),
            "z_stat": round(truth["z_stat"] * 0.5, 4),
            "significant_95": not truth["significant_95"],
        }
        items.append(
            {
                "id": f"M07-AB-{idx:02d}",
                "mission": "mission-07-consumer-platform",
                "intent": "ab_lift_test",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission07_consumer_platform_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_ltv_items() + _make_take_rate_items() + _make_ab_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
