"""
build_quality_probe.py  --  one-time authoring script for quality_probe_v1.jsonl

WHY THIS LIVES OUTSIDE THE HARNESS
----------------------------------
AC4 (quant_retention) is a *contract*, not a knob the harness may tune. The set
of task classes that gate a quantization, and the per-class retention the
reference run recorded against a full-precision baseline, are authored once and
committed. The harness loads this file, checksum-pins it, and applies the floor
from the registry; it never regenerates the numbers. That is what makes AC4
auditable: if a future run rejects a quant, you can prove which classes and which
floor did the rejecting.

DATA MODEL (one row per task class):
    {"id","class","checker","full_precision_reference","retention","note"}
  - retention: reference-run per-class quality retained vs the fp16 baseline.
  - The harness verdict is purely  retention >= registry["quant_floor"].

PROVENANCE (illustrative fixture, not measured evidence):
These four retention values are an illustrative fixture for the deterministic
educational simulation. The notebook does NOT invoke a full-precision model or a
quantized model and does not compute retention; it reads these committed numbers
and compares them to the floor for exposition only. They are therefore not a
measured verdict: AC4 is reported as SIMULATED, not as a passing measurement, and
the numbers are not tuned to produce any particular acceptance outcome. The
numeric_extraction value sits at the fragile end on purpose -- it is the class the
Section 5 incident returns to -- and is left as authored rather than adjusted to
clear the floor.
"""
import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "quality_probe_v1.jsonl"

# Per-class reference retention (quantized vs full precision). Authored data.
ROWS = [
    {"id": "qp-general_fluency",   "class": "general_fluency",
     "checker": "retention_floor", "full_precision_reference": 1.000,
     "retention": 0.985,
     "note": "open-ended generation; least sensitive to weight precision"},
    {"id": "qp-summarization",     "class": "summarization",
     "checker": "retention_floor", "full_precision_reference": 1.000,
     "retention": 0.962,
     "note": "abstractive summaries; mild degradation under q4"},
    {"id": "qp-numeric_extraction","class": "numeric_extraction",
     "checker": "retention_floor", "full_precision_reference": 1.000,
     "retention": 0.874,
     "note": "exact numeric fields; the fragile class under quantization, shown "
             "here at the floor's edge -- illustrative fixture, not a measured "
             "verdict (AC4 is SIMULATED; the model is not invoked)"},
    {"id": "qp-structured_json",   "class": "structured_json",
     "checker": "retention_floor", "full_precision_reference": 1.000,
     "retention": 0.938,
     "note": "schema-valid JSON; structural checks survive quantization well"},
]


def build():
    with OUT.open("w") as f:
        for r in ROWS:
            f.write(json.dumps(r) + "\n")
    return ROWS


if __name__ == "__main__":
    rows = build()
    print(f"wrote {len(rows)} quality-probe rows to {OUT}")
