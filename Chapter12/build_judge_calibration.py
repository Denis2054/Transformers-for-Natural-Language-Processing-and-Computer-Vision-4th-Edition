"""
build_judge_calibration.py  --  one-time AUTHORING script for the synthetic fixture.

Why this lives OUTSIDE the harness (evaluation_spine.ipynb)
-----------------------------------------------------------
The included data is a *synthetic calibration fixture*: fifty generated examples
whose ``human`` field is assigned from latent ``truth`` by construction. It is
checksum-pinned so the arithmetic and gate wiring reproduce, but it is not evidence
that a real judge agrees with human annotators. A production run must replace it with
content-bearing examples independently labelled by people from the target workload.

The harness never regenerates its calibration input. If it did, it could silently
change what "agreement" was measured against. The generator is committed here and
its output --
`judge_calibration_v1.jsonl` -- is committed alongside it. The notebook only
*loads and checksums* that file (the fixture is data; the harness is logic).

The generator retains the original seed and call order, and adds the explicit
``label_source`` disclosure. Re-running it reproduces checksum 1287ee67d333.

    python build_judge_calibration.py            # writes judge_calibration_v1.jsonl

The two open-ended classes (groundedness, quality) alternate; `truth` is the
latent simulated quality and `human` is a fixture label set equal to `truth` by
construction. The name is retained to exercise the production schema.
"""
import json, random, hashlib, pathlib

N_LABELS = 50
PASS_FRACTION = 0.5
SEED = 7
OUT = pathlib.Path(__file__).resolve().parent / "judge_calibration_v1.jsonl"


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
                     "human": truth,      # synthetic fixture label, not a human annotation
                     "label_source": "synthetic_fixture"})
    return rows


def main():
    rows = build_calibration_set(N_LABELS, PASS_FRACTION, SEED)
    with OUT.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    # Checksum over canonical JSON; the notebook records this same pin.
    checksum = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:12]
    print(f"wrote {len(rows)} rows to {OUT.name}  |  checksum {checksum}")
    assert checksum == "1287ee67d333", f"fixture checksum drift: {checksum}"


if __name__ == "__main__":
    main()
