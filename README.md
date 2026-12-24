# Telegraph Evaluation Adapter — Mission 12 (Mining & Power)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 12 (Mining & Power)** (`telegraphprotocol/bounties#200`).

## Adapters (`src/telegraph_eval_mining_power/__init__.py`)
- `verify_hashprice_margin`: Miner daily revenue, PUE-adjusted power cost, gross profit, margin %, and breakeven $/kWh.
- `verify_grid_curtailment`: Mining net margin vs grid spot resale + demand-response curtailment net gain and optimal dispatch boolean.
- `verify_fleet_efficiency`: Multi-model ASIC fleet total PH/s, hashrate-weighted J/TH, IT load MW, and PUE-adjusted facility MW.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
