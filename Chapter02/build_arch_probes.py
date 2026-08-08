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
import hashlib, json, pathlib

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
FILLER_LINES = 100                        # filler LINES, not tokens. P1 forbids naming a
                                          # line or word count "tokens": 100 of the filler
                                          # sentence below is ~1.3k tokens under a BPE
                                          # tokenizer, well inside a small context.
EXPECTED_CHECKSUM = "875cc394b8dfa11e"    # sha256(file bytes)[:16]; the harness asserts it


def build_context(depth: float) -> str:
    """Place the needle at `depth` inside a bed of filler.

    The +1 on each side guarantees one filler line before and after the needle, so it
    is never flush against the <document> tags. The total number of filler lines is the
    same at every depth, so depth is the only variable that moves across the grid.
    """
    before = int(FILLER_LINES * depth)
    after = FILLER_LINES - before
    return (FILLER * (before + 1)) + NEEDLE + " " + (FILLER * (after + 1))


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

    # Re-read from disk exactly as the harness will, and verify. A checksum that is
    # printed but never compared is a fingerprint, not a pin.
    reloaded = [json.loads(line) for line in out.read_text().splitlines() if line.strip()]
    assert reloaded == probes, "probe grid drifted item-for-item on reload"
    checksum = hashlib.sha256(out.read_bytes()).hexdigest()[:16]
    assert checksum == EXPECTED_CHECKSUM, (
        f"checksum drift: {checksum} != {EXPECTED_CHECKSUM}. If you deliberately changed "
        f"the grid, update EXPECTED_CHECKSUM here and in the notebook.")

    print(f"wrote {len(probes)} probes to {out}  "
          f"({len(DEPTHS)} depths x {len(WORDINGS)} wordings x {REPS} reps)")
    print(f"checksum {checksum} == expected {EXPECTED_CHECKSUM}")
