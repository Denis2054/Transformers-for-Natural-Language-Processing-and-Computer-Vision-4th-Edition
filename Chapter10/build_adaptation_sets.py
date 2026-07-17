#!/usr/bin/env python3
"""
build_adaptation_sets.py — the one-time authoring script for Chapter 10.

WHY THIS LIVES OUTSIDE THE HARNESS
----------------------------------
Authoring a golden set and grading against a golden set are two different jobs
with two different lifetimes. Generation runs once, by a human, and its output is
committed and checksum-pinned. Grading runs on every session and must never be
able to change what it grades: a harness that regenerates its own evaluation data
can silently move the yardstick under the result, and no scorecard it emits is
auditable afterwards. So the generator was lifted verbatim out of
`adaptation_decision.ipynb` and parked here. The notebook now *loads* the three
files this script writes, checksums them, and stamps those checksums onto the
scorecard (AC4). It never calls this script.

WHAT IT WRITES (into the Chapter10/ folder, one directory above this one)
    tickets_train_v1.jsonl      600 target-task training items (data blueprint)
    tickets_eval_v1.jsonl       120 target-task eval items, held out from training
    capability_probe_v1.jsonl    60 held-out general-capability items (P2: disjoint)

THE RNG CONTRACT
----------------
The notebook drew all three sets from ONE `random.Random(seed)` stream, in this
order: 600 make_example() calls, then 120 make_example() calls, then 60
make_capability_item() calls. That order is reproduced here exactly, so the
committed files are item-for-item what the inline code produced. Do not reorder,
do not split the stream, do not insert a draw.

THE ONE DELIBERATE DEPARTURE (and why it is a bug fix, not a change)
--------------------------------------------------------------------
The inline generator chose the counted letter with `rng.choice(list(set(word)))`.
Python randomizes string hashing per process, so `list(set(word))` has no stable
order across sessions: 24 of the 60 capability items came out different every
time the notebook was opened, even though the seed was fixed. The capability
probe is the load-bearing AC3 measurement, so a probe that reshuffles itself
between sessions makes `capability_before`, `capability_after`, and the retention
verdict irreproducible for reasons that have nothing to do with the model, and
AC4 cannot hold. `sorted(set(word))` pins the choice. Both spellings consume
exactly one `rng.choice` on a sequence of the same length, so the stream position
is untouched and every other item in every set is byte-identical to the inline
output. Externalizing the file is what makes the fix permanent: from now on the
letters are frozen in `capability_probe_v1.jsonl`, not re-derived at run time.

Usage:
    python authoring/build_adaptation_sets.py            # writes ../ (Chapter10/)
    python authoring/build_adaptation_sets.py --out DIR
"""

import argparse
import hashlib
import json
import pathlib
import random

# ---------------------------------------------------------------------------
# Global knobs. These mirror config.json; the authoring script is deliberately
# standalone (it must run without the notebook, the registry, or a GPU), so the
# handful of values it needs are restated here and asserted against config.json
# by the notebook's checksum, not by an import.
# ---------------------------------------------------------------------------
SEED = 3
N_TRAIN = 600
N_TARGET_EVAL = 120
N_CAPABILITY = 60

# ---------------------------------------------------------------------------
# The data blueprint: a deterministic slot-filling generator for the target task.
# Lifted verbatim from the notebook. Every example carries a ground-truth label,
# which is what lets the target verifier grade without a model in the loop.
# ---------------------------------------------------------------------------
INTENTS = ["billing", "cancel", "technical", "upgrade", "status"]
PRODUCTS = ["basic", "pro", "enterprise"]
URGENCY = ["low", "high"]

TEMPLATES = {
    "billing":   ["I was charged twice on my {product} plan.", "Why did my {product} invoice go up?"],
    "cancel":    ["I want to cancel my {product} subscription.", "Please close my {product} account."],
    "technical": ["The {product} dashboard won't load for me.", "My {product} export keeps failing."],
    "upgrade":   ["How do I move from {product} to a higher tier?", "I'd like to upgrade my {product} plan."],
    "status":    ["Where is my {product} order?", "What's the status of my {product} request?"],
}
URGENCY_MARK = {"high": [" This is urgent.", " I need this resolved today."], "low": ["", ""]}

SYS = ("You convert a customer message into a JSON ticket with exactly the keys "
       "intent, product, urgency. Reply with JSON only.")


def make_example(rng):
    intent = rng.choice(INTENTS)
    product = rng.choice(PRODUCTS)
    urg = rng.choice(URGENCY)
    msg = rng.choice(TEMPLATES[intent]).format(product=product) + rng.choice(URGENCY_MARK[urg])
    label = {"intent": intent, "product": product, "urgency": urg}
    return msg.strip(), label


def to_chat(msg, label=None):
    """The chat form of one ticket item. With a label it is a training example;
    without one it is an eval prompt. Identical to the notebook's to_chat()."""
    user = f"Message: {msg}\nReturn the JSON ticket."
    msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": user}]
    if label is not None:
        msgs.append({"role": "assistant", "content": json.dumps(label)})
    return msgs


# ---------------------------------------------------------------------------
# The held-out capability probe: general tasks the fine-tune never trains on and
# that have nothing to do with tickets, so a drop on it can only mean the
# training eroded a capability the target never needed (P2 disjointness).
# ---------------------------------------------------------------------------
def make_capability_item(rng):
    kind = rng.choice(["arith", "compare", "count"])
    if kind == "arith":
        a, b = rng.randint(11, 89), rng.randint(11, 89)
        return kind, (f"What is {a} + {b}? Answer with the number only.", str(a + b))
    if kind == "compare":
        a, b = rng.sample(range(1, 100), 2)
        return kind, (f"Which is larger, {a} or {b}? Answer with the number only.", str(max(a, b)))
    word = rng.choice(["banana", "strawberry", "mississippi", "assessment"])
    letter = rng.choice(sorted(set(word)))   # sorted(), not list(): see module docstring
    return kind, (f"How many times does the letter '{letter}' appear in '{word}'? Number only.",
                  str(word.count(letter)))


def build():
    """Draw all three sets from one seeded stream, in the notebook's original order."""
    rng = random.Random(SEED)
    train_raw = [make_example(rng) for _ in range(N_TRAIN)]
    target_eval = [make_example(rng) for _ in range(N_TARGET_EVAL)]
    cap_probe = [make_capability_item(rng) for _ in range(N_CAPABILITY)]

    train_rows = [
        {"id": f"t{i:04d}", "class": label["intent"], "checker": "json_fields",
         "expected": label, "messages": to_chat(msg, label)}
        for i, (msg, label) in enumerate(train_raw, start=1)
    ]
    eval_rows = [
        {"id": f"e{i:04d}", "class": label["intent"], "checker": "json_fields",
         "expected": label, "messages": to_chat(msg)}
        for i, (msg, label) in enumerate(target_eval, start=1)
    ]
    cap_rows = [
        {"id": f"c{i:03d}", "class": kind, "checker": "first_int",
         "expected": ans, "messages": [{"role": "user", "content": q}]}
        for i, (kind, (q, ans)) in enumerate(cap_probe, start=1)
    ]
    return train_rows, eval_rows, cap_rows


def write_jsonl(rows, path):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    digest = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()[:16]
    print(f"wrote {len(rows):>3} items to {path.name:<28} checksum {digest}")
    return digest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    train_rows, eval_rows, cap_rows = build()
    write_jsonl(train_rows, out / "tickets_train_v1.jsonl")
    write_jsonl(eval_rows, out / "tickets_eval_v1.jsonl")
    write_jsonl(cap_rows, out / "capability_probe_v1.jsonl")
    print(f"\nseed {SEED} | one stream | {N_TRAIN} train -> {N_TARGET_EVAL} eval -> "
          f"{N_CAPABILITY} capability")


if __name__ == "__main__":
    main()
