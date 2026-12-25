# Telegraph Evaluation Adapter — Mission 07 (Consumer Platform)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 07 (Consumer Platform)** (`telegraphprotocol/bounties#195`).

## Adapters (`src/telegraph_eval_consumer_platform/__init__.py`)
- `verify_cohort_ltv_cac`: Gross-margin-adjusted subscription LTV, LTV:CAC ratio, CAC payback months, and unit-economics health boolean.
- `verify_take_rate_econ`: Marketplace gross/net revenue after promo subsidies, GMV-based payment processing fees, contribution margin, and net take rate %.
- `verify_ab_lift_test`: Two-proportion A/B conversion relative lift %, pooled z-statistic, and 95% statistical significance verdict (`|z| >= 1.96`).

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
