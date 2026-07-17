"""Authoring script for the orchestrate_v1 golden set (Chapter 7).

Why this lives outside the notebook
-----------------------------------
The harness must *load* the suite it grades, never build it. A harness that
regenerates its own golden set on every run cannot be checksum pinned, so a
change to the suite is indistinguishable from a change to the pipeline, and the
dated scorecards it writes stop being comparable across runs. Authoring is
therefore a one-time act that happens here and is committed to the repository as
orchestrate_v1.jsonl; the notebook downloads that file, hashes it, and stamps
the hash into every scorecard.

The tasks below are the ones the Chapter 7 reference implementation shipped
inline. This script is the verbatim carrier of that literal: running it must
reproduce Chapter07/orchestrate_v1.jsonl item for item.

Usage
-----
    python authoring/build_orchestrate_v1.py            # writes ../orchestrate_v1.jsonl
    python authoring/build_orchestrate_v1.py --check    # verifies the committed file

Provenance: authored for this book, permissively licensed, no third-party text.
Two of the four tasks (t3, t4) carry a distractor passage that out-matches the
correct passage lexically, so retrieval surfaces the wrong evidence and the
verification gate has the failure it is graded on.
"""

import argparse
import hashlib
import json
import pathlib

SUITE = [
    {"id": "t1", "question": "What is the refund window for standard orders?",
     "subject": "standard", "gold": "30 days",
     "corpus": ["Standard orders may be refunded within 30 days of delivery.",
                "Gift cards are non-refundable under all circumstances.",
                "Shipping is free above the order threshold."]},
    {"id": "t2", "question": "How many days do warranty claims take to process?",
     "subject": "warranty", "gold": "14 business days",
     "corpus": ["Warranty claims are processed within 14 business days.",
                "Returns require the original packaging.",
                "Store credit never expires."]},
    {"id": "t3", "question": "What is the refund window for gift cards?",
     "subject": "gift", "gold": "non-refundable", "distractor": True,
     "corpus": ["The refund window for standard orders is 30 days.",   # lure: out-matches
                "Gift cards are non-refundable under all circumstances.",
                "Refunds are issued to the original payment method."]},
    {"id": "t4", "question": "How many days is the return window for opened electronics?",
     "subject": "electronics", "gold": "may not be returned", "distractor": True,
     "corpus": ["The return window for unopened items is 30 days.",    # lure: out-matches
                "Opened electronics may not be returned once activated.",
                "Refunds are issued to the original payment method."]},
]

OUT = pathlib.Path(__file__).resolve().parent.parent / "orchestrate_v1.jsonl"


def render() -> str:
    """One task per line, keys in a fixed order so the checksum is stable."""
    lines = []
    for t in SUITE:
        ordered = {k: t[k] for k in ("id", "question", "subject", "gold") }
        if "distractor" in t:
            ordered["distractor"] = t["distractor"]
        ordered["corpus"] = t["corpus"]
        lines.append(json.dumps(ordered, ensure_ascii=False))
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="compare the committed file with what this script would write")
    args = ap.parse_args()

    text = render()
    checksum = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]

    if args.check:
        on_disk = OUT.read_text(encoding="utf-8")
        same = on_disk == text
        print(f"{OUT.name}: {'identical' if same else 'DIFFERS'} | checksum {checksum}")
        raise SystemExit(0 if same else 1)

    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {len(SUITE)} tasks to {OUT} | checksum {checksum}")
    print(f"distractors: {sum(t.get('distractor', False) for t in SUITE)}")


if __name__ == "__main__":
    main()
