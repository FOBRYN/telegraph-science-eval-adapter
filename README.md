# Telegraph Evaluation Adapter — Mission 06 (Resources & Agriculture)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 06 (Resources & Agriculture)** (`telegraphprotocol/bounties#194`).

## Adapters (`src/telegraph_eval_resources_agri/__init__.py`)
- `verify_crop_margin`: Moisture-adjusted marketable grain tonnage, drying fee, gross revenue/ha, and net operating margin/ha.
- `verify_ore_recovery`: Ore tonnage × head grade (g/t) × metallurgical recovery converted to exact troy oz (31.1034768 g/oz), gross revenue, and AISC net profit.
- `verify_water_allocation`: Reservoir inflow minus evaporation and ecological reserve floor, deliverable irrigation volume (m³), fulfillment ratio, and drought rationing flag.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
