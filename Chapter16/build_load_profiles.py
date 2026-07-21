"""
build_load_profiles.py  --  one-time authoring script for load_profiles_v1.jsonl

WHY THIS LIVES OUTSIDE THE HARNESS
----------------------------------
The harness must *load and grade* a fixed workload, never *invent* one on the
fly. If the notebook regenerated the load profile at run time, two runs a week
apart could be graded against two different workloads and the drift check would
compare apples to oranges. So generation is authoring (done once, here, and
committed) and the harness only reads the committed, checksum-pinned file.

This script reproduces, verbatim, the generator that lived inline in the
original notebook (`serving_sizing.ipynb`, sweep cell):

    random.seed(16)
    [(random.randint(200, 1400), random.randint(64, 512)) for _ in range(200)]

Each record is one request shape the load generator replays:
    {"id": "lp000", "prompt_tokens": <int>, "output_tokens": <int>}

The seed (16) and the call order are identical to the notebook, so the file this
script writes is item-for-item what the inline code would have produced. Extend
the workload by appending a day of your own request shapes; re-checksum after.
"""
import json
import random
import pathlib

SEED = 16
N = 200
OUT = pathlib.Path(__file__).resolve().parent.parent / "load_profiles_v1.jsonl"


def build():
    random.seed(SEED)                       # same seed as the notebook
    rows = []
    for i in range(N):                      # same call order as the notebook
        prompt_tokens = random.randint(200, 1400)
        output_tokens = random.randint(64, 512)
        rows.append({"id": f"lp{i:03d}",
                     "prompt_tokens": prompt_tokens,
                     "output_tokens": output_tokens})
    with OUT.open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return rows


if __name__ == "__main__":
    rows = build()
    print(f"wrote {len(rows)} load-profile rows to {OUT}")
