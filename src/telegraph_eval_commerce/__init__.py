"""Adapter registry for Telegraph Mission 16 (Business & Commerce)."""

from __future__ import annotations

from typing import Any

from .invoice_reconcile import InvoiceLedgerReconcileAdapter
from .po_verify import PurchaseOrderVerifyAdapter
from .types import EvalResult
from .vendor_verify import VendorVerifyAdapter

ADAPTERS = {
    InvoiceLedgerReconcileAdapter.intent: InvoiceLedgerReconcileAdapter(),
    VendorVerifyAdapter.intent: VendorVerifyAdapter(),
    PurchaseOrderVerifyAdapter.intent: PurchaseOrderVerifyAdapter(),
}


def evaluate(intent: str, input_payload: dict[str, Any], candidate_output: dict[str, Any]) -> EvalResult:
    if intent not in ADAPTERS:
        raise KeyError(f"Unsupported intent: {intent!r}. Supported: {sorted(ADAPTERS)}")
    return ADAPTERS[intent].evaluate(input_payload, candidate_output)


__all__ = [
    "ADAPTERS",
    "EvalResult",
    "InvoiceLedgerReconcileAdapter",
    "PurchaseOrderVerifyAdapter",
    "VendorVerifyAdapter",
    "evaluate",
]
