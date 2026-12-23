# telegraph-science-eval-adapter

Deterministic **Evaluator Adapters** and curated **Evaluation Pool Material** for **Telegraph Season II · Part 2 — Mission 18 (Science & Engineering)** ([telegraphprotocol/bounties#268](https://github.com/telegraphprotocol/bounties/issues/268)).

## Coverage (3 Versioned Adapters + 30 Distinct Pool Items)

| Canonical Intent | Adapter ID | Version | Pool Items | What Is Verified |
| --- | --- | --- | ---: | --- |
| `SENSOR_TELEMETRY_VERIFY_GENERAL` | `fobryn-sensor-telemetry-verify` | `1.0.0` | 12 | Missing intervals, clock inversions, ADC rail clipping, stuck flatlines, non-finite readings, calibration bias, unit preservation |
| `REGRESSION_VERIFY_GENERAL` | `fobryn-regression-verify` | `1.0.0` | 10 | Exact MAE/RMSE/R² from raw vectors, pre-split scaling leakage, temporal shuffle leakage, group leakage, negative R², impossible `RMSE < MAE` |
| `CODE_PATCH_VERIFY_GENERAL` | `fobryn-code-patch-verify` | `1.0.0` | 8 | AST safety gate (blocks disallowed imports & `eval`/`exec`/`os.system`) + deterministic scientific numerical test vectors (Kahan summation, physical unit bounds, `math.hypot`, `math.log1p`) |

## Integrity Safeguards

- Strict score bounds (`[0.0, 1.0]`, finite floats only — rejects `NaN`/`Inf`).
- Canonical SHA-256 digests over both `input_payload` and `candidate_output` on every evaluation.
- Static AST allowlist (`math`, `statistics`, `decimal` only) before evaluating any candidate patch.
- Every pool item ships with both a reference-passing candidate and a paired adversarial-failing candidate to verify discrimination.

## Reproducible Verification

```bash
pip install pytest
pytest -v
python scripts/benchmark_baseline.py
```

## Baseline Comparison

Running `python scripts/benchmark_baseline.py` across all 30 items (60 evaluations: 30 reference-passing + 30 adversarial-failing):

- **Naive structural/keyword baseline:** Accuracy `0.5000`, Precision `0.5000`, Recall `1.0000`, F1 `0.6667` (30 false positives on adversarial payloads)
- **Deterministic adapters (this repo):** Accuracy `1.0000`, Precision `1.0000`, Recall `1.0000`, F1 `1.0000` (0 false positives, 0 false negatives)

## License & Provenance

- License: MIT
- All 30 evaluation pool items are synthetic, deterministic, non-sensitive engineering fixtures with zero proprietary or customer data.
