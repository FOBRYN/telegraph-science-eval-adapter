# Telegraph Evaluation Adapter — Mission 08 (Commodities)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 08 (Commodities)** (`telegraphprotocol/bounties#196`).

## Adapters (`src/telegraph_eval_commodities/__init__.py`)
- `verify_futures_curve`: Contango/backwardation structure classification, calendar spread, and annualized long roll yield %.
- `verify_crack_spread`: 3-2-1 refinery crack spread ($/bbl using 42 gal/bbl), net refining margin after opex, and daily profit USD.
- `verify_storage_arbitrage`: Cash-and-carry fair futures price (spot + financing + storage), net arb/unit, total arb USD, and executable signal.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
