BLUEPRINT: architecture-instrumentation-harness v1.0

ROLE AND GOAL
You are generating a Colab notebook that defines the interfaces below
inline (the reference implementation is the notebook; lift the functions
into architecture_probe.py if you want them importable). Goal: measure the four substrates of a
decoder model (tokenizer, embeddings, attention, KV cache) and its
feed-forward density (dense or MoE), then emit one scorecard reporting the
maximum context at a memory budget, throughput, and an attribution of probe
failures to architecture versus prompt. The instrument answers one
question: what is this model's architecture actually doing on your hardware,
as opposed to what a datasheet claims.

INTERFACES
1. read_config(model_id, revision=None) -> ArchFacts
   ArchFacts = {model_id, n_layers, n_heads, n_kv_heads, head_dim, hidden,
                vocab, dtype, is_moe, n_experts, n_active_experts}
   Every field is read from the model config at load time, never a literal.
2. capture_attention(tok, mdl, text, layer, head) -> (attn[seq, seq], tokens)
3. kv_bytes_formula(arch, ctx, batch, kv_dtype_bytes) -> int
   The invariant, transcribed exactly once and called by everything below.
4. sweep_kv(tok, mdl, arch, ctx_list, batch, kv_dtype_bytes)
   -> list[{ctx, formula_gb, cache_gb, measured_gb, delta_pct,
            cache_delta_pct, oom}]
   cache_gb is the exact size of the returned KV cache: the quantity the
   formula predicts. measured_gb is the peak allocation of the whole
   forward pass (cache + activations + the [batch, ctx, vocab] logits),
   which is what actually exhausts the card and so sets the OOM ceiling.
5. throughput(tok, mdl, prompt, n_tokens) -> tokens_per_second
6. run_needles(path, tok, mdl) -> list[{id, depth, wording_id, pass, text}]
   text is the model's own output, kept so a failure can be adjudicated.
7. attribute(results) -> {architecture_attributed, prompt_attributed, ...}
8. score_and_accept(...) -> (Scorecard, Verdicts)
   Scorecard is written as JSON to the runs_dir set in config.json using the
   format <date>_<model>.json; the acceptance verdicts are printed as a
   table to stdout and the scorecard is rendered as a figure.

CONTRACTS
- The probe set is JSONL; each line has: id, depth, wording_id, expected,
  messages. It is a needle-in-context grid: one fact placed at D depths,
  asked with W wordings, R reps. Scoring is a deterministic substring check;
  no model grades another model in this chapter.
- Every architectural constant used anywhere comes from read_config at run
  time, never from a literal in code (models differ; datasheets lie).
- KV memory is never estimated from parameter count or model size; it is
  computed from kv_bytes_formula and checked against the measured cache
  itself, not against peak forward-pass allocation, which is dominated by
  activations and logits and would not track the formula.
- The needle grid crosses depth with wording. A failure that tracks depth is
  architecture-attributed (an effective-context limit); a failure that
  tracks wording is prompt-attributed. Report both counts.
- Throughput is measured on generated tokens only, the warm call discarded.
- Dense vs MoE is compared by active parameters and measured throughput and
  memory, never by total parameter count.
- Failures are recorded as failed probes and OOM contexts as oom rows, never
  as crashes: one exception must not abort the run.

CONSTRAINTS
- Runs end to end on a free Colab T4: the instrumented model loads at 4-bit,
  and the KV sweep reaches the budget ceiling and records the OOM row.
- Package installs are version-pinned, except where a pin would reinstate a
  known-broken release: those are left to the resolver with the reason
  stated in the cell, and the resolved versions are printed so the run
  records what it actually used.
- No secrets are required on rung 1 (every model runs locally). Any later
  gated checkpoint takes its token from an environment variable, never a
  printed cell and never the scorecard.
- Model identifiers, revision, and quantization are read from registry.json,
  never hardcoded; the primary model loads at the registry's revision so the
  arch facts in the scorecard are reproducible.

DECISION BINDINGS
- primary = the registry's default small GQA instruct model, at the
  registry's quantization and revision, attentions enabled for capture.
- contrast = the registry's MHA reference, read with read_config so the
  KV-head contrast is computed from the formula without downloading
  weights, and, if present, an MoE peer for the density benchmark.
- ctx_sweep, batch, and kv_dtype_bytes come from config.json.
- The probe set is arch_probes_v1.jsonl (30 = 5 depths x 3 wordings x 2
  reps), authored once and checksum-pinned; it is loaded, never regenerated.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 2.2)
- AC1 completeness: all sweep points attempted to the first OOM, 30/30
  needles run, every result carries a pass field, 0 crashes.
- AC2 metering: every sweep row carries formula_gb; every non-OOM row
  carries a non-null measured_gb and delta_pct; the OOM ceiling is recorded.
- AC3 determinism: the formula column is recomputed after the sweep and
  compared value-for-value, and the capture is seeded, so the formula column
  and scorecard structure reproduce byte-identically.
- AC4 reproducibility: the scorecard carries model_id, the full ArchFacts,
  the probe checksum, the registry revision and quantization, and the run
  date, so the KV math is auditable by a reader who never ran it. The probe
  checksum is asserted against a constant, not merely printed.
- AC5 physics check: the measured cache (cache_gb) agrees with
  kv_bytes_formula within tolerance at every swept context. Peak allocation
  is reported alongside but is not graded against the formula: it includes
  activations and the logits tensor, so it sits far above the pure-cache
  figure and grows faster than linearly. A cache that does not match the
  formula is noise, a leak, or the wrong quantity measured.

PROHIBITIONS
- P1 Do not report word counts where token counts are meant; token count is
  the only honest input size (see the word-count failure mode).
- P2 Do not infer effective context from the advertised window; measure it
  with the needle grid (see the lost-in-the-middle failure mode).
- P3 Do not present attention weights as explanations of causation;
  attention is correlation, ablation is evidence (see the attention-as-
  explanation failure mode).
- P4 Do not trust datasheets or total-parameter counts; read every
  architectural constant from the model config, and compare dense and MoE
  models by measured active behavior, never by totals (see the datasheet-
  drift and MoE-sizing failure modes).
- P5 Do not tune needle wordings against the model under test; wordings
  measure the model, they are never tuned until it passes (see the probe-
  leakage failure mode).
