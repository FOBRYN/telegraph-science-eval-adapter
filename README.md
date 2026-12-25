# Telegraph Evaluation Adapter — Mission 05 (Conflict Intelligence)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 05 (Conflict Intelligence)** (`telegraphprotocol/bounties#193`).

## Adapters (`src/telegraph_eval_conflict_intel/__init__.py`)
- `verify_corridor_disruption`: Maritime chokepoint reroute nautical miles delta, added transit days, extra bunker fuel cost, and net reroute cost vs war-risk insurance surcharge.
- `verify_source_corroboration`: Independence-deduplicated multi-source OSINT probability combination, geolocated count, and confirmation tier (`confirmed` / `probable` / `unverified`).
- `verify_escalation_index`: Severity-weighted 7-day daily incident rate vs 30-day baseline z-score and alert level (`normal` / `elevated` / `critical`).

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
