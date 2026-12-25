"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 05 (Conflict Intelligence)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_conflict_intel import verify_item


def _make_corridor_items() -> list[dict[str, Any]]:
    cases = [
        (6500.0, 9900.0, 14.0, 45.0, 620.0, 350_000.0),
        (6500.0, 9900.0, 14.0, 45.0, 620.0, 180_000.0),
        (4200.0, 7400.0, 16.0, 55.0, 590.0, 300_000.0),
        (8000.0, 11200.0, 15.0, 60.0, 640.0, 400_000.0),
        (5100.0, 8600.0, 13.0, 38.0, 600.0, 220_000.0),
        (7200.0, 10500.0, 17.0, 70.0, 610.0, 380_000.0),
        (3600.0, 6200.0, 12.0, 32.0, 580.0, 190_000.0),
        (9000.0, 12600.0, 18.0, 80.0, 650.0, 460_000.0),
        (5800.0, 9100.0, 15.0, 50.0, 630.0, 250_000.0),
        (6100.0, 9600.0, 14.5, 48.0, 615.0, 320_000.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (base_nm, re_nm, knots, f_day, f_px, war) in enumerate(cases, start=1):
        payload = {
            "base_route_nm": base_nm,
            "reroute_nm": re_nm,
            "vessel_speed_knots": knots,
            "fuel_tonnes_per_day": f_day,
            "fuel_usd_per_tonne": f_px,
            "war_risk_surcharge_usd": war,
        }
        truth = verify_item("corridor_disruption", payload, {}).expected
        # Adversarial near-miss: divides extra_nm by knots only (hours instead of days * 24) or drops war-risk comparison.
        wrong_net = truth["extra_fuel_usd"] + war
        distractor = {
            "extra_nm": truth["extra_nm"],
            "extra_days": truth["extra_days"],
            "extra_fuel_usd": truth["extra_fuel_usd"],
            "net_reroute_cost_usd": round(wrong_net, 2),
            "prefer_reroute": wrong_net < 0.0,
        }
        items.append(
            {
                "id": f"M05-CORR-{idx:02d}",
                "mission": "mission-05-conflict-intel",
                "intent": "corridor_disruption",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_corroboration_items() -> list[dict[str, Any]]:
    cases = [
        [{"origin_id": "sat-1", "reliability": 0.75, "geolocated": True}, {"origin_id": "sat-1", "reliability": 0.75, "geolocated": True}, {"origin_id": "local-2", "reliability": 0.60, "geolocated": False}],
        [{"origin_id": "wire-a", "reliability": 0.65, "geolocated": False}, {"origin_id": "wire-a", "reliability": 0.65, "geolocated": False}, {"origin_id": "wire-a", "reliability": 0.65, "geolocated": False}],
        [{"origin_id": "img-1", "reliability": 0.80, "geolocated": True}, {"origin_id": "ais-2", "reliability": 0.70, "geolocated": True}],
        [{"origin_id": "soc-1", "reliability": 0.40, "geolocated": False}, {"origin_id": "soc-1", "reliability": 0.40, "geolocated": False}],
        [{"origin_id": "sar-1", "reliability": 0.85, "geolocated": True}, {"origin_id": "sar-1", "reliability": 0.80, "geolocated": True}, {"origin_id": "port-2", "reliability": 0.50, "geolocated": False}],
        [{"origin_id": "rf-1", "reliability": 0.55, "geolocated": False}, {"origin_id": "rf-2", "reliability": 0.50, "geolocated": False}, {"origin_id": "rf-2", "reliability": 0.50, "geolocated": False}],
        [{"origin_id": "vid-1", "reliability": 0.70, "geolocated": True}, {"origin_id": "vid-2", "reliability": 0.65, "geolocated": True}, {"origin_id": "vid-1", "reliability": 0.60, "geolocated": True}],
        [{"origin_id": "press-1", "reliability": 0.45, "geolocated": False}, {"origin_id": "press-1", "reliability": 0.45, "geolocated": False}, {"origin_id": "press-1", "reliability": 0.45, "geolocated": False}],
        [{"origin_id": "geo-1", "reliability": 0.60, "geolocated": True}, {"origin_id": "geo-2", "reliability": 0.60, "geolocated": False}, {"origin_id": "geo-2", "reliability": 0.60, "geolocated": False}],
        [{"origin_id": "osint-a", "reliability": 0.50, "geolocated": True}, {"origin_id": "osint-a", "reliability": 0.50, "geolocated": True}, {"origin_id": "osint-b", "reliability": 0.50, "geolocated": False}],
    ]
    items: list[dict[str, Any]] = []
    for idx, reports in enumerate(cases, start=1):
        payload = {"reports": reports}
        truth = verify_item("source_corroboration", payload, {}).expected
        # Adversarial near-miss: fails to deduplicate syndicated origin_id copies before combining probabilities.
        miss_all = 1.0
        for r in reports:
            miss_all *= 1.0 - r["reliability"]
        conf_all = round(1.0 - miss_all, 4)
        distractor = {
            "unique_origins": len(reports),
            "geolocated_origins": sum(1 for r in reports if r["geolocated"]),
            "combined_confidence": conf_all,
            "tier": "confirmed" if (len(reports) >= 2 and any(r["geolocated"] for r in reports) and conf_all >= 0.85) else ("probable" if conf_all >= 0.60 else "unverified"),
        }
        if distractor == truth:
            distractor["unique_origins"] = truth["unique_origins"] + 1
            distractor["combined_confidence"] = round(min(0.9999, truth["combined_confidence"] + 0.08), 4)
        items.append(
            {
                "id": f"M05-CORR-SRC-{idx:02d}",
                "mission": "mission-05-conflict-intel",
                "intent": "source_corroboration",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_escalation_items() -> list[dict[str, Any]]:
    cases = [
        ([{"count": 10, "severity": 1.0}, {"count": 4, "severity": 3.0}, {"count": 2, "severity": 5.0}], 2.0, 0.8),
        ([{"count": 6, "severity": 1.0}, {"count": 2, "severity": 2.0}], 1.8, 0.6),
        ([{"count": 12, "severity": 2.0}, {"count": 5, "severity": 4.0}], 3.5, 1.0),
        ([{"count": 8, "severity": 1.5}, {"count": 3, "severity": 3.0}], 2.2, 0.5),
        ([{"count": 4, "severity": 1.0}, {"count": 1, "severity": 2.0}], 1.5, 0.5),
        ([{"count": 15, "severity": 1.0}, {"count": 6, "severity": 3.0}], 3.0, 0.9),
        ([{"count": 9, "severity": 2.0}, {"count": 4, "severity": 5.0}], 4.0, 0.7),
        ([{"count": 7, "severity": 1.0}, {"count": 3, "severity": 2.5}], 2.5, 0.6),
        ([{"count": 5, "severity": 3.0}, {"count": 2, "severity": 6.0}], 2.0, 0.6),
        ([{"count": 11, "severity": 1.5}, {"count": 2, "severity": 4.0}], 2.4, 0.5),
    ]
    items: list[dict[str, Any]] = []
    for idx, (inc, mean, std) in enumerate(cases, start=1):
        payload = {"incidents_7d": inc, "baseline_daily_mean": mean, "baseline_daily_std": std}
        truth = verify_item("escalation_index", payload, {}).expected
        # Adversarial near-miss: uses unweighted incident count instead of severity-weighted sum.
        raw_cnt = sum(x["count"] for x in inc)
        raw_rate = raw_cnt / 7.0
        raw_z = (raw_rate - mean) / std
        distractor = {
            "weighted_7d_total": round(float(raw_cnt), 2),
            "daily_rate_7d": round(raw_rate, 4),
            "z_score": round(raw_z, 4),
            "alert_level": "critical" if raw_z >= 2.5 else ("elevated" if raw_z >= 1.5 else "normal"),
        }
        items.append(
            {
                "id": f"M05-ESC-{idx:02d}",
                "mission": "mission-05-conflict-intel",
                "intent": "escalation_index",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission05_conflict_intel_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_corridor_items() + _make_corroboration_items() + _make_escalation_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
