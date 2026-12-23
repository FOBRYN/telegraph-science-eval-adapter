"""Core types, canonical SHA-256 digests, and integrity safeguards for Telegraph Evaluator Adapters."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
import hashlib
import json
import math
from typing import Any


ADAPTER_SCHEMA_VERSION = "1.0.0"


def canonical_json(obj: Any) -> str:
    """Deterministic JSON serialization for reproducible provenance digests."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_canonical(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    weight: float
    detail: str


@dataclass(frozen=True)
class AdapterEvaluation:
    schema_version: str
    adapter_id: str
    adapter_version: str
    intent: str
    item_id: str
    score: float
    verdict: str  # "PASS" | "PARTIAL" | "FAIL"
    checks: list[CheckResult]
    input_digest: str
    output_digest: str
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_score(score: float) -> float:
    if not isinstance(score, (int, float)) or not math.isfinite(score):
        raise ValueError(f"Non-finite adapter score rejected: {score!r}")
    if score < 0.0 or score > 1.0:
        raise ValueError(f"Out-of-range adapter score rejected: {score!r}")
    return round(float(score), 6)


def verdict_from_score(score: float) -> str:
    if score >= 0.85:
        return "PASS"
    if score >= 0.50:
        return "PARTIAL"
    return "FAIL"


def build_evaluation(
    *,
    adapter_id: str,
    adapter_version: str,
    intent: str,
    item_id: str,
    input_payload: dict[str, Any],
    candidate_output: dict[str, Any],
    checks: list[CheckResult],
    warnings: list[str] | None = None,
) -> AdapterEvaluation:
    total_weight = sum(c.weight for c in checks)
    if total_weight <= 0.0 or not math.isfinite(total_weight):
        raise ValueError("Adapter checks must have positive finite total weight.")
    earned = sum(c.weight for c in checks if c.passed)
    score = validate_score(earned / total_weight)
    return AdapterEvaluation(
        schema_version=ADAPTER_SCHEMA_VERSION,
        adapter_id=adapter_id,
        adapter_version=adapter_version,
        intent=intent,
        item_id=item_id,
        score=score,
        verdict=verdict_from_score(score),
        checks=checks,
        input_digest=sha256_canonical(input_payload),
        output_digest=sha256_canonical(candidate_output),
        warnings=list(warnings or []),
    )
