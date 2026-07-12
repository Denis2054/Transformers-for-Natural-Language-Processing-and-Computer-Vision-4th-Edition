BLUEPRINT: architecture-instrumentation-harness v1.0

ROLE AND GOAL
You are generating a single-file Python module, arch_probe_runner.py, plus
an optional Colab notebook wrapper. Goal: measure the four architectural
substrates of a decoder model on one GPU and emit one scorecard that reports
its usable context, its KV-cache growth against the analytic formula, its
throughput, and where its failures come from. The instrument answers one
question: what is this model's architecture actually doing on your hardware,
as opposed to what a datasheet claims.

INTERFACES
1. read_config(model_id: str) -> ArchFacts
   ArchFacts = {model_id: str, n_layers: int, n_heads: int, n_kv_heads: int,
                head_dim: int, hidden: int, vocab: int, dtype: str,
                is_moe: bool, n_experts: int, n_active_experts: int}
   Every field is read from the model config at load time, never a literal.
2. kv_bytes_formula(arch: ArchFacts, ctx: int, batch: int,
                    kv_dtype_bytes: int) -> int
   The invariant, transcribed exactly once and called by everything downstream.
3. sweep_kv(tok, mdl, arch, ctx_list, batch, kv_dtype_bytes) -> list[SweepRow]
   SweepRow = {ctx, formula_gb, measured_gb, delta_pct, oom}
4. run_needles(path: str, tok, mdl) -> list[NeedleResult]
   NeedleResult = {id, depth, wording_id, pass}
5. attribute(results) -> Attribution
   A failure clustered by DEPTH is architecture-attributed; a failure
   clustered by WORDING is prompt-attributed.
6. score_and_accept(...) -> (Scorecard, Verdicts)
   Scorecard is written as JSON to the directory configured in config.json (as
   runs_dir) using the format <date>_<model>.json and rendered as a table to
   stdout.

CONTRACTS
- The probe set is JSONL; each line has: id, depth, wording_id, expected,
  messages. It is a needle-in-context grid: one fact placed at N depths, asked
  with M wordings, R reps. Scoring is a deterministic substring check
  (expected in output); no model grades another model in this chapter.
- Every architectural constant used anywhere (layer count, head count,
  kv-head count, head dim) is read from the model config through read_config,
  never from a datasheet, a memory, or a marketing page.
- KV memory is never estimated from parameter count or model size; it is
  computed from kv_bytes_formula and verified against a measured cache.
- Every sweep row records formula_gb and, unless it hits the budget ceiling,
  measured_gb and delta_pct. An out-of-memory context is recorded as a row
  with oom=true, never as a crash.
- Failures are recorded as failed probes, never as crashes: any exception in
  one needle probe must not abort the run.

CONSTRAINTS
- Runs end to end on a free Colab T4 GPU: the primary model must load in 4-bit
  and the sweep must reach the T4 budget ceiling and record the OOM row.
- All package installs are version-pinned.
- No secrets are required on rung 1 (every model runs locally). If a later
  rung introduces a gated checkpoint, its token arrives via an environment
  variable and is never printed or written into the scorecard.
- Model identifiers, revisions, and quantization are read from registry.json,
  never hardcoded. The primary model is loaded at the registry's revision so
  the arch facts in the scorecard are reproducible.

DECISION BINDINGS
- primary = the registry's default small instruct model, loaded at the
  registry's quantization and revision, with attentions enabled for capture.
- contrast = the registry's small MHA reference, for the attention and
  KV-head contrast against the GQA primary.
- moe = the registry's optional MoE peer for the density benchmark; when it is
  null the benchmark is skipped on rung 1.
- The probe set is arch_probes_v1.jsonl (30 probes = 5 depths x 3 wordings x
  2 reps), authored once and checksum-pinned. It is loaded, never regenerated
  inside the harness.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 2.2)
- AC1 completeness: 30/30 needle probes attempted; every result carries a
  pass field; 0 crashes.
- AC2 metering: every sweep row carries formula_gb; every non-OOM row carries
  a non-null measured_gb and delta_pct; the OOM ceiling is recorded.
- AC3 determinism: the formula is pure and the attention capture is seeded, so
  two runs over the same saved facts produce byte-identical formula columns
  and scorecard structure.
- AC4 reproducibility: the scorecard JSON contains model_id, the full
  arch_facts, the probe set checksum, and the run date, sufficient to explain
  any future drift.
- AC5 physics: measured KV memory tracks the formula's linear growth in
  context; a measurement that does not track the formula is noise, not cache.

PROHIBITIONS
- P1 Do not quote an advertised context window as the usable one; the
  effective window is the deepest depth the needle grid still retrieves (see
  the context-marketing failure mode).
- P2 Do not estimate KV memory from parameter count or model size; compute it
  from the config-derived formula and verify against measurement (see the
  wrong-mental-model failure mode).
- P3 Do not read attention weights as causal explanations; they are
  correlations over positions (see the attention-as-explanation failure mode).
- P4 Do not trust datasheets or total-parameter counts; read every
  architectural constant from the model config, and compare models by active
  parameters and measured speed, never by totals (see the datasheet-drift and
  MoE-marketing failure modes).
- P5 Do not tune wordings against the probe grid; wordings measure the model,
  they are never tuned to flatter it (see the probe-leakage failure mode).
