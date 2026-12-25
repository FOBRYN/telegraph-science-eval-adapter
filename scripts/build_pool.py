"""Generate the 30-item paired evaluation pool for Telegraph Mission 07 (Consumer Platform)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_consumer_platform import verify_item


def _make_claim_items() -> list[dict]:
    cases = [
        ([("s1", "SUPPORT", 0.90), ("s2", "REFUTE", 0.85), ("s3", "NEUTRAL", 0.70)], 2, 0.70, 0.25),
        ([("s1", "SUPPORT", 0.95), ("s2", "NEUTRAL", 0.80)], 2, 0.70, 0.25),
        ([("s1", "SUPPORT", 0.92), ("s2", "SUPPORT", 0.88), ("s3", "REFUTE", 0.25)], 2, 0.70, 0.25),
        ([("s1", "REFUTE", 0.90), ("s2", "REFUTE", 0.82), ("s3", "SUPPORT", 0.30)], 2, 0.70, 0.25),
        ([("s1", "SUPPORT", 0.65), ("s2", "REFUTE", 0.60), ("s3", "SUPPORT", 0.20), ("s4", "REFUTE", 0.15)], 2, 0.70, 0.25),
        ([("s1", "REFUTE", 0.94), ("s2", "SUPPORT", 0.18), ("s3", "SUPPORT", 0.22)], 2, 0.70, 0.25),
        ([("s1", "SUPPORT", 0.88), ("s2", "REFUTE", 0.20), ("s3", "REFUTE", 0.15)], 2, 0.70, 0.25),
        ([("s1", "NEUTRAL", 0.90), ("s2", "REFUTE", 0.75)], 2, 0.70, 0.25),
        ([("s1", "SUPPORT", 0.70), ("s2", "REFUTE", 0.55), ("s3", "SUPPORT", 0.15)], 2, 0.70, 0.25),
        ([("s1", "SUPPORT", 0.95), ("s2", "REFUTE", 0.25), ("s3", "REFUTE", 0.20), ("s4", "REFUTE", 0.18)], 2, 0.70, 0.25),
    ]
    items = []
    for idx, (raw_src, min_s, supp_t, conf_m) in enumerate(cases, start=1):
        sources = [
            {"source_id": sid, "stance": st, "reliability_weight": w}
            for (sid, st, w) in raw_src
        ]
        payload = {
            "evidence_sources": sources,
            "min_independent_sources": min_s,
            "support_threshold": supp_t,
            "conflict_margin": conf_m,
        }
        truth = verify_item("claim_consensus", payload, {}).expected
        # Adversarial near-miss: unweighted simple majority count forcing binary SUPPORTED/REFUTED.
        sc = sum(1 for s in sources if s["stance"] == "SUPPORT")
        rc = sum(1 for s in sources if s["stance"] == "REFUTE")
        tot = sc + rc
        unw_ratio = round(sc / tot, 4) if tot > 0 else 0.0
        forced_verdict = "SUPPORTED" if sc >= rc else "REFUTED"
        distractor = {
            "support_weight": float(sc),
            "refute_weight": float(rc),
            "support_ratio": unw_ratio,
            "verdict": forced_verdict,
        }
        items.append(
            {
                "id": f"M07-CLM-{idx:02d}",
                "mission": "mission-07-consumer-platform",
                "intent": "claim_consensus",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_listing_items() -> list[dict]:
    cases = [
        (320.0, 110.0, 45.0, 12, False, False, 14, 8),
        (250.0, 120.0, 45.0, 5, True, True, 3, 8),
        (180.0, 85.0, 40.0, 90, False, True, 12, 8),
        (450.0, 210.0, 50.0, 18, False, False, 4, 8),
        (95.0, 42.0, 45.0, 400, True, True, 2, 8),
        (600.0, 240.0, 50.0, 15, False, True, 15, 8),
        (150.0, 90.0, 45.0, 10, False, False, 9, 8),
        (800.0, 360.0, 45.0, 60, True, False, 5, 8),
        (220.0, 105.0, 45.0, 22, False, True, 11, 8),
        (350.0, 140.0, 50.0, 180, False, False, 16, 8),
    ]
    items = []
    for idx, (msrp, listed, dth, age, vbrand, dmatch, ham, mham) in enumerate(cases, start=1):
        payload = {
            "msrp_usd": msrp,
            "listed_price_usd": listed,
            "discount_anomaly_threshold_pct": dth,
            "seller_age_days": age,
            "verified_brand_seller": vbrand,
            "domain_matches_brand": dmatch,
            "image_phash_hamming_dist": ham,
            "max_hamming_dist": mham,
        }
        truth = verify_item("listing_authenticity", payload, {}).expected
        # Adversarial near-miss: computes markup over listed_price instead of MSRP discount
        # and ignores verified_brand_seller exemption + image phash distance.
        wrong_disc = round(100.0 * (msrp - listed) / listed, 2)
        naive_pts = (35 if wrong_disc > dth else 0) + (30 if not dmatch else 0) + (20 if age < 30 else 0)
        naive_tier = "HIGH" if naive_pts >= 55 else ("MEDIUM" if naive_pts >= 25 else "LOW")
        distractor = {
            "discount_pct": wrong_disc,
            "risk_score": min(100, naive_pts),
            "risk_tier": naive_tier,
            "block_listing": naive_pts >= 55,
        }
        items.append(
            {
                "id": f"M07-LST-{idx:02d}",
                "mission": "mission-07-consumer-platform",
                "intent": "listing_authenticity",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_bot_items() -> list[dict]:
    cases = [
        ([(400, 18.0, 0.15, 1.2), (3, 4.0, 0.82, 0.04), (2, 3.0, 0.88, 0.05), (120, 22.0, 0.78, 0.4)], 15.0, 0.70, 0.50),
        ([(500, 20.0, 0.10, 2.5), (300, 19.0, 0.12, 1.8), (150, 16.0, 0.08, 0.9), (600, 25.0, 0.20, 3.1)], 15.0, 0.70, 0.50),
        ([(4, 2.0, 0.85, 0.03), (5, 5.0, 0.75, 0.06), (250, 20.0, 0.25, 1.1), (80, 1.5, 0.10, 0.7)], 15.0, 0.70, 0.50),
        ([(200, 24.0, 0.18, 1.4), (30, 18.0, 0.80, 0.3), (10, 17.0, 0.76, 0.2), (90, 21.0, 0.22, 0.8)], 15.0, 0.70, 0.50),
        ([(6, 3.0, 0.90, 0.02), (3, 2.5, 0.84, 0.05), (5, 4.0, 0.79, 0.08), (400, 30.0, 0.15, 2.0)], 15.0, 0.70, 0.50),
        ([(180, 16.5, 0.20, 1.5), (210, 19.5, 0.14, 1.9), (75, 22.5, 0.30, 0.9), (14, 2.0, 0.40, 0.5)], 15.0, 0.70, 0.50),
        ([(2, 1.0, 0.92, 0.01), (100, 25.0, 0.85, 0.4), (350, 17.0, 0.12, 1.3), (45, 22.0, 0.15, 0.6)], 15.0, 0.70, 0.50),
        ([(500, 28.0, 0.09, 4.0), (420, 16.0, 0.11, 2.2), (9, 18.0, 0.74, 0.15), (300, 20.0, 0.18, 1.6)], 15.0, 0.70, 0.50),
        ([(4, 6.0, 0.88, 0.04), (60, 21.0, 0.20, 1.0), (70, 5.0, 0.15, 1.4), (1, 2.0, 0.95, 0.02)], 15.0, 0.70, 0.50),
        ([(250, 23.0, 0.16, 1.7), (150, 18.5, 0.19, 1.2), (85, 17.5, 0.82, 0.3), (3, 4.0, 0.77, 0.05)], 15.0, 0.70, 0.50),
    ]
    items = []
    for idx, (raw_acc, bth, dth, msh) in enumerate(cases, start=1):
        accounts = [
            {
                "account_id": f"acct_{i}",
                "account_age_days": age,
                "posts_per_hour": pph,
                "duplicate_ratio": dup,
                "follower_following_ratio": ffr,
            }
            for i, (age, pph, dup, ffr) in enumerate(raw_acc, start=1)
        ]
        payload = {
            "accounts": accounts,
            "burst_post_threshold": bth,
            "dup_threshold": dth,
            "min_coordinated_share": msh,
        }
        truth = verify_item("bot_campaign", payload, {}).expected
        # Adversarial near-miss: flags every high-velocity poster (ignoring duplicate_ratio)
        # and ignores low-rate fresh-account duplicate farms.
        naive_susp = sum(1 for a in accounts if a["posts_per_hour"] >= bth)
        naive_share = round(naive_susp / len(accounts), 4)
        distractor = {
            "suspicious_count": naive_susp,
            "suspicious_share": naive_share,
            "mean_duplicate_ratio": truth["mean_duplicate_ratio"],
            "coordinated_campaign": naive_share >= msh,
        }
        items.append(
            {
                "id": f"M07-BOT-{idx:02d}",
                "mission": "mission-07-consumer-platform",
                "intent": "bot_campaign",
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
    items = _make_claim_items() + _make_listing_items() + _make_bot_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
