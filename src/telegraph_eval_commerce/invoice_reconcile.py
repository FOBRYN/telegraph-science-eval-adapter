"""Deterministic evaluator for INVOICE_LEDGER_RECONCILE_GENERAL (3-way PO/GR/Invoice match)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from .types import EvalResult, canonical_sha256

Q2 = Decimal("0.01")


def _dec(value: Any, label: str) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"invalid decimal for {label}: {value!r}")
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"invalid decimal for {label}: {value!r}") from exc
    if not d.is_finite():
        raise ValueError(f"non-finite decimal for {label}: {value!r}")
    return d


def compute_three_way_reconciliation(payload: dict[str, Any]) -> dict[str, Any]:
    """Deterministically reconcile PO, goods receipt (GR), and supplier invoice."""
    po = payload["purchase_order"]
    gr = payload["goods_receipt"]
    inv = payload["invoice"]
    seen_invoices = set(payload.get("already_paid_invoice_ids", []))
    price_tol_pct = _dec(payload.get("price_tolerance_pct", "0"), "price_tolerance_pct")

    po_currency = str(po["currency"]).upper()
    inv_currency = str(inv["currency"]).upper()
    tax_rate = _dec(po.get("tax_rate", "0"), "po.tax_rate")

    po_lines = {str(line["sku"]): line for line in po["lines"]}
    gr_qty = {str(line["sku"]): _dec(line["received_qty"], f"gr.{line['sku']}") for line in gr["lines"]}

    discrepancies: list[dict[str, Any]] = []

    if str(inv["invoice_id"]) in seen_invoices:
        discrepancies.append({"type": "DUPLICATE_INVOICE", "sku": None, "detail": f"Invoice {inv['invoice_id']} already paid"})

    if str(inv.get("vendor_id", "")) != str(po["vendor_id"]):
        discrepancies.append({"type": "VENDOR_MISMATCH", "sku": None, "detail": f"{inv.get('vendor_id')} != {po['vendor_id']}"})

    if inv_currency != po_currency:
        discrepancies.append({"type": "CURRENCY_MISMATCH", "sku": None, "detail": f"{inv_currency} != {po_currency}"})

    expected_subtotal = Decimal("0.00")
    billed_subtotal = Decimal("0.00")

    for line in inv["lines"]:
        sku = str(line["sku"])
        inv_qty = _dec(line["qty"], f"inv.{sku}.qty")
        inv_price = _dec(line["unit_price"], f"inv.{sku}.unit_price")
        line_total = (inv_qty * inv_price).quantize(Q2, rounding=ROUND_HALF_UP)
        billed_subtotal += line_total

        if sku not in po_lines:
            discrepancies.append({"type": "PHANTOM_LINE", "sku": sku, "detail": f"SKU {sku} not in PO"})
            continue

        po_line = po_lines[sku]
        po_qty = _dec(po_line["ordered_qty"], f"po.{sku}.ordered_qty")
        po_price = _dec(po_line["unit_price"], f"po.{sku}.unit_price")
        rec_qty = gr_qty.get(sku, Decimal("0"))

        if inv_qty > rec_qty:
            discrepancies.append({"type": "QTY_EXCEEDS_RECEIPT", "sku": sku, "detail": f"billed {inv_qty} > received {rec_qty}"})
        if inv_qty > po_qty:
            discrepancies.append({"type": "QTY_EXCEEDS_PO", "sku": sku, "detail": f"billed {inv_qty} > ordered {po_qty}"})

        if po_price > 0:
            drift_pct = (abs(inv_price - po_price) / po_price) * Decimal("100")
            if drift_pct > price_tol_pct:
                discrepancies.append({"type": "UNIT_PRICE_MISMATCH", "sku": sku, "detail": f"inv {inv_price} vs po {po_price}"})
        elif inv_price != po_price:
            discrepancies.append({"type": "UNIT_PRICE_MISMATCH", "sku": sku, "detail": f"inv {inv_price} vs po {po_price}"})

        billable_qty = min(inv_qty, rec_qty, po_qty)
        expected_subtotal += (billable_qty * po_price).quantize(Q2, rounding=ROUND_HALF_UP)

    expected_tax = (expected_subtotal * tax_rate).quantize(Q2, rounding=ROUND_HALF_UP)
    expected_total = (expected_subtotal + expected_tax).quantize(Q2, rounding=ROUND_HALF_UP)

    inv_tax = _dec(inv.get("tax_amount", "0"), "inv.tax_amount").quantize(Q2, rounding=ROUND_HALF_UP)
    inv_total = _dec(inv["total_amount"], "inv.total_amount").quantize(Q2, rounding=ROUND_HALF_UP)

    if inv_tax != expected_tax and inv_currency == po_currency:
        discrepancies.append({"type": "TAX_MISMATCH", "sku": None, "detail": f"inv tax {inv_tax} != expected {expected_tax}"})
    if (billed_subtotal + inv_tax).quantize(Q2, rounding=ROUND_HALF_UP) != inv_total:
        discrepancies.append({"type": "ARITHMETIC_TOTAL_MISMATCH", "sku": None, "detail": f"lines+tax {(billed_subtotal + inv_tax).quantize(Q2)} != total {inv_total}"})

    variance = (inv_total - expected_total).quantize(Q2, rounding=ROUND_HALF_UP)
    reconciled = len(discrepancies) == 0 and variance == Decimal("0.00")

    return {
        "reconciled": reconciled,
        "expected_total": f"{expected_total:.2f}",
        "invoiced_total": f"{inv_total:.2f}",
        "variance": f"{variance:.2f}",
        "discrepancy_types": sorted({d["type"] for d in discrepancies}),
        "discrepancies": discrepancies,
    }


class InvoiceLedgerReconcileAdapter:
    adapter_id = "fobryn-invoice-ledger-reconcile"
    adapter_version = "1.0.0"
    intent = "INVOICE_LEDGER_RECONCILE_GENERAL"

    def evaluate(self, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
        in_hash = canonical_sha256(input_payload)
        cand_hash = canonical_sha256(candidate_output)
        violations: list[str] = []

        try:
            truth = compute_three_way_reconciliation(input_payload)
        except Exception as exc:
            return EvalResult(
                adapter_id=self.adapter_id,
                adapter_version=self.adapter_version,
                intent=self.intent,
                passed=False,
                score=0.0,
                checks={"valid_input": False},
                violations=[f"input error: {exc}"],
                input_sha256=in_hash,
                candidate_sha256=cand_hash,
            )

        checks: dict[str, bool] = {}

        cand_reconciled = candidate_output.get("reconciled")
        checks["verdict_match"] = isinstance(cand_reconciled, bool) and (cand_reconciled == truth["reconciled"])
        if not checks["verdict_match"]:
            violations.append(f"reconciled mismatch: got {cand_reconciled!r}, expected {truth['reconciled']!r}")

        try:
            cand_expected = _dec(candidate_output.get("expected_total"), "candidate.expected_total").quantize(Q2)
            checks["expected_total_exact"] = cand_expected == Decimal(truth["expected_total"])
        except Exception:
            checks["expected_total_exact"] = False
        if not checks["expected_total_exact"]:
            violations.append(f"expected_total mismatch: got {candidate_output.get('expected_total')!r}, expected {truth['expected_total']}")

        try:
            cand_var = _dec(candidate_output.get("variance"), "candidate.variance").quantize(Q2)
            checks["variance_exact"] = cand_var == Decimal(truth["variance"])
        except Exception:
            checks["variance_exact"] = False
        if not checks["variance_exact"]:
            violations.append(f"variance mismatch: got {candidate_output.get('variance')!r}, expected {truth['variance']}")

        cand_types = candidate_output.get("discrepancy_types", [])
        if isinstance(cand_types, list) and all(isinstance(x, str) for x in cand_types):
            checks["discrepancy_types_match"] = sorted(set(cand_types)) == truth["discrepancy_types"]
        else:
            checks["discrepancy_types_match"] = False
        if not checks["discrepancy_types_match"]:
            violations.append(f"discrepancy_types mismatch: got {cand_types!r}, expected {truth['discrepancy_types']!r}")

        cand_review = candidate_output.get("requires_human_review")
        expected_review = not truth["reconciled"]
        checks["human_review_flag"] = isinstance(cand_review, bool) and (cand_review == expected_review)
        if not checks["human_review_flag"]:
            violations.append(f"requires_human_review mismatch: got {cand_review!r}, expected {expected_review!r}")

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
            metadata={"truth_discrepancy_types": truth["discrepancy_types"], "truth_variance": truth["variance"]},
        )
