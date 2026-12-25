"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 11 (Autonomous Systems).

Covers three robotics & autonomous vehicle verification intents:
1. battery_mission  — usable Wh energy budget, mission Wh consumption, remaining reserve %, and feasibility verdict.
2. braking_safety   — reaction distance + kinematic braking distance v^2/(2*mu*g), total stop distance, and safety verdict.
3. sensor_fusion    — inverse-variance weighted 1D sensor fusion mean, fused variance, and fused sigma.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class VerificationResult:
    passed: bool
    score: float
    errors: tuple[str, ...]
    expected: dict[str, Any]


def _close(actual: Any, expected: float, tol: float) -> bool:
    if not isinstance(actual, (int, float)) or isinstance(actual, bool):
        return False
    return abs(float(actual) - expected) <= tol


def verify_battery_mission(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify UAV/UGV battery energy budget, reserve margin, and mission feasibility."""
    capacity_wh = float(payload["battery_capacity_wh"])
    soc_start = float(payload["start_soc_ratio"])
    min_reserve = float(payload["min_reserve_soc_ratio"])
    distance_km = float(payload["mission_distance_km"])
    speed_kmh = float(payload["cruise_speed_kmh"])
    base_power_w = float(payload["base_power_w"])
    payload_kg = float(payload["payload_kg"])
    w_per_kg = float(payload["power_w_per_kg"])

    duration_hr = distance_km / speed_kmh
    total_power_w = base_power_w + payload_kg * w_per_kg
    energy_used_wh = total_power_w * duration_hr
    start_wh = capacity_wh * soc_start
    end_wh = start_wh - energy_used_wh
    end_soc = end_wh / capacity_wh
    feasible = end_soc >= min_reserve

    expected = {
        "mission_hours": round(duration_hr, 4),
        "energy_used_wh": round(energy_used_wh, 2),
        "end_soc_ratio": round(end_soc, 4),
        "feasible": feasible,
    }

    errors: list[str] = []
    for k, tol in (("mission_hours", 1e-3), ("energy_used_wh", 0.5), ("end_soc_ratio", 1e-3)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("feasible") is not expected["feasible"]:
        errors.append("feasible mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_braking_safety(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify autonomous vehicle stopping distance (reaction + kinematic braking) vs obstacle clearance."""
    speed_mps = float(payload["speed_mps"])
    latency_s = float(payload["perception_latency_s"])
    friction_mu = float(payload["friction_mu"])
    obstacle_dist_m = float(payload["obstacle_distance_m"])
    g = 9.80665

    reaction_m = speed_mps * latency_s
    braking_m = (speed_mps ** 2) / (2.0 * friction_mu * g)
    total_stop_m = reaction_m + braking_m
    clearance_m = obstacle_dist_m - total_stop_m
    is_safe = clearance_m >= 0.0

    expected = {
        "reaction_distance_m": round(reaction_m, 3),
        "braking_distance_m": round(braking_m, 3),
        "total_stopping_m": round(total_stop_m, 3),
        "clearance_m": round(clearance_m, 3),
        "is_safe": is_safe,
    }

    errors: list[str] = []
    for k in ("reaction_distance_m", "braking_distance_m", "total_stopping_m", "clearance_m"):
        if not _close(candidate.get(k), expected[k], 0.05):
            errors.append(f"{k} mismatch")
    if candidate.get("is_safe") is not expected["is_safe"]:
        errors.append("is_safe mismatch")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_sensor_fusion(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify inverse-variance weighted Gaussian fusion of multiple independent 1D sensors."""
    readings: list[dict[str, float]] = payload["readings"]  # [{"value": ..., "sigma": ...}]
    weights = [1.0 / (float(r["sigma"]) ** 2) for r in readings]
    sum_w = sum(weights)
    fused_mean = sum(w * float(r["value"]) for w, r in zip(weights, readings)) / sum_w
    fused_var = 1.0 / sum_w
    fused_sigma = math.sqrt(fused_var)

    expected = {
        "fused_mean": round(fused_mean, 5),
        "fused_variance": round(fused_var, 6),
        "fused_sigma": round(fused_sigma, 5),
    }

    errors: list[str] = []
    if not _close(candidate.get("fused_mean"), expected["fused_mean"], 1e-3):
        errors.append("fused_mean mismatch")
    if not _close(candidate.get("fused_variance"), expected["fused_variance"], 1e-4):
        errors.append("fused_variance mismatch")
    if not _close(candidate.get("fused_sigma"), expected["fused_sigma"], 1e-3):
        errors.append("fused_sigma mismatch")

    score = max(0.0, 1.0 - len(errors) / 3.0)
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "battery_mission": verify_battery_mission,
    "braking_safety": verify_braking_safety,
    "sensor_fusion": verify_sensor_fusion,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported autonomous eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
