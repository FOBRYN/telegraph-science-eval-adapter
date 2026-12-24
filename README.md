# Telegraph Evaluation Adapter — Mission 03 (Institutional Markets)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 03 (Institutional Markets)** (`telegraphprotocol/bounties#191`).

## Adapters (`src/telegraph_eval_institutional/__init__.py`)
- `verify_bond_pricing`: Fixed-income ACT/365 accrued interest, dirty price, current yield, modified duration, and DV01 USD.
- `verify_fx_forward`: Covered interest rate parity FX outright forward rate, forward points (pips), and annualized carry bps.
- `verify_var_margin`: Parametric 1-day VaR, stressed VaR, required initial margin, margin deficit USD, and margin call status.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
