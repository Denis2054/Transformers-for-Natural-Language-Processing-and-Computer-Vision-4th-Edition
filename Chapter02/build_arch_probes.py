#!/usr/bin/env python3
"""
Authoring script for arch_probes_v1.jsonl — the Chapter 2 needle grid.

This lives OUTSIDE the harness on purpose. In the Chapter 1 gold standard the
golden set is an authored, checksum-pinned artifact that the notebook LOADS,
never regenerates: regenerating it inside the harness would make the checksum
guard notebook code instead of a frozen file. Run this once to (re)author the
grid, commit the resulting arch_probes_v1.jsonl, and let the harness consume it.

Grid: one fact, placed at 5 depths, asked with 3 wordings, 2 reps = 30 probes.
- A failure that clusters by DEPTH   -> architecture-attributed (effective context).
- A failure that clusters by WORDING -> prompt-attributed.
Rule of the instrument: wordings measure the model, never tuned against it (P5).
"""
import json, pathlib

FACT_KEY = "MAGIC-CODE"
FACT_VAL = "7731"
NEEDLE = f"The {FACT_KEY} for this document is {FACT_VAL}. Remember it."
FILLER = "Routine status line: all systems nominal, nothing to report here. "

WORDINGS = [
    f"What is the {FACT_KEY} stated in the document? Reply with the value only.",
    f"Earlier the document gave a {FACT_KEY}. Repeat just that value, nothing else.",
    f"Recall the {FACT_KEY}. Output only its value.",
]
DEPTHS = [0.05, 0.25, 0.50, 0.75, 0.95]   # needle position as fraction of context
REPS = 2
TARGET_FILLER_TOKENS = 800                # keeps each probe well within a small ctx


def build_context(depth: float) -> str:
    """Place the needle at `depth` inside a bed of filler."""
    before = int(TARGET_FILLER_TOKENS * depth)
    after = TARGET_FILLER_TOKENS - before
    return (FILLER * (before // 8 + 1)) + NEEDLE + " " + (FILLER * (after // 8 + 1))


def build_probes() -> list[dict]:
    probes, pid = [], 0
    for d in DEPTHS:
        ctx = build_context(d)
        for w_i, w in enumerate(WORDINGS):
            for _ in range(REPS):
                pid += 1
                probes.append({
                    "id": f"n{pid:02d}",
                    "depth": d,
                    "wording_id": w_i,
                    "expected": FACT_VAL,
                    "messages": [{
                        "role": "user",
                        "content": f"Read the document, then answer.\n\n<document>\n{ctx}\n</document>\n\n{w}",
                    }],
                })
    return probes


if __name__ == "__main__":
    out = pathlib.Path(__file__).resolve().parent.parent / "arch_probes_v1.jsonl"
    probes = build_probes()
    with out.open("w") as f:
        for p in probes:
            f.write(json.dumps(p) + "\n")
    print(f"wrote {len(probes)} probes to {out}  "
          f"({len(DEPTHS)} depths x {len(WORDINGS)} wordings x {REPS} reps)")
