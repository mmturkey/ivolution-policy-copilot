# Bounded Query Decomposition Experiment

Run command examples from the repository root. Examples using `evaluation/private/`
require a locally prepared benchmark, ingested chunks, and completed manual review;
these inputs are not shipped. Offline commands require previously provisioned models.

## Decision

**Final retest: KEEP QUERY DECOMPOSITION OFF.** The later comparison used 17 synthetic cases, separately from the official 35-case benchmark. It found no answer-completeness, status, or refusal improvement; only a minor citation-match change with extra candidates and embedding work. The live Ollama planner failed 4/4 attempts with grammar/runner failures. Those live failures do not establish a viable production latency benefit. Earlier measurements below are historical experiments and must not be pooled with either cohort. No decomposition implementation or default was changed by final submission cleanup.

Implemented as an isolated opt-in retrieval experiment. The measured synthetic
comparison did **not** improve FullEvidence, so its success criterion was not met.
Do not enable it in production or recommend adopting it from these results.
The code and fixtures preserve a reproducible negative result. No private data was
inspected, no private benchmark or Ollama was run during the original experiment implementation, and no commit was made. The later live-planner retest is summarized above.

Production generation, authority/version resolution, veto-only relevance,
extractive construction, citation validation, evidence-selection semantics,
the 0.65 threshold, boilerplate logic and MiniLM defaults were not edited.
Neighbor expansion is absent from this experiment. No dependency was added.

## Architecture

The experiment accepts the existing retrieval stack through dependency injection.
For a simple, disabled or rejected plan, it calls baseline.search with the exact
original query and requested Top-K, returning the baseline results unchanged.

For a valid multi-part plan:

1. Search the original question and each subquestion through the same BM25/dense/RRF
   candidate retriever. Existing boilerplate filtering/refill runs at its existing
   location in each query's retrieval path; full raw indexes are retained.
2. Deduplicate chunk IDs within each query list, then perform cross-query RRF using
   rank positions and smoothing constant 60. Query index, contributing ranks,
   contributions and best rank are retained in last_contributions, separately
   from the original chunk/citation metadata.
3. Bound the candidate pool using deterministic round-robin list coverage, then
   restore RRF order. This prevents one long list consuming the entire pool when
   other lists contain distinct candidates. Fairness applies to the candidate
   pool, not to the final reranker or statement selector. Truncation can still drop
   baseline candidates; monotonic recall is not guaranteed.
4. Rerank each unique candidate once against the ORIGINAL question with the shared
   existing MiniLM cross-encoder. There is no separate encoder per subquestion.
5. Consumers pass results and the ORIGINAL question to the existing generation
   service. Its authority catalogue filters versions before statement selection
   and extractive generation, exactly as before. No subquestion drives authority
   resolution or creates answer text. No automatic partial-answer fallback exists.

The dedicated CLI compares raw retrieval metrics and also resolves the unchanged
full-corpus authority catalogue after each merged result for safe counts. It does
not run statement selection or answer generation. Synthetic integration tests
separately exercise the existing generation service after merging.

## Planning Contract

The exact two-field schema is:

```json
{"complexity": "simple", "subquestions": []}
```

or:

```json
{"complexity": "multi_part", "subquestions": ["... ?", "... ?"]}
```

Additional properties and incorrect types are rejected. A multi-part plan needs
two distinct useful subquestions, at most three by default, with an absolute cap
of four. Each string is bounded to 4000 characters. Empty, malformed, excessive,
missing-intent, invented-term or statement-like plans fall back to the original
baseline. Duplicate intents are removed; if fewer than two remain, fallback occurs.

Validation normalizes whitespace and compares NFC/case-folded word sets after
removing a small English grammatical scaffolding vocabulary. Content terms must
come from the original query, every original content term must be covered across
the plan, and each part must be a proper subset rather than the whole question.
Numeric/date/identifier tokens, explicit temporal scope such as current/latest,
and negation must be retained in every part. Each part must end in a question mark.
This is intentionally conservative: valid synonymous decompositions can fall back.
It is not a semantic equivalence proof, does not fully resolve actors/condition
scope, and has not been calibrated for Arabic planning.

QueryDecomposer.decompose(question) returns QueryPlan. Implementations:

- NoOpQueryDecomposer returns simple; no inference.
- ScriptedQueryDecomposer uses synthetic fixture plans; unknown queries are simple.
- OllamaQueryDecomposer prepares one local schema-constrained JSON request using
  llama3:8b-instruct-q4_K_M, temperature zero and a 512-token output budget.

The Ollama adapter reuses OllamaConfig, accepts only the existing local/Compose
host policy, bypasses proxies and rejects redirects. It sends the question, not
document chunks. Its response is size-limited. Transport errors, timeouts and bad
output cause baseline fallback through the wrapper. There are no retries, repair
loops, tools or recursive planning. Its HTTP transport is injectable for tests.

## Configuration and Functions

DecompositionConfig defaults: enabled=False, max_subquestions=3,
retrieval_depth=20, max_candidates=40, rrf_k=60. Retrieval depth and candidate cap
have absolute bounds of 100; the configured cap must accommodate all query lists.
With the default, there are at most four query searches and one merged rerank.
Simple queries still pay planning latency when a model planner is enabled.

validate_query_plan validates scope and structure; build_decomposition_prompt
requests faithful searchable subquestions without answers. merge_query_results
returns the capped deduplicated pool, contribution metadata and duplicate count.
DecomposingRetriever.search owns planning, retrieval and failure fallback.

build_experiment_retriever loads the existing cached MiniLM models offline and
reuses the same objects across A and B. CountedCandidates observes pool sizes
without changing ranking. compare_decomposition uses existing Hit/FullEvidence/MRR
logic, records timing separately, checks simple results, and aggregates by expected
synthetic complexity and gold source-document count. For private inputs without
complexity annotations, both arms use B's effective planning classification.

The wrapper is not installed in the production API or service by this change.
An experimental caller may inject it before the existing generation service;
the original question and existing authority catalogue/selector must be retained.
Supply candidate_retriever=baseline.retriever and reranker=baseline.reranker to
share the existing encoder and avoid reranking per query. This is the wiring used
by the evaluator. The generation service must have neighbor expansion disabled.
last_diagnostics and last_contributions are sequential experiment state, not a
concurrent request logging API.

## Synthetic Measurement

Tracked fixtures contain 49 fictional chunks and 16 cases: four simple and twelve
multi-part. Fourteen are answerable; two are refusal controls, including one with
an answerable part and an unsupported part. Coverage includes same-document rules,
cross-document facts, exceptions, comparisons, technical/procedure combinations,
approval conditions, dates/versions, an 'and' inside a name, and duplicate intents.
Five answerable cases require multiple documents. Gold IDs were defined before
running the comparison and were not tuned afterward.

Both arms use the actual cached MiniLM dense model and reranker. B uses manually
authored synthetic plans, not a measured Llama planner. BM25/RRF depths stay fixed.
No generated answer accuracy or refusal rate is inferred from retrieval metrics.

| Scope | Arm | Hit@1 | Hit@3 | Hit@5 | Hit@10 | Full@5 | Full@10 | MRR@10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Overall (14 answerable) | A / B | 92.86% | 100% | 100% | 100% | 92.86% | 100% | 0.9643 |
| Simple (4) | A / B | 100% | 100% | 100% | 100% | 100% | 100% | 1.0000 |
| Multi-part (10 answerable) | A / B | 90% | 100% | 100% | 100% | 90% | 100% | 0.9500 |
| Multi-document (5) | A / B | 100% | 100% | 100% | 100% | 100% | 100% | 1.0000 |
| Single-document (9) | A / B | 88.89% | 100% | 100% | 100% | 88.89% | 100% | 0.9444 |
| Unanswerable (2) | A / B | N/A | N/A | N/A | N/A | N/A | N/A | N/A |

FullEvidence@5 and @10: zero improved and zero regressed cases. All four simple
Top-10 result lists matched exactly. Subquestion evidence coverage@10 was 100% in
both arms over 26 known answerable intent groups. The unavailable intent groups
are excluded from that denominator; finding an answerable part never labels the
whole unanswerable question answerable. Complete multi-part coverage@10 was 100%
in both arms over ten fully answerable multi-part cases. Private benchmarks without
intent annotations report those coverage metrics as N/A, not invented labels.

| Measurement | A: disabled | B: scripted decomposition |
| --- | ---: | ---: |
| Mean planning latency | 0 ms | 0.368 ms |
| Mean retrieval latency | 477.143 ms | 680.652 ms |
| Mean total planning + retrieval | 477.178 ms | 681.074 ms |
| Mean candidate count | 20 | 26.4375 |
| Maximum candidate count | 20 | 38 (cap 40) |
| Duplicate occurrences removed across query lists | 0 | 397 |
| Duplicate results returned | 0 | 0 |
| Planning fallback count | 0 | 0 |

Mean added latency was 203.896 ms on this shared CPU machine. Timings exclude model
load/index build and downstream authority/generation time. Planning time here is
scripted validation cost; real Ollama planning latency is unmeasured and may dominate.
An initial run before adding the document-scope breakdown produced identical
retrieval metrics with about 166 ms added latency. Timings are not isolated hardware
benchmarks. The fixtures already saturate baseline Top-10 coverage and cannot
demonstrate improvement there. The controlled unit test where one query misses a
second document proves the merge mechanism, not empirical model-backed accuracy.

## Safety Limits and Verification

Synthetic tests cover simple-path identity, valid/capped/duplicate/invalid plans,
invented terms and missing scope, one-call local planning with injected transport,
balanced RRF, original-query retention, unchanged citation/table metadata,
boilerplate refill, authority before extraction, historical selection, conflicts,
wrong-identifier vetoes, scripted refusals, and output that cannot emit text fields.

Scripted refusal tests exercise two unavailable scenarios in both modes. They do
not establish real-model refusal recall. The unchanged verifier checks the selected
claims; it is not a general proof that every requested intent was answered. A model
could still select only the answerable portion of a partially unsupported question.
This experiment adds no automatic partial-answer fallback and no new acceptance rule.

Focused offline verification: **118 passed in 2.07 seconds**. The single full
offline run completed with **641 passed, 1 pre-existing xfailed, 0 failed in
295.69 seconds** (exit code zero). The known Windows WinError 5 pytest-current
temporary-directory cleanup warning appeared after successful completion. No
Ollama/private evaluation was part of these checks, and the full suite was not
rerun.

Files added: app/retrieval/query_planning.py, app/retrieval/decomposition.py,
app/evaluation/decomposition.py, scripts/evaluate_query_decomposition.py,
evaluation/examples/decomposition_benchmark.jsonl,
evaluation/examples/decomposition_chunks.jsonl,
tests/unit/test_query_decomposition.py and this report. The .gitignore change
only permits the two named synthetic fixtures. The user's pre-existing
docs/EVALUATION_RESULTS.md edit was preserved. No private/model artifacts are
tracked or staged, and no Git commit was created.

## Local Commands

Reproduce the synthetic comparison:

```powershell
# Run from the repository root.
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/evaluate_query_decomposition.py --synthetic --planner scripted --aggregate-only
```

Private metadata-only baseline/plumbing diagnostic, no planner or answer model:

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_query_decomposition.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --manual-boilerplate-review evaluation/private/boilerplate_review.csv `
  --planner disabled --limit 6 --metadata-only
```

This disabled command compares identical baseline paths. It cannot estimate the
benefit of decomposition. Private scripted plans are deliberately disallowed;
the evaluator never derives subquestions from gold labels.

Small model-backed PLANNING diagnostic for a later user-run experiment:

```powershell
$env:OLLAMA_TIMEOUT_SECONDS='300'
.\.venv\Scripts\python.exe scripts/evaluate_query_decomposition.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --manual-boilerplate-review evaluation/private/boilerplate_review.csv `
  --planner ollama --ollama-model llama3:8b-instruct-q4_K_M `
  --limit 6 --metadata-only
```

The limit takes the first six input records without selecting cases by private text.
Repeated --case-id options can select user-chosen IDs instead. There is at most one
planning request per selected case and no answer-generation request. Console output
contains only case/chunk IDs, controlled complexity labels, counts, timings and
aggregate metrics, including authoritative candidate counts. No question, subquestion,
answer, source filename, chunk text or raw exception is printed. All output is always
metadata-only; the explicit flag documents the user's intent. Neither private command
was executed during implementation. Production defaults remain unchanged. No commit.
