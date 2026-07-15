BLUEPRINT: reasoning-roi-harness v1.0

ROLE AND GOAL
You are generating a single-file Python module, reasoning_roi.py, plus an
optional Colab notebook wrapper. Goal: run a hosted frontier reasoning model
and a matched local standard model against the same task suite at a matched
token budget, meter accuracy against tokens spent, sweep the reasoning
budget to find where the return saturates and reverses, and emit one ROI
scorecard with a pay / no-pay verdict per task class. The instrument
answers one question: for which of your task classes is inference-time
reasoning worth its token bill.

INTERFACES
1. answer(task: dict, effort: int) -> {answer: str,
                                       reasoning_tokens: int,
                                       answer_tokens: int}
   Both models sit behind this one adapter; a deterministic reference
   backend, a local (transformers) backend, and a hosted (OpenAI Responses
   API) backend implement it interchangeably. effort is the matched token
   ceiling (AC3), threaded unchanged into max_new_tokens for the local
   backend and max_output_tokens for the hosted backend.
2. score(answer: str, task: dict) -> bool          # deterministic verifier
3. run_matched(models, suite, budget) -> list[Trial]
4. sweep_budget(models, suite, budget_list) -> list[SweepRow]
5. roi(trials, cost_bar) -> Scorecard              # per class, never averaged
6. acceptance(trials, scorecard) -> Verdicts
7. The scorecard is written as JSON to the directory configured in
   config.json (as runs_dir) using the format <date>_reasoning_roi.json and
   rendered to stdout.

CONTRACTS
- The task suite is JSONL; each line has: id, cls, prompt, gold, checker.
  cls is one of: decomposable, flat. checker is declarative
  (trailing_exact: normalized equality, or the final whitespace token equals
  the gold); the file carries data, never code.
- Scoring is deterministic. No model grades another model in this chapter;
  LLM-as-judge is deferred to Chapter 12.
- Both real models receive one identical answer-only instruction (reply
  with the final answer alone, no working, no markdown). It is shared, not
  per-model: instructing them differently would measure the prompt, not the
  reasoning. It does not change the task suite or score(); it exists because
  an unconstrained chat model explains itself in Markdown, which the
  trailing-token checker cannot see past, and because that explanation
  spends the very ceiling AC3 is matching.
- Every trial records whether the model's ceiling ran out before a visible
  answer appeared (truncation). A truncated trial is scored wrong -- it
  produced no answer -- but the flag preserves why, so a low-budget
  accuracy drop is never mistaken for a reasoning failure.
- Both models are called through the single answer() adapter. No
  model-specific logic outside its backend class (ReferenceBackend,
  HFBackend, OpenAIBackend).
- Every trial records, per model: correct, reasoning_tokens, answer_tokens,
  total_tokens, the ceiling it was offered, and whether it was truncated.
  Token counts come from the model's or tokenizer's own accounting, never a
  heuristic.
- ROI is reported per class with a pay / no-pay verdict; a class whose gain
  over the standard model is not positive is no-pay regardless of absolute
  accuracy.

CONSTRAINTS
- Runs end to end on a free Colab session: the reference backend needs no
  GPU and no secret; the real backend loads the standard model 4-bit on a
  T4 and calls the hosted reasoning model over the network.
- All package installs are version-pinned. The frontier key for the hosted
  reasoning model arrives via an environment variable whose NAME is read
  from registry.json's reasoning_api_key_env_var (currently
  FRONTIER_API_KEY); no secret literals anywhere.
- Model identifiers, provider, revision/quantization (standard model), and
  reasoning effort (hosted model) are read from registry.json, never
  hardcoded; global knobs live in config.json.
- Failures are recorded as failed trials, never as crashes: one exception
  must not abort the run.

DECISION BINDINGS
- reasoning = the registry's hosted frontier reasoning model, called via
  the OpenAI Responses API at a fixed reasoning effort ("high").
- standard = the registry's size-matched local instruct model, 4-bit, no
  reasoning stage.
- The matched ceiling (AC3) is threaded identically into both calls as the
  effort argument: max_new_tokens for the local model, max_output_tokens
  for the hosted model.
- The suite is roi_probes_v1.jsonl (66 tasks, 2 classes, 33 each), authored
  once and checksum-pinned; it is loaded, never regenerated in the harness.
- The deployed budget is the measured plateau from the sweep, recorded in
  config.json as plateau_budget, never the widest ceiling.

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
- P3 Do not grade with a model; every verifier in this chapter is
  deterministic (see the judge-drift failure mode).
- P4 Do not average ROI across classes; the average hides the class the
  reasoner loses (see the blended-metric failure mode).
- P5 Do not deploy the widest budget; deploy the measured plateau, because
  past it accuracy reverses while cost keeps rising (see the overthinking
  failure mode).
