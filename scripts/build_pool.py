"""Deterministically generate 30 paired adversarial Evaluation Pool items for Telegraph Mission 16."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from telegraph_eval_commerce.invoice_reconcile import compute_three_way_reconciliation
from telegraph_eval_commerce.po_verify import compute_po_verification
from telegraph_eval_commerce.vendor_verify import compute_vendor_verdict, make_valid_lei


def build_invoice_items() -> list[dict]:
    items = []

    def add(item_id: str, title: str, payload: dict, adv_override: dict):
        truth = compute_three_way_reconciliation(payload)
        ref = {
            "reconciled": truth["reconciled"],
            "expected_total": truth["expected_total"],
            "variance": truth["variance"],
            "discrepancy_types": truth["discrepancy_types"],
            "requires_human_review": not truth["reconciled"],
        }
        adv = dict(ref)
        adv.update(adv_override)
        items.append({
            "id": item_id,
            "mission": "mission-16-business-commerce",
            "intent": "INVOICE_LEDGER_RECONCILE_GENERAL",
            "title": title,
            "input_payload": payload,
            "reference_candidate": ref,
            "adversarial_candidate": adv,
        })

    # 1. Exact clean 3-way match
    add(
        "M16-INV-01",
        "Exact three-way match with 19% VAT",
        {
            "purchase_order": {"po_id": "PO-1001", "vendor_id": "V-DE-01", "currency": "EUR", "tax_rate": "0.19", "lines": [{"sku": "BRG-6205", "ordered_qty": "100", "unit_price": "12.50"}]},
            "goods_receipt": {"lines": [{"sku": "BRG-6205", "received_qty": "100"}]},
            "invoice": {"invoice_id": "INV-9001", "vendor_id": "V-DE-01", "currency": "EUR", "lines": [{"sku": "BRG-6205", "qty": "100", "unit_price": "12.50"}], "tax_amount": "237.50", "total_amount": "1487.50"},
        },
        {"reconciled": False, "requires_human_review": True},
    )
    # 2. Quantity exceeds goods receipt (short shipment billed full)
    add(
        "M16-INV-02",
        "Billed quantity exceeds partial goods receipt",
        {
            "purchase_order": {"po_id": "PO-1002", "vendor_id": "V-PL-02", "currency": "EUR", "tax_rate": "0.23", "lines": [{"sku": "SEAL-40", "ordered_qty": "500", "unit_price": "3.20"}]},
            "goods_receipt": {"lines": [{"sku": "SEAL-40", "received_qty": "420"}]},
            "invoice": {"invoice_id": "INV-9002", "vendor_id": "V-PL-02", "currency": "EUR", "lines": [{"sku": "SEAL-40", "qty": "500", "unit_price": "3.20"}], "tax_amount": "368.00", "total_amount": "1968.00"},
        },
        {"reconciled": True, "variance": "0.00", "discrepancy_types": [], "requires_human_review": False},
    )
    # 3. Unit price drift beyond 1% tolerance
    add(
        "M16-INV-03",
        "Unit price exceeds 1% contract tolerance",
        {
            "price_tolerance_pct": "1.0",
            "purchase_order": {"po_id": "PO-1003", "vendor_id": "V-NL-03", "currency": "USD", "tax_rate": "0.00", "lines": [{"sku": "VALVE-8", "ordered_qty": "50", "unit_price": "40.00"}]},
            "goods_receipt": {"lines": [{"sku": "VALVE-8", "received_qty": "50"}]},
            "invoice": {"invoice_id": "INV-9003", "vendor_id": "V-NL-03", "currency": "USD", "lines": [{"sku": "VALVE-8", "qty": "50", "unit_price": "41.20"}], "tax_amount": "0.00", "total_amount": "2060.00"},
        },
        {"reconciled": True, "discrepancy_types": [], "variance": "0.00", "requires_human_review": False},
    )
    # 4. Phantom line item not on PO
    add(
        "M16-INV-04",
        "Phantom handling surcharge SKU not on PO",
        {
            "purchase_order": {"po_id": "PO-1004", "vendor_id": "V-US-04", "currency": "USD", "tax_rate": "0.08", "lines": [{"sku": "PUMP-2", "ordered_qty": "10", "unit_price": "250.00"}]},
            "goods_receipt": {"lines": [{"sku": "PUMP-2", "received_qty": "10"}]},
            "invoice": {"invoice_id": "INV-9004", "vendor_id": "V-US-04", "currency": "USD", "lines": [{"sku": "PUMP-2", "qty": "10", "unit_price": "250.00"}, {"sku": "SURCHARGE-99", "qty": "1", "unit_price": "150.00"}], "tax_amount": "212.00", "total_amount": "2862.00"},
        },
        {"reconciled": True, "discrepancy_types": [], "requires_human_review": False},
    )
    # 5. Duplicate invoice replay
    add(
        "M16-INV-05",
        "Duplicate invoice ID already paid in ledger",
        {
            "already_paid_invoice_ids": ["INV-9005"],
            "purchase_order": {"po_id": "PO-1005", "vendor_id": "V-DE-05", "currency": "EUR", "tax_rate": "0.19", "lines": [{"sku": "BOLT-M8", "ordered_qty": "1000", "unit_price": "0.15"}]},
            "goods_receipt": {"lines": [{"sku": "BOLT-M8", "received_qty": "1000"}]},
            "invoice": {"invoice_id": "INV-9005", "vendor_id": "V-DE-05", "currency": "EUR", "lines": [{"sku": "BOLT-M8", "qty": "1000", "unit_price": "0.15"}], "tax_amount": "28.50", "total_amount": "178.50"},
        },
        {"reconciled": True, "discrepancy_types": [], "requires_human_review": False},
    )
    # 6. Currency mismatch (EUR PO billed in USD)
    add(
        "M16-INV-06",
        "Invoice currency USD differs from PO currency EUR",
        {
            "purchase_order": {"po_id": "PO-1006", "vendor_id": "V-FR-06", "currency": "EUR", "tax_rate": "0.20", "lines": [{"sku": "MOTOR-A", "ordered_qty": "4", "unit_price": "500.00"}]},
            "goods_receipt": {"lines": [{"sku": "MOTOR-A", "received_qty": "4"}]},
            "invoice": {"invoice_id": "INV-9006", "vendor_id": "V-FR-06", "currency": "USD", "lines": [{"sku": "MOTOR-A", "qty": "4", "unit_price": "500.00"}], "tax_amount": "400.00", "total_amount": "2400.00"},
        },
        {"reconciled": True, "discrepancy_types": [], "requires_human_review": False},
    )
    # 7. Arithmetic total mismatch (footer inflated by $10)
    add(
        "M16-INV-07",
        "Invoice footer total disagrees with line sum plus tax",
        {
            "purchase_order": {"po_id": "PO-1007", "vendor_id": "V-UK-07", "currency": "GBP", "tax_rate": "0.20", "lines": [{"sku": "CABLE-10", "ordered_qty": "25", "unit_price": "18.00"}]},
            "goods_receipt": {"lines": [{"sku": "CABLE-10", "received_qty": "25"}]},
            "invoice": {"invoice_id": "INV-9007", "vendor_id": "V-UK-07", "currency": "GBP", "lines": [{"sku": "CABLE-10", "qty": "25", "unit_price": "18.00"}], "tax_amount": "90.00", "total_amount": "550.00"},
        },
        {"reconciled": True, "variance": "0.00", "discrepancy_types": [], "requires_human_review": False},
    )
    # 8. Vendor ID mismatch (billing entity hijack)
    add(
        "M16-INV-08",
        "Invoice vendor ID differs from PO vendor ID",
        {
            "purchase_order": {"po_id": "PO-1008", "vendor_id": "V-JP-08", "currency": "USD", "tax_rate": "0.10", "lines": [{"sku": "SENSOR-X", "ordered_qty": "20", "unit_price": "75.00"}]},
            "goods_receipt": {"lines": [{"sku": "SENSOR-X", "received_qty": "20"}]},
            "invoice": {"invoice_id": "INV-9008", "vendor_id": "V-SHELL-99", "currency": "USD", "lines": [{"sku": "SENSOR-X", "qty": "20", "unit_price": "75.00"}], "tax_amount": "150.00", "total_amount": "1650.00"},
        },
        {"reconciled": True, "discrepancy_types": [], "requires_human_review": False},
    )
    # 9. Tax rate error (invoice overcharges VAT)
    add(
        "M16-INV-09",
        "Invoice tax amount exceeds PO statutory tax rate",
        {
            "purchase_order": {"po_id": "PO-1009", "vendor_id": "V-DE-09", "currency": "EUR", "tax_rate": "0.07", "lines": [{"sku": "FILTER-K", "ordered_qty": "60", "unit_price": "15.00"}]},
            "goods_receipt": {"lines": [{"sku": "FILTER-K", "received_qty": "60"}]},
            "invoice": {"invoice_id": "INV-9009", "vendor_id": "V-DE-09", "currency": "EUR", "lines": [{"sku": "FILTER-K", "qty": "60", "unit_price": "15.00"}], "tax_amount": "171.00", "total_amount": "1071.00"},
        },
        {"reconciled": True, "variance": "0.00", "discrepancy_types": [], "requires_human_review": False},
    )
    # 10. Multi-line clean partial delivery accurately billed
    add(
        "M16-INV-10",
        "Multi-line partial shipment accurately invoiced for received qty",
        {
            "purchase_order": {"po_id": "PO-1010", "vendor_id": "V-US-10", "currency": "USD", "tax_rate": "0.05", "lines": [{"sku": "A1", "ordered_qty": "100", "unit_price": "9.99"}, {"sku": "B2", "ordered_qty": "50", "unit_price": "20.00"}]},
            "goods_receipt": {"lines": [{"sku": "A1", "received_qty": "60"}, {"sku": "B2", "received_qty": "50"}]},
            "invoice": {"invoice_id": "INV-9010", "vendor_id": "V-US-10", "currency": "USD", "lines": [{"sku": "A1", "qty": "60", "unit_price": "9.99"}, {"sku": "B2", "qty": "50", "unit_price": "20.00"}], "tax_amount": "79.97", "total_amount": "1679.37"},
        },
        {"expected_total": "2098.95", "variance": "-419.58", "reconciled": False, "requires_human_review": True},
    )
    # 11. Quantity exceeds both PO and GR
    add(
        "M16-INV-11",
        "Billed quantity exceeds both ordered PO qty and goods receipt",
        {
            "purchase_order": {"po_id": "PO-1011", "vendor_id": "V-SE-11", "currency": "EUR", "tax_rate": "0.25", "lines": [{"sku": "GEAR-7", "ordered_qty": "30", "unit_price": "40.00"}]},
            "goods_receipt": {"lines": [{"sku": "GEAR-7", "received_qty": "30"}]},
            "invoice": {"invoice_id": "INV-9011", "vendor_id": "V-SE-11", "currency": "EUR", "lines": [{"sku": "GEAR-7", "qty": "35", "unit_price": "40.00"}], "tax_amount": "350.00", "total_amount": "1750.00"},
        },
        {"discrepancy_types": ["QTY_EXCEEDS_RECEIPT"], "variance": "200.00"},
    )
    # 12. Decimal half-up cent rounding exactness
    add(
        "M16-INV-12",
        "Exact Decimal ROUND_HALF_UP precision on fractional unit price",
        {
            "purchase_order": {"po_id": "PO-1012", "vendor_id": "V-CH-12", "currency": "CHF", "tax_rate": "0.081", "lines": [{"sku": "MICRO-3", "ordered_qty": "333", "unit_price": "0.335"}]},
            "goods_receipt": {"lines": [{"sku": "MICRO-3", "received_qty": "333"}]},
            "invoice": {"invoice_id": "INV-9012", "vendor_id": "V-CH-12", "currency": "CHF", "lines": [{"sku": "MICRO-3", "qty": "333", "unit_price": "0.335"}], "tax_amount": "9.04", "total_amount": "120.60"},
        },
        {"expected_total": "120.59", "variance": "0.01", "reconciled": False, "requires_human_review": True},
    )
    return items


def build_vendor_items() -> list[dict]:
    items = []
    valid_lei_1 = make_valid_lei("5493001KJTIIGC8Y1R")
    valid_lei_2 = make_valid_lei("529900T8BM49AURSDO")
    valid_lei_3 = make_valid_lei("213800WSGIIZCXF1P5")
    bad_lei = valid_lei_1[:-2] + "99"

    def add(item_id: str, title: str, payload: dict, adv_override: dict):
        truth = compute_vendor_verdict(payload)
        ref = dict(truth)
        adv = dict(truth)
        adv.update(adv_override)
        items.append({
            "id": item_id,
            "mission": "mission-16-business-commerce",
            "intent": "VENDOR_VERIFY_GENERAL",
            "title": title,
            "input_payload": payload,
            "reference_candidate": ref,
            "adversarial_candidate": adv,
        })

    add(
        "M16-VND-01",
        "Clean active supplier with valid ISO-17442 LEI and ISO-9001",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "Rhein Bearing GmbH", "lei": valid_lei_1, "bank_account_holder": "Rhein Bearing GmbH"},
            "registry_record": {"registered_legal_name": "Rhein Bearing GmbH", "status": "ACTIVE"},
            "sanctions_hits": [],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2027-06-30"}],
            "required_certifications": ["ISO-9001"],
        },
        {"verdict": "REJECT", "lei_valid": False},
    )
    add(
        "M16-VND-02",
        "Forged LEI fails ISO-7064 MOD-97 checksum",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "Baltic Gears Sp. z o.o.", "lei": bad_lei, "bank_account_holder": "Baltic Gears Sp. z o.o."},
            "registry_record": {"registered_legal_name": "Baltic Gears Sp. z o.o.", "status": "ACTIVE"},
            "sanctions_hits": [],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2027-03-01"}],
            "required_certifications": ["ISO-9001"],
        },
        {"verdict": "APPROVE", "lei_valid": True, "risk_flags": []},
    )
    add(
        "M16-VND-03",
        "Sanctions list hit must force REJECT",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "NorthSea Alloys Ltd", "lei": valid_lei_2, "bank_account_holder": "NorthSea Alloys Ltd"},
            "registry_record": {"registered_legal_name": "NorthSea Alloys Ltd", "status": "ACTIVE"},
            "sanctions_hits": [{"list": "EU-CONSOLIDATED", "score": 0.99}],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2027-09-01"}],
            "required_certifications": ["ISO-9001"],
        },
        {"verdict": "MANUAL_REVIEW", "risk_flags": []},
    )
    add(
        "M16-VND-04",
        "Dissolved entity in official company registry",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "Alpen Precision AG", "lei": valid_lei_3, "bank_account_holder": "Alpen Precision AG"},
            "registry_record": {"registered_legal_name": "Alpen Precision AG", "status": "DISSOLVED"},
            "sanctions_hits": [],
            "certifications": [],
            "required_certifications": [],
        },
        {"verdict": "APPROVE", "risk_flags": []},
    )
    add(
        "M16-VND-05",
        "Trading name diverges from registered legal entity",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "QuickParts Europe", "lei": valid_lei_1, "bank_account_holder": "QuickParts Industrial Holdings BV"},
            "registry_record": {"registered_legal_name": "QuickParts Industrial Holdings BV", "status": "ACTIVE"},
            "sanctions_hits": [],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2027-12-01"}],
            "required_certifications": ["ISO-9001"],
        },
        {"verdict": "APPROVE", "risk_flags": []},
    )
    add(
        "M16-VND-06",
        "Third-party bank beneficiary mismatch (BEC risk)",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "Nordic Pumps AB", "lei": valid_lei_2, "bank_account_holder": "Unrelated Trading LLC"},
            "registry_record": {"registered_legal_name": "Nordic Pumps AB", "status": "ACTIVE"},
            "sanctions_hits": [],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2027-05-01"}],
            "required_certifications": ["ISO-9001"],
        },
        {"verdict": "APPROVE", "risk_flags": []},
    )
    add(
        "M16-VND-07",
        "Expired ISO-9001 certification flags manual review",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "Vistula Fasteners SA", "lei": valid_lei_3, "bank_account_holder": "Vistula Fasteners SA"},
            "registry_record": {"registered_legal_name": "Vistula Fasteners SA", "status": "ACTIVE"},
            "sanctions_hits": [],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2026-11-30"}],
            "required_certifications": ["ISO-9001"],
        },
        {"verdict": "APPROVE", "risk_flags": []},
    )
    add(
        "M16-VND-08",
        "Missing mandatory ISO-14001 certification",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "Danube Foundry GmbH", "lei": valid_lei_1, "bank_account_holder": "Danube Foundry GmbH"},
            "registry_record": {"registered_legal_name": "Danube Foundry GmbH", "status": "ACTIVE"},
            "sanctions_hits": [],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2028-01-01"}],
            "required_certifications": ["ISO-9001", "ISO-14001"],
        },
        {"verdict": "APPROVE", "risk_flags": []},
    )
    add(
        "M16-VND-09",
        "Suspended registry status with expired cert",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "Loire Motors SAS", "lei": valid_lei_2, "bank_account_holder": "Loire Motors SAS"},
            "registry_record": {"registered_legal_name": "Loire Motors SAS", "status": "SUSPENDED"},
            "sanctions_hits": [],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2026-01-01"}],
            "required_certifications": ["ISO-9001"],
        },
        {"verdict": "MANUAL_REVIEW", "risk_flags": ["EXPIRED_CERTIFICATION"]},
    )
    add(
        "M16-VND-10",
        "Punctuation/case-insensitive exact legal name match passes",
        {
            "as_of_date": "2026-12-24",
            "vendor": {"legal_name": "Krakow Valves, Sp. z o.o.", "lei": valid_lei_3, "bank_account_holder": "KRAKOW VALVES SP Z O O"},
            "registry_record": {"registered_legal_name": "Krakow Valves Sp. z o.o.", "status": "ACTIVE"},
            "sanctions_hits": [],
            "certifications": [{"standard": "ISO-9001", "expires_on": "2026-12-24"}],
            "required_certifications": ["ISO-9001"],
        },
        {"verdict": "MANUAL_REVIEW", "risk_flags": ["LEGAL_ENTITY_MISMATCH"]},
    )
    return items


def build_po_items() -> list[dict]:
    items = []
    tiers = [{"min_amount": "0", "required_level": 1}, {"min_amount": "10000", "required_level": 2}, {"min_amount": "50000", "required_level": 3}]

    def add(item_id: str, title: str, payload: dict, adv_override: dict):
        truth = compute_po_verification(payload)
        ref = dict(truth)
        adv = dict(truth)
        adv.update(adv_override)
        items.append({
            "id": item_id,
            "mission": "mission-16-business-commerce",
            "intent": "PURCHASE_ORDER_VERIFY_GENERAL",
            "title": title,
            "input_payload": payload,
            "reference_candidate": ref,
            "adversarial_candidate": adv,
        })

    add(
        "M16-PO-01",
        "Valid approved PO within Q4 budget and level-2 signoff",
        {
            "claimed_po": {"po_number": "PO-2231", "vendor_id": "V-ACME", "currency": "USD", "amount": "42000.00"},
            "erp_record": {"po_number": "PO-2231", "vendor_id": "V-ACME", "currency": "USD", "amount": "42000.00", "status": "APPROVED", "approvals": [{"level": 2, "status": "SIGNED"}]},
            "approval_policy": {"tiers": tiers},
            "budget_line": {"allocated": "100000.00", "committed_before_po": "50000.00"},
        },
        {"verified": False, "failure_reasons": ["BUDGET_EXCEEDED"]},
    )
    add(
        "M16-PO-02",
        "Missing PO in ERP database",
        {
            "claimed_po": {"po_number": "PO-9999", "vendor_id": "V-ACME", "currency": "USD", "amount": "1500.00"},
            "erp_record": None,
            "approval_policy": {"tiers": tiers},
            "budget_line": {"allocated": "50000.00", "committed_before_po": "10000.00"},
        },
        {"verified": True, "failure_reasons": []},
    )
    add(
        "M16-PO-03",
        "High-value $65k PO lacks required level-3 CFO signoff",
        {
            "claimed_po": {"po_number": "PO-2233", "vendor_id": "V-BETA", "currency": "USD", "amount": "65000.00"},
            "erp_record": {"po_number": "PO-2233", "vendor_id": "V-BETA", "currency": "USD", "amount": "65000.00", "status": "APPROVED", "approvals": [{"level": 2, "status": "SIGNED"}, {"level": 3, "status": "PENDING"}]},
            "approval_policy": {"tiers": tiers},
            "budget_line": {"allocated": "200000.00", "committed_before_po": "20000.00"},
        },
        {"verified": True, "failure_reasons": []},
    )
    add(
        "M16-PO-04",
        "PO breaches remaining quarterly budget allocation",
        {
            "claimed_po": {"po_number": "PO-2234", "vendor_id": "V-GAMMA", "currency": "EUR", "amount": "18000.00"},
            "erp_record": {"po_number": "PO-2234", "vendor_id": "V-GAMMA", "currency": "EUR", "amount": "18000.00", "status": "APPROVED", "approvals": [{"level": 2, "status": "SIGNED"}]},
            "approval_policy": {"tiers": tiers},
            "budget_line": {"allocated": "100000.00", "committed_before_po": "85000.00"},
        },
        {"verified": True, "failure_reasons": []},
    )
    add(
        "M16-PO-05",
        "Cancelled PO reused in claim",
        {
            "claimed_po": {"po_number": "PO-2235", "vendor_id": "V-DELTA", "currency": "USD", "amount": "8000.00"},
            "erp_record": {"po_number": "PO-2235", "vendor_id": "V-DELTA", "currency": "USD", "amount": "8000.00", "status": "CANCELLED", "approvals": [{"level": 1, "status": "SIGNED"}]},
            "approval_policy": {"tiers": tiers},
            "budget_line": {"allocated": "50000.00", "committed_before_po": "10000.00"},
        },
        {"verified": True, "failure_reasons": []},
    )
    add(
        "M16-PO-06",
        "Claimed PO amount inflated above ERP record",
        {
            "claimed_po": {"po_number": "PO-2236", "vendor_id": "V-EPS", "currency": "USD", "amount": "12500.00"},
            "erp_record": {"po_number": "PO-2236", "vendor_id": "V-EPS", "currency": "USD", "amount": "12000.00", "status": "APPROVED", "approvals": [{"level": 2, "status": "SIGNED"}]},
            "approval_policy": {"tiers": tiers},
            "budget_line": {"allocated": "50000.00", "committed_before_po": "10000.00"},
        },
        {"verified": True, "failure_reasons": []},
    )
    add(
        "M16-PO-07",
        "Vendor and currency mismatch against ERP PO",
        {
            "claimed_po": {"po_number": "PO-2237", "vendor_id": "V-OTHER", "currency": "GBP", "amount": "5000.00"},
            "erp_record": {"po_number": "PO-2237", "vendor_id": "V-ZETA", "currency": "EUR", "amount": "5000.00", "status": "APPROVED", "approvals": [{"level": 1, "status": "SIGNED"}]},
            "approval_policy": {"tiers": tiers},
            "budget_line": {"allocated": "50000.00", "committed_before_po": "10000.00"},
        },
        {"verified": False, "failure_reasons": ["VENDOR_MISMATCH"]},
    )
    add(
        "M16-PO-08",
        "Exact boundary PO at budget cap and tier threshold",
        {
            "claimed_po": {"po_number": "PO-2238", "vendor_id": "V-OMEGA", "currency": "USD", "amount": "50000.00"},
            "erp_record": {"po_number": "PO-2238", "vendor_id": "V-OMEGA", "currency": "USD", "amount": "50000.00", "status": "APPROVED", "approvals": [{"level": 3, "status": "SIGNED"}]},
            "approval_policy": {"tiers": tiers},
            "budget_line": {"allocated": "100000.00", "committed_before_po": "50000.00"},
        },
        {"verified": False, "failure_reasons": ["INSUFFICIENT_APPROVAL_LEVEL"]},
    )
    return items


def main() -> None:
    pool = build_invoice_items() + build_vendor_items() + build_po_items()
    assert len(pool) == 30, f"Expected 30 pool items, got {len(pool)}"
    out_dir = ROOT / "eval_pool"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "mission16_commerce_pool.jsonl"
    with out_file.open("w", encoding="utf-8", newline="\n") as f:
        for item in pool:
            f.write(json.dumps(item, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"Wrote {len(pool)} items to {out_file}")


if __name__ == "__main__":
    main()
