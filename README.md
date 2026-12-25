# Telegraph Evaluation Adapter — Mission 15 (Consumer Automation)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 15 (Consumer Automation)** (`telegraphprotocol/bounties#203`).

## Adapters (`src/telegraph_eval_consumer_auto/__init__.py`)
- `verify_travel_compensation`: EU261 statutory flight delay compensation (including Article 7(2) 50% long-haul reduction and extraordinary-circumstance exemption), receipt-verified capped care expenses, total payout, and eligibility verdict (`TRAVEL_DISRUPTION`).
- `verify_checkout_budget`: Discounted subtotal, post-discount free-shipping threshold, sales tax, total landed cost, and permissioned checkout authorization checking stock, quote freshness, budget cap, and explicit user consent (`LIVE_SHELF_PRICE` / `SKU_IN_STOCK` / `COMMERCE_PURCHASE_VERIFY`).
- `verify_sla_credit`: Maintenance-adjusted countable downtime, exact availability percentage, tiered SLA breach credit percentage, dollar credit amount, and breach verdict (`SLA_COMPLIANCE` / `SERVER_UPTIME_MONITOR`).

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
