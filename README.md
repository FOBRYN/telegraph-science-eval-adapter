# Telegraph Evaluation Adapter — Mission 10 (Model Economy)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 10 (Model Economy)** (`telegraphprotocol/bounties#198`).

## Adapters (`src/telegraph_eval_model_economy/__init__.py`)
- `verify_inference_cost`: Exact LLM token billing with prompt-cache discount, output pricing, batch discount, and blended $/1M tokens.
- `verify_gpu_cluster_econ`: Self-hosted GPU cluster hourly cost, utilization-adjusted TPS, $/1M output tokens, and savings vs API benchmark.
- `verify_router_sla`: Two-tier model cascade router blended cost, accuracy, latency, and SLA compliance verdict.

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
