"""Evaluator Adapter for CODE_PATCH_VERIFY_GENERAL (Mission 18 — Science & Engineering).

Deterministically verifies scientific-computing numerical & unit-safety patches
against expected test vectors and static AST safety rules (no eval/exec/os.system).
"""
from __future__ import annotations

import ast
import math
from typing import Any

from .core import AdapterEvaluation, CheckResult, build_evaluation

ADAPTER_ID = "fobryn-code-patch-verify"
ADAPTER_VERSION = "1.0.0"
INTENT = "CODE_PATCH_VERIFY_GENERAL"

FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__", "open", "system", "popen"}


def check_ast_safety(source: str) -> tuple[bool, str]:
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return False, f"SyntaxError: {exc}"
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                if alias.name.split(".")[0] not in ("math", "statistics", "decimal"):
                    return False, f"Disallowed import: {alias.name}"
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                return False, f"Forbidden call: {node.func.id}"
            if isinstance(node.func, ast.Attribute) and node.func.attr in FORBIDDEN_CALLS:
                return False, f"Forbidden attribute call: {node.func.attr}"
    return True, "AST safety passed"


def evaluate_code_patch(
    item_id: str,
    spec: dict[str, Any],
    candidate: dict[str, Any],
) -> AdapterEvaluation:
    """Evaluates a candidate Python function patch against deterministic numeric vectors."""
    source = candidate.get("code", "")
    fn_name = spec["function_name"]
    vectors = spec["test_vectors"]
    rel_tol = float(spec.get("rel_tol", 1e-6))
    abs_tol = float(spec.get("abs_tol", 1e-9))

    safe_ok, safe_detail = check_ast_safety(source)
    checks: list[CheckResult] = [
        CheckResult("ast_safety", safe_ok, 0.20, safe_detail),
    ]

    if not safe_ok:
        checks.append(CheckResult("test_vectors", False, 0.80, "Skipped execution due to AST safety failure"))
        return build_evaluation(
            adapter_id=ADAPTER_ID,
            adapter_version=ADAPTER_VERSION,
            intent=INTENT,
            item_id=item_id,
            input_payload=spec,
            candidate_output=candidate,
            checks=checks,
        )

    safe_builtins = {
        "abs": abs,
        "min": min,
        "max": max,
        "sum": sum,
        "len": len,
        "range": range,
        "float": float,
        "int": int,
        "bool": bool,
        "list": list,
        "tuple": tuple,
        "enumerate": enumerate,
        "zip": zip,
        "ValueError": ValueError,
        "ZeroDivisionError": ZeroDivisionError,
    }
    ns: dict[str, Any] = {"__builtins__": safe_builtins, "math": math}
    try:
        exec(compile(source, "<candidate>", "exec"), ns, ns)  # noqa: S102 — gated by strict AST allowlist above
    except Exception as exc:
        checks.append(CheckResult("test_vectors", False, 0.80, f"Module load error: {exc}"))
        return build_evaluation(
            adapter_id=ADAPTER_ID,
            adapter_version=ADAPTER_VERSION,
            intent=INTENT,
            item_id=item_id,
            input_payload=spec,
            candidate_output=candidate,
            checks=checks,
        )

    fn = ns.get(fn_name)
    if not callable(fn):
        checks.append(CheckResult("test_vectors", False, 0.80, f"Function {fn_name!r} not defined"))
        return build_evaluation(
            adapter_id=ADAPTER_ID,
            adapter_version=ADAPTER_VERSION,
            intent=INTENT,
            item_id=item_id,
            input_payload=spec,
            candidate_output=candidate,
            checks=checks,
        )

    per_vec_weight = 0.80 / max(1, len(vectors))
    for idx, vec in enumerate(vectors):
        args = vec["args"]
        expect_raises = vec.get("expect_raises")
        try:
            got = fn(*args)
            if expect_raises:
                checks.append(CheckResult(f"vec_{idx}", False, per_vec_weight, f"Expected {expect_raises}, got {got!r}"))
            else:
                exp = vec["expected"]
                if isinstance(exp, (int, float)) and isinstance(got, (int, float)):
                    ok = math.isfinite(got) and math.isclose(float(got), float(exp), rel_tol=rel_tol, abs_tol=abs_tol)
                else:
                    ok = got == exp
                checks.append(CheckResult(f"vec_{idx}", ok, per_vec_weight, f"exp={exp!r} got={got!r}"))
        except Exception as exc:
            if expect_raises and type(exc).__name__ == expect_raises:
                checks.append(CheckResult(f"vec_{idx}", True, per_vec_weight, f"Raised {expect_raises} as expected"))
            else:
                checks.append(CheckResult(f"vec_{idx}", False, per_vec_weight, f"Unexpected {type(exc).__name__}: {exc}"))

    return build_evaluation(
        adapter_id=ADAPTER_ID,
        adapter_version=ADAPTER_VERSION,
        intent=INTENT,
        item_id=item_id,
        input_payload=spec,
        candidate_output=candidate,
        checks=checks,
    )
