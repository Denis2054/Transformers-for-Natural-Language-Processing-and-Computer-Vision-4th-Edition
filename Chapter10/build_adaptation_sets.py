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
    tickets_eval_v1.jsonl       120 target-task eval items from reserved paraphrase families
    capability_probe_v1.jsonl    60 held-out general-capability items (P2: disjoint)

THE SPLIT CONTRACT
------------------
Training and evaluation use different paraphrase families. The authoring script
asserts zero exact user-prompt overlap before it writes either set. Evaluation
rows are also unique within the evaluation set. This makes the target score a
test of transfer to reserved language, not recall of prompts seen in training.

CAPABILITY-PROBE REPRODUCIBILITY
--------------------------------
The counted letter is selected from `sorted(set(word))`. Sorting is required:
Python randomizes set iteration order between processes, so choosing from an
unsorted set would reshuffle part of the capability probe even under a fixed
seed. The committed JSONL then freezes the generated probe for every run.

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

TRAIN_TEMPLATES = {
    "billing": [
        "I was charged twice on my {product} plan.",
        "Why did my {product} invoice go up?",
        "There is an extra fee on my {product} bill.",
        "Please explain the latest charge for {product}.",
    ],
    "cancel": [
        "I want to cancel my {product} subscription.",
        "Please close my {product} account.",
        "Stop renewing my {product} service.",
        "I no longer want the {product} plan.",
    ],
    "technical": [
        "The {product} dashboard won't load for me.",
        "My {product} export keeps failing.",
        "I cannot sign in to the {product} workspace.",
        "The {product} app shows an error when I save.",
    ],
    "upgrade": [
        "How do I move from {product} to a higher tier?",
        "I'd like to upgrade my {product} plan.",
        "Can I add more capacity to {product}?",
        "Show me the next plan above {product}.",
    ],
    "status": [
        "Where is my {product} order?",
        "What's the status of my {product} request?",
        "Has my {product} case been processed yet?",
        "I need an update on my {product} submission.",
    ],
}

EVAL_TEMPLATES = {
    "billing": [
        "My {product} statement lists the same payment two times.",
        "The amount due for {product} is higher than I expected.",
        "A fee I do not recognize appeared on {product}.",
        "Could you break down the newest {product} charge?",
    ],
    "cancel": [
        "Please end the {product} membership.",
        "Do not renew {product} for another term.",
        "I need my {product} service terminated.",
        "Remove me from the {product} subscription.",
    ],
    "technical": [
        "The page for {product} stays blank.",
        "Downloads from {product} fail every time.",
        "My credentials are rejected by {product}.",
        "Saving work in {product} produces an error.",
    ],
    "upgrade": [
        "I need more features than the {product} tier provides.",
        "What is the upgrade path from {product}?",
        "Please increase the capacity of my {product} service.",
        "Which plan comes after {product}?",
    ],
    "status": [
        "Can you tell me where my {product} case stands?",
        "Has the {product} request moved forward?",
        "Please update me on the {product} submission.",
        "Is the {product} order still pending?",
    ],
}

TRAIN_URGENCY_MARK = {"high": [" This is urgent.", " I need this resolved today."], "low": ["", ""]}
EVAL_URGENCY_MARK = {"high": [" Please handle this immediately.", " It cannot wait."], "low": ["", " When convenient."]}

SYS = ("You convert a customer message into a JSON ticket with exactly the keys "
       "intent, product, urgency. Reply with JSON only.")


def make_example(rng, templates, urgency_marks):
    intent = rng.choice(INTENTS)
    product = rng.choice(PRODUCTS)
    urg = rng.choice(URGENCY)
    msg = rng.choice(templates[intent]).format(product=product) + rng.choice(urgency_marks[urg])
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
    """Build a deterministic, family-disjoint target split plus a capability probe."""
    train_rng = random.Random(SEED)
    eval_rng = random.Random(SEED + 1)
    cap_rng = random.Random(SEED + 2)
    train_raw = [make_example(train_rng, TRAIN_TEMPLATES, TRAIN_URGENCY_MARK)
                 for _ in range(N_TRAIN)]

    # Draw until the evaluation set contains 120 unique prompts. Its paraphrase
    # families are reserved, so none can be a training prompt.
    target_eval, seen_eval = [], set()
    while len(target_eval) < N_TARGET_EVAL:
        item = make_example(eval_rng, EVAL_TEMPLATES, EVAL_URGENCY_MARK)
        if item[0] not in seen_eval:
            target_eval.append(item)
            seen_eval.add(item[0])
    cap_probe = [make_capability_item(cap_rng) for _ in range(N_CAPABILITY)]

    train_prompts = {msg for msg, _ in train_raw}
    eval_prompts = {msg for msg, _ in target_eval}
    overlap = train_prompts & eval_prompts
    assert not overlap, f"target split leakage: {sorted(overlap)[:3]}"
    assert len(eval_prompts) == N_TARGET_EVAL, "evaluation prompts must be unique"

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
    print(f"\nseed {SEED} | reserved paraphrase families | {N_TRAIN} train -> "
          f"{N_TARGET_EVAL} unique eval -> {N_CAPABILITY} capability")


if __name__ == "__main__":
    main()
