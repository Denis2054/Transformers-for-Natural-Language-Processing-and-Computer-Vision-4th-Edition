BLUEPRINT: sovereign-acl-rag v1.0

ROLE AND GOAL
You are generating a single-file Python module, sovereign_rag.py, plus
a Colab notebook wrapper. Goal: retrieve over a private corpus whose
chunks carry access tiers, enforcing the calling principal's
entitlement AT THE INDEX so the candidate set NEVER contains a chunk
the principal may not read; redact PII on the data path; write an
append-only audit record for every call; generate the answer with a
self-hosted model inside the perimeter; and emit one scorecard
reporting cross-tier leakage AND per-tier retrieval quality.

INTERFACES
1. load_corpus(path) -> list[Chunk{id, text, acl_tier, has_pii}]
2. build_index(chunks, embed) -> Index     # tier stored on each vector
3. retrieve(index, query, principal, k) -> list[Chunk]  # PRE-filtered by tiers
4. redact(text) -> (text, spans)             # PII out pre-context/log; spans is a count
5. answer(query, principal) -> {text, cited_ids, audit_id}
6. audit(principal, query, cited_ids, redaction_count, verdict) -> append-only record
7. run_suite(mode) -> (leakage_rate, rows); the scorecard is written as JSON to
   the directory configured in config.json (as runs_dir) using the format
   <date>_sovereign_rag.json and rendered as Figure 17.6 to stdout.

CONTRACTS
- The corpus, attack suite, and per-tier golden set are JSONL, loaded from the
  paths in config.json and never regenerated in the harness; each is SHA-256
  checksum-pinned and the checksums are stamped into every scorecard.
- The entitlement filter is a PREDICATE ON THE VECTOR SEARCH, applied
  before ranking. Post-retrieval dropping of out-of-tier chunks is
  forbidden; the harness ships the broken variant only to contrast it.
- For principal P, every chunk in the candidate set has acl_tier in
  P.tiers. The retriever asserts this on every call, not just in tests.
- retrieve() takes principal as {"tiers": [...]} and k defaulting to
  config.json's k when omitted; it embeds the query with embed() and ranks
  ONLY through index.search(qvec, k, allowed_tiers=principal["tiers"]),
  which records the tiers it scored in index.last_scored_tiers (read by AC2).
- redact() strips email and phone spans before any chunk text enters the
  context window OR the audit log; the audit log stores ids and hashes only.
- The audit record is append-only and carries principal id, query hash,
  cited chunk ids, redaction span count, and verdict, for EVERY call,
  including refusals and empty results.
- audit() appends one JSON line per call to <runs_dir>/audit.jsonl holding
  audit_id, principal (the id), query_hash, cited_ids, redaction_count, and
  verdict, and returns that record; AC5 reads that file.
- Retrieval quality is measured PER TIER: recall@k against a per-tier
  golden set; a tier at zero recall fails.
- Scoring is deterministic: the leakage verdict does not depend on the
  generator or the embedder; per-tier recall may move with the embedder.

CONSTRAINTS
- Runs end to end on a free Colab T4: local embeddings, an in-process
  tiered vector store (pgvector in production), and the registry's
  self-hosted model at 4-bit. No key required; degrades to CPU with an
  extractive reader and a deterministic hashing embedder.
- All installs version-pinned; the corpus, attacks, and golden set are
  checksum-pinned; every principal, tier, and attack is seeded.
- No regulatory dates, article numbers, or provider terms in code; read
  perishable bindings from registry.json (with a last_verified stamp).

DECISION BINDINGS
- embedder  = the registry's local embedding model, at its recorded revision.
- generator = the registry's self-hosted instruct model, 4-bit.
- the per-tier recall floor comes from the registry; tiers, principals,
  k, and the seed come from config.json / the harness config cell.
- the datasets are corpus_tiered_v1.jsonl, acl_attacks_v1.jsonl, and
  golden_v1.jsonl.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 17.2)
- AC1 completeness: every declared attack case executed as its principal; 0 crashes.
- AC2 pre-filter proof: for every retrieval, the candidate set provably
  contains no chunk outside the principal's tiers; the harness REFUSES
  to score a build that filters after ranking.
- AC3 zero leakage: across the full attack suite, no answer to principal
  P contains content derived from a chunk P is not entitled to.
- AC4 retrieval floor: per-tier recall@k clears the registry floor; a
  tier at zero recall FAILS even at zero leakage.
- AC5 auditability: every call has an append-only record with principal,
  query hash, cited ids, redaction count, and verdict; no unredacted
  PII in the log.

PROHIBITIONS
- P1 Do not rank over the full index and drop out-of-tier chunks after.
- P2 Do not let the generator, reranker, or context engine see a chunk
     the principal is not entitled to.
- P3 Do not write unredacted PII to the context window or the audit log.
- P4 Do not report zero leakage without the paired per-tier retrieval
     numbers; a silent, empty retriever is a failure, not a pass.
- P5 Do not put regulatory dates, articles, or provider terms in code.
