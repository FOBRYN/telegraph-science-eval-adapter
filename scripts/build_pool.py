"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 13 (Asset Management)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_asset_mgmt import verify_item


def _make_nav_items() -> list[dict[str, Any]]:
    cases = [
        (100.0, 12.0, 200.0, 20.0, 100.0),
        (100.0, -4.5, 150.0, 20.0, 100.0),
        (110.0, 8.0, 100.0, 15.0, 115.0),
        (125.0, 15.0, 175.0, 20.0, 120.0),
        (95.0, 6.0, 125.0, 20.0, 102.0),
        (250.0, 18.5, 200.0, 25.0, 260.0),
        (1000.0, 4.2, 50.0, 10.0, 1000.0),
        (88.0, 14.0, 150.0, 20.0, 96.0),
        (140.0, 0.0, 100.0, 20.0, 140.0),
        (500.0, 22.0, 200.0, 20.0, 520.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (start_nav, gross_ret, mgmt_bps, perf_pct, hwm) in enumerate(cases, start=1):
        payload = {
            "start_nav": start_nav,
            "gross_return_pct": gross_ret,
            "mgmt_fee_bps": mgmt_bps,
            "perf_fee_pct": perf_pct,
            "high_water_mark": hwm,
        }
        truth = verify_item("nav_return", payload, {}).expected
        # Adversarial near-miss: omits management fee before computing net NAV and performance fee.
        distractor = dict(truth)
        distractor["mgmt_fee"] = 0.0
        distractor["net_nav"] = round(truth["net_nav"] + truth["mgmt_fee"], 6)
        distractor["net_return_pct"] = round(((distractor["net_nav"] - start_nav) / start_nav) * 100.0, 4)
        items.append(
            {
                "id": f"M13-NAV-{idx:02d}",
                "mission": "mission-13-asset-mgmt",
                "intent": "nav_return",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_risk_items() -> list[dict[str, Any]]:
    cases = [
        ([0.02, -0.01, 0.03, 0.01, -0.02, 0.04], 12, 0.04),
        ([0.05, 0.02, -0.04, -0.03, 0.06, 0.01], 12, 0.03),
        ([0.01, 0.015, -0.005, 0.02, 0.01, 0.005], 12, 0.04),
        ([-0.03, -0.02, 0.04, -0.01, 0.02, -0.04], 12, 0.02),
        ([0.08, -0.05, 0.07, -0.04, 0.06, 0.03], 4, 0.045),
        ([0.012, -0.008, 0.015, -0.010, 0.020, -0.005, 0.018], 52, 0.04),
        ([0.004, 0.006, -0.002, 0.005, 0.003, -0.004, 0.007], 252, 0.05),
        ([0.03, -0.06, -0.02, 0.05, 0.04, -0.01], 12, 0.035),
        ([0.025, 0.01, -0.015, 0.03, -0.025, 0.02], 12, 0.04),
        ([-0.01, 0.04, -0.03, 0.05, -0.02, 0.03], 12, 0.03),
    ]
    items: list[dict[str, Any]] = []
    for idx, (rets, ppy, rf) in enumerate(cases, start=1):
        payload = {
            "period_returns": rets,
            "periods_per_year": ppy,
            "rf_annual": rf,
        }
        truth = verify_item("risk_metrics", payload, {}).expected
        # Adversarial near-miss: uses simple additive sum of returns instead of geometric compounding and drops sqrt(ppy) on vol.
        distractor = dict(truth)
        distractor["cumulative_return_pct"] = round(sum(rets) * 100.0, 4)
        distractor["annualized_vol_pct"] = round(truth["annualized_vol_pct"] / (ppy ** 0.5), 4)
        items.append(
            {
                "id": f"M13-RISK-{idx:02d}",
                "mission": "mission-13-asset-mgmt",
                "intent": "risk_metrics",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_rebalance_items() -> list[dict[str, Any]]:
    cases = [
        ({"BTC": 55000.0, "ETH": 30000.0, "USDC": 15000.0}, {"BTC": 0.50, "ETH": 0.30, "USDC": 0.20}, 300.0),
        ({"BTC": 51000.0, "ETH": 29500.0, "USDC": 19500.0}, {"BTC": 0.50, "ETH": 0.30, "USDC": 0.20}, 200.0),
        ({"SPY": 650000.0, "TLT": 250000.0, "GLD": 100000.0}, {"SPY": 0.60, "TLT": 0.30, "GLD": 0.10}, 400.0),
        ({"SOL": 40000.0, "BTC": 40000.0, "USDC": 20000.0}, {"SOL": 0.25, "BTC": 0.50, "USDC": 0.25}, 500.0),
        ({"ETH": 82000.0, "USDC": 18000.0}, {"ETH": 0.80, "USDC": 0.20}, 250.0),
        ({"BTC": 320000.0, "ETH": 180000.0, "SOL": 100000.0, "USDC": 400000.0}, {"BTC": 0.30, "ETH": 0.20, "SOL": 0.10, "USDC": 0.40}, 150.0),
        ({"QQQ": 72000.0, "SHY": 28000.0}, {"QQQ": 0.70, "SHY": 0.30}, 150.0),
        ({"BTC": 49500.0, "USDC": 50500.0}, {"BTC": 0.50, "USDC": 0.50}, 100.0),
        ({"BTC": 90000.0, "ETH": 60000.0, "USDC": 50000.0}, {"BTC": 0.40, "ETH": 0.30, "USDC": 0.30}, 300.0),
        ({"GLD": 35000.0, "BTC": 45000.0, "USDC": 20000.0}, {"GLD": 0.30, "BTC": 0.40, "USDC": 0.30}, 400.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (holdings, targets, thresh) in enumerate(cases, start=1):
        payload = {
            "holdings_usd": holdings,
            "target_weights": targets,
            "drift_threshold_bps": thresh,
        }
        truth = verify_item("rebalance_drift", payload, {}).expected
        # Adversarial near-miss: double-counts buy+sell turnover (omits /2) and flips trade signs.
        distractor = dict(truth)
        distractor["turnover_usd"] = round(truth["turnover_usd"] * 2.0, 2)
        distractor["trades_usd"] = {k: round(-v, 2) for k, v in truth["trades_usd"].items()}
        items.append(
            {
                "id": f"M13-REBAL-{idx:02d}",
                "mission": "mission-13-asset-mgmt",
                "intent": "rebalance_drift",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission13_asset_mgmt_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_nav_items() + _make_risk_items() + _make_rebalance_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
