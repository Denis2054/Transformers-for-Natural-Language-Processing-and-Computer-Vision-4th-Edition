"""Build the deterministic Chapter 13 simulator fixture set.

This authoring script creates metadata fixtures, not images. The class field is
reserved for evaluation slicing. The router sees only the features object,
which stands in for measurements a real routing estimator would compute from
pixels and task metadata.
"""

import argparse
import hashlib
import json
from pathlib import Path


FEATURES = {
    "printed_text": {"text_density": 0.95, "blur": 0.05, "objectness": 0.08, "chartness": 0.03},
    "bounded_object": {"text_density": 0.10, "blur": 0.05, "objectness": 0.92, "chartness": 0.05},
    "open_visual": {"text_density": 0.35, "blur": 0.10, "objectness": 0.15, "chartness": 0.94},
    "degraded": {"text_density": 0.82, "blur": 0.86, "objectness": 0.08, "chartness": 0.05},
}


def build_corpus(n_per_class=24):
    records = []
    counters = {name: 0 for name in FEATURES}

    def add(klass, task, gold, checker, truth):
        index = counters[klass]
        counters[klass] += 1
        records.append({
            "id": f"{klass}-{index:02d}",
            "class": klass,
            "task": task,
            "gold": gold,
            "checker": checker,
            "truth": truth,
            "features": FEATURES[klass],
        })

    for i in range(n_per_class):
        invoice_id = f"INV-{1000 + i}"
        add("printed_text", "extract the invoice id", invoice_id, "exact",
            {"text": invoice_id, "region": "field"})

        label = ("logo", "stamp", "signature")[i % 3]
        x = 0.05 + (i % 4) * 0.1
        gold_box = [round(x, 2), 0.15, round(x + 0.25, 2), 0.45]
        add("bounded_object", "locate and name the marked object", label, "box_iou",
            {"label": label, "gold_box": gold_box})

        trend = ("up", "down", "flat")[i % 3]
        changed = i % 6 != 0
        add("open_visual", "does the chart trend up, down, or flat?", trend, "exact",
            {"answer": trend, "region": "plot", "grounding_probe_changed": changed})

        amount = f"AMT-{50 + i}"
        add("degraded", "extract the amount code from the blurred scan", amount, "exact",
            {"text": amount, "region": "field", "quality": 0.4})

    return records


def write_jsonl(records, output):
    output = Path(output)
    output.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in records),
                      encoding="utf-8")
    return hashlib.sha256(output.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-per-class", type=int, default=24)
    parser.add_argument("--output", default="corpus_v1.jsonl")
    args = parser.parse_args()
    records = build_corpus(args.n_per_class)
    checksum = write_jsonl(records, args.output)
    print(f"wrote {len(records)} simulator fixtures to {args.output}")
    print(f"sha256={checksum}")


if __name__ == "__main__":
    main()

