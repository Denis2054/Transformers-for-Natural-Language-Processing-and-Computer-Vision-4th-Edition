BLUEPRINT: modality-router-harness v1.1

ROLE AND GOAL
Generate vision_router.py plus a notebook wrapper. Route a mixed image stream
to OCR, a specialist detector, or a vision-language model (VLM). The router
must estimate suitability without executing all readers and without reading
evaluation labels. It must meter the estimator plus the one selected reader,
calibrate its confidence, evaluate grounding evidence, and emit a per-class
scorecard.

EVIDENCE MODES
1. simulator: deterministic metadata fixtures. It may validate routing,
   metering, calibration, and acceptance logic, but it must state that it did
   not execute images, models, or a pixel-masking experiment.
2. real: requires image-bearing items, working OCR/detector/VLM adapters,
   immutable model revisions, measured call cost/latency, and a real masking
   probe. Refuse this mode if any requirement is missing.

INTERFACES
1. read(path, item) -> Reading(answer, region, raw_confidence, cost, latency,
   grounding_probe_changed)
2. estimate_route(item) -> RouteEstimate(raw_scores_by_path, cost, latency)
3. calibrate(scores, labels) -> Calibrator
4. route(item, calibrators) -> selected_path | escalate
5. verify(item, reading) -> label_correct
6. report(trials) -> Scorecard

CONTRACTS
- item.class is evaluation-only. route() and estimate_route() must not read it.
- Routing estimates come from observable input features and task metadata. In
  simulator mode, authored feature fixtures stand in for pixel measurements.
- A production routing decision executes the estimator once and no more than
  one reader. Baseline evaluation may execute each reader separately.
- Router cost = estimator cost + selected-reader cost. Router latency is
  metered the same way. Calibration cost is reported outside online inference.
- Confidence is calibrated on a held-out calibration split before any
  evaluation item is routed.
- Grounding is an operational probe, not proof of causality. Mark an answer
  correct only when the task verifier passes and the recorded grounding probe
  passes. Simulator outcomes must be labelled synthetic.
- Use exact match for closed text/choice tasks, IoU >= 0.5 for a box task, and
  a separately calibrated judge only when a real open-ended task requires it.
- Report quality, latency, and cost per correct by class, plus overall quality
  and cost per correct for baseline-frontier comparison.

DECISION BINDINGS
- The registry contains economic bindings and path-level quality bars.
- Mutable revisions such as main are forbidden in real mode. Simulator model
  identifiers are illustrative only and must say PIN_REQUIRED_FOR_REAL_RUN.
- The escalation floor, estimator overhead, split, seed, and output directory
  come from config.json.

ACCEPTANCE CRITERIA
- AC1 completeness: every evaluation item has one router outcome, every
  baseline has one outcome, and zero recorded errors occur.
- AC2 metering: each router trial records selected path, calibrated
  confidence, estimator cost/latency, selected-reader cost/latency, total
  cost/latency, label correctness, grounding, and final correctness. Each
  baseline records the corresponding reader evidence.
- AC3 calibration: the held-out calibration split is non-empty and calibration
  completes before routing. Refuse uncalibrated routing.
- AC4 grounding: no answer is finally correct if its grounding probe fails.
  The criterion must inspect both label_correct and grounded, not reuse a
  pre-gated correct field as its own evidence.
- AC5 quality-cost frontier: router quality is at least the best single-path
  baseline quality, and router cost per correct is no greater than the
  cheapest baseline that attains that best quality. Report per-class metrics
  diagnostically; do not demand that a nonzero-overhead router beat an oracle
  per-class path on every class.

PROHIBITIONS
- Do not execute all three readers in route() and charge only the selected one.
- Do not read item.class or golden truth to route an evaluation item.
- Do not describe simulator outcomes as real-model, image, or masking results.
- Do not treat fluent output or masking alone as proof that an answer came
  from pixels.
- Do not convert caught exceptions into a passing completeness row.
