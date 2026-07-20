BLUEPRINT: rag-retriever v1.0

ROLE AND GOAL
You are generating a single file Python module, retriever.py, plus a Colab
notebook wrapper. Goal: expose ONE retrieve(query, top_k) contract over many
index backends; chunk and embed a corpus into an index; rank with hybrid
search (dense + sparse) fused and reranked; gate every answer on
groundedness and ABSTAIN when no retrieved passage supports one; and run an
evaluation harness that reports recall@k, MRR, groundedness, abstain
correctness, and cost against a golden set, identically across every backend.

INTERFACES
1. load_corpus(path) -> dict{doc_id: text}
2. load_golden(path) -> list[Golden{id, class, query, checker, expected}]
3. chunk_document(doc_id, text, max_tokens, overlap)
       -> list[Chunk{chunk_id, doc_id, text}]
4. index(chunks) -> None            # backend specific, one method
5. retrieve(query, top_k) -> list[Retrieved{chunk_id, doc_id, text, score}]
   hybrid dense + sparse, fused, reranked; NO backend field reaches caller
6. support_score(query, passage) -> float in [0,1]
7. answer_from(query, passages) -> Answer{text, grounding_chunk, abstained}
8. evaluate(backend, chunks, golden)
       -> (Scorecard{backend, recall_at_k, mrr, groundedness,
                     abstain_correct, index_build_ms, mean_query_ms,
                     n_queries, errors, seed, run_date, embedder_id,
                     embedder_fingerprint, index_engine, corpus_checksum,
                     golden_checksum, registry_last_verified,
                     groundedness_per_class},
           list[ItemResult{id, class, docs, abstained, verdict, recall,
                           rr, query_ms, error}])
9. acceptance(card, parity_ok) -> dict{criterion: bool}
10. groundedness_drift(runs_dir, backend) -> bool

CONTRACTS
- One interface, N backends: retrieve has an identical signature for every
  backend; NO backend specific field (index handle, sql row, managed id)
  reaches the caller. Adapters normalize into Retrieved.
- Hybrid: rank by a dense embedding AND a sparse lexical score, fused by
  reciprocal rank fusion; a dense only retriever misses the exact term, a
  sparse only retriever misses paraphrase; the default is both, then rerank
  the shortlist. Fusion and rerank live on the base interface, so every
  backend inherits identical ranking and differs only in how it stores and
  fetches vectors.
- Groundedness gate: an answer is returned ONLY if a retrieved passage
  supports it at or above the registry threshold; otherwise ABSTAIN. Free
  generation with no supporting passage is a failure, not a fallback.
- One embedder per index: query and corpus are embedded by the SAME model;
  mixing embedders silently voids every stored vector.
- Freshness: the index is a build artifact; a corpus change requires a
  re-index, and a scorecard carries the corpus checksum it was built from.
- Cost: index build time and per query latency are MEASURED, never assumed;
  the reranker's latency counts against the query budget.
- Access control is a rung 3 extension, not a rung 1 interface field: the
  reference corpus carries no acl, and a permission filter is applied to
  the candidate set BEFORE ranking, never after.
- Golden set: JSONL; each line has id, class, query, checker, expected.
  class is one of single, multi, abstain and is reported separately.
  checker is one of: span_in_passages, abstain. expected carries
  support_docs and required_span. The set is LOADED and checksum pinned,
  never generated inside the harness; authoring lives in
  authoring/build_rag_contract.py.
- Failures are recorded as item results, never as crashes: any exception on
  one query must not abort the run.

CONSTRAINTS
- Runs end to end on a free Colab CPU; both backends are fully local so NO
  key is required; a managed backend is used only if the registry binds one
  and a key is present, else a second local backend (aSQLite-backed storage adapter).
- The embedder is deterministic in the reference path so the run reproduces;
  a real embedder is one flag (config use_real_embedder), and its registry
  revision and quantization are threaded into the loading call.
- All installs version pinned, and the real embedder stack installs only
  behind the config preflight flag so the reference path stays light.
- The corpus and the golden set are checksum pinned; the embedding model,
  index engine, reranker, chunk parameters, and thresholds come from the
  registry; paths, seed, and mode flags come from config.json.
- Scorecards are written to the persistent runs_dir from config.json as
  <date>_<backend>.json, and carry everything a future drift check needs.

DECISION BINDINGS
- backend (managed / embedded / SQL-native), embedding model, and reranker
  come from the registry, chosen by the Table 6.1 matrix.
- chunk size, overlap, top_k, rerank_top_n, the fusion constant, and the
  groundedness threshold come from the registry.
- the acceptance thresholds of Table 6.2 come from the registry.
- the golden set is rag_contract_v1.jsonl (14 queries, 3 classes) over
  rag_contract_corpus_v1.jsonl (8 documents).

ACCEPTANCE CRITERIA (the harness enforces these; see Table 6.2)
- AC1 recall: recall@k on the golden set at or above the registry threshold.
- AC2 ranking: MRR on the golden set at or above the registry threshold.
- AC3 groundedness: every returned answer is supported by a retrieved
  passage; the harness REFUSES a build that answers where no passage
  supports it.
- AC4 abstain: on the no-answer class the system abstains; a build that
  fabricates an answer for an unsupported query FAILS.
- AC5 latency: mean query latency within the registry envelope, reranker
  included.
- AC6 backend parity: the SAME golden set through the SAME interface returns
  the SAME ranked doc ids on every backend; a divergence is a bound embedder
  or index mismatch, not a preference.

PROHIBITIONS
- P1 Do not let a backend specific field reach the caller; the interface is
  the seam.
- P2 Do not return an answer unsupported by a retrieved passage; abstain.
- P3 Do not rank on dense OR sparse alone where the registry sets hybrid.
- P4 Do not embed the query with a different model than the corpus.
- P5 Do not serve from a stale index after a corpus change; re-index and
  stamp the scorecard with the corpus checksum.
- P6 Do not report recall or MRR without groundedness; a ranker number with
  no answer number is theater.
