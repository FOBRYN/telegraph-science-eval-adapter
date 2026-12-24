"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 12 (Mining & Power)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_mining_power import verify_item


def _make_hashprice_items() -> list[dict[str, Any]]:
    cases = [
        (100_000.0, 0.055, 17.5, 0.045, 1.08),
        (250_000.0, 0.052, 21.5, 0.050, 1.10),
        (50_000.0, 0.060, 15.0, 0.038, 1.05),
        (500_000.0, 0.048, 25.0, 0.055, 1.12),
        (120_000.0, 0.058, 19.0, 0.042, 1.06),
        (300_000.0, 0.050, 29.5, 0.060, 1.15),
        (80_000.0, 0.065, 16.0, 0.035, 1.04),
        (400_000.0, 0.045, 18.5, 0.048, 1.09),
        (150_000.0, 0.054, 23.0, 0.040, 1.10),
        (200_000.0, 0.062, 17.0, 0.052, 1.07),
    ]
    items: list[dict[str, Any]] = []
    for idx, (th, hp, jth, kwh, pue) in enumerate(cases, start=1):
        payload = {
            "hashrate_th": th,
            "hashprice_usd_per_th_day": hp,
            "efficiency_j_per_th": jth,
            "power_usd_per_kwh": kwh,
            "pue": pue,
        }
        truth = verify_item("hashprice_margin", payload, {}).expected
        # Adversarial near-miss: forgets PUE multiplier on power consumption.
        no_pue_kwh = (th * jth / 1000.0) * 24.0
        no_pue_cost = no_pue_kwh * kwh
        no_pue_profit = truth["daily_revenue_usd"] - no_pue_cost
        distractor = {
            "daily_revenue_usd": truth["daily_revenue_usd"],
            "daily_power_cost_usd": round(no_pue_cost, 2),
            "gross_profit_usd": round(no_pue_profit, 2),
            "gross_margin_pct": round((no_pue_profit / truth["daily_revenue_usd"]) * 100.0, 4),
            "breakeven_usd_per_kwh": round(truth["daily_revenue_usd"] / no_pue_kwh, 5),
        }
        items.append(
            {
                "id": f"M12-HP-{idx:02d}",
                "mission": "mission-12-mining-power",
                "intent": "hashprice_margin",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_curtailment_items() -> list[dict[str, Any]]:
    cases = [
        (50.0, 4.0, 110.0, 40.0, 180.0, 15.0),
        (50.0, 4.0, 110.0, 40.0, 85.0, 10.0),
        (100.0, 3.0, 95.0, 35.0, 250.0, 25.0),
        (25.0, 6.0, 130.0, 45.0, 90.0, 0.0),
        (80.0, 2.0, 105.0, 38.0, 140.0, 20.0),
        (40.0, 5.0, 120.0, 42.0, 115.0, 10.0),
        (150.0, 4.0, 88.0, 32.0, 320.0, 30.0),
        (60.0, 3.0, 140.0, 50.0, 110.0, 15.0),
        (75.0, 2.5, 100.0, 36.0, 105.0, 12.0),
        (30.0, 8.0, 115.0, 40.0, 70.0, 5.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (mw, hrs, m_rev, ppa, spot, dr) in enumerate(cases, start=1):
        payload = {
            "load_mw": mw,
            "window_hours": hrs,
            "mining_revenue_usd_per_mwh": m_rev,
            "ppa_cost_usd_per_mwh": ppa,
            "grid_spot_usd_per_mwh": spot,
            "dr_credit_usd_per_mwh": dr,
        }
        truth = verify_item("grid_curtailment", payload, {}).expected
        # Adversarial near-miss: drops PPA cost deduction from curtailment net proceeds.
        mwh = mw * hrs
        wrong_curtail = (spot + dr) * mwh
        wrong_adv = wrong_curtail - truth["mine_net_usd"]
        distractor = {
            "mine_net_usd": truth["mine_net_usd"],
            "curtail_net_usd": round(wrong_curtail, 2),
            "curtail_advantage_usd": round(wrong_adv, 2),
            "should_curtail": wrong_adv > 0.0,
        }
        items.append(
            {
                "id": f"M12-CURT-{idx:02d}",
                "mission": "mission-12-mining-power",
                "intent": "grid_curtailment",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_fleet_items() -> list[dict[str, Any]]:
    cases = [
        ([{"count": 1000, "th_per_unit": 200.0, "watts_per_unit": 3500.0}, {"count": 500, "th_per_unit": 140.0, "watts_per_unit": 3010.0}], 1.08),
        ([{"count": 2000, "th_per_unit": 234.0, "watts_per_unit": 3510.0}, {"count": 1000, "th_per_unit": 110.0, "watts_per_unit": 3250.0}], 1.10),
        ([{"count": 800, "th_per_unit": 335.0, "watts_per_unit": 5360.0}, {"count": 400, "th_per_unit": 200.0, "watts_per_unit": 3500.0}], 1.05),
        ([{"count": 1500, "th_per_unit": 195.0, "watts_per_unit": 3412.5}, {"count": 1500, "th_per_unit": 120.0, "watts_per_unit": 3300.0}], 1.12),
        ([{"count": 600, "th_per_unit": 270.0, "watts_per_unit": 3645.0}, {"count": 900, "th_per_unit": 150.0, "watts_per_unit": 3150.0}], 1.07),
        ([{"count": 3000, "th_per_unit": 200.0, "watts_per_unit": 3500.0}, {"count": 1000, "th_per_unit": 100.0, "watts_per_unit": 3050.0}], 1.09),
        ([{"count": 500, "th_per_unit": 400.0, "watts_per_unit": 5400.0}, {"count": 500, "th_per_unit": 200.0, "watts_per_unit": 3500.0}], 1.04),
        ([{"count": 1200, "th_per_unit": 234.0, "watts_per_unit": 3510.0}, {"count": 800, "th_per_unit": 141.0, "watts_per_unit": 3032.0}], 1.11),
        ([{"count": 400, "th_per_unit": 180.0, "watts_per_unit": 3420.0}, {"count": 1200, "th_per_unit": 104.0, "watts_per_unit": 3068.0}], 1.14),
        ([{"count": 2500, "th_per_unit": 250.0, "watts_per_unit": 3750.0}, {"count": 500, "th_per_unit": 140.0, "watts_per_unit": 3010.0}], 1.06),
    ]
    items: list[dict[str, Any]] = []
    for idx, (units, pue) in enumerate(cases, start=1):
        payload = {"units": units, "pue": pue}
        truth = verify_item("fleet_efficiency", payload, {}).expected
        # Adversarial near-miss: unweighted arithmetic mean of per-model J/TH instead of hashrate-weighted J/TH, and ignores PUE.
        unweighted = sum(u["watts_per_unit"] / u["th_per_unit"] for u in units) / len(units)
        distractor = {
            "total_ph_s": truth["total_ph_s"],
            "weighted_j_per_th": round(unweighted, 4),
            "it_load_mw": truth["it_load_mw"],
            "facility_load_mw": truth["it_load_mw"],
        }
        items.append(
            {
                "id": f"M12-FLEET-{idx:02d}",
                "mission": "mission-12-mining-power",
                "intent": "fleet_efficiency",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission12_mining_power_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_hashprice_items() + _make_curtailment_items() + _make_fleet_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
