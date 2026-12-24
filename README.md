# Telegraph Evaluation Adapter — Mission 13 (Asset Management)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 13 (Asset Management)** (`telegraphprotocol/bounties#201`).

## Adapters (`src/telegraph_eval_asset_mgmt/__init__.py`)
- `verify_nav_return`: Fund gross NAV, management fee, high-water-mark performance fee, net NAV per share, and net return %.
- `verify_risk_metrics`: Geometrically compounded cumulative return %, annualized sample volatility %, annualized Sharpe ratio, and maximum peak-to-trough drawdown %.
- `verify_rebalance_drift`: Multi-asset weight drift in bps, rebalance trigger boolean, one-way portfolio turnover USD, and exact signed buy/sell trade notionals.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
