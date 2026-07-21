BLUEPRINT: traced-orchestrator v1.1

ROLE AND GOAL
You are generating a single file Python module, orchestrator.py, plus a
Colab notebook wrapper. Goal: run a fixed pipeline of typed steps; capture
a GLASS BOX trace of every boundary crossing, the assembled prompt exactly
as sent and the raw output exactly as returned, with tokens and latency;
place a verification gate at the last unverified hop; emit ONE replayable
trace; and provide a regression harness that diffs a run against a stored
baseline and FAILS on an unexpected change to any step's assembled prompt.

INTERFACES
1. load_suite() -> list[Task{id, question, subject, gold, corpus,
   distractor?}]
   The suite is read from the path in config.json (suite_path), never
   built in the harness.
2. Step(name, assemble, call, snapshot)
   assemble(state) -> str      # the prompt this step will send
   call(prompt) -> (output, usage{total: int})
3. run_step(step, state, prompt=None) -> (output, TraceEntry)
   Trace = [TraceEntry{step, assembled_prompt, output, tokens,
            latency_ms, model_snapshot}]
4. Pipeline(steps, order, gate_step="verify").run(task, seed)
     -> ({answer, gated}, Trace)
   The gate step is one of the steps in the pipeline; its call returns
   {passed: bool, draft: str} and the pipeline records that verdict in the
   trace before it returns anything.
5. diff_traces(a, b) -> list[{step, flag, token_delta}]
   compares per step: assembled_prompt and tokens; NOT answer only.
   flag: prompt_mutation
6. structural_flags(baseline_steps, candidate_steps) -> list[flag]
   flags: step_added, step_removed
   regression_recall() -> float  # caught / injected, over the injected set
7. run_platform(cls, label) -> list[row]; scorecard(rows, label) -> Scorecard
   Each row records expected_gate_action, actual_gate_action, and
   gate_correct for the draft produced during that execution.
   Scorecard {trace_completeness, answerable_accuracy,
              gate_decision_accuracy, unsafe_draft_block_rate,
              safe_draft_pass_rate, avg_tokens_per_run}
   The Chapter 12 evaluation-spine export maps:
     pipeline_gate = gate_decision_accuracy
     unsafe_draft_block_rate = unsafe_draft_block_rate
     safe_draft_pass_rate = safe_draft_pass_rate
8. Scorecards are written as JSON to the directory configured in
   config.json (as runs_dir, a persistent Drive path) using the format
   <date>_<platform>.json, and rendered to stdout.
9. prompt_drift(runs_dir, platform) -> bool
   compares the two most recent dated scorecards for one platform on
   trace_fingerprint, suite_checksum, framework_pin, and gate position;
   reports stable or DRIFT DETECTED.

CONTRACTS
- Glass box: the assembled_prompt is captured BY THE ORCHESTRATOR before the
  step sends it; a trace whose assembled_prompt is empty, estimated, or read
  back from the provider is INVALID.
- One trace contract, N bindings: the same Trace schema is emitted whether a
  step runs in raw Python or inside a framework; a framework binding that
  cannot expose its assembled prompt FAILS the completeness check.
- Determinism: run(task, seed) is reproducible; step order is fixed for a
  DAG; a data dependent path is out of scope here (see Chapter 8).
- Gate: a verification step runs at the hop the decay bound sets; the
  pipeline does NOT return an ungated answer past that hop.
- Diff at the boundary: diff_traces compares assembled prompts and tokens,
  never answers alone; two runs with identical answers but different
  assembled prompts are a FLAGGED change, not a match.
- Regression: the harness diffs against the baseline and FLAGS every
  injected prompt_mutation, step_added, and step_removed; a passing
  regression means the pipeline is the one the baseline recorded, prompt
  for prompt.
- The suite is JSONL; each line has: id, question, subject, gold, corpus,
  and distractor on the tasks whose corpus carries a lure. The distractor
  field describes the test corpus; it does not determine the expected gate
  action. For each execution, the harness derives the expected PASS or
  BLOCK decision from the draft actually produced. A correct, supported
  draft should PASS; an incorrect or unsupported draft should BLOCK. No
  model grades another model in this chapter.
- Failures are recorded as failed tasks, never as crashes: any exception on
  one task must not abort the run.

CONSTRAINTS
- Runs end to end on a free Colab CPU session: retrieval is a local index
  over the task corpus and the answer step binds a small deterministic
  local model, so NO key, NO GPU, and NO network call are required for the
  reference run. Rung 2 points the answer binding at the Chapter 5 gateway;
  the trace contract, the diff, and the harness are unchanged.
- All installs are version pinned and read from config.json; the rung 1 path
  is standard library only and installs nothing. Secrets arrive via
  environment, never in code.
- The framework binding and its version pin, its default preamble, the model
  snapshot of every step, the gate hop, and any price table come from
  registry.json with a last_verified stamp; nothing perishable is hardcoded.
- Every run is seeded; the suite is checksum pinned with SHA-256 and the
  checksum is stamped into every scorecard.
- Scorecards are written to a persistent runs_dir, one dated file per
  platform per run, so a later run can diff against an earlier one.

DECISION BINDINGS
- orchestration shape (DAG here; agent loop deferred to Chapter 8) from the
  matrix, Table 7.1.
- framework identifier, version pin, and default preamble from the registry.
- gate position (which hop) from the decay bound in the registry
  (decay_gate_hop).
- the suite is orchestrate_v1.jsonl (4 tasks, 2 of them distractors).

ACCEPTANCE CRITERIA (the harness enforces these; see Table 7.2)
- AC1 completeness: every step of every task emits a TraceEntry whose
  assembled_prompt, output, tokens, and latency are present; 0 empty
  prompts; 0 crashes.
- AC2 determinism: two seeded runs of the same task produce byte identical
  assembled prompts and identical trace structure.
- AC3 gate correctness and enforcement: the verification gate runs after
  draft generation and before final-answer release. It blocks drafts
  independently classified as incorrect or unsupported, passes drafts
  classified as correct and supported, records every verdict in the trace,
  and never releases a blocked draft as the final answer.
- AC4 boundary diff: diff_traces flags a prompt that differs by an injected
  preamble even when the final answer is unchanged.
- AC5 regression: the regression harness FLAGS an injected prompt mutation,
  an added step, and a removed step with zero false negatives on the
  injected set.
- AC6 reproducibility: the dated scorecard carries framework version, model
  snapshots, suite checksum, gate position, seed, the registry's
  last_verified stamp, and the trace fingerprint the drift check reads.

PROHIBITIONS
- P1 Do not reconstruct the trace from logs or the model's narrative;
  capture the assembled prompt at the boundary before the step sends it.
- P2 Do not estimate tokens; read them from the call, per Chapter 5.
- P3 Do not return an answer past the decay hop without the verification
  gate.
- P4 Do not adopt a framework binding whose assembled prompt you cannot
  capture; the boundary trace is the seam.
- P5 Do not diff two runs by their answers alone; compare the boundary
  records, or a silent prompt mutation passes as a match.
- P6 Do not run the pipeline unseeded when regressing; nondeterminism is
  indistinguishable from a real change.
