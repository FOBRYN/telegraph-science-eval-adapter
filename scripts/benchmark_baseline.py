"""Benchmark naive structural baseline vs deterministic Mission 16 commerce adapters."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from telegraph_eval_commerce import evaluate


def naive_structural_pass(intent: str, candidate: dict) -> bool:
    """Naive baseline that only checks presence of top-level keys without verifying math or checksums."""
    required = {
        "INVOICE_LEDGER_RECONCILE_GENERAL": {"reconciled", "expected_total", "variance", "discrepancy_types", "requires_human_review"},
        "VENDOR_VERIFY_GENERAL": {"verdict", "risk_flags", "lei_valid"},
        "PURCHASE_ORDER_VERIFY_GENERAL": {"verified", "failure_reasons"},
    }[intent]
    return required.issubset(candidate.keys())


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
    pool_path = ROOT / "eval_pool" / "mission16_commerce_pool.jsonl"
    items = [json.loads(line) for line in pool_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    naive_preds: list[tuple[bool, bool]] = []
    adapter_preds: list[tuple[bool, bool]] = []

    for item in items:
        intent = item["intent"]
        inp = item["input_payload"]
        ref = item["reference_candidate"]
        adv = item["adversarial_candidate"]

        naive_preds.append((True, naive_structural_pass(intent, ref)))
        naive_preds.append((False, naive_structural_pass(intent, adv)))

        r_ref = evaluate(intent, inp, ref)
        r_adv = evaluate(intent, inp, adv)
        adapter_preds.append((True, r_ref.passed))
        adapter_preds.append((False, r_adv.passed))

    m_naive = metrics(naive_preds)
    m_adapt = metrics(adapter_preds)
    print(f"Pool items: {len(items)} ({len(adapter_preds)} paired evaluations)")
    print(f"Naive baseline:       acc={m_naive['accuracy']:.4f} prec={m_naive['precision']:.4f} rec={m_naive['recall']:.4f} f1={m_naive['f1']:.4f} fp={m_naive['fp']} fn={m_naive['fn']}")
    print(f"Deterministic adapter: acc={m_adapt['accuracy']:.4f} prec={m_adapt['precision']:.4f} rec={m_adapt['recall']:.4f} f1={m_adapt['f1']:.4f} fp={m_adapt['fp']} fn={m_adapt['fn']}")
    assert m_adapt["f1"] == 1.0, "Adapter must achieve 1.0000 F1 on paired pool"


if __name__ == "__main__":
    main()
