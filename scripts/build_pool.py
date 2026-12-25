"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 04 (Legal)."""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_legal import verify_item


def _make_deadline_items() -> list[dict[str, Any]]:
    cases = [
        ("2026-06-05", 15, [], "2026-06-22"),  # raw 2026-06-20 (Sat) -> rolls to Mon 2026-06-22
        ("2026-06-05", 15, ["2026-06-22"], "2026-06-23"),  # Sat + Mon holiday -> Tue 2026-06-23
        ("2026-07-01", 3, ["2026-07-04"], "2026-07-06"),  # Sat Jul 4 -> Mon Jul 6
        ("2026-07-01", 3, ["2026-07-04"], "2026-07-07"),  # late by 1 day
        ("2026-08-03", 14, [], "2026-08-17"),  # exact Mon
        ("2026-08-07", 21, [], "2026-08-29"),  # Fri + 21 = Fri Aug 28 -> late
        ("2026-09-01", 5, ["2026-09-07"], "2026-09-08"),  # Sun Sep 6 + Labor Day Sep 7 -> Tue Sep 8
        ("2026-10-01", 30, [], "2026-11-02"),  # Sat Oct 31 -> Mon Nov 2
        ("2026-11-11", 14, ["2026-11-26"], "2026-11-25"),  # Wed Nov 25 timely
        ("2026-12-01", 25, ["2026-12-25"], "2026-12-28"),  # Sat Dec 26 -> Mon Dec 28
    ]
    items: list[dict[str, Any]] = []
    for idx, (trig, days, hols, filed) in enumerate(cases, start=1):
        payload = {
            "trigger_date": trig,
            "period_days": days,
            "court_holidays": hols,
            "filed_date": filed,
        }
        truth = verify_item("deadline_computation", payload, {}).expected
        # Adversarial near-miss: uses raw calendar date without weekend/holiday roll-forward.
        raw_due = date.fromisoformat(trig) + timedelta(days=days)
        filed_d = date.fromisoformat(filed)
        distractor = {
            "effective_deadline": raw_due.isoformat(),
            "timely": filed_d <= raw_due,
            "days_before_deadline": (raw_due - filed_d).days,
        }
        if distractor == truth:
            shifted = raw_due + timedelta(days=2)
            distractor = {
                "effective_deadline": shifted.isoformat(),
                "timely": filed_d <= shifted,
                "days_before_deadline": (shifted - filed_d).days,
            }
        items.append(
            {
                "id": f"M04-DDL-{idx:02d}",
                "mission": "mission-04-legal",
                "intent": "deadline_computation",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_damages_items() -> list[dict[str, Any]]:
    cases = [
        (500_000.0, 75_000.0, 9.0, "2025-01-15", "2026-07-15"),
        (1_200_000.0, 200_000.0, 6.0, "2024-06-01", "2026-06-01"),
        (250_000.0, 50_000.0, 10.0, "2025-03-10", "2026-09-10"),
        (800_000.0, 100_000.0, 8.0, "2025-05-01", "2026-11-01"),
        (3_000_000.0, 450_000.0, 5.5, "2024-01-01", "2026-01-01"),
        (150_000.0, 25_000.0, 12.0, "2025-09-01", "2026-09-01"),
        (950_000.0, 150_000.0, 7.5, "2025-02-01", "2026-08-01"),
        (400_000.0, 60_000.0, 9.0, "2025-04-15", "2026-10-15"),
        (2_000_000.0, 350_000.0, 6.5, "2024-11-01", "2026-11-01"),
        (600_000.0, 90_000.0, 8.5, "2025-06-15", "2026-12-15"),
    ]
    items: list[dict[str, Any]] = []
    for idx, (gross, mit, rate, b_dt, j_dt) in enumerate(cases, start=1):
        payload = {
            "gross_damages_usd": gross,
            "mitigation_offset_usd": mit,
            "statutory_interest_pct": rate,
            "breach_date": b_dt,
            "judgment_date": j_dt,
        }
        truth = verify_item("damages_interest", payload, {}).expected
        # Adversarial near-miss: computes prejudgment interest on gross_damages before subtracting mitigation.
        elapsed = truth["elapsed_days"]
        wrong_int = gross * (rate / 100.0) * (elapsed / 365.0)
        distractor = {
            "net_principal_usd": truth["net_principal_usd"],
            "elapsed_days": elapsed,
            "prejudgment_interest_usd": round(wrong_int, 2),
            "total_award_usd": round(truth["net_principal_usd"] + wrong_int, 2),
        }
        items.append(
            {
                "id": f"M04-DMG-{idx:02d}",
                "mission": "mission-04-legal",
                "intent": "damages_interest",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_waterfall_items() -> list[dict[str, Any]]:
    cases = [
        (20_000_000.0, 10_000_000.0, 1.0, 0.25),  # pref=10M > conv=5M -> preference
        (60_000_000.0, 10_000_000.0, 1.0, 0.25),  # conv=15M > pref=10M -> convert
        (8_000_000.0, 10_000_000.0, 1.0, 0.30),   # underwater -> pref=8M, common=0
        (50_000_000.0, 15_000_000.0, 1.5, 0.35),  # pref=22.5M > conv=17.5M -> preference
        (100_000_000.0, 15_000_000.0, 1.5, 0.35), # conv=35M > pref=22.5M -> convert
        (30_000_000.0, 12_000_000.0, 1.0, 0.20),  # pref=12M > conv=6M -> preference
        (80_000_000.0, 12_000_000.0, 1.0, 0.20),  # conv=16M > pref=12M -> convert
        (15_000_000.0, 5_000_000.0, 2.0, 0.25),   # pref=10M > conv=3.75M -> preference
        (120_000_000.0, 20_000_000.0, 1.0, 0.30), # conv=36M > pref=20M -> convert
        (25_000_000.0, 8_000_000.0, 1.0, 0.40),   # conv=10M > pref=8M -> convert
    ]
    items: list[dict[str, Any]] = []
    for idx, (exit_p, inv, mult, own) in enumerate(cases, start=1):
        payload = {
            "exit_proceeds_usd": exit_p,
            "preferred_invested_usd": inv,
            "liq_pref_multiple": mult,
            "preferred_ownership_ratio": own,
        }
        truth = verify_item("cap_table_waterfall", payload, {}).expected
        # Adversarial near-miss: treats non-participating preferred as participating (double-dipping pref + pro-rata remainder).
        pref_claim = min(exit_p, inv * mult)
        part_pref = pref_claim + max(0.0, exit_p - pref_claim) * own
        distractor = {
            "preferred_election": "preference" if truth["preferred_election"] == "convert" else "convert",
            "preferred_payout_usd": round(part_pref, 2),
            "common_payout_usd": round(exit_p - part_pref, 2),
        }
        items.append(
            {
                "id": f"M04-CAP-{idx:02d}",
                "mission": "mission-04-legal",
                "intent": "cap_table_waterfall",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission04_legal_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_deadline_items() + _make_damages_items() + _make_waterfall_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
