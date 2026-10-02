# Final Evaluation

## Benchmark Composition

- Total questions: 13
- Answerable: 10
- Unanswerable: 3
- Table cases: 3
- Conflict/version cases: 3
- Multi-chunk cases: 1

## Retrieval Comparison

| Retriever | Hit@1 | Hit@3 | Hit@5 | Full Evidence@5 | MRR | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 0.700 | 1.000 | 1.000 | 1.000 | 0.850 | 0.000421 |
| Dense | 0.900 | 1.000 | 1.000 | 1.000 | 0.950 | 0.020868 |
| BM25 + Dense + RRF | 0.900 | 1.000 | 1.000 | 1.000 | 0.950 | 0.012625 |
| BM25 + Dense + RRF + Cross-Encoder | 0.900 | 1.000 | 1.000 | 1.000 | 0.950 | 0.317288 |

## End-to-End Results

Full-pipeline evaluation was not run.

## Category Breakdown

Category-level generation metrics were not available.

## Failure Analysis

- No classified failures.

## Latency

Generation latency was not measured.

## Limitations

- Retrieval metrics exclude unanswerable questions from their denominators.
- Expected-term match is a literal check, not semantic answer accuracy.
- Deterministic grounding is a lightweight validator, not full semantic entailment.
- Results describe this benchmark and hardware context; small differences should not be overgeneralized.
- Retrieval state and one-time model loading are not included in normal per-question latency.
