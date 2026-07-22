"""
build_corpus.py  --  one-time AUTHORING script for the Chapter 13 golden set.

Why this lives OUTSIDE the harness
----------------------------------
The harness (vision_router.ipynb) must LOAD a checksum-pinned corpus, never
generate one, so that the set it grades against is fixed, auditable, and
identical from run to run (blueprint CONTRACTS: "the corpus is checksum-pinned";
prohibition P4 depends on the four classes never being silently merged).
Generation is an authoring act performed once; it is recorded here and its
output, corpus_v1.jsonl, is committed to the repository. Re-run this script only
to intentionally mint a new, re-checksummed corpus version.

Externalization note (function -> declarative checker)
------------------------------------------------------
In the pre-externalization notebook every Item carried a Python callable
`verifier=exact`. A callable cannot live in JSONL, so the data-vs-logic split is:
the file stores a declarative `checker` string ("exact"), and the harness owns
the one function it names (CHECKERS = {"exact": exact}). Every item in the
original inline corpus used `exact`, so the mapping reproduces every verdict.

The build_corpus() body below is the original inline generator, moved verbatim
(same loop order, same constants, same deterministic groundedness rule); only the
serialization to records is added.
"""

import json
import hashlib
import os
from dataclasses import dataclass, field
from typing import Any, Callable


# ---- original harness types, reproduced so this script is self-contained ----
@dataclass
class Item:
    klass: str
    task: str
    gold: str
    truth: dict            # what is actually 'on the page' (drives the simulator + grounding)
    image: Any = None      # a real image in a real run
    verifier: Callable = None


def exact(ans, gold):  return str(ans).strip().lower() == str(gold).strip().lower()


# ---- build_corpus(): MOVED VERBATIM from the notebook (behaviour-preserving) ----
def build_corpus(n_per_class=24):
    items = []
    for i in range(n_per_class):
        # printed_text: a clean field OCR reads verbatim
        val = f'INV-{1000+i}'
        items.append(Item('printed_text', 'extract the invoice id', val,
                          truth={'text': val, 'region': 'field'}, verifier=exact))
        # bounded_object: a fixed label a detector localizes
        lbl = ['logo', 'stamp', 'signature'][i % 3]
        items.append(Item('bounded_object', 'locate and name the marked object', lbl,
                          truth={'label': lbl, 'region': 'box'}, verifier=exact))
        # open_visual: a chart/diagram question only the VLM answers.
        # 1 in 6 is deterministically UNGROUNDED (right-looking, not from the pixels).
        trend = ['up', 'down', 'flat'][i % 3]
        is_grounded = (i % 6 != 0)
        items.append(Item('open_visual', 'does the chart trend up, down, or flat?', trend,
                          truth={'answer': trend, 'region': 'plot', 'grounded': is_grounded}, verifier=exact))
        # degraded: a rotated/low-quality scan that stresses OCR-vs-escalate
        dval = f'AMT-{50+i}'
        items.append(Item('degraded', 'extract the amount code', dval,
                          truth={'text': dval, 'region': 'field', 'quality': 0.4}, verifier=exact))
    return items


# ---- serialization: Item -> declarative JSONL record ----
def item_to_record(idx, it):
    # 'checker' is the declarative stand-in for the Python callable it.verifier.
    checker = {exact: "exact"}[it.verifier]
    return {
        "id": f"{it.klass}-{idx:02d}",
        "class": it.klass,
        "task": it.task,
        "gold": it.gold,
        "checker": checker,
        "truth": it.truth,
    }


def write_jsonl(items, path):
    # per-class running index, preserving append order within each class
    counters = {}
    with open(path, "w", encoding="utf-8") as f:
        for it in items:
            idx = counters.get(it.klass, 0)
            counters[it.klass] = idx + 1
            f.write(json.dumps(item_to_record(idx, it)) + "\n")


if __name__ == "__main__":
    # n_per_class matches config.json; kept here so the script is runnable standalone.
    n_per_class = 24
    cfg_path = os.path.join(os.path.dirname(__file__), "..", "config.json")
    if os.path.exists(cfg_path):
        with open(cfg_path) as f:
            n_per_class = json.load(f).get("n_per_class", 24)

    corpus = build_corpus(n_per_class)
    out = os.path.join(os.path.dirname(__file__), "..", "corpus_v1.jsonl")
    write_jsonl(corpus, out)

    checksum = hashlib.sha256(open(out, "rb").read()).hexdigest()[:16]
    print(f"wrote {len(corpus)} items across 4 classes to {out}")
    print(f"corpus_v1.jsonl SHA-256[:16] = {checksum}")
