"""Generate the 30-item paired evaluation pool for Telegraph Season II Part 2 — Mission 11 (Autonomous Systems)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_autonomous import verify_item


def _make_battery_items() -> list[dict[str, Any]]:
    cases = [
        (500.0, 0.95, 0.20, 12.0, 36.0, 420.0, 2.0, 80.0),
        (500.0, 0.90, 0.20, 25.0, 36.0, 450.0, 3.0, 90.0),
        (1200.0, 1.00, 0.25, 30.0, 45.0, 600.0, 4.0, 75.0),
        (800.0, 0.85, 0.20, 22.0, 40.0, 520.0, 5.0, 85.0),
        (2500.0, 0.95, 0.15, 60.0, 50.0, 900.0, 8.0, 60.0),
        (350.0, 0.90, 0.20, 10.0, 30.0, 380.0, 1.5, 70.0),
        (1000.0, 0.80, 0.25, 18.0, 36.0, 550.0, 3.5, 80.0),
        (1600.0, 0.95, 0.20, 45.0, 48.0, 720.0, 6.0, 65.0),
        (600.0, 0.90, 0.20, 16.0, 32.0, 480.0, 2.5, 95.0),
        (4000.0, 0.98, 0.15, 90.0, 60.0, 1200.0, 12.0, 55.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (cap, soc, res, dist, spd, base_w, pkg, wkg) in enumerate(cases, start=1):
        payload = {
            "battery_capacity_wh": cap,
            "start_soc_ratio": soc,
            "min_reserve_soc_ratio": res,
            "mission_distance_km": dist,
            "cruise_speed_kmh": spd,
            "base_power_w": base_w,
            "payload_kg": pkg,
            "power_w_per_kg": wkg,
        }
        truth = verify_item("battery_mission", payload, {}).expected
        # Adversarial near-miss: omits payload power draw (uses only base_power_w).
        dur = dist / spd
        wrong_wh = base_w * dur
        wrong_soc = (cap * soc - wrong_wh) / cap
        distractor = {
            "mission_hours": truth["mission_hours"],
            "energy_used_wh": round(wrong_wh, 2),
            "end_soc_ratio": round(wrong_soc, 4),
            "feasible": wrong_soc >= res,
        }
        items.append(
            {
                "id": f"M11-BAT-{idx:02d}",
                "mission": "mission-11-autonomous",
                "intent": "battery_mission",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_braking_items() -> list[dict[str, Any]]:
    cases = [
        (20.0, 0.25, 0.75, 40.0),
        (25.0, 0.30, 0.40, 80.0),
        (15.0, 0.20, 0.80, 25.0),
        (30.0, 0.35, 0.65, 95.0),
        (18.0, 0.40, 0.30, 60.0),
        (12.0, 0.15, 0.85, 15.0),
        (28.0, 0.25, 0.70, 62.0),
        (22.0, 0.30, 0.50, 58.0),
        (10.0, 0.20, 0.60, 12.0),
        (33.0, 0.25, 0.75, 85.0),
    ]
    items: list[dict[str, Any]] = []
    for idx, (v, lat, mu, obs) in enumerate(cases, start=1):
        payload = {
            "speed_mps": v,
            "perception_latency_s": lat,
            "friction_mu": mu,
            "obstacle_distance_m": obs,
        }
        truth = verify_item("braking_safety", payload, {}).expected
        # Adversarial near-miss: drops reaction_distance_m from total stopping distance.
        wrong_stop = truth["braking_distance_m"]
        wrong_clr = obs - wrong_stop
        distractor = {
            "reaction_distance_m": 0.0,
            "braking_distance_m": truth["braking_distance_m"],
            "total_stopping_m": round(wrong_stop, 3),
            "clearance_m": round(wrong_clr, 3),
            "is_safe": wrong_clr >= 0.0,
        }
        items.append(
            {
                "id": f"M11-BRK-{idx:02d}",
                "mission": "mission-11-autonomous",
                "intent": "braking_safety",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def _make_fusion_items() -> list[dict[str, Any]]:
    cases = [
        [{"value": 10.0, "sigma": 0.2}, {"value": 10.6, "sigma": 0.8}],
        [{"value": 42.1, "sigma": 0.5}, {"value": 41.5, "sigma": 0.15}, {"value": 42.8, "sigma": 1.0}],
        [{"value": 100.0, "sigma": 2.0}, {"value": 103.0, "sigma": 0.5}],
        [{"value": 5.20, "sigma": 0.1}, {"value": 5.50, "sigma": 0.4}, {"value": 5.10, "sigma": 0.2}],
        [{"value": 25.0, "sigma": 1.5}, {"value": 24.2, "sigma": 0.3}],
        [{"value": 0.80, "sigma": 0.05}, {"value": 0.92, "sigma": 0.20}],
        [{"value": 75.0, "sigma": 0.4}, {"value": 77.0, "sigma": 1.2}, {"value": 74.6, "sigma": 0.6}],
        [{"value": 18.4, "sigma": 0.25}, {"value": 19.2, "sigma": 1.0}],
        [{"value": 310.0, "sigma": 5.0}, {"value": 316.0, "sigma": 1.0}],
        [{"value": 1.20, "sigma": 0.08}, {"value": 1.35, "sigma": 0.32}, {"value": 1.18, "sigma": 0.16}],
    ]
    items: list[dict[str, Any]] = []
    for idx, readings in enumerate(cases, start=1):
        payload = {"readings": readings}
        truth = verify_item("sensor_fusion", payload, {}).expected
        # Adversarial near-miss: unweighted arithmetic average of sensor values and sigmas.
        unw_mean = sum(r["value"] for r in readings) / len(readings)
        unw_sig = sum(r["sigma"] for r in readings) / len(readings)
        distractor = {
            "fused_mean": round(unw_mean, 5),
            "fused_variance": round(unw_sig ** 2, 6),
            "fused_sigma": round(unw_sig, 5),
        }
        items.append(
            {
                "id": f"M11-FUS-{idx:02d}",
                "mission": "mission-11-autonomous",
                "intent": "sensor_fusion",
                "payload": payload,
                "ground_truth": truth,
                "adversarial_distractor": distractor,
            }
        )
    return items


def build_pool() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "eval_pool" / "mission11_autonomous_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    items = _make_battery_items() + _make_braking_items() + _make_fusion_items()
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for item in items:
            fh.write(json.dumps(item, sort_keys=True) + "\n")
    print(f"Wrote {len(items)} items to {out}")
    return out


if __name__ == "__main__":
    build_pool()
