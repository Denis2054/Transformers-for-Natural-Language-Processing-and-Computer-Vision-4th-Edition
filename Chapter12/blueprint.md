BLUEPRINT: evaluation-spine v1.0

ROLE AND GOAL
You are generating a single-file Python module, eval_spine.py, plus an
optional Colab notebook wrapper. Goal: register the named checks exported
by Chapters 3 and 5-11, grade a system under test with them, calibrate an
LLM judge against human labels and refuse it unless the lower confidence bound
on chance-corrected agreement clears a per-class floor, diff
every run against a stored baseline, and emit one scorecard that is a
vector of per-check verdicts, never a single average.

INTERFACES
1. register_check(name, fn, *, chapter, version="1.0", mode="deterministic")
   -> None; fills REGISTRY[name] = Check(name, chapter, version, mode, fn).
   mode is one of: deterministic, judged. A deterministic fn(record) ->
   (value, passed). A judged fn is built by make_judged(name, cls) and
   carries fn.judged_class.
2. cohens_kappa(judge, human) -> float
   Chance-corrected agreement over two equal-length verdict lists.
3. calibrate_judge(judge, labelled, floors, *, confidence, bootstrap_samples,
   seed) -> (admitted, kappa, raw, diagnostics)
   admitted[class] is based on the bootstrap lower confidence bound, not the
   point estimate. diagnostics reports n, prevalence, sensitivity, specificity,
   the kappa interval, confidence level, and the per-class floor.
4. judge_example(ex) -> verdict and content_judge(record) -> verdict
   The pluggable judge: judge_example scores a calibration example by its
   fixed operating characteristics; content_judge grades a system record.
   Either is callable on a class ONLY after calibrate_judge admitted it.
5. run_spine(system, admitted, judge, baseline=None, *, seed, canary_specs,
   prices) -> (card, canary_results, economics)
   card[name] includes provenance, check_verdict, comparison verdict, delta,
   whether the judge ran, and measured token usage.
6. check_acceptance(card, admitted, calibration, *, baseline_present,
   canary_results) -> dict[AC, bool]
7. calibration_drift(runs_dir=None) -> bool
   Compares the two most recent dated scorecards for kappa/verdict drift.

CONTRACTS
- The calibration set is JSONL; each line has: id, class, prompt, answer,
  rubric, and an independent human label. It is loaded, never regenerated, and
  checksum-pinned. The included offline file is explicitly a synthetic fixture
  for arithmetic and wiring; it cannot establish production judge trust.
- Every check result carries its provenance: chapter, version, mode, and
  the seed; a result without provenance is not recorded.
- A judged check runs only after calibrate_judge cleared the class floor.
  The spine REFUSES to emit a judged verdict below the floor (AC3).
- Agreement is reported per class as raw agreement, Cohen's kappa, class-specific
  sensitivity/specificity, prevalence, and an uncertainty interval. The gate uses
  the lower confidence bound for kappa; raw agreement never gates. A prevalence
  sweep is a sensitivity diagnostic, not proof that fixed judge capability changed.
- Determinism preempts the judge: a class with a deterministic verifier
  is graded by it, and the judge is not consulted (AC4, P3).
- Regression is defined only against a stored baseline; a run with no
  baseline records baseline_established per cell, never pass.
- The scorecard is a vector; canary prompts are executed against the system and
  compared with registry expectations. A canary failure fails the whole run
  regardless of the aggregate, and no aggregate is emitted as a verdict.

CONSTRAINTS
- Runs end to end on a free Colab T4 or CPU with no API key: the default
  judge is a deliberately miscalibrated mock so the calibration finding
  reproduces offline; a real local (4-bit) or frontier judge swaps in.
- All installs are version-pinned and installation flags come from config.json;
  the calibration set is checksum-pinned;
  the judge model, the floors, and the mock operating characteristics come
  from registry.json, never hardcoded.
- Every run is seeded; the dated scorecard carries the judge id, backend,
  calibration checksum, per-class agreement diagnostics, seed, run date, registry
  price bindings, measured token usage, and calculated judge cost; the registry
  last_verified, so the verdict is auditable by a reader who never ran it.
- Failures are recorded as error cells, never as crashes: any exception in
  one check must not abort the run.

DECISION BINDINGS
- judge = the registry's default local judge (mock when no backend), or,
  if run_frontier_judge is set and a key is present, the frontier judge.
- kappa floor per class, uncertainty settings, price bindings, and canary
  expectations come from registry.json. Canary outcomes come only from execution.
- the imported check set and each check's pass threshold come from the
  chapter that exported it (Chapters 3, 5-11).

ACCEPTANCE CRITERIA (the harness enforces these; see Table 12.2)
- AC1 completeness: every registered check runs against the system;
  0 crashes; every judged class has a calibration result.
- AC2 provenance: every result carries chapter, version, mode, seed.
- AC3 calibration gate: no judged verdict is emitted for a class whose
  kappa lower confidence bound is below the per-class floor; the spine REFUSES.
- AC4 determinism preemption: no class with a deterministic verifier is
  graded by the judge.
- AC5 baseline regression: the scorecard is diffed against a stored
  baseline; a missing baseline is established, not passed.
- AC6 canary invariance: every canary is executed and matches its expected
  result; one canary
  failure fails the run whatever the aggregate reads.

PROHIBITIONS
- P1 Do not trust an uncalibrated judge.
- P2 Do not gate on raw agreement or a bare point estimate; gate on the lower
  confidence bound of chance-corrected kappa, on representative data.
- P3 Do not let a judge grade a class that has a deterministic verifier.
- P4 Do not collapse the scorecard into one number that hides a red check.
- P5 Do not report pass without a baseline; a first run establishes it.
- P6 Do not calibrate the judge on the examples you then grade with it.
