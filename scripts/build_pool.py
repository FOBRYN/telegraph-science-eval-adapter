"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 08 (Commodities)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_commodities import verify_item


def _make_curve_items() -> list[dict[str, Any]]:
    cases = [
        (78.50, 77.20, 30),
        (74.00, 75.80, 60),
        (82.10, 80.50, 90),
        (3.15, 3.45, 30),
        (2640.0, 2675.0, 60),
        (4.25, 4.18, 45),
        (71.50, 72.10, 30),
        (85.00, 82.00, 120),
        (2.80, 3.05, 60),
        (92.40, 90.10, 30),
    ]
    items: list[dict[str, Any]] = []
    for idx, (front, deferred, days) in enumerate(cases, start=1):
        payload = {"front_price": front, "deferred_price": deferred, "days_between_expiries": days}
        truth = verify_item("futures_curve", payload, {}).expected
        # Adversarial near-miss: flips contango/backwardation roll-yield sign.
        distractor = dict(truth)
        distractor["annualized_roll_yield_pct"] = round(-truth["annualized_roll_yield_pct"], 4)
        distractor["structure"] = "backwardation" if truth["structure"] == "contango" else "contango"
        items.append(
            {
                "id": f"M08-CURVE-{idx:02d}",
                "mission": "mission-08-commodities",
                "intent": "futures_curve",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_crack_items() -> list[dict[str, Any]]:
    cases = [
        (75.0, 2.35, 2.55, 8.5, 100_000.0),
        (82.0, 2.50, 2.70, 9.0, 150_000.0),
        (68.0, 2.10, 2.25, 7.5, 80_000.0),
        (90.0, 2.65, 2.95, 10.0, 200_000.0),
        (72.5, 2.20, 2.40, 8.0, 120_000.0),
        (79.0, 2.42, 2.60, 8.5, 95_000.0),
        (65.0, 2.05, 2.15, 7.0, 60_000.0),
        (86.0, 2.58, 2.80, 9.5, 175_000.0),
        (70.0, 2.18, 2.30, 8.2, 110_000.0),
        (84.5, 2.48, 2.68, 9.2, 140_000.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (crude, rbob, ulsd, opex, bpd) in enumerate(cases, start=1):
        payload = {
            "crude_usd_per_bbl": crude,
            "rbob_usd_per_gal": rbob,
            "ulsd_usd_per_gal": ulsd,
            "refining_cost_per_bbl": opex,
            "throughput_bpd": bpd,
        }
        truth = verify_item("crack_spread", payload, {}).expected
        # Adversarial near-miss: uses 40 gal/bbl instead of 42 gal/bbl and forgets refining opex.
        wrong_crack = (2.0 * rbob * 40.0 + ulsd * 40.0 - 3.0 * crude) / 3.0
        distractor = {
            "crack_321_usd_per_bbl": round(wrong_crack, 4),
            "net_margin_usd_per_bbl": round(wrong_crack, 4),
            "daily_profit_usd": round(wrong_crack * bpd, 2),
        }
        items.append(
            {
                "id": f"M08-CRACK-{idx:02d}",
                "mission": "mission-08-commodities",
                "intent": "crack_spread",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_storage_items() -> list[dict[str, Any]]:
    cases = [
        (75.0, 79.20, 5.0, 0.55, 6, 10_000.0),
        (75.0, 77.50, 5.0, 0.55, 6, 10_000.0),
        (2600.0, 2690.0, 4.8, 2.50, 6, 500.0),
        (2600.0, 2650.0, 4.8, 2.50, 6, 500.0),
        (4.10, 4.42, 5.2, 0.03, 9, 50_000.0),
        (82.0, 86.00, 5.5, 0.60, 4, 25_000.0),
        (68.0, 72.80, 4.5, 0.50, 6, 15_000.0),
        (3.20, 3.35, 5.0, 0.04, 6, 100_000.0),
        (90.0, 96.50, 5.0, 0.65, 6, 20_000.0),
        (72.0, 74.10, 4.8, 0.50, 3, 30_000.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (spot, fut, rate, stor, months, qty) in enumerate(cases, start=1):
        payload = {
            "spot_price": spot,
            "futures_price": fut,
            "financing_rate_pct": rate,
            "storage_cost_per_month": stor,
            "tenor_months": months,
            "quantity": qty,
        }
        truth = verify_item("storage_arbitrage", payload, {}).expected
        # Adversarial near-miss: omits storage cost from fair futures price.
        wrong_fair = spot + spot * (rate / 100.0) * (months / 12.0)
        wrong_arb = fut - wrong_fair
        distractor = {
            "fair_futures_price": round(wrong_fair, 4),
            "arb_per_unit": round(wrong_arb, 4),
            "total_arb_usd": round(wrong_arb * qty, 2),
            "executable": wrong_arb > 0.0,
        }
        items.append(
            {
                "id": f"M08-STOR-{idx:02d}",
                "mission": "mission-08-commodities",
                "intent": "storage_arbitrage",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission08_commodities_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_curve_items() + _make_crack_items() + _make_storage_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
