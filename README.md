# Telegraph Evaluation Adapter — Mission 11 (Autonomous Systems)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 11 (Autonomous Systems)** (`telegraphprotocol/bounties#199`).

## Adapters (`src/telegraph_eval_autonomous/__init__.py`)
- `verify_battery_mission`: UAV/UGV mission duration, payload-adjusted Wh consumption, ending SOC ratio, and reserve feasibility verdict.
- `verify_braking_safety`: Perception reaction distance + kinematic braking distance (`v^2 / (2 * mu * g)`), total stop distance, obstacle clearance, and safety boolean.
- `verify_sensor_fusion`: Inverse-variance weighted 1D Gaussian sensor fusion mean, fused variance, and fused sigma.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
