"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 01 (Exchange)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_exchange import verify_item


def _make_execution_items() -> list[dict[str, Any]]:
    cases = [
        ("buy", 100.0, 10.0, 5.0, [{"price": 100.1, "qty": 6.0}, {"price": 100.3, "qty": 10.0}]),
        ("sell", 100.0, 12.0, 4.0, [{"price": 99.9, "qty": 5.0}, {"price": 99.7, "qty": 10.0}]),
        ("buy", 3500.0, 20.0, 6.0, [{"price": 3502.0, "qty": 8.0}, {"price": 3505.0, "qty": 8.0}, {"price": 3510.0, "qty": 10.0}]),
        ("sell", 3500.0, 15.0, 5.0, [{"price": 3498.0, "qty": 6.0}, {"price": 3494.0, "qty": 12.0}]),
        ("buy", 68000.0, 2.5, 3.0, [{"price": 68010.0, "qty": 1.0}, {"price": 68035.0, "qty": 2.0}]),
        ("sell", 68000.0, 3.0, 2.5, [{"price": 67990.0, "qty": 1.5}, {"price": 67950.0, "qty": 2.0}]),
        ("buy", 180.0, 500.0, 8.0, [{"price": 180.2, "qty": 200.0}, {"price": 180.6, "qty": 200.0}, {"price": 181.2, "qty": 200.0}]),
        ("sell", 180.0, 400.0, 7.5, [{"price": 179.8, "qty": 150.0}, {"price": 179.3, "qty": 300.0}]),
        ("buy", 1.0, 50000.0, 1.0, [{"price": 1.0002, "qty": 30000.0}, {"price": 1.0006, "qty": 30000.0}]),
        ("sell", 0.55, 100000.0, 10.0, [{"price": 0.549, "qty": 40000.0}, {"price": 0.547, "qty": 80000.0}]),
    ]
    items: list[dict[str, Any]] = []
    for idx, (side, mid, qty, fee_bps, levels) in enumerate(cases, start=1):
        payload = {
            "side": side,
            "mid_price": mid,
            "order_qty": qty,
            "fee_bps": fee_bps,
            "levels": levels,
        }
        truth = verify_item("execution_cost", payload, {}).expected
        # Adversarial near-miss: drops fee_bps from all_in_bps and uses top-of-book price instead of VWAP.
        distractor = dict(truth)
        distractor["vwap"] = round(float(levels[0]["price"]), 6)
        distractor["all_in_bps"] = truth["slippage_bps"]
        items.append(
            {
                "id": f"M01-EXEC-{idx:02d}",
                "mission": "mission-01-exchange",
                "intent": "execution_cost",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_listing_items() -> list[dict[str, Any]]:
    cases = [
        (250_000.0, 22.0, 0.08, True, False),
        (12_000.0, 68.0, 0.52, False, True),
        (45_000.0, 35.0, 0.12, True, True),
        (180_000.0, 61.0, 0.41, True, False),
        (5_000.0, 82.0, 0.70, True, True),
        (90_000.0, 18.0, 0.05, False, False),
        (30_000.0, 55.0, 0.20, True, False),
        (500_000.0, 49.0, 0.34, True, False),
        (60_000.0, 52.0, 0.38, False, False),
        (18_000.0, 40.0, 0.60, False, True),
    ]
    items: list[dict[str, Any]] = []
    for idx, (depth, top10, wash, verified, mint) in enumerate(cases, start=1):
        payload = {
            "depth_2pct_usd": depth,
            "top10_holder_pct": top10,
            "wash_volume_ratio": wash,
            "contract_verified": verified,
            "has_mint_authority": mint,
        }
        truth = verify_item("listing_risk", payload, {}).expected
        distractor = dict(truth)
        distractor["risk_score"] = max(0, truth["risk_score"] - 15) if truth["risk_score"] >= 15 else truth["risk_score"] + 15
        distractor["tier"] = "approve" if truth["tier"] != "approve" else "caution"
        items.append(
            {
                "id": f"M01-LIST-{idx:02d}",
                "mission": "mission-01-exchange",
                "intent": "listing_risk",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_solvency_items() -> list[dict[str, Any]]:
    cases = [
        ([{"qty": 1000.0, "price_usd": 68000.0, "haircut_bps": 200}, {"qty": 50_000_000.0, "price_usd": 1.0, "haircut_bps": 0}], 110_000_000.0, 1.0),
        ([{"qty": 500.0, "price_usd": 68000.0, "haircut_bps": 500}, {"qty": 10_000_000.0, "price_usd": 1.0, "haircut_bps": 0}], 44_000_000.0, 1.0),
        ([{"qty": 20000.0, "price_usd": 3400.0, "haircut_bps": 300}, {"qty": 25_000_000.0, "price_usd": 1.0, "haircut_bps": 50}], 85_000_000.0, 1.02),
        ([{"qty": 80000.0, "price_usd": 180.0, "haircut_bps": 400}, {"qty": 6_000_000.0, "price_usd": 1.0, "haircut_bps": 0}], 20_500_000.0, 1.0),
        ([{"qty": 2500.0, "price_usd": 65000.0, "haircut_bps": 100}, {"qty": 100_000_000.0, "price_usd": 1.0, "haircut_bps": 0}], 250_000_000.0, 1.03),
        ([{"qty": 15000.0, "price_usd": 3200.0, "haircut_bps": 600}, {"qty": 5_000_000.0, "price_usd": 1.0, "haircut_bps": 100}], 51_000_000.0, 1.0),
        ([{"qty": 300.0, "price_usd": 70000.0, "haircut_bps": 150}, {"qty": 30_000_000.0, "price_usd": 1.0, "haircut_bps": 0}], 48_000_000.0, 1.05),
        ([{"qty": 40000.0, "price_usd": 175.0, "haircut_bps": 500}, {"qty": 2_000_000.0, "price_usd": 1.0, "haircut_bps": 0}], 9_000_000.0, 1.0),
        ([{"qty": 10000.0, "price_usd": 3500.0, "haircut_bps": 250}, {"qty": 40_000_000.0, "price_usd": 1.0, "haircut_bps": 0}], 72_000_000.0, 1.02),
        ([{"qty": 400.0, "price_usd": 66000.0, "haircut_bps": 800}, {"qty": 12_000_000.0, "price_usd": 1.0, "haircut_bps": 25}], 37_000_000.0, 1.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (assets, liab, min_r) in enumerate(cases, start=1):
        payload = {
            "wallet_assets": assets,
            "customer_liabilities_usd": liab,
            "min_coverage_ratio": min_r,
        }
        truth = verify_item("solvency_proof", payload, {}).expected
        # Adversarial distractor ignores collateral haircuts (uses gross_assets_usd instead of haircut_assets_usd).
        distractor = dict(truth)
        distractor["haircut_assets_usd"] = truth["gross_assets_usd"]
        distractor["coverage_ratio"] = round(truth["gross_assets_usd"] / liab, 6)
        distractor["surplus_usd"] = round(truth["gross_assets_usd"] - liab, 2)
        items.append(
            {
                "id": f"M01-SOLV-{idx:02d}",
                "mission": "mission-01-exchange",
                "intent": "solvency_proof",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission01_exchange_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_execution_items() + _make_listing_items() + _make_solvency_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
