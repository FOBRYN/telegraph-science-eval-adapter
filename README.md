# Telegraph Evaluation Adapter — Mission 01 (Exchange)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 01 (Exchange)** (`telegraphprotocol/bounties#189`).

## Adapters (`src/telegraph_eval_exchange/__init__.py`)
- `verify_execution_cost`: Multi-level orderbook VWAP execution price, slippage in bps, taker fee USD, and all-in execution cost bps.
- `verify_listing_risk`: Deterministic listing risk points (0–100), risk flags (`thin_depth`, `high_concentration`, `wash_trading_signal`, `unverified_contract`, `active_mint_authority`), and decision tier (`approve` / `caution` / `reject`).
- `verify_solvency_proof`: Exchange proof-of-reserves gross vs haircut-adjusted assets, coverage ratio, surplus/deficit USD, and solvency boolean.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
