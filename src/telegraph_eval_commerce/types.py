"""Core evaluation result schema and canonical digest helpers."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any


def canonical_sha256(obj: Any) -> str:
    """Return deterministic SHA-256 hex digest over canonical UTF-8 JSON."""
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class EvalResult:
    adapter_id: str
    adapter_version: str
    intent: str
    passed: bool
    score: float
    checks: dict[str, bool]
    violations: list[str] = field(default_factory=list)
    input_sha256: str = ""
    candidate_sha256: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.score, (int, float)) or not math.isfinite(self.score):
            raise ValueError(f"Non-finite score: {self.score!r}")
        if not (0.0 <= float(self.score) <= 1.0):
            raise ValueError(f"Score out of [0.0, 1.0]: {self.score!r}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "adapter_id": self.adapter_id,
            "adapter_version": self.adapter_version,
            "intent": self.intent,
            "passed": self.passed,
            "score": round(float(self.score), 6),
            "checks": dict(self.checks),
            "violations": list(self.violations),
            "input_sha256": self.input_sha256,
            "candidate_sha256": self.candidate_sha256,
            "metadata": dict(self.metadata),
        }
