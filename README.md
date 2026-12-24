# telegraph-commerce-eval-adapter

Deterministic **Evaluator Adapters** and curated **Evaluation Pool Material** for **Telegraph Season II · Part 2 — Mission 16 (Business & Commerce)** ([telegraphprotocol/bounties#266](https://github.com/telegraphprotocol/bounties/issues/266)).

## Coverage (3 Versioned Adapters + 30 Distinct Paired Pool Items)

| Canonical Intent | Adapter ID | Version | Pool Items | What Is Verified |
| --- | --- | --- | ---: | --- |
| `INVOICE_LEDGER_RECONCILE_GENERAL` | `fobryn-invoice-ledger-reconcile` | `1.0.0` | 12 | Exact `Decimal` (`ROUND_HALF_UP`) 3-way PO / goods-receipt / invoice match, qty overbilling, unit-price tolerance drift, phantom SKU lines, duplicate invoice replay, currency/vendor mismatch, tax & arithmetic footer checks |
| `VENDOR_VERIFY_GENERAL` | `fobryn-vendor-verify` | `1.0.0` | 10 | Real ISO-17442 / ISO-7064 MOD-97-10 LEI checksum verification, legal-name vs trading-name disambiguation, BEC bank-beneficiary mismatch, registry status (`ACTIVE` vs `DISSOLVED`/`SUSPENDED`), ISO certification expiry, mandatory sanctions-hit rejection |
| `PURCHASE_ORDER_VERIFY_GENERAL` | `fobryn-purchase-order-verify` | `1.0.0` | 8 | ERP PO existence, `APPROVED` status enforcement, multi-tier approval level signoffs, quarterly budget cap overflow, claimed vs ERP amount/vendor/currency mismatches |

## Integrity Safeguards

- Zero floating-point money: all invoice, tax, tolerance, and budget math uses `decimal.Decimal` with explicit `ROUND_HALF_UP` cent quantization.
- Strict score bounds (`[0.0, 1.0]`, finite floats only — rejects `NaN`/`Inf`).
- Canonical SHA-256 digests over both `input_payload` and `candidate_output` on every evaluation.
- Every pool item ships with both a reference-passing candidate and a paired adversarial-failing candidate (60 evaluations total) to prove discrimination.

## Reproducible Verification

```bash
pip install pytest
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```

## Baseline Comparison

Across all 30 items (60 evaluations: 30 reference-passing + 30 adversarial-failing):

- **Naive structural baseline:** Accuracy `0.5000`, Precision `0.5000`, Recall `1.0000`, F1 `0.6667` (30 false positives on adversarial payloads)
- **Deterministic adapters (this repo):** Accuracy `1.0000`, Precision `1.0000`, Recall `1.0000`, F1 `1.0000` (0 false positives, 0 false negatives)

## License & Provenance

- License: MIT
- All 30 evaluation pool items are synthetic, deterministic, non-sensitive commercial fixtures with zero proprietary or customer data.
