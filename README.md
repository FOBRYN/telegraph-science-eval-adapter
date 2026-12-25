# Telegraph Evaluation Adapter — Mission 04 (Legal)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 04 (Legal)** (`telegraphprotocol/bounties#192`).

## Adapters (`src/telegraph_eval_legal/__init__.py`)
- `verify_deadline_computation`: FRCP Rule 6(a) style filing deadline with weekend and court holiday roll-forward, timely verdict, and days delta.
- `verify_damages_interest`: Breach principal net of mitigation offset plus ACT/365 simple statutory prejudgment interest and total award USD.
- `verify_cap_table_waterfall`: 1x non-participating preferred vs pro-rata common conversion optimal exit election and payout split.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
