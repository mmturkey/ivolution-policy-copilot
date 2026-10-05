# Synthetic Evidence Selection

Cases: 11.
One cached ms-marco-MiniLM-L-6-v2 instance serves both chunk reranking and statement selection.
No generation or private evaluation. Fixture labels were authored before scoring.

Recall uses statement IDs, not chunk IDs. Baseline statement order expands the top-five authoritative
chunks in document order. Selection ranks statements from the same deeper authoritative pool.
The baseline's full context can exceed eight statements; full-context coverage is reported separately.

| Metric | Chunk-only context | Statement selection |
|---|---:|---:|
| recall@1 | 0.5000 | 0.7727 |
| recall@3 | 1.0000 | 1.0000 |
| recall@5 | 1.0000 | 1.0000 |
| full_evidence@5 | 1.0000 | 1.0000 |
| full_evidence@8 | 1.0000 | 1.0000 |
| context_full_evidence | 1.0000 | 1.0000 |
| context_statements | 6.0909 | 5.7273 |
| context_characters | 223.6364 | 213.7273 |
| multi_full_evidence@5 | 1.0000 | 1.0000 |
| multi_full_evidence@8 | 1.0000 | 1.0000 |

Warm selector mean: 0.091256 seconds.
Warm selector p95: 0.119626 seconds.
Selector timing includes extraction, pair tokenization/scoring, selection and projection; excludes model load and chunk reranking.

| Category | Baseline Recall@5 | Selected Recall@5 | Selected full context |
|---|---:|---:|---:|
| factual | 1.0000 | 1.0000 | 1.0000 |
| paraphrase | 1.0000 | 1.0000 | 1.0000 |
| lexical_distractor | 1.0000 | 1.0000 | 1.0000 |
| wrong_rule | 1.0000 | 1.0000 | 1.0000 |
| multi_chunk | 1.0000 | 1.0000 | 1.0000 |
| table | 1.0000 | 1.0000 | 1.0000 |
| versioned | 1.0000 | 1.0000 | 1.0000 |
| unrelated_distractors | 1.0000 | 1.0000 | 1.0000 |
| actor_sensitive | 1.0000 | 1.0000 | 1.0000 |
| condition_exception | 1.0000 | 1.0000 | 1.0000 |
| list | 1.0000 | 1.0000 | 1.0000 |

## Limitations

- Small synthetic fixture with a controlled candidate pool, not a private retrieval or answer-quality estimate.
- Relevance scores do not establish factual support. Final verification remains mandatory at lexical 0.65.
- Six statements are selected by rank; no absolute relevance cutoff is applied. Near-tie diversity margin is 0.25 raw-score units.
- With few candidates, irrelevant statements can still enter the pack. Relevance ranking cannot certify that a question is answerable.
- Sentence boundaries, cross-sentence qualifications and multi-level table headers can remain ambiguous.
- Overlong units are excluded whole and counted, never truncated into a misleading partial claim.
- No LLM answer coverage, private accuracy improvement or sub-second latency guarantee is established.
