"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 03 (Institutional Markets)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_institutional import verify_item


def _make_bond_items() -> list[dict[str, Any]]:
    cases = [
        (1_000_000.0, 98.50, 5.0, 5.35, 2, 90, 4.60),
        (2_500_000.0, 102.25, 6.25, 5.70, 2, 45, 6.10),
        (5_000_000.0, 95.00, 4.0, 4.80, 2, 120, 7.80),
        (1_000_000.0, 100.00, 4.5, 4.50, 2, 0, 3.20),
        (10_000_000.0, 91.40, 3.25, 4.65, 2, 150, 8.90),
        (500_000.0, 104.80, 7.0, 5.90, 2, 30, 5.40),
        (3_000_000.0, 97.10, 4.75, 5.20, 1, 180, 6.50),
        (1_500_000.0, 99.20, 5.5, 5.65, 2, 60, 2.85),
        (4_000_000.0, 88.60, 2.75, 4.40, 2, 110, 9.40),
        (2_000_000.0, 101.50, 5.8, 5.45, 4, 25, 4.10),
    ]
    items: list[dict[str, Any]] = []
    for idx, (face, clean, cpn, ytm, freq, days, mac) in enumerate(cases, start=1):
        payload = {
            "face_value": face,
            "clean_price_pct": clean,
            "coupon_rate_pct": cpn,
            "ytm_pct": ytm,
            "payments_per_year": freq,
            "days_since_coupon": days,
            "macaulay_duration": mac,
        }
        truth = verify_item("bond_pricing", payload, {}).expected
        # Adversarial near-miss: uses Macaulay duration directly as modified duration and drops accrued interest from dirty price.
        distractor = dict(truth)
        distractor["modified_duration"] = round(mac, 4)
        distractor["dirty_price_pct"] = round(clean, 6)
        distractor["dv01_usd"] = round((clean / 100.0) * face * mac * 0.0001, 2)
        items.append(
            {
                "id": f"M03-BOND-{idx:02d}",
                "mission": "mission-03-institutional",
                "intent": "bond_pricing",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_fx_items() -> list[dict[str, Any]]:
    cases = [
        (1.0850, 5.25, 3.50, 90, 360, 10_000.0),
        (1.2720, 5.25, 4.75, 180, 360, 10_000.0),
        (152.40, 0.25, 5.25, 90, 360, 100.0),
        (0.8840, 1.50, 5.25, 60, 360, 10_000.0),
        (1.3650, 4.25, 5.25, 30, 360, 10_000.0),
        (0.6580, 5.25, 4.35, 120, 360, 10_000.0),
        (1.0920, 4.90, 3.10, 360, 360, 10_000.0),
        (148.90, 0.40, 4.80, 180, 360, 100.0),
        (0.8550, 4.90, 3.25, 90, 360, 10_000.0),
        (1.2600, 5.00, 4.20, 45, 360, 10_000.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (spot, rq, rb, days, dc, pip) in enumerate(cases, start=1):
        payload = {
            "spot_rate": spot,
            "quote_rate_pct": rq,
            "base_rate_pct": rb,
            "tenor_days": days,
            "day_count": dc,
            "pip_scale": pip,
        }
        truth = verify_item("fx_forward", payload, {}).expected
        # Adversarial near-miss: inverts quote/base interest rate differential sign.
        t = days / float(dc)
        wrong_fwd = spot * (1.0 + (rb / 100.0) * t) / (1.0 + (rq / 100.0) * t)
        distractor = {
            "forward_rate": round(wrong_fwd, 6),
            "forward_points_pips": round((wrong_fwd - spot) * pip, 2),
            "annualized_carry_bps": round(-truth["annualized_carry_bps"], 2),
        }
        items.append(
            {
                "id": f"M03-FX-{idx:02d}",
                "mission": "mission-03-institutional",
                "intent": "fx_forward",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_var_items() -> list[dict[str, Any]]:
    cases = [
        (10_000_000.0, 0.015, 2.3263, 1.5, 600_000.0),
        (25_000_000.0, 0.022, 2.3263, 1.4, 1_500_000.0),
        (5_000_000.0, 0.035, 2.3263, 1.25, 450_000.0),
        (50_000_000.0, 0.012, 2.3263, 1.6, 2_500_000.0),
        (8_000_000.0, 0.028, 2.3263, 1.5, 700_000.0),
        (15_000_000.0, 0.018, 1.6449, 1.5, 750_000.0),
        (20_000_000.0, 0.040, 2.3263, 1.3, 2_000_000.0),
        (12_000_000.0, 0.010, 2.3263, 1.8, 550_000.0),
        (30_000_000.0, 0.025, 2.3263, 1.5, 2_200_000.0),
        (4_000_000.0, 0.050, 2.3263, 1.2, 600_000.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (notional, vol, z, mult, collat) in enumerate(cases, start=1):
        payload = {
            "notional_usd": notional,
            "daily_vol": vol,
            "z_score": z,
            "stress_multiplier": mult,
            "posted_collateral_usd": collat,
        }
        truth = verify_item("var_margin", payload, {}).expected
        # Adversarial near-miss: uses unstressed VaR as required_margin_usd, ignoring stress_multiplier.
        distractor = dict(truth)
        distractor["required_margin_usd"] = truth["var_1d_usd"]
        distractor["margin_deficit_usd"] = round(max(0.0, truth["var_1d_usd"] - collat), 2)
        distractor["margin_call"] = distractor["margin_deficit_usd"] > 0.0
        items.append(
            {
                "id": f"M03-VAR-{idx:02d}",
                "mission": "mission-03-institutional",
                "intent": "var_margin",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission03_institutional_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_bond_items() + _make_fx_items() + _make_var_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
