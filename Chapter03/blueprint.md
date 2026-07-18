BLUEPRINT: reasoning-roi-harness v1.0

ROLE AND GOAL
You are generating a single-file Python module, reasoning_roi.py, plus an
optional Colab notebook wrapper. Goal: run a reasoning model and a matched
standard model against the same task suite at a matched token budget, meter
accuracy against tokens spent, sweep the reasoning budget to find where the
return saturates and reverses, and emit one ROI scorecard with a pay /
no-pay verdict per task class. The instrument answers one question: for
which of your task classes is inference-time reasoning worth its token bill.

INTERFACES
1. answer(task: dict, effort: int) -> {answer: str,
                                       reasoning_tokens: int,
                                       answer_tokens: int}
   Both models sit behind this one adapter; a deterministic reference
   backend and a real (transformers) backend implement it interchangeably.
   effort is the matched token ceiling (AC3), threaded unchanged into
   max_new_tokens. An optional frontier backend implements the same
   signature for a one-call billing audit only; it never runs the sweep.
2. score(answer: str, task: dict) -> bool          # deterministic verifier
3. run_matched(models, suite, budget) -> list[Trial]
4. sweep_budget(models, suite, budget_list) -> list[SweepRow]
5. roi(trials, cost_bar) -> Scorecard              # per class, never averaged
6. acceptance(trials, scorecard) -> Verdicts
7. The scorecard is written as JSON to the directory configured in
   config.json (as runs_dir) using the format <date>_<timestamp>_<SCENARIO>_reasoning_roi.json and
   rendered to stdout.

CONTRACTS
- The task suite is JSONL; each line has: id, cls, prompt, gold, checker.
  cls is one of: decomposable, flat. checker is declarative
  (trailing_exact: normalized equality, or the final whitespace token equals
  the gold); the file carries data, never code.
- Scoring is deterministic. No model grades another model in this chapter;
  LLM-as-judge is deferred to Chapter 12.
- Both real models receive one identical final-line instruction (work if
  needed; the last line is the bare answer). It is shared, not per-model:
  instructing them differently would measure the prompt, not the reasoning.
  It constrains only the last line, so the standard model reaches its answer
  the way a standard model does, while the trailing-token checker can still
  see it.
- Every trial records whether the model's ceiling ran out before a visible
  answer appeared (truncation). A truncated trial is scored wrong -- it
  produced no answer -- but the flag preserves why, so a low-budget
  accuracy drop is never mistaken for a reasoning failure.
- Both models are called through the single answer() adapter. No
  model-specific logic outside its backend class (ReferenceBackend,
  HFBackend, FrontierCanaryBackend).
- Every trial records, per model: correct, reasoning_tokens, answer_tokens,
  total_tokens, the ceiling it was offered, and whether it was truncated.
  Token counts come from the model's or tokenizer's own accounting, never a
  heuristic.
- ROI is reported per class with a pay / no-pay verdict; a class whose gain
  over the standard model is not positive is no-pay regardless of absolute
  accuracy.

CONSTRAINTS
- Runs end to end on a free Colab session: the reference backend needs no
  GPU and no secret; the real backend loads both models 4-bit on a T4.
- All package installs are version-pinned. Any frontier key used on rung 3
  arrives via an environment variable whose NAME is read from registry.json;
  no secret literals anywhere.
- Model identifiers, revision, and quantization are read from
  registry.json, never hardcoded; global knobs live in config.json.
- Failures are recorded as failed trials, never as crashes: one exception
  must not abort the run.

DECISION BINDINGS
- reasoning = the registry's distilled local reasoner, 4-bit. Its
  reasoning/answer split is measured by locating the closing think tag in
  the generated token ids, never by re-encoding decoded text.
- standard = the registry's size-matched instruct model, 4-bit, no
  reasoning stage.
- The matched ceiling (AC3) is threaded identically into both calls.
- A frontier reasoner is bound only as the rung-3 billing canary: one
  call, audit only. It is excluded from the sweep by design, because a
  frontier reasoner answers this suite without binding the ceiling, so it
  measures billing, not budget.
- The suite is roi_probes_v1.jsonl (66 tasks, 2 classes, 33 each), authored
  once and checksum-pinned; it is loaded, never regenerated in the harness.
- The deployed budget is the measured plateau from the sweep, recorded in
  config.json as plateau_budget, never the widest ceiling. Where several
  budgets tie at peak accuracy, the plateau is the smallest of them.

- The scorecard filename carries the backend, and drift is only ever
  computed between cards from the same backend: two backends are two
  instruments, and their disagreement is not drift.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 3.2)
- AC1 completeness: every task attempted on both models; no missing cells;
  0 crashes.
- AC2 metering: every trial carries the reasoning/answer token split and a
  correctness verdict for both models, non-null.
- AC3 matched budget: both models were offered the identical per-task
  ceiling; a run with unequal ceilings is refused, not scored.
- AC4 reproducibility: the scorecard JSON contains both model ids, the
  backend flag, the suite checksum, the seed, and the run date, sufficient
  to explain any future drift.
- AC5 ROI consistency: a class with no accuracy gain over the standard
  model is reported no-pay; the verdict can never contradict the gain.

PROHIBITIONS
- P1 Do not compare models at unequal token ceilings; an unequal run
  measures budget, not reasoning (see the unmatched-budget failure mode).
- P2 Do not estimate the reasoning/answer token split when the model or
  tokenizer reports it (see the metering mismatch failure mode).
- P3 Do not read the reasoning trace as the explanation of the answer; the
  trace is a lead to test, and only an intervention on it is evidence (see
  the trace-as-explanation failure mode).
- P4 Do not average ROI across classes; the average hides the class the
  reasoner loses (see the blended-metric failure mode).
- P5 Do not deploy the widest budget; deploy the measured plateau, because
  past it accuracy reverses while cost keeps rising (see the overthinking
  failure mode).
