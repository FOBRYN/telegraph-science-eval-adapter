"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 06 (Resources & Agriculture)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_resources_agri import verify_item


def _make_crop_items() -> list[dict[str, Any]]:
    cases = [
        (10.5, 19.0, 14.0, 210.0, 1150.0, 2.50),
        (8.2, 16.5, 13.5, 280.0, 1300.0, 3.00),
        (12.0, 21.0, 15.0, 195.0, 1250.0, 2.25),
        (4.5, 15.0, 13.0, 460.0, 1100.0, 2.80),
        (7.0, 13.0, 14.0, 240.0, 950.0, 2.50),
        (11.4, 22.0, 14.5, 205.0, 1350.0, 2.60),
        (6.8, 17.5, 14.0, 310.0, 1200.0, 2.40),
        (9.5, 18.0, 13.5, 225.0, 1080.0, 2.75),
        (5.2, 16.0, 12.0, 520.0, 1450.0, 3.10),
        (13.0, 20.5, 15.0, 190.0, 1400.0, 2.30),
    ]
    items: list[dict[str, Any]] = []
    for idx, (wet, hm, sm, px, inp, dry) in enumerate(cases, start=1):
        payload = {
            "wet_yield_t_per_ha": wet,
            "harvest_moisture_pct": hm,
            "standard_moisture_pct": sm,
            "price_usd_per_t": px,
            "input_cost_usd_per_ha": inp,
            "drying_cost_usd_per_pt_t": dry,
        }
        truth = verify_item("crop_margin", payload, {}).expected
        # Adversarial near-miss: uses unadjusted wet weight as marketable tonnage and ignores drying cost.
        wrong_rev = wet * px
        distractor = {
            "marketable_t_per_ha": round(wet, 4),
            "drying_cost_usd_per_ha": 0.0,
            "gross_revenue_usd_per_ha": round(wrong_rev, 2),
            "net_margin_usd_per_ha": round(wrong_rev - inp, 2),
        }
        items.append(
            {
                "id": f"M06-CROP-{idx:02d}",
                "mission": "mission-06-resources-agri",
                "intent": "crop_margin",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_ore_items() -> list[dict[str, Any]]:
    cases = [
        (50_000.0, 2.4, 0.92, 2650.0, 1350.0),
        (120_000.0, 1.5, 0.88, 2600.0, 1420.0),
        (25_000.0, 4.8, 0.94, 2700.0, 1180.0),
        (80_000.0, 1.1, 0.85, 2550.0, 1500.0),
        (150_000.0, 0.9, 0.82, 2620.0, 1600.0),
        (40_000.0, 3.2, 0.91, 2680.0, 1290.0),
        (200_000.0, 1.8, 0.90, 2640.0, 1380.0),
        (15_000.0, 6.5, 0.95, 2720.0, 1100.0),
        (95_000.0, 1.3, 0.87, 2580.0, 1480.0),
        (60_000.0, 2.1, 0.93, 2660.0, 1310.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (tonnes, grade, rec, px, aisc) in enumerate(cases, start=1):
        payload = {
            "ore_tonnes": tonnes,
            "head_grade_g_per_t": grade,
            "recovery_ratio": rec,
            "metal_price_usd_per_oz": px,
            "aisc_usd_per_oz": aisc,
        }
        truth = verify_item("ore_recovery", payload, {}).expected
        # Adversarial near-miss: divides by avoirdupois oz (28.3495g) instead of troy oz (31.1034768g).
        wrong_oz = (tonnes * grade * rec) / 28.3495
        distractor = {
            "recovered_troy_oz": round(wrong_oz, 3),
            "gross_revenue_usd": round(wrong_oz * px, 2),
            "net_profit_usd": round(wrong_oz * (px - aisc), 2),
        }
        items.append(
            {
                "id": f"M06-ORE-{idx:02d}",
                "mission": "mission-06-resources-agri",
                "intent": "ore_recovery",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_water_items() -> list[dict[str, Any]]:
    cases = [
        (5_000_000.0, 2_000_000.0, 0.12, 1_500_000.0, 4_000_000.0),
        (3_000_000.0, 1_000_000.0, 0.15, 1_200_000.0, 3_000_000.0),
        (8_000_000.0, 3_500_000.0, 0.10, 2_000_000.0, 7_500_000.0),
        (2_500_000.0, 800_000.0, 0.18, 1_000_000.0, 2_200_000.0),
        (10_000_000.0, 4_000_000.0, 0.08, 2_500_000.0, 9_000_000.0),
        (4_200_000.0, 1_500_000.0, 0.14, 1_800_000.0, 3_500_000.0),
        (6_500_000.0, 2_200_000.0, 0.11, 1_600_000.0, 5_800_000.0),
        (1_800_000.0, 600_000.0, 0.20, 900_000.0, 1_500_000.0),
        (12_000_000.0, 5_000_000.0, 0.09, 3_000_000.0, 13_000_000.0),
        (3_600_000.0, 1_400_000.0, 0.13, 1_100_000.0, 3_100_000.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (st, inf, evap, eco, dem) in enumerate(cases, start=1):
        payload = {
            "start_storage_m3": st,
            "inflow_m3": inf,
            "evaporation_loss_ratio": evap,
            "ecological_reserve_m3": eco,
            "irrigation_demand_m3": dem,
        }
        truth = verify_item("water_allocation", payload, {}).expected
        # Adversarial near-miss: forgets evaporation loss before computing deliverable water.
        raw_avail = st + inf
        wrong_alloc = min(max(0.0, raw_avail - eco), dem)
        distractor = {
            "net_available_m3": round(raw_avail, 2),
            "allocated_m3": round(wrong_alloc, 2),
            "fulfillment_ratio": round(wrong_alloc / dem, 4),
            "drought_rationing": wrong_alloc < dem,
        }
        items.append(
            {
                "id": f"M06-WTR-{idx:02d}",
                "mission": "mission-06-resources-agri",
                "intent": "water_allocation",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission06_resources_agri_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_crop_items() + _make_ore_items() + _make_water_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
