# telegraph-stablecoin-eval-adapter

Deterministic **Evaluator Adapters** and **30-item Paired Evaluation Pool** for **Telegraph Season II · Part 2 — Mission 02 (Stablecoin)** ([telegraphprotocol/bounties#190](https://github.com/telegraphprotocol/bounties/issues/190)).

- `ASSET_RESERVE_ATTESTATION_GENERAL` (`fobryn-asset-reserve-attestation` v1.0.0, 10 items)
- `CRYPTO_TRANSFER_VERIFY_GENERAL` (`fobryn-crypto-transfer-verify` v1.0.0, 10 items)
- `SANCTIONS_SCREENING_MATCH_GENERAL` (`fobryn-sanctions-screening-match` v1.0.0, 10 items)

Run: `python scripts/build_pool.py && pytest -v && python scripts/benchmark_baseline.py` (32/32 tests, 60/60 paired evals F1=1.0000 vs naive 0.6667). MIT License.
