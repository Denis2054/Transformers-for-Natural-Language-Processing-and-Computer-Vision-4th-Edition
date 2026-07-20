BLUEPRINT: llm-gateway v1.0

ROLE AND GOAL
You are generating a single file Python module, llm_gateway.py, plus a
Colab notebook wrapper. Goal: expose ONE complete(messages, spec) contract
over many provider bindings; route around a failing provider with bounded
backoff and a circuit breaker; meter tokens, latency, and cost on every
call from the response usage, never estimated; validate structured output
against the declared schema; and run a contract test suite as a drift
monitor that flags schema violations, latency regressions, and token count
anomalies against a golden set.

INTERFACES
1. load_suite(path) -> list[Task{kind, messages, schema, verifier}]
   kinds: translation, summarization, structured
2. complete(messages, spec) -> Record
   Record = {text, usage{prompt_tokens, completion_tokens}, latency_ms,
             provider, model_snapshot, schema_ok}
3. route(request, policy) -> ordered provider list (primary then fallbacks)
4. meter(record, price_table) -> {cost, tokens}   # read usage, never estimate
5. validate(text, schema) -> bool                 # structured output only
6. monitor(suite, providers, baseline) -> DriftReport
   flags: schema_violation, latency_regression, token_anomaly, output_shift

CONTRACTS
- One interface, N bindings: complete has an identical signature for every
  provider; NO provider specific field reaches the caller. Adapters
  normalize into Record.
- Fallback: on a retriable failure (rate limit, timeout, 5xx) route to the
  next provider in the policy; every switch is logged with its reason;
  a switch is NEVER silent.
- Backpressure: retries are bounded and jittered; a per provider circuit
  breaker opens after N consecutive failures so retries cannot storm.
- Metering: prompt_tokens and completion_tokens are READ from the response
  usage; cost is computed from the registry price table; a run that
  estimates tokens has already broken the contract.
- Conformance: when spec declares a schema, the Record is accepted only if
  validate returns True; free text where a schema was required is a failure.
- Drift: the monitor runs the golden set per provider and compares to a
  stored baseline; a schema violation, a latency past the envelope, a token
  count outside the band, or an output agreement drop is FLAGGED, not
  swallowed.

CONSTRAINTS
- Runs end to end on a free Colab CPU or T4; at least one binding is a small
  local open weight model so NO key is required; a second binding is an API
  only if a key is present, else a second local model.
- All installs version pinned; secrets (if a binding is an API) via
  environment, never in code.
- Every call is seeded where the provider allows; the suite is checksum
  pinned; the price table and snapshots come from the registry.

DECISION BINDINGS
- provider metadata and price table come from the registry.
- routing policy comes from config.
- model snapshot pin versus floating alias comes from the registry.
- latency envelope and token count band come from config.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 5.2)
- AC1 completeness: every task served through the gateway on both bindings;
  fallback exercised at least once; 0 crashes.
- AC2 metering: every call carries prompt_tokens, completion_tokens read
  from usage, latency, provider, and model_snapshot; cost from the table.
- AC3 conformance: schema declared tasks validate against the schema; the
  harness REFUSES a build that accepts free text where a schema was required.
- AC4 fallback: on an induced primary failure the request is served by the
  fallback and the switch is logged with its reason; no request is dropped.
- AC5 drift: the monitor flags an injected schema violation, latency
  regression, and token anomaly with zero false negatives on the injected set.
- AC6 reproducibility: the scorecard carries provider specs, model snapshots,
  price table version, suite checksum, and seed.

PROHIBITIONS
- P1 Do not let a provider specific field leak into the caller; the interface
  is the seam.
- P2 Do not estimate tokens or cost; read usage and price from the registry.
- P3 Do not retry without bounded, jittered backoff and a circuit breaker.
- P4 Do not accept free text where the contract required a validated schema.
- P5 Do not fall back silently; every provider switch carries a logged reason.
- P6 Do not point a drift sensitive task at a floating alias without the
  monitor; pin the snapshot or watch the alias.
