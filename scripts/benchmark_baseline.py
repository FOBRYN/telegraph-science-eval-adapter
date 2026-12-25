"""Compare naive JSON presence baseline vs deterministic consumer platform evaluation adapter."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from telegraph_eval_consumer_platform import verify_item


def _metrics(preds: list[tuple[bool, bool]]) -> dict[str, float | int]:
    tp = sum(1 for y, p in preds if y and p)
    tn = sum(1 for y, p in preds if not y and not p)
    fp = sum(1 for y, p in preds if not y and p)
    fn = sum(1 for y, p in preds if y and not p)
    acc = (tp + tn) / len(preds)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"acc": acc, "prec": prec, "rec": rec, "f1": f1, "fp": fp, "fn": fn}


def main() -> None:
    pool_path = Path(__file__).resolve().parent.parent / "eval_pool" / "mission07_consumer_platform_pool.jsonl"
    items = [json.loads(line) for line in pool_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    naive_preds: list[tuple[bool, bool]] = []
    adapter_preds: list[tuple[bool, bool]] = []

    for item in items:
        truth = item["ground_truth"]
        distractor = item["adversarial_distractor"]
        required_keys = set(truth.keys())

        naive_preds.append((True, required_keys.issubset(truth.keys())))
        naive_preds.append((False, required_keys.issubset(distractor.keys())))

        adapter_preds.append((True, verify_item(item["intent"], item["payload"], truth).passed))
        adapter_preds.append((False, verify_item(item["intent"], item["payload"], distractor).passed))

    nm = _metrics(naive_preds)
    am = _metrics(adapter_preds)
    print(f"Pool items: {len(items)} ({len(adapter_preds)} paired evaluations)")
    print(
        f"Naive baseline:        acc={nm['acc']:.4f} prec={nm['prec']:.4f} rec={nm['rec']:.4f} "
        f"f1={nm['f1']:.4f} fp={nm['fp']} fn={nm['fn']}"
    )
    print(
        f"Deterministic adapter: acc={am['acc']:.4f} prec={am['prec']:.4f} rec={am['rec']:.4f} "
        f"f1={am['f1']:.4f} fp={am['fp']} fn={am['fn']}"
    )
    assert am["f1"] == 1.0, f"Expected perfect F1, got {am}"


if __name__ == "__main__":
    main()
