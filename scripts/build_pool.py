"""Generate the 30-item paired evaluation pool for Telegraph Mission 09 (Personal Agent)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_personal_agent import verify_item


def _make_wallet_items() -> list[dict]:
    cases = [
        (5.0, 2.5, 1.0, [("web_search", 0.5, False, False), ("book_ticket", 0.8, True, False), ("fx_quote", 0.6, False, False)]),
        (3.0, 1.8, 0.75, [("qa", 0.9, False, False), ("weather", 0.4, False, False), ("translate", 0.5, False, False)]),
        (4.0, 3.2, 1.0, [("search", 0.6, False, False), ("summarize", 0.5, False, False), ("verify_url", 0.2, False, False)]),
        (10.0, 4.0, 2.0, [("send_email", 0.25, True, False), ("extract", 1.5, False, False), ("pay_invoice", 2.5, True, True)]),
        (2.5, 1.0, 0.6, [("search", 0.5, False, False), ("code_gen", 0.7, False, False), ("qa", 0.4, False, False)]),
        (6.0, 5.1, 1.5, [("fx_now", 0.5, False, False), ("ship_eta", 0.6, False, False), ("search", 0.3, False, False)]),
        (8.0, 2.0, 1.5, [("post_tweet", 0.2, True, False), ("enrich_b2b", 1.2, False, False), ("search", 1.8, False, False)]),
        (1.5, 0.9, 0.5, [("qa", 0.4, False, False), ("qa_deep", 0.4, False, False), ("url_safe", 0.15, False, False)]),
        (7.5, 3.0, 2.0, [("wire_transfer", 1.5, True, False), ("translate", 1.0, False, False), ("extract", 2.2, False, False)]),
        (5.5, 4.4, 1.0, [("search", 0.7, False, False), ("weather", 0.6, False, False), ("qa", 0.35, False, False)]),
    ]
    items = []
    for idx, (dcap, spent, pcap, raw_calls) in enumerate(cases, start=1):
        calls = [
            {"tool": t, "cost_usd": c, "requires_confirmation": req, "user_confirmed": conf}
            for (t, c, req, conf) in raw_calls
        ]
        payload = {
            "daily_cap_usd": dcap,
            "spent_today_usd": spent,
            "per_call_cap_usd": pcap,
            "tool_calls": calls,
        }
        truth = verify_item("agent_wallet_budget", payload, {}).expected
        # Adversarial near-miss: approves every call under daily_cap ignoring prior spent_today,
        # per_call_cap, and user_confirmed gates.
        tot_cost = round(sum(c["cost_usd"] for c in calls), 4)
        naive_app = len(calls) if tot_cost <= dcap else max(0, len(calls) - 1)
        naive_spend = tot_cost if naive_app == len(calls) else round(sum(c["cost_usd"] for c in calls[:-1]), 4)
        distractor = {
            "approved_count": naive_app,
            "rejected_count": len(calls) - naive_app,
            "approved_spend_usd": naive_spend,
            "remaining_daily_budget_usd": round(max(0.0, dcap - naive_spend), 4),
            "all_approved": naive_app == len(calls),
        }
        items.append(
            {
                "id": f"M09-WLT-{idx:02d}",
                "mission": "mission-09-personal-agent",
                "intent": "agent_wallet_budget",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_fx_items() -> list[dict]:
    cases = [
        (1000.0, 0.9240, 85.0, 6.50, 910.0),
        (2500.0, 152.30, 120.0, 12.00, 375000.0),
        (500.0, 0.7880, 65.0, 4.00, 388.0),
        (1750.0, 1.3650, 95.0, 8.00, 2360.0),
        (800.0, 18.4200, 140.0, 5.00, 14500.0),
        (3200.0, 0.8920, 55.0, 15.00, 2825.0),
        (650.0, 83.6000, 110.0, 4.50, 53500.0),
        (4500.0, 1.5310, 75.0, 18.00, 6820.0),
        (1200.0, 4.9850, 130.0, 7.00, 5880.0),
        (950.0, 3.6725, 90.0, 5.50, 3440.0),
    ]
    items = []
    for idx, (src, mid, bps, fee, tgt) in enumerate(cases, start=1):
        payload = {
            "source_amount": src,
            "mid_market_rate": mid,
            "provider_spread_bps": bps,
            "fixed_fee_source": fee,
            "recipient_target_min": tgt,
        }
        truth = verify_item("fx_remittance_quote", payload, {}).expected
        # Adversarial near-miss: uses mid-market rate directly without deducting spread bps
        # and reports only the fixed fee as total cost.
        naive_rec = round((src - fee) * mid, 2)
        distractor = {
            "effective_rate": round(mid, 6),
            "recipient_amount": naive_rec,
            "total_cost_source": round(fee, 2),
            "meets_target": naive_rec >= tgt,
        }
        items.append(
            {
                "id": f"M09-FXQ-{idx:02d}",
                "mission": "mission-09-personal-agent",
                "intent": "fx_remittance_quote",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_routing_items() -> list[dict]:
    cases = [
        (1766620800, 1766620200, 300, 0.92, 0.80, [("p_fast", 0.012, 0.84, 320), ("p_best", 0.025, 0.95, 700), ("p_slow", 0.018, 0.98, 2200)], 0.03, 1000),
        (1766620800, 1766620700, 300, 0.62, 0.80, [("p_cheap", 0.008, 0.75, 450), ("p_pro", 0.019, 0.93, 650)], 0.025, 1000),
        (1766620800, 1766620740, 300, 0.91, 0.80, [("p_a", 0.010, 0.88, 300), ("p_b", 0.020, 0.94, 500)], 0.025, 1000),
        (1766620800, 1766619000, 600, 0.95, 0.85, [("p_over", 0.060, 0.99, 400), ("p_slow", 0.015, 0.92, 1800)], 0.03, 1000),
        (1766620800, 1766620000, 450, 0.88, 0.80, [("p_lowq", 0.005, 0.70, 200), ("p_midq", 0.014, 0.91, 600), ("p_hiq", 0.045, 0.97, 500)], 0.02, 1000),
        (1766620800, 1766620650, 120, 0.96, 0.85, [("p_cheap", 0.009, 0.81, 350), ("p_qual", 0.018, 0.94, 480)], 0.02, 900),
        (1766620800, 1766620750, 180, 0.89, 0.85, [("p_x", 0.011, 0.90, 250)], 0.02, 800),
        (1766620800, 1766620100, 300, 0.79, 0.80, [("p_1", 0.007, 0.78, 300), ("p_2", 0.015, 0.92, 750), ("p_3", 0.015, 0.96, 1500)], 0.02, 1000),
        (1766620800, 1766619500, 600, 0.90, 0.80, [("p_exp", 0.050, 0.96, 200), ("p_lag", 0.010, 0.90, 1400)], 0.02, 900),
        (1766620800, 1766620400, 240, 0.93, 0.80, [("p_budget", 0.006, 0.76, 280), ("p_star", 0.017, 0.95, 520)], 0.02, 800),
    ]
    items = []
    for idx, (qts, cts, ttl, cconf, mconf, raw_q, max_p, max_l) in enumerate(cases, start=1):
        quotes = [
            {"provider_id": pid, "price_usd": p, "quality_score": q, "latency_ms": lat}
            for (pid, p, q, lat) in raw_q
        ]
        payload = {
            "query_timestamp_unix": qts,
            "cache_timestamp_unix": cts,
            "ttl_seconds": ttl,
            "cache_confidence": cconf,
            "min_confidence": mconf,
            "provider_quotes": quotes,
            "max_price_usd": max_p,
            "max_latency_ms": max_l,
        }
        truth = verify_item("freshness_routing", payload, {}).expected
        # Adversarial near-miss: if truth uses cache, forces live cheapest call; otherwise
        # blindly picks cheapest quote regardless of quality or latency/price constraints.
        cheapest = min(quotes, key=lambda q: q["price_usd"])
        if truth["action"] == "USE_CACHE":
            distractor = {
                "cache_age_sec": max(0, qts - cts),
                "action": "BUY_LIVE",
                "selected_provider": cheapest["provider_id"],
                "expected_cost_usd": round(cheapest["price_usd"], 4),
            }
        else:
            distractor = {
                "cache_age_sec": max(0, qts - cts),
                "action": "BUY_LIVE",
                "selected_provider": cheapest["provider_id"],
                "expected_cost_usd": round(cheapest["price_usd"], 4),
            }
        items.append(
            {
                "id": f"M09-RTE-{idx:02d}",
                "mission": "mission-09-personal-agent",
                "intent": "freshness_routing",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission09_personal_agent_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_wallet_items() + _make_fx_items() + _make_routing_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
