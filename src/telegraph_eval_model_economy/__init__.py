"""Deterministic evaluation adapters for Telegraph Season II Part 2 — Mission 10 (Model Economy).

Covers three AI inference & compute economics verification intents:
1. inference_cost     — token billing with cached input discount, output tokens, batch discount, and blended $/1M tokens.
2. gpu_cluster_econ   — GPU fleet utilization, hourly cost, throughput (tok/s), and served $/1M output tokens.
3. router_sla         — multi-model cascade router weighted cost, p95 latency, quality score, and SLA verdict.
"""

from __future__ import annotations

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


def verify_inference_cost(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify exact LLM inference cost with prompt caching and optional batch discount."""
    uncached_in = float(payload["uncached_input_tokens"])
    cached_in = float(payload["cached_input_tokens"])
    out_toks = float(payload["output_tokens"])
    in_price_m = float(payload["input_usd_per_1m"])
    cache_discount = float(payload["cache_discount_ratio"])  # e.g. 0.75 means 75% off (pay 25%)
    out_price_m = float(payload["output_usd_per_1m"])
    batch_discount = float(payload.get("batch_discount_ratio", 0.0))

    raw_in_cost = (uncached_in / 1_000_000.0) * in_price_m
    cached_cost = (cached_in / 1_000_000.0) * in_price_m * (1.0 - cache_discount)
    out_cost = (out_toks / 1_000_000.0) * out_price_m
    subtotal = raw_in_cost + cached_cost + out_cost
    total_usd = subtotal * (1.0 - batch_discount)
    total_tokens = uncached_in + cached_in + out_toks
    blended_per_1m = (total_usd / total_tokens) * 1_000_000.0

    expected = {
        "input_cost_usd": round(raw_in_cost + cached_cost, 6),
        "output_cost_usd": round(out_cost, 6),
        "total_cost_usd": round(total_usd, 6),
        "blended_usd_per_1m": round(blended_per_1m, 4),
    }

    errors: list[str] = []
    for k, tol in (("input_cost_usd", 1e-4), ("output_cost_usd", 1e-4), ("total_cost_usd", 1e-4), ("blended_usd_per_1m", 0.01)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_gpu_cluster_econ(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify self-hosted GPU cluster unit economics per 1M generated output tokens."""
    num_gpus = int(payload["num_gpus"])
    usd_per_gpu_hr = float(payload["usd_per_gpu_hour"])
    peak_tps_per_gpu = float(payload["peak_output_tps_per_gpu"])
    utilization = float(payload["utilization_ratio"])
    api_benchmark_per_1m = float(payload["api_benchmark_usd_per_1m"])

    hourly_cost = num_gpus * usd_per_gpu_hr
    effective_tps = num_gpus * peak_tps_per_gpu * utilization
    tokens_per_hour = effective_tps * 3600.0
    self_hosted_per_1m = (hourly_cost / tokens_per_hour) * 1_000_000.0
    savings_pct = ((api_benchmark_per_1m - self_hosted_per_1m) / api_benchmark_per_1m) * 100.0
    cheaper_self_hosted = self_hosted_per_1m < api_benchmark_per_1m

    expected = {
        "hourly_cluster_usd": round(hourly_cost, 2),
        "effective_output_tps": round(effective_tps, 2),
        "self_hosted_usd_per_1m": round(self_hosted_per_1m, 4),
        "savings_vs_api_pct": round(savings_pct, 2),
        "cheaper_self_hosted": cheaper_self_hosted,
    }

    errors: list[str] = []
    for k, tol in (("hourly_cluster_usd", 0.05), ("effective_output_tps", 0.5), ("self_hosted_usd_per_1m", 0.01), ("savings_vs_api_pct", 0.1)):
        if not _close(candidate.get(k), expected[k], tol):
            errors.append(f"{k} mismatch")
    if candidate.get("cheaper_self_hosted") is not expected["cheaper_self_hosted"]:
        errors.append("cheaper_self_hosted mismatch")

    score = max(0.0, 1.0 - 0.2 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


def verify_router_sla(payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    """Verify two-tier model router blended cost, quality, latency, and SLA pass boolean."""
    fast_share = float(payload["fast_tier_share"])
    fast_cost = float(payload["fast_cost_per_req"])
    strong_cost = float(payload["strong_cost_per_req"])
    fast_acc = float(payload["fast_accuracy"])
    strong_acc = float(payload["strong_accuracy"])
    fast_ms = float(payload["fast_latency_ms"])
    strong_ms = float(payload["strong_latency_ms"])
    max_cost = float(payload["sla_max_cost_per_req"])
    min_acc = float(payload["sla_min_accuracy"])
    max_ms = float(payload["sla_max_avg_latency_ms"])

    strong_share = 1.0 - fast_share
    blended_cost = fast_share * fast_cost + strong_share * strong_cost
    blended_acc = fast_share * fast_acc + strong_share * strong_acc
    blended_ms = fast_share * fast_ms + strong_share * strong_ms
    meets_sla = (blended_cost <= max_cost) and (blended_acc >= min_acc) and (blended_ms <= max_ms)

    expected = {
        "blended_cost_per_req": round(blended_cost, 6),
        "blended_accuracy": round(blended_acc, 4),
        "blended_latency_ms": round(blended_ms, 2),
        "meets_sla": meets_sla,
    }

    errors: list[str] = []
    if not _close(candidate.get("blended_cost_per_req"), expected["blended_cost_per_req"], 1e-4):
        errors.append("blended_cost_per_req mismatch")
    if not _close(candidate.get("blended_accuracy"), expected["blended_accuracy"], 1e-3):
        errors.append("blended_accuracy mismatch")
    if not _close(candidate.get("blended_latency_ms"), expected["blended_latency_ms"], 0.5):
        errors.append("blended_latency_ms mismatch")
    if candidate.get("meets_sla") is not expected["meets_sla"]:
        errors.append("meets_sla mismatch")

    score = max(0.0, 1.0 - 0.25 * len(errors))
    return VerificationResult(passed=len(errors) == 0, score=round(score, 4), errors=tuple(errors), expected=expected)


VERIFIERS = {
    "inference_cost": verify_inference_cost,
    "gpu_cluster_econ": verify_gpu_cluster_econ,
    "router_sla": verify_router_sla,
}


def verify_item(intent: str, payload: dict[str, Any], candidate: dict[str, Any]) -> VerificationResult:
    if intent not in VERIFIERS:
        raise KeyError(f"Unsupported model economy eval intent: {intent}")
    return VERIFIERS[intent](payload, candidate)
