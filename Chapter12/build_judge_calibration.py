"""
build_judge_calibration.py  --  one-time AUTHORING script for the golden set.

Why this lives OUTSIDE the harness (evaluation_spine.ipynb)
-----------------------------------------------------------
The judge calibration set is a *golden artifact*: fifty human-labeled examples,
checksum-pinned, that the spine loads and never regenerates. If the harness
built the set at run time it could silently change what "agreement" was measured
against, which is exactly the drift the checksum exists to catch. So the
generator is committed here, run once by the author, and its output --
`judge_calibration_v1.jsonl` -- is committed alongside it. The notebook only
*loads and checksums* that file (rule of the instrument: the golden set is data,
the harness is logic).

This function is byte-for-byte the `build_calibration_set` that used to run
inline in the notebook (same seed, same call order, same fields), so the
committed JSONL is item-for-item identical to what the inline code produced.
Re-running this script must reproduce the pinned checksum ca0ac91dca1f.

    python build_judge_calibration.py            # writes judge_calibration_v1.jsonl

The two open-ended classes (groundedness, quality) alternate; `truth` is the
latent quality a perfect judge would read, and `human` is the ground-truth
label a person assigned (here equal to `truth` by construction).
"""
import json, random, hashlib, pathlib

N_LABELS = 50
PASS_FRACTION = 0.5
SEED = 7
OUT = pathlib.Path(__file__).resolve().parent.parent / "judge_calibration_v1.jsonl"


def build_calibration_set(n=50, pass_fraction=0.5, seed=7):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        cls = "groundedness" if i % 2 == 0 else "quality"
        truth = "pass" if rng.random() < pass_fraction else "fail"  # latent quality
        rows.append({"id": i, "class": cls,
                     "prompt": f"example prompt {i}",
                     "answer": f"candidate answer {i}",
                     "rubric": f"is the answer {cls}?",
                     "truth": truth,      # what a perfect judge would see
                     "human": truth})     # the human label = ground truth
    return rows


def main():
    rows = build_calibration_set(N_LABELS, PASS_FRACTION, SEED)
    with OUT.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    # Checksum over the canonical JSON of the row list, identical to the
    # notebook's inline computation, so the pin is stable across externalization.
    checksum = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:12]
    print(f"wrote {len(rows)} rows to {OUT.name}  |  checksum {checksum}")
    assert checksum == "ca0ac91dca1f", f"checksum drift: {checksum}"


if __name__ == "__main__":
    main()
