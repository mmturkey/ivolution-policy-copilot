# Final Evaluation

## Benchmark Composition

- Total questions: 35
- Answerable: 27
- Unanswerable: 8
- Table cases: 4
- Conflict/version cases: 3
- Multi-chunk cases: 4

## Retrieval Comparison

| Retriever | Hit@1 | Hit@3 | Hit@5 | Full Evidence@5 | MRR | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|

## End-to-End Results

| Metric | Result |
|---|---:|
| Status accuracy | 0.657 |
| Grounded answers | 1.000 |
| Citation validity | 1.000 |
| Citation evidence match | 0.667 |
| Citation completeness | 0.533 |
| Refusal recall | 1.000 |
| False refusal rate | 0.444 |
| Conflict detection | N/A |
| Expected-term match | 0.800 |

## Category Breakdown

| Category | Cases | Status Correct | Grounded | Citation Evidence Match |
|---|---:|---:|---:|---:|
| conflict | 1 | 0.000 | N/A | N/A |
| factual | 8 | 0.750 | 1.000 | 0.833 |
| lexical | 3 | 0.333 | 1.000 | 0.000 |
| multi_chunk | 4 | 0.500 | 1.000 | 0.000 |
| out_of_corpus | 8 | 1.000 | N/A | N/A |
| paraphrase | 5 | 0.400 | 1.000 | 1.000 |
| table | 4 | 0.750 | 1.000 | 0.667 |
| versioned | 2 | 0.500 | 1.000 | 1.000 |

## Failure Analysis

- pipeline - false refusal: 12
- pipeline - partial evidence: 3
- pipeline - retrieval miss: 2
- pipeline - wrong citation: 1

## Latency

- Mean retrieval latency: 1.081378 seconds
- P95 retrieval latency: 1.759322 seconds
- Mean generation latency: 71.918485 seconds
- P95 generation latency: 115.187617 seconds
- Mean total latency: 72.999864 seconds
- P95 total latency: 116.528894 seconds
- One warm-up request was excluded from measured pipeline latency.

## Limitations

- Retrieval metrics exclude unanswerable questions from their denominators.
- Expected-term match is a literal check, not semantic answer accuracy.
- Deterministic grounding is a lightweight validator, not full semantic entailment.
- Results describe this benchmark and hardware context; small differences should not be overgeneralized.
- Retrieval state and one-time model loading are not included in normal per-question latency.
