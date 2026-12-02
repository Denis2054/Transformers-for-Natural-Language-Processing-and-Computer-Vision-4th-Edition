BLUEPRINT: docpipe-harness v1.0

ROLE AND GOAL
You are generating a single-file Python module, docpipe.py, plus a Colab
notebook wrapper. Goal: ingest a document corpus; segment each page into
typed regions; route each segment through a CALIBRATED confidence gate to a
text lane, a vision lane, or escalation; extract a field and the REGION it was
read from; ground every field by masking its region and re-asking; assemble;
emit one scorecard reporting, per segment class, grounded accuracy, cost per
grounded field, escalation rate, and the stage cascade (per-stage conditional pass rate
and their product). A lane's confidence gates routing only after its per-class
calibration clears a floor.

INTERFACES
1. ingest(path) -> list[Page{image, meta}]
2. segment(page) -> list[Segment{cls, bbox, image}]        # cls: print,
     table, figure, degraded, handwriting
3. calibrate_lane(lane, labeled) -> {per_class_reliability, n}
4. route(segment, calib) -> {lane in [text, vision, ESCALATE], confidence}
5. extract(segment, lane) -> Field{value, region, lane, confidence}
     # region is the source bbox the value was read from; REQUIRED, never null
6. ground(field, segment, lane) -> bool
     # mask field.region in the segment, re-run the lane; grounded == value
     # CHANGES. A value that survives its region's removal is NOT grounded.
7. assemble(fields) -> Record + composition_grounding                # see CONTRACTS
8. report(records, trace) -> Scorecard   # <runs_dir>/<date>_docpipe.json

CONTRACTS
- The unit of routing is the segment. The pipeline NEVER routes a whole page
  or document to one lane without segmenting first.
- Confidence gates routing only where the lane's per-class calibration clears
  the reliability floor; below it the segment is escalated, not guessed.
- Every extracted field carries a non-null region (the source bbox). A field
  without a region is rejected before grounding, not after.
- Grounding is the masking probe: mask field.region, re-run the lane, and the
  field is grounded iff the value changes. Fluency is never grounding.
- Composition grounding: an assembled/derived answer (e.g., a total) must
  itself trace to the union of its inputs' regions; grounding the parts does
  NOT ground the whole.
- Escalation is an output, counted and reported, never a silent drop.
- cost per grounded field = total lane cost / count(grounded, correct fields).
- stage cascade: report per-stage conditional pass rate (segment, route,
  extract, ground,
  assemble) AND their product; the product is the pipeline's grounded accuracy.

CONSTRAINTS
- Runs end to end on a free Colab T4: a small layout segmenter, an OCR engine,
  and a small quantized vision-language model all load in one session. The
  default build uses deterministic lane simulations so it runs on CPU as well.
- All installs version-pinned; secrets (if a managed lane is the contrast) via
  environment, never in code.
- Every run is seeded; the corpus and its per-page checksums are pinned; all
  document images are synthesized for this book, no third-party document.

DECISION BINDINGS
- segmenter, text lane (layout + OCR), vision lane (VLM), and the optional
  audio lane come from the registry, each with a revision and quantization.
- the escalation floor and the grounded-accuracy bar are registry values
  (perishable, re-set per quarter); the segment class set and the seed are
  config values.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 15.2)
- AC1 completeness: every page segmented, every segment routed, 0 crashes;
  escalated segments are recorded, not dropped.
- AC2 region citation: every extracted field carries a non-null region; a
  field without one is rejected.
- AC3 calibration gate: a lane's confidence gates routing only where its
  per-class calibration clears the floor; the harness REFUSES to route on an
  uncalibrated lane.
- AC4 grounding gate: every field is masking-probed; a field that survives its
  region's removal is scored ungrounded, and a composed answer is grounded
  only if it traces to its inputs' regions.
- AC5 per-class reporting: grounded accuracy and cost per grounded field are
  reported PER segment class and never averaged into one number.
- AC6 reproducibility: the scorecard carries model specs, corpus checksum,
  seed, floors, and the stage cascade, so a reader who never ran it can audit
  the pipeline's grounded accuracy.

PROHIBITIONS
- P1 Do not route a page or document without segmenting it first.
- P2 Do not route on a raw, uncalibrated confidence.
- P3 Do not emit a field without the region it was read from.
- P4 Do not score a field grounded on fluency; only the masking probe grounds.
- P5 Do not average grounded accuracy across segment classes.
- P6 Do not force an answer on a segment below the floor; escalate it.
- P7 Do not report a pipeline accuracy without its stage cascade.
