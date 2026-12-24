"""Deterministic evaluator for PURCHASE_ORDER_VERIFY_GENERAL (ERP PO existence, approval, budget)."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from .invoice_reconcile import Q2, _dec
from .types import EvalResult, canonical_sha256


def compute_po_verification(payload: dict[str, Any]) -> dict[str, Any]:
    """Deterministically verify a claimed PO against ERP record, approval policy, and budget."""
    claim = payload["claimed_po"]
    erp = payload.get("erp_record")
    policy = payload["approval_policy"]
    budget = payload["budget_line"]

    reasons: list[str] = []

    if not erp or str(erp.get("po_number")) != str(claim["po_number"]):
        return {"verified": False, "failure_reasons": ["PO_NOT_FOUND"]}

    if str(erp.get("status", "")).upper() != "APPROVED":
        reasons.append("PO_STATUS_NOT_APPROVED")

    if str(erp.get("vendor_id")) != str(claim["vendor_id"]):
        reasons.append("VENDOR_MISMATCH")

    if str(erp.get("currency", "")).upper() != str(claim["currency"]).upper():
        reasons.append("CURRENCY_MISMATCH")

    claimed_amount = _dec(claim["amount"], "claim.amount").quantize(Q2, rounding=ROUND_HALF_UP)
    erp_amount = _dec(erp["amount"], "erp.amount").quantize(Q2, rounding=ROUND_HALF_UP)
    if claimed_amount != erp_amount:
        reasons.append("AMOUNT_MISMATCH")

    # Approval tier check: determine required minimum approver level for erp_amount
    tiers = sorted(policy["tiers"], key=lambda t: _dec(t["min_amount"], "tier.min_amount"))
    required_level = 1
    for tier in tiers:
        if erp_amount >= _dec(tier["min_amount"], "tier.min_amount"):
            required_level = int(tier["required_level"])
    approvers = erp.get("approvals", [])
    max_level = max((int(a["level"]) for a in approvers if a.get("status") == "SIGNED"), default=0)
    if max_level < required_level:
        reasons.append("INSUFFICIENT_APPROVAL_LEVEL")

    budget_cap = _dec(budget["allocated"], "budget.allocated").quantize(Q2)
    budget_spent = _dec(budget["committed_before_po"], "budget.committed_before_po").quantize(Q2)
    if budget_spent + erp_amount > budget_cap:
        reasons.append("BUDGET_EXCEEDED")

    reasons_sorted = sorted(set(reasons))
    return {"verified": len(reasons_sorted) == 0, "failure_reasons": reasons_sorted}


class PurchaseOrderVerifyAdapter:
    adapter_id = "fobryn-purchase-order-verify"
    adapter_version = "1.0.0"
    intent = "PURCHASE_ORDER_VERIFY_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        in_hash = canonical_sha256(input_payload)
        cand_hash = canonical_sha256(candidate_output)
        violations: list[str] = []

        truth = compute_po_verification(input_payload)
        checks: dict[str, bool] = {}

        cand_verified = candidate_output.get("verified")
        checks["verified_match"] = isinstance(cand_verified, bool) and (cand_verified == truth["verified"])
        if not checks["verified_match"]:
            violations.append(f"verified mismatch: got {cand_verified!r}, expected {truth['verified']!r}")

        cand_reasons = candidate_output.get("failure_reasons", [])
        if isinstance(cand_reasons, list) and all(isinstance(x, str) for x in cand_reasons):
            checks["failure_reasons_match"] = sorted(set(cand_reasons)) == truth["failure_reasons"]
        else:
            checks["failure_reasons_match"] = False
        if not checks["failure_reasons_match"]:
            violations.append(f"failure_reasons mismatch: got {cand_reasons!r}, expected {truth['failure_reasons']!r}")

        passed = all(checks.values())
        score = sum(1.0 for v in checks.values() if v) / len(checks)
        return EvalResult(
            adapter_id=self.adapter_id,
            adapter_version=self.adapter_version,
            intent=self.intent,
            passed=passed,
            score=score,
            checks=checks,
            violations=violations,
            input_sha256=in_hash,
            candidate_sha256=cand_hash,
            metadata={"truth_verified": truth["verified"], "truth_reasons": truth["failure_reasons"]},
        )
