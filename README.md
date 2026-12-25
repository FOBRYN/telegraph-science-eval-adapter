# Telegraph Evaluation Adapter — Mission 07 (Consumer Platform)

Deterministic Python evaluation adapters, 30-item paired evaluation pool (60 evaluations), unit tests, and baseline benchmark for **Telegraph Season II Part 2 — Mission 07 (Consumer Platform)** (`telegraphprotocol/bounties#195`).

## Adapters (`src/telegraph_eval_consumer_platform/__init__.py`)
- `verify_claim_consensus`: Reliability-weighted tri-state claim verification (`SUPPORTED`, `REFUTED`, `UNKNOWN`) enforcing minimum independent directional sources and surfacing `UNKNOWN` on conflicting evidence instead of forced binary verdicts (`FACT_CHECK`).
- `verify_listing_authenticity`: Counterfeit & phishing marketplace risk scorer combining MSRP discount anomaly, brand-seller verification, domain mismatch, seller age, and image perceptual-hash distance (`PRODUCT_AUTHENTICITY` / `URL_SAFE`).
- `verify_bot_campaign`: Coordinated inauthentic behavior evaluator combining burst posting rate, duplicate content ratio, fresh-account amplification, and campaign share threshold (`SOCIAL_BOT_DETECTION`).

## Quickstart
```bash
python scripts/build_pool.py
pytest -v
python scripts/benchmark_baseline.py
```
