"""Generate the 30-item paired evaluation pool for Telegraph Mission 15 (Consumer Automation)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_consumer_auto import verify_item


def _make_travel_items() -> list[dict]:
    cases = [
        (4200, 210, False, 140.0, 120.0, True),
        (1100, 195, False, 85.0, 100.0, False),
        (2400, 260, True, 95.0, 150.0, True),
        (5100, 225, False, 210.0, 150.0, True),
        (1450, 165, False, 60.0, 100.0, True),
        (2900, 200, False, 130.0, 90.0, True),
        (6800, 310, True, 180.0, 150.0, True),
        (3600, 205, False, 75.0, 120.0, False),
        (1800, 150, False, 50.0, 80.0, False),
        (4900, 235, False, 160.0, 100.0, True),
    ]
    items = []
    for idx, (dist, delay, extra, exp, cap, verified) in enumerate(cases, start=1):
        payload = {
            "flight_distance_km": dist,
            "arrival_delay_min": delay,
            "extraordinary_circumstance": extra,
            "claimed_expenses_eur": exp,
            "expense_cap_eur": cap,
            "receipt_verified": verified,
        }
        truth = verify_item("travel_compensation", payload, {}).expected
        # Adversarial near-miss: ignores Art. 7(2) 50% reduction, extraordinary exemption,
        # receipt check, and expense cap, paying full statutory tier + uncapped claimed expenses.
        if delay >= 180:
            naive_stat = 250.0 if dist <= 1500 else (400.0 if dist <= 3500 else 600.0)
        else:
            naive_stat = 250.0 if delay >= 120 else 0.0
        naive_exp = round(exp, 2)
        naive_tot = round(naive_stat + naive_exp, 2)
        distractor = {
            "statutory_comp_eur": naive_stat,
            "approved_expenses_eur": naive_exp,
            "total_payout_eur": naive_tot,
            "claim_eligible": naive_tot > 0.0,
        }
        items.append(
            {
                "id": f"M15-TRV-{idx:02d}",
                "mission": "mission-15-consumer-automation",
                "intent": "travel_compensation",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_checkout_items() -> list[dict]:
    cases = [
        (48.0, 2, 10, 15.0, 12.0, 90.0, 0.085, 95.0, 20, 60, True),
        (120.0, 1, 3, 10.0, 15.0, 100.0, 0.09, 130.0, 95, 60, True),
        (35.0, 4, 2, 12.0, 9.0, 120.0, 0.07, 160.0, 15, 60, True),
        (75.0, 2, 8, 20.0, 14.0, 130.0, 0.08, 150.0, 30, 60, False),
        (29.99, 3, 15, 10.0, 8.5, 85.0, 0.065, 98.0, 12, 60, True),
        (210.0, 1, 5, 15.0, 18.0, 190.0, 0.10, 215.0, 45, 60, True),
        (64.0, 2, 4, 25.0, 11.0, 100.0, 0.075, 115.0, 10, 60, True),
        (19.5, 5, 20, 10.0, 7.0, 95.0, 0.08, 105.0, 70, 60, True),
        (88.0, 2, 6, 18.0, 15.0, 150.0, 0.095, 180.0, 25, 60, True),
        (150.0, 2, 1, 10.0, 20.0, 280.0, 0.08, 320.0, 10, 60, True),
    ]
    items = []
    for idx, (px, qty, stk, disc, ship, free_t, tax_r, bud, age, max_age, consent) in enumerate(cases, start=1):
        payload = {
            "unit_price_usd": px,
            "quantity": qty,
            "available_stock": stk,
            "discount_pct": disc,
            "shipping_usd": ship,
            "free_shipping_threshold_usd": free_t,
            "tax_rate": tax_r,
            "max_budget_usd": bud,
            "quote_age_sec": age,
            "max_quote_age_sec": max_age,
            "user_consent": consent,
        }
        truth = verify_item("checkout_budget", payload, {}).expected
        # Adversarial near-miss: taxes pre-discount gross, applies free shipping on gross subtotal,
        # ignores quote staleness and consent, and compares subtotal against budget.
        gross = round(px * qty, 2)
        sub = round(gross * (1.0 - disc / 100.0), 2)
        naive_ship = 0.0 if gross >= free_t else round(ship, 2)
        naive_tax = round(gross * tax_r, 2)
        naive_total = round(sub + naive_ship + naive_tax, 2)
        distractor = {
            "discounted_subtotal_usd": sub,
            "effective_shipping_usd": naive_ship,
            "tax_usd": naive_tax,
            "total_landed_usd": naive_total,
            "checkout_approved": bool(sub <= bud and stk > 0),
        }
        items.append(
            {
                "id": f"M15-CHK-{idx:02d}",
                "mission": "mission-15-consumer-automation",
                "intent": "checkout_budget",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_sla_items() -> list[dict]:
    tiers = [
        {"min_uptime_pct": 99.9, "credit_pct": 10.0},
        {"min_uptime_pct": 99.0, "credit_pct": 25.0},
        {"min_uptime_pct": 95.0, "credit_pct": 50.0},
    ]
    cases = [
        (43200.0, 58.0, 20.0, 1200.0),
        (43200.0, 480.0, 60.0, 3500.0),
        (43200.0, 75.0, 40.0, 800.0),
        (44640.0, 2300.0, 180.0, 5000.0),
        (43200.0, 45.0, 15.0, 950.0),
        (43200.0, 520.0, 110.0, 2400.0),
        (44640.0, 95.0, 60.0, 1600.0),
        (43200.0, 2500.0, 400.0, 4200.0),
        (43200.0, 62.0, 30.0, 1100.0),
        (44640.0, 470.0, 45.0, 2800.0),
    ]
    items = []
    for idx, (period, down, excl, fee) in enumerate(cases, start=1):
        payload = {
            "period_minutes": period,
            "unplanned_downtime_min": down,
            "excluded_maintenance_min": excl,
            "monthly_fee_usd": fee,
            "tiers": tiers,
        }
        truth = verify_item("sla_credit", payload, {}).expected
        # Adversarial near-miss: counts excluded maintenance window as billable downtime.
        naive_up = round(100.0 * (period - down) / period, 4)
        naive_cpct = max((t["credit_pct"] for t in tiers if naive_up < t["min_uptime_pct"]), default=0.0)
        naive_cusd = round(fee * (naive_cpct / 100.0), 2)
        distractor = {
            "countable_downtime_min": round(down, 2),
            "uptime_pct": naive_up,
            "credit_pct": round(naive_cpct, 2),
            "credit_amount_usd": naive_cusd,
            "sla_breached": naive_cpct > 0.0,
        }
        items.append(
            {
                "id": f"M15-SLA-{idx:02d}",
                "mission": "mission-15-consumer-automation",
                "intent": "sla_credit",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission15_consumer_automation_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_travel_items() + _make_checkout_items() + _make_sla_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
