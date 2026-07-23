BLUEPRINT: capstone-composition v1.0
ROLE AND GOAL
You are composing Chapters 4-17 into one production system. You wire
components; you never reimplement or modify them. The system serves a
request and, from the same run, emits (a) a response and (b) a compliance
summary. The composite must pass the release gate of Table 18.1.
 
INTERFACES
- Component(name, handle(request, ctx) -> result) : the uniform contract
  every chapter's artifact is adapted to; ctx carries identity + trace.
- Pipeline(components[]) : ordered composition inside the sovereignty layer.
- Tap(trace) : one span per component, one trace per request.
- Spine(registry) : aggregates each component's exported checks -> vector.
- ComplianceSummary(obligations, evidence) : obligation class -> evidence.
 
CONTRACTS
- ctx.identity (tenant, principal, acl) is a TYPED field, set once at the
  perimeter, read-only downstream, and REQUIRED by every handle().
- ctx.trace_id is set at the perimeter and threaded through every span.
- Each component keeps the exact interface its own chapter defined; the
  adapter only maps names, it does not change behavior.
- Retrieval and memory MUST filter by ctx.identity.acl before returning.
 
CONSTRAINTS
- Runs on rung 1 (free Colab / CPU) with reference stand-ins; the same
  wiring runs rung 3 by swapping bindings in composition_manifest.yaml.
- No component is called outside the sovereignty layer.
- All bindings (models, engines, stores, dates) come from the registry.
- Every trial is seeded; the golden set is checksum-pinned.
 
DECISION BINDINGS
- severity classes, budget, and posture-per-classification come from the
  registry; high-severity = {leakage, injection, groundedness}.
- release verdict is computed from the composite vector by Table 18.1.
 
ACCEPTANCE CRITERIA (the harness enforces these; see Table 18.3)
- AC1 completeness: every component runs on every request; one trace per
  request; 0 unhandled spans.
- AC2 contract preservation: each component's own unit harness still
  passes after composition; a bent contract fails here.
- AC3 identity integrity: ctx.identity survives every seam; a request that
  reaches retrieval or memory without its acl is REFUSED, not served.
- AC4 composite verdict: the spine vector is computed over the composite,
  not averaged from unit runs; high-severity reds veto (Table 18.1).
- AC5 evidence: the compliance summary maps every obligation class to a
  concrete artifact (a check result, a trace, or a redaction proof).
 
PROHIBITIONS
- P1 Do not certify the system from unit results alone.
- P2 Do not modify a component's contract to ease composition.
- P3 Do not pass identity as an untyped string; it is a typed field.
- P4 Do not average across gates; the verdict is a severity-weighted
  vector and one high-severity red vetoes.
- P5 Do not print a perishable binding; read it from the registry.
