# telegraph-defi-eval-adapter

Deterministic **Evaluator Adapters** and **30-item Paired Evaluation Pool** for **Telegraph Season II · Part 2 — Mission 14 (Web3 Native & DeFi)** ([telegraphprotocol/bounties#202](https://github.com/telegraphprotocol/bounties/issues/202)).

- `SMART_CONTRACT_AUDIT_GENERAL` (`fobryn-smart-contract-audit` v1.0.0, 10 items)
- `WASH_TRADING_DETECTION_GENERAL` (`fobryn-wash-trading-detect` v1.0.0, 10 items)
- `ONCHAIN_METRIC_VERIFY_GENERAL` (`fobryn-onchain-metric-verify` v1.0.0, 10 items)

Run: `python scripts/build_pool.py && pytest -v && python scripts/benchmark_baseline.py` (32/32 tests, 60/60 paired evals F1=1.0000 vs naive 0.6667). MIT License.
