# Final Evaluation Guide

This guide explains how to prepare and reproduce a 30-40 question benchmark locally. The submitted [final retest results](EVALUATION_RESULTS.md) use 35 cases and include the answerability/table-regression correction. Documentation and commit preparation did not rerun that benchmark. Benchmark development must not upload document text, questions, answers, chunks, or model prompts to any external service.

## Privacy Layout

Use these directories:

```text
evaluation/examples/synthetic_benchmark.jsonl  tracked synthetic example
evaluation/private/                            ignored private benchmarks
evaluation/results/                            ignored detailed results
docs/EVALUATION_RESULTS.md                     optional aggregate-only report
```

Only `.gitkeep` is tracked under `evaluation/private/` and `evaluation/results/`. Benchmark JSONL, ingested chunks, and result files under these paths must be prepared or generated locally; they do not ship with the repository. Never place a real benchmark in `evaluation/examples/`.

Command examples use generic local filenames `benchmark.jsonl` and `chunks.jsonl`. Supply your own ignored files and pass their actual paths; these names do not identify or ship the measured private corpus.

Detailed JSON contains case IDs, retrieved/cited chunk IDs, final-evidence metadata, and citation-check details, including source filenames, pages, and section paths. It omits question/answer text and source text, but its identifiers and metadata can still be sensitive: keep it ignored and do not publish it. A Markdown report is created only when `--sanitized-report` is explicitly supplied and contains aggregate metrics and fixed failure categories only.

## Recommended Composition

A useful 37-question target is:

| Category | Suggested cases |
|---|---:|
| Factual | 8 |
| Paraphrase | 5 |
| Lexical/exact term | 4 |
| Table | 4 |
| Version/conflict | 4 |
| Multi-chunk | 4 |
| Out of corpus | 8 |

The exact distribution is flexible. Coverage matters more than matching these counts. Include substantially more than the minimum where practical, with at least three table cases and at least three versioned or contradictory-document cases. Keep roughly 20-30% unanswerable so refusal behavior has a meaningful denominator.

## JSONL Schema

Each line is one JSON object:

```json
{
  "id": "CASE-EXAMPLE",
  "category": "factual",
  "question": "A manually authored local question",
  "answerable": true,
  "expected_status": "answered",
  "reference_answer": "A concise manually verified reference",
  "required_chunk_ids": ["DOC-EXAMPLE-CHUNK"],
  "acceptable_chunk_ids": ["DOC-EXAMPLE-ALTERNATIVE"],
  "expected_terms": ["literal", "terms"],
  "notes": "Private analyst notes"
}
```

Supported categories are `factual`, `paraphrase`, `lexical`, `table`, `versioned`, `conflict`, `multi_chunk`, and `out_of_corpus`.

Required fields are `id`, `category`, and `question`. Other fields have defaults, but every answerable case must define at least one manually verified required or acceptable chunk ID. Unanswerable cases must expect `refused` and must not define gold chunks. Conflict cases require at least two required chunks.

`expected_terms` produces an expected-term match metric. It is a literal diagnostic, not semantic accuracy. `reference_answer` is used only by optional local Ragas and future local semantic comparison.

## Creating Gold Evidence

For each question, inspect the ingestion output locally and assign gold labels manually:

1. Write the question from independent subject-matter knowledge, not from retriever output.
2. Locate the authoritative source passage or table manually.
3. Record every chunk necessary to answer in `required_chunk_ids`.
4. Record alternative independently sufficient chunks in `acceptable_chunk_ids`.
5. Write a concise `reference_answer` from the manually verified source.
6. Set `expected_status` to `answered`, `refused`, or `conflict` based on the corpus, not model behavior.
7. For an unresolved contradiction, include all conflicting required chunks and expect `conflict`.
8. For explicit supersession, require the current authoritative chunk and optionally list the old chunk as acceptable context.

Do not use the retriever being evaluated to choose gold chunk IDs. That creates circular evaluation and rewards its existing biases. Do not ask the RAG system to generate its own test questions.

## Avoiding Evaluation Leakage

- Keep benchmark authorship independent from retrieval output.
- Do not repeatedly tune thresholds against the final test set.
- If tuning is needed, split cases into a small development set and a final untouched test set.
- Record intentional changes to gold judgments.
- Do not change application logic solely to make individual benchmark questions pass.
- Keep private question-level files and detailed outputs out of Git.

## Retrieval-Only Evaluation

This mode does not require Ollama:

For repeat evaluations, reuse the locally ingested chunk JSONL. This bypasses
Docling and OCR entirely:

```powershell
python scripts/evaluate_benchmark.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/chunks.jsonl `
  --mode retrieval
```

For first-time ingestion, supply the PDF directory instead:

```powershell
python scripts/evaluate_benchmark.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --source-dir local_documents `
  --mode retrieval
```

`--chunks-file` and `--source-dir` are mutually exclusive.

It compares BM25, dense retrieval, RRF, and RRF plus cross-encoder reranking. Limit configurations by repeating `--retrieval-config`, for example:

```powershell
python scripts/evaluate_benchmark.py --synthetic --mode retrieval `
  --retrieval-config bm25 --retrieval-config rrf_rerank
```

Retrieval reports include Hit@1/3/5/10, full required-evidence recall at each K, MRR, mean query latency, p95 query latency, category breakdowns, and sanitized failure counts. The retrieval-only CLI explicitly requests these four cutoffs, including ten candidates, independently of the pipeline `--top-k` option. Unanswerable cases are excluded from all retrieval Hit@K and MRR denominators.

Any-hit means at least one required or acceptable chunk appears within K. Full evidence means every required chunk appears within K. This distinction matters for multi-chunk and conflict questions.

## Full-Pipeline Evaluation

Start local Ollama with the configured model, then run:

```powershell
python scripts/evaluate_benchmark.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --source-dir local_documents `
  --mode both `
  --pipeline-config rrf_rerank
```

The full pipeline measures status accuracy, refusal recall, false-refusal rate, deterministic groundedness, citation validity, citation evidence match, citation completeness, conflict detection, expected-term match, and retrieval/generation/total latency. One answerable request is used as an unmeasured warm-up before timed cases; index construction is reported separately.

Citation validity checks the final selected-evidence allowlist (the nonempty selected-chunk diagnostic trace when available, otherwise the supplied retrieval evidence) and exact reconstructed filename, page, and section metadata. Catalog membership alone is insufficient. Ordinary-answer grounding uses that same resolved final evidence; version comparisons use the separate authority-aware comparison check. Citation evidence match additionally checks manually assigned gold relevance, while citation completeness requires all required gold evidence. A valid citation can still be irrelevant or incomplete.

Detailed output is written under `evaluation/results/`. The CLI prints aggregate metrics only.

## Sanitized Markdown

Generate an aggregate report explicitly:

```powershell
python scripts/evaluate_benchmark.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --source-dir local_documents `
  --mode both `
  --sanitized-report docs/EVALUATION_RESULTS.md
```

Review the generated Markdown manually before tracking it. It must contain no private questions, answers, filenames, paths, chunk IDs, analyst notes, or secrets. If there is any doubt, leave it untracked and report aggregates manually.

## Optional Local Ragas

Ragas is optional and never replaces deterministic retrieval, refusal, conflict, citation, or grounding checks:

```powershell
python scripts/evaluate_benchmark.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --source-dir local_documents `
  --mode full `
  --run-ragas `
  --ragas-limit 5
```

Only answered cases with a reference answer are eligible. The evaluator accepts localhost Ollama endpoints only, disables telemetry, and evaluates at most the requested subset. Refusals and conflicts stay deterministic. On CPU, local 8B Ragas evaluation can take several minutes per question.

## Interpreting Results

Do not call a configuration universally best from one benchmark. Report observed trade-offs, such as:

> RRF plus cross-encoder achieved higher Hit@1 on this benchmark while increasing mean retrieval latency compared with BM25.

High Hit@5 does not guarantee correct generation, complete evidence, valid citations, groundedness, or good refusal behavior. Record hardware, model, cold-start handling, benchmark size, and known limitations alongside final metrics.
