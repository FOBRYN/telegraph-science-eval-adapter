"""Benchmark naive structural baseline vs deterministic Mission 14 Web3/DeFi adapters."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from telegraph_eval_defi import evaluate


def naive_pass(intent: str, cand: dict) -> bool:
    req = {
        "SMART_CONTRACT_AUDIT_GENERAL": {"decision", "risk_flags"},
        "WASH_TRADING_DETECTION_GENERAL": {"wash_trading_detected", "wash_volume_ratio", "flags"},
        "ONCHAIN_METRIC_VERIFY_GENERAL": {"metrics_healthy", "top10_holder_pct", "flags"},
    }[intent]
    return req.issubset(cand.keys())


def metrics(preds: list[tuple[bool, bool]]) -> dict[str, float]:
    tp = sum(1 for y, p in preds if y and p)
    fp = sum(1 for y, p in preds if not y and p)
    fn = sum(1 for y, p in preds if y and not p)
    tn = sum(1 for y, p in preds if not y and not p)
    acc = (tp + tn) / len(preds)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "fp": fp, "fn": fn}


def main() -> None:
    items = [json.loads(l) for l in (ROOT / "eval_pool" / "mission14_defi_pool.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    naive_p, adapt_p = [], []
    for it in items:
        naive_p.append((True, naive_pass(it["intent"], it["reference_candidate"])))
        naive_p.append((False, naive_pass(it["intent"], it["adversarial_candidate"])))
        adapt_p.append((True, evaluate(it["intent"], it["input_payload"], it["reference_candidate"]).passed))
        adapt_p.append((False, evaluate(it["intent"], it["input_payload"], it["adversarial_candidate"]).passed))
    mn, ma = metrics(naive_p), metrics(adapt_p)
    print(f"Pool items: {len(items)} ({len(adapt_p)} paired evaluations)")
    print(f"Naive baseline:        acc={mn['accuracy']:.4f} prec={mn['precision']:.4f} rec={mn['recall']:.4f} f1={mn['f1']:.4f} fp={mn['fp']} fn={mn['fn']}")
    print(f"Deterministic adapter: acc={ma['accuracy']:.4f} prec={ma['precision']:.4f} rec={ma['recall']:.4f} f1={ma['f1']:.4f} fp={ma['fp']} fn={ma['fn']}")
    assert ma["f1"] == 1.0


if __name__ == "__main__":
    main()
