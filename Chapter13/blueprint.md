BLUEPRINT: modality-router-harness v1.0

ROLE AND GOAL
You are generating a single-file Python module, vision_router.py, plus a
Colab notebook wrapper. Goal: route each input in a mixed image corpus to
one of three paths (OCR, specialist detector, vision-language model),
calibrate the routing confidence before trusting it, verify every answer
against the image region that should support it, and emit one scorecard
reporting, per input class, quality, cost per correct answer, latency, and
whether the router beat every single-path baseline.

INTERFACES
1. load_path(spec) -> Path
   Path.read(image, task) -> {answer, region, raw_confidence, cost, latency}
2. load_corpus(path) -> list[Item{class, image, task, gold, verifier}]
   classes: printed_text, bounded_object, open_visual, degraded
3. calibrate(scores, labels) -> Calibrator   # temperature scaling on a held-out split
4. route(item, calibrator) -> path_name       # cheapest path above its calibrated bar
5. grounded(answer, region, image) -> bool     # masking probe, see CONTRACTS
6. report(trials) -> Scorecard                 # written to config["runs_dir"] as <date>_modality_router.json

CONTRACTS
- Confidence is calibrated on a held-out split BEFORE it routes anything;
  a run that routes on raw, uncalibrated scores is refused (AC3).
- Cost and latency are read per call from each path's own accounting and
  reported per input; total cost is their sum, never an estimate.
- Grounding: an answer is grounded only if masking its cited image region
  changes the answer. An answer that survives the mask is ungrounded and
  scored wrong regardless of correctness against the gold label.
- The checker is declarative and deterministic per class; this reference
  corpus uses exact match for every class (the JSONL `checker` field), with
  box IoU and a calibrated open_visual judge as the extensions for real
  image data (that judge is the Chapter 12 spine's judge, calibrated first).
- cost_per_correct = total_cost / correct_answers, reported per class.

CONSTRAINTS
- Runs end to end on a free Colab T4: a 4-bit small VLM, a lightweight OCR
  engine, and a small detector all load in one session.
- All installs version-pinned; any API keys via environment, never in code.
- Every routing decision is logged with its calibrated confidence and the
  path taken; the corpus is checksum-pinned.

DECISION BINDINGS
- vlm = the registry's default small open vision-language model (local),
  or, if a key is present, the registry's frontier VLM.
- ocr = the registry's default OCR engine.
- detector = the registry's default open-set detector.
- class bars come from the registry; the escalation confidence floor and
  the calibration split come from config.json.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 13.2)
- AC1 completeness: every item routed and answered; every single-path
  baseline also run on every item; 0 crashes.
- AC2 metering: every trial carries path, calibrated confidence, cost,
  latency, correctness, and grounded flag.
- AC3 calibration: routing confidence was calibrated on a held-out split;
  the harness REFUSES to score a run routed on raw scores.
- AC4 grounding: no answer marked correct that fails the masking probe;
  ungrounded answers are scored wrong.
- AC5 baseline-beating: the router's quality is >= the best single-path
  baseline, and on the mixed stream its overall cost per correct answer is
  <= that of every single-path baseline that reaches the router's quality;
  a router that only looks cheap by ignoring most of the stream is FAIL.

PROHIBITIONS
- P1 Do not route on uncalibrated confidence.
- P2 Do not mark an answer correct that fails the grounding probe.
- P3 Do not read a fluent VLM answer as proof it read the image.
- P4 Do not average cost per correct across classes; report per class,
  because averaging hides the class where the cheap path wins.
- P5 Do not force a low-confidence input down a path; escalate it.
