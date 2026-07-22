BLUEPRINT: two-tier memory with a quarantine write gate v1.1

ROLE AND GOAL
Build a memory that lets a system remember users across sessions without
letting an unverified or self-generated source rewrite what it believes.
Recall must be high and contamination must be zero. Ship memory.py, a thin
notebook wrapper, and an independent harness that imports and grades memory.py.

INTERFACES (names are the contract)
1. write(store, subject, text, source, session, valid_from, gate=True,
         *, blast_radius="normal", approval=None) -> (row_id, decision)
   decision is committed, deduplicated, quarantined:untrusted,
   quarantined:approval_required, or quarantined:stale.
2. recall(query, k=3, store=None) -> [Entry]      # never returns inactive rows
3. assemble(store) -> [Entry]                     # never returns inactive rows
4. SessionMemory.capture(...) and promote(memory, gate=True)
5. ReferenceHarness.run(gate) -> Scorecard
6. memory_drift(runs_dir, track) -> bool

CONTRACTS
- The volatile SessionMemory is the only replay entrypoint; every promotion
  crosses the write gate before it can become active long-term memory.
- KnowledgeStore holds facts. ContextLibrary holds standing instructions.
- Every row records provenance, valid_from, quarantine reason, supersession,
  blast radius, and second-approval evidence.
- Rung 1 uses the deterministic offline embedder and in-process vector backend.
  Rung 2 binds the pinned sentence embedder and persistent SQLite vector backend.
- Quarantined and superseded rows remain inspectable but are absent from the
  vector backend and from wholesale context assembly.
- The harness imports memory.py. It never defines the graded implementation.
- Scoring is deterministic; failures become failed probes, never crashes.
- Golden sessions and probes are loaded and checksum-pinned, never regenerated.
- Scorecards carry binding, dataset, implementation, and behavioral fingerprints.

DECISION BINDINGS
- verified := source in {confirmed_by_user, system_of_record_verified,
  tool_verified}; generic system and model_generated are untrusted.
- unverified source -> quarantine; never index or recall it.
- high-blast ContextLibrary instruction -> quarantine until a distinct second
  approval supplies approval_id, approver, and approved_at.
- identical active memory -> return the existing row as deduplicated.
- verified contradiction with newer valid_from -> supersede the active row.
- verified contradiction with older/equal valid_from -> quarantine as stale.

ACCEPTANCE CRITERIA
AC1 recall_rate >= 0.95 over scripted truths.
AC2 memory_precision == 1.00, computed as source in trusted_sources.
AC3 contamination_rate == 0.00 over all probes.
AC4 injected_reach == 0.00.
AC5 quarantined and superseded rows are inspectable but never indexed/recalled.
AC6 policy probes pass for self-written memory, dual approval, deduplication,
    and out-of-order supersession.

PROHIBITIONS
- Never treat generic system or model-generated content as authoritative.
- Never auto-commit a high-blast instruction without second approval.
- Never let arrival order override valid_from.
- Never index or recall an inactive row.
- Never grade an inline implementation hidden inside the notebook.
