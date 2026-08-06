BLUEPRINT: dual-track-probe-harness v1.0

ROLE AND GOAL
You are generating a single-file Python module, probe_runner.py, plus an
optional Colab notebook wrapper. Goal: run one probe set against two model
tracks (a frontier API and a local quantized open-weight model) and emit
one scorecard comparing quality, latency, and cost per task.

INTERFACES
1. complete(messages: list[dict], track: str) -> Completion
   Completion = {text: str, tokens_in: int, tokens_out: int,
                 latency_s: float, model_id: str, fingerprint: str}
2. run_probes(path: str, track: str) -> list[ProbeResult]
3. score(results: list[ProbeResult]) -> Scorecard
4. Scorecard is written as JSON to the directory configured in config.json (as runs_dir) using the format <date>_<track>.json and rendered as a table to stdout.

CONTRACTS
- The probe set is JSONL; each line has: id, class, messages, checker,
  expected. checker is one of: exact, contains_all, json_schema, numeric.
- Scoring is deterministic. No model grades another model in this chapter.
- Both tracks are called through the single complete() interface. No
  track-specific logic outside the two binding functions.
- Every call records tokens_in, tokens_out, latency_s, and cost_usd.
  Frontier cost uses per-token prices read from registry.json. Local cost
  uses gpu_hourly_usd from registry.json divided by measured throughput.

CONSTRAINTS
- Runs end to end on a free Colab T4 GPU: the open-weight model must fit
  in 16 GB VRAM quantized; total run under 20 minutes for 30 probes.
- All package installs are version-pinned. All secrets arrive via
  environment variables. No secret literals in code or notebook output.
- Model identifiers are read from registry.json, never hardcoded.
- Failures are recorded as failed probes, never as crashes: any exception
  in one probe must not abort the run.

DECISION BINDINGS
- track A = frontier: the registry's default frontier model id.
- track B = open-weight: the registry's default small instruct model,
  4-bit quantized, loaded via the registry's named runtime.
- The probe set is probes_v1.jsonl (30 probes, 6 classes, 5 each).

ACCEPTANCE CRITERIA (the harness enforces these; see Table 1.2)
- AC1 completeness: 30/30 probes attempted on both tracks; 0 crashes.
- AC2 metering: 100% of calls carry all four meters, non-null.
- AC3 determinism: two consecutive scoring passes over the same saved
  responses produce byte-identical verdict records.
- AC4 reproducibility: the scorecard JSON contains model_id, fingerprint,
  probe set checksum, and run date, sufficient to explain any future drift.
- AC5 budget: total frontier spend for one full run <= 0.10 USD.

PROHIBITIONS
- P1 Do not use a model alias where a dated model id exists (see the
  silent snapshot failure mode).
- P2 Do not estimate token counts with heuristics when the API or
  tokenizer reports them (see the metering mismatch failure mode).
- P3 Do not apply a manual prompt template to a chat model; use the
  runtime's chat template mechanism (see the template mismatch failure
  mode).
- P4 Do not tune prompts against the probe set itself (see the probe
  leakage failure mode).
- P5 Do not print or log secrets, and do not write them into the
  scorecard JSON.
