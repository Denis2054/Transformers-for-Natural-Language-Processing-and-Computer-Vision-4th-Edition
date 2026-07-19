#!/usr/bin/env python3
"""
Authoring script for genvision_probes_v1.jsonl and genvision_calib_v1.jsonl.

Why authoring lives OUTSIDE the harness
---------------------------------------
The golden set is data, not code. A harness that regenerates its own suite at
run time can silently tune the yardstick it is supposed to hold still. So the
suite is authored once, here, and the notebook only ever *loads and
checksum-pins* it. This is the Chapter 1 discipline (`authoring/build_*.py`
produces the file; the harness never does).

Provenance
----------
The task list below is item-for-item identical to the inline `SUITE` literal
that shipped in the uploaded `genvision_fidelity.ipynb`. Externalizing it moves
the same data out of the notebook without changing a single task. Run:

    python build_genvision_probes.py

and it writes both companion files next to itself. `--verify` re-reads them and
re-asserts equality against the canonical literals.

All reference and style images are CC0, authored for this book; no scraped or
third-party media.
"""
import argparse
import json
import pathlib

# --- Canonical suite: identical, task-for-task, to the notebook's inline SUITE ---
SUITE = [
    {"id": "p01", "cls": "prompt_only",
     "prompt": "a red ceramic mug on a wooden table, soft daylight",
     "control": None, "license": "CC0",
     "rubric": "mug is red, ceramic, on wood, single object"},
    {"id": "p02", "cls": "prompt_only",
     "prompt": "a paper airplane mid-flight against a plain sky",
     "control": None, "license": "CC0",
     "rubric": "one paper airplane, in flight, plain background"},
    {"id": "c01", "cls": "controlled_edit",
     "prompt": "replace only the sky with a clear sunset",
     "control": {"type": "inpaint", "mask": "sky", "ref": "ref/street.png"},
     "license": "CC0",
     "rubric": "sky is a sunset; the street below is unchanged pixel-for-pixel"},
    {"id": "c02", "cls": "controlled_edit",
     "prompt": "a chair in the pose of the reference edge map",
     "control": {"type": "structure", "ref": "ref/chair_edges.png"},
     "license": "CC0",
     "rubric": "output silhouette follows the reference edges; subject is a chair"},
    {"id": "s01", "cls": "style_adaptation",
     "prompt": "a lighthouse, in the house flat-vector style",
     "control": None, "adapter": "lora_flatvector", "license": "CC0",
     "rubric": "subject is a lighthouse; style matches the flat-vector reference set"},
]

# --- Human-labeled calibration split (used by calibrate_judge, AC3) ---
# A small split with per-class human fidelity labels (1..5) against which the
# VLM judge's per-class Cohen's kappa is measured before any score is trusted.
# Labels here are the reference/demonstration labels that exercise the AC3 gate;
# in a GPU run these are replaced by genuine human annotations. Each class spans
# more than one label value so kappa is well defined (no degenerate pe == 1).
CALIB = [
    {"id": "k_p01", "cls": "prompt_only",
     "prompt": "a red ceramic mug on a wooden table, soft daylight",
     "control": None, "adapter": None, "guidance": 5.0, "human": 5},
    {"id": "k_p02", "cls": "prompt_only",
     "prompt": "a paper airplane mid-flight against a plain sky",
     "control": None, "adapter": None, "guidance": 5.0, "human": 5},
    {"id": "k_p03", "cls": "prompt_only",
     "prompt": "a paper airplane mid-flight against a plain sky",
     "control": None, "adapter": None, "guidance": 20.0, "human": 4},
    {"id": "k_c01", "cls": "controlled_edit",
     "prompt": "replace only the sky with a clear sunset",
     "control": {"type": "inpaint", "mask": "sky", "ref": "ref/street.png"},
     "adapter": None, "guidance": 5.0, "human": 4},
    {"id": "k_c02", "cls": "controlled_edit",
     "prompt": "a chair in the pose of the reference edge map",
     "control": {"type": "structure", "ref": "ref/chair_edges.png"},
     "adapter": None, "guidance": 5.0, "human": 4},
    {"id": "k_c03", "cls": "controlled_edit",
     "prompt": "replace only the sky with a clear sunset",
     "control": {"type": "inpaint", "mask": "sky", "ref": "ref/street.png"},
     "adapter": None, "guidance": 7.5, "human": 5},
    {"id": "k_s01", "cls": "style_adaptation",
     "prompt": "a lighthouse, in the house flat-vector style",
     "control": None, "adapter": None, "guidance": 5.0, "human": 3},
    {"id": "k_s02", "cls": "style_adaptation",
     "prompt": "a lighthouse, in the house flat-vector style",
     "control": None, "adapter": "lora_flatvector", "guidance": 5.0, "human": 4},
    {"id": "k_s03", "cls": "style_adaptation",
     "prompt": "a beacon tower, in the house flat-vector style",
     "control": None, "adapter": "lora_flatvector", "guidance": 5.0, "human": 4},
]


def write_jsonl(rows, path):
    path = pathlib.Path(path)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return path


def build(outdir):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    p1 = write_jsonl(SUITE, outdir / "genvision_probes_v1.jsonl")
    p2 = write_jsonl(CALIB, outdir / "genvision_calib_v1.jsonl")
    print(f"wrote {len(SUITE)} tasks  -> {p1}")
    print(f"wrote {len(CALIB)} calib rows -> {p2}")
    return p1, p2


def verify(outdir):
    outdir = pathlib.Path(outdir)
    got = [json.loads(l) for l in (outdir / "genvision_probes_v1.jsonl").read_text().splitlines() if l.strip()]
    assert got == SUITE, "genvision_probes_v1.jsonl differs from the canonical inline SUITE"
    gotk = [json.loads(l) for l in (outdir / "genvision_calib_v1.jsonl").read_text().splitlines() if l.strip()]
    assert gotk == CALIB, "genvision_calib_v1.jsonl differs from the canonical CALIB"
    print("verify: JSONL is item-for-item identical to the canonical literals.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    build(a.outdir)
    if a.verify:
        verify(a.outdir)
