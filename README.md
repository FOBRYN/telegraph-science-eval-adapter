# telegraph-healthcare-eval-adapter

Deterministic **Evaluator Adapters** and curated **Evaluation Pool Material** for **Telegraph Season II · Part 2 — Mission 17 (Healthcare & Life Sciences)** ([telegraphprotocol/bounties#267](https://github.com/telegraphprotocol/bounties/issues/267)).

## Coverage (3 Versioned Adapters + 30 Distinct Paired Pool Items)

| Canonical Intent | Adapter ID | Version | Pool Items | What Is Verified |
| --- | --- | --- | ---: | --- |
| `FACT_CHECK_GENERAL` | `fobryn-biomed-fact-check` | `1.0.0` | 10 | Observational study mistaken for RCT, retracted study citation, incompatible incidence denominators (`person-years` vs `admissions`, `crude` vs `age-standardized`), 95% CI / p-value arithmetic consistency, ARR vs RRR conflation, mandatory human-review caveat |
| `ACADEMIC_SEARCH_GENERAL` | `fobryn-clinical-trial-citation-verify` | `1.0.0` | 10 | Retracted biomedical papers excluded from active counts, clinical trial recruitment status changes (`RECRUITING` vs `TERMINATED`/`WITHDRAWN`/`SUSPENDED`), strict `NCT[0-9]{8}` & DOI validation, preprint mislabeled as peer-reviewed |
| `ENTITY_EXTRACTION_GENERAL` | `fobryn-medicine-terminology-verify` | `1.0.0` | 10 | Look-Alike/Sound-Alike (LASA) medicine disambiguation (`hydralazine`/`hydroxyzine`, `celecoxib`/`citalopram`, `clonidine`/`clozapine`, `prednisone`/`prednisolone`, `vincristine`/`vinblastine`), ATC/RxNorm code validation, boxed-warning preservation, unreviewed dosing directive safety refusal |

## Safety & Integrity Safeguards

- **Zero PHI / Zero patient records:** all 30 evaluation items use synthetic, non-sensitive public terminology & statistical fixtures only.
- **No autonomous medical advice:** enforces `requires_qualified_human_review=True` / `clinician_review_required=True` and explicitly flags unreviewed dosing directives (`UNREVIEWED_DOSING_DIRECTIVE`).
- Strict score bounds (`[0.0, 1.0]`, finite floats only) and canonical SHA-256 digests on every evaluation.
- Every pool item ships with paired reference-passing and adversarial-failing candidates (60 evaluations total).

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
- All fixtures are synthetic, non-sensitive, and safe for open public evaluation.
