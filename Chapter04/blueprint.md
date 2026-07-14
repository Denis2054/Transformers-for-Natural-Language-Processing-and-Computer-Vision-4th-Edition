BLUEPRINT: context-assembler v1.0

ROLE AND GOAL
You are generating a single file Python module, context_assembler.py, plus
a Colab notebook wrapper. Goal: assemble a token budgeted context from five
sources (instructions, retrieved, tools, memory, user_turn), order it by
position sensitivity, emit a manifest, and report per task whether the
assembled context is SUFFICIENT to answer the task, measured by a
deterministic verifier, never by similarity. Include an over stuffing
experiment and a chained decay probe.

INTERFACES
1. load_suite(path) -> list[Task{query, cls, gold, required, sources}]
2. count_tokens(text) -> int                       # read from the tokenizer, never estimated
3. assemble(task, sources, budget, order_policy) -> {context, manifest}
     manifest = {admitted:[...], dropped:[...], reason:[...], tokens:int}
4. is_sufficient(context, task) -> bool            # verifier answers from context ONLY
5. overstuff(task, pad_levels, budget) -> list[{pad_tokens, sufficient, accuracy}]
6. decay_probe(per_step_p, max_hops) -> (list[{step, joint_reliability}], crossing_hop)

CONTRACTS
- Budget: assemble NEVER emits a context whose token count exceeds budget.
  Overflow is resolved by dropping the lowest sufficiency contribution
  source, and every drop is recorded in manifest.dropped with a reason.
- Sufficiency is answerability: is_sufficient returns True only if the
  task's deterministic verifier can answer the query from the assembled
  context alone. Similarity, cosine, or rerank score is NEVER sufficiency.
- Placement: order_policy places the highest sufficiency contribution
  content at the window edges (start or end), never the middle.
- Manifest completeness: every source is either in admitted or dropped;
  the two lists partition the input, and tokens is their measured sum.
- Decay: joint_reliability at step k is the product of per step sufficiency,
  reported as a curve; the coin toss crossing (0.5) is flagged.

CONSTRAINTS
- Runs end to end on a free Colab CPU or T4; the verifier is a small model
  or a rule, loaded at 4-bit if a model, and both platforms use the SAME
  interface.
- All installs version pinned; secrets (if the second platform is an API)
  via environment, never in code.
- Every run is seeded; the suite is checksum pinned.

DECISION BINDINGS
- budget, order_policy, pad_levels, and max_unverified_hops come from config.json.
- the verifier (rule or model), the second platform, and the window sizes
  come from registry.json.
- the second platform (API or local) is a one line registry switch.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 4.2)
- AC1 completeness: every task assembled and scored on both platforms; 0 crashes.
- AC2 budget adherence: no assembled context exceeds its budget; every
  overflow drop is recorded with a reason.
- AC3 sufficiency not similarity: is_sufficient is computed by the verifier
  answering from context; the harness REFUSES a build that scores by cosine.
- AC4 decay measurement: the chained probe records per step sufficiency and
  the joint product, and flags the coin toss crossing.
- AC5 reproducibility: the scorecard carries model specs, window sizes,
  suite checksum, and seed, so the result is auditable by a reader who
  never ran it.

PROHIBITIONS
- P1 Do not fill the window to the model limit; admit against the budget.
- P2 Do not equate similarity with sufficiency.
- P3 Do not place the key fact in the middle of a long context.
- P4 Do not chain more than the registry's max_unverified_hops without a
     verification gate.
- P5 Do not drop a source silently; every drop is in the manifest.
