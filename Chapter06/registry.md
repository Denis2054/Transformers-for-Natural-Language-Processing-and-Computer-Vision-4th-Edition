# Chapter06 / registry.md

Perishable bindings for the retriever. Everything here has a shelf life of weeks.
The notebook reads these values rather than trusting a number printed in the book.
Update the stamp whenever you re-verify a row.

> last verified: replace-with-date-at-refresh-pass

## Embedding model
| binding | reference value | notes |
|---|---|---|
| reference (deterministic) | hashing embedder, dim 256 | reproducible, no download, no key |
| real path (rung 2) | a current small sentence-embedding model | set `CONFIG["use_real_embedder"] = True` |

One embedder indexes both the corpus and the query. Changing it voids every stored vector (prohibition P4): re-index.

## Index engine (backends)
| row of Table 6.1 | reference backend | production swap |
|---|---|---|
| embedded | in-memory NumPy index | keep for prototypes and low load |
| SQL-native | SQLite vector table | Postgres + pgvector, ACL-aware, inside the perimeter |
| managed | (used only if a key is present) | a current managed vector service |

## Reranker
| binding | reference value | production swap |
|---|---|---|
| rung 1 | lexical cross scorer | marked swap point in `retrieve()` |
| rung 2+ | a current cross-encoder reranker | its latency counts against the query budget (AC5) |

## Chunk parameters and thresholds (bound into the index)
| key | reference value |
|---|---|
| chunk_max_tokens | 60 |
| chunk_overlap | 12 |
| top_k | 5 |
| rrf_k | 60 |
| groundedness_threshold | 0.35 |
| seed | 20260709 |

## Acceptance thresholds (Table 6.2)
| criterion | threshold |
|---|---|
| AC1 recall@k | >= 0.90 |
| AC2 MRR | >= 0.70 |
| AC3 groundedness | >= 0.85 |
| AC4 abstain correctness | >= 0.90 |
| AC5 mean query latency | < 250 ms (reference envelope; set per deployment) |
| AC6 backend parity | identical ranked doc ids across backends |

## Cost bindings
Prices for managed index storage and any hosted embedding/rerank calls are per-provider
and change often. Record them here with a date at each refresh pass; never print them in the book.

## Reference run (for the baseline the harness compares against)
| metric | in_memory | sqlite |
|---|---|---|
| recall@k | 1.0 | 1.0 |
| MRR | 0.909 | 0.909 |
| groundedness | 1.0 | 1.0 |
| abstain_correct | 1.0 | 1.0 |
| backend parity | 14 / 14 queries identical |

Stress experiment (broken chunking 6/0): recall 1.0, MRR 1.0, groundedness 0.357, abstain 0.667.
The ranker metrics rose while groundedness fell: report groundedness beside recall (prohibition P6).
