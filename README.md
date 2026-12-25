# Telegraph Evaluation Adapter — Mission 09 (Personal Agent)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 09 (Personal Agent)** (`telegraphprotocol/bounties#197`).

## Adapters (`src/telegraph_eval_personal_agent/__init__.py`)
- `verify_agent_wallet_budget`: Sequential personal-agent wallet enforcement across daily spend cap, per-call cap, and explicit confirmation gates for external side effects.
- `verify_fx_remittance_quote`: Net-of-fee FX conversion with basis-point spread deduction, total all-in source cost, and recipient minimum target check (`FX_NOW`).
- `verify_freshness_routing`: Cache TTL + confidence freshness validation and constrained live-provider selection by highest quality within price/latency budgets (`WEB_SEARCH` / `QUESTION_ANSWERING` / `TASK_EXECUTION_QUALITY`).

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
