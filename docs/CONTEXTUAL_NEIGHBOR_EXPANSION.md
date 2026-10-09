# Opt-In Contextual Neighbor Expansion

Run command examples from the repository root. The private benchmark, chunk JSONL,
and completed manual-review CSV referenced below are user-supplied local inputs;
none ship with the repository. Provision model caches before enabling offline mode.

## Placement and Invariants

Hybrid retrieval -> optional post-retrieval boilerplate filtering/refill -> existing
authority/version resolution -> top-ranked seeds -> bounded neighbors + non-seed merge
-> chunk and statement deduplication
-> existing statement cross-encoder ranking -> compact evidence pack -> existing
extractive evidence-ID selection -> unchanged deterministic construction and verification.

Default is **disabled**. No changes to retrieval indexes, BM25 statistics, fusion,
generation mode, the veto-only relevance guard, lexical threshold 0.65, semantic
acceptance, authority resolution, or citation validation rules. The selector borrows
the retrieval reranker's existing model; expansion does not load any model.

## Algorithm

- Identify the same document by source path plus filename. Use ingestion's positive
  chunk_index, or the trailing numeric chunk ID as a fallback. Ambiguous/missing
  order disables expansion for that document instead of guessing.
- Defensively recheck seed authority using the existing catalogue and evidence
  eligibility rules. Current and historically applicable versions use the same
  existing resolver, without introducing a new version-selection rule.
- Choose the first four eligible unique candidates by retrieval rank, with chunk ID
  as a deterministic tie-breaker. Do not compare incompatible raw retrieval scores.
  The original authoritative pool and raw indexed chunks remain unmodified.
- Merge a bounded high-ranked non-seed prefix (default eight). Reserve seeds and
  that prefix before filling remaining slots with neighbor proposals. Under a
  tight cap, the non-seed prefix gets at most half the slots remaining after seeds,
  leaving room for local context. With neighbor search disabled it can use all
  remaining slots. Omitted candidates are counted, not removed from raw data/indexes.
- Default: preceding chunk + seed + following chunk. Never more than two added
  neighbors per seed. If one side is unsuitable, prefer the second chunk on the
  available side, then bounded search on the other allowed side.
- Every neighbor must pass the existing authority/evidence checks. REMOVE flags
  and explicitly excluded IDs are checked before any neighbor is considered.
  KEEP decisions remain eligible. No private IDs are embedded in production code.
- Metadata-only and header-only neighbors are not standalone answer facts. Use
  existing cleaned authority views for mixed metadata/factual chunks; do not
  reintroduce their raw metadata. Preserve existing section labels on factual chunks.
- Require the same normalized section. Cross-section table continuations require
  the same structured table self_ref and identical nonempty headers. Unrelated
  tables and different-section headings stop search on that side.
- Deduplicate overlapping chunks by original ID; preserve document order within
  first-seed document order, followed by retained non-seed documents. Reserve budget
  for seeds and the non-seed prefix before allocating neighbors.
- Deduplicate exactly matching whitespace-normalized statements only within the
  same document, section, evidence kind and table identity. Keep the first original
  citation identity. No fuzzy or cross-document statement merging.
- Existing conflict analysis sees expanded context before the compact pack. The
  unchanged verifier sees selected-only original-ID chunk views, not the raw pool.

No new LLM call is added. Cross-encoder scores are relevance rankings only, not
entailment, probabilities or acceptance thresholds. IDs, page lists, sections and
structured table metadata remain attached to evidence.

## Configuration

CLI flag: --neighbor-expansion. Bounds default to:

| CLI Option | Environment Setting | Default |
| --- | --- | --- |
| --neighbor-expansion | RAG_NEIGHBOR_EXPANSION_ENABLED | false |
| --neighbor-seed-count | RAG_NEIGHBOR_SEED_COUNT | 4 |
| --neighbor-non-seed-count | RAG_NEIGHBOR_NON_SEED_COUNT | 8 |
| --neighbor-chunks-before | RAG_NEIGHBOR_CHUNKS_BEFORE | 1 |
| --neighbor-chunks-after | RAG_NEIGHBOR_CHUNKS_AFTER | 1 |
| --max-neighbor-search-distance | RAG_MAX_NEIGHBOR_SEARCH_DISTANCE | 2 |
| --max-expanded-chunks-total | RAG_MAX_EXPANDED_CHUNKS_TOTAL | 24 |

Before/after must be nonnegative and sum to at most two. Search distance is bounded
to 1-4 chunk ordinals; global budget is 1-64. Seed count is 1-64 (three to five
recommended for this experiment); non-seed count is 0-64. Existing API contracts and Docker
defaults remain unchanged. Environment settings are read when the service starts;
the neighbor catalogue is built with its ingestion state.

## Current Three-Arm Measurement

Eleven controlled synthetic cases, identical input rankings for all arms, three
warm passes with the existing local cross-encoder. Two pools contain 12 candidates;
nine fill the 24-chunk cap to test candidate-budget pressure. Includes split facts,
exceptions, conditions, fallback, overlap, tables, boundary/boilerplate protection,
already-retrieved neighbors and a complementary fifth-ranked payroll document.
The 24-candidate cases are cap-stress fixtures, not an assertion about the private
diagnostic's approximately 12-candidate pool.

A: no expansion. B: previous expand-all behavior, reproduced with seed count 64
and non-seed count zero (all fixture pools fit within the original 24 cap).
C: four seeds plus up to eight non-seeds, global cap 24. Authority, section, version,
table and exclusion checks are identical in B and C. Ranking uses one shared model,
the unchanged six-statement selector and no Ollama. Arm order rotates between passes.

| Metric | A: None | B: All | C: Top Seeds |
| --- | ---: | ---: | ---: |
| Novel neighbors per 11-case pass | 0 | 3 | 14 |
| Novel required/gold neighbors per pass | 0 | 2 | 13 |
| Candidate evidence-unit recall (macro) | 56.06% | 65.15% | 100% |
| Compact-pack evidence-unit recall (macro) | 56.06% | 65.15% | 100% |
| Complete evidence packs | 18.18% | 36.36% | 100% |
| Mean candidate chunk count | 21.82 | 22.09 | 13.27 |
| Statement candidates per pass | 240 | 242 | 145 |
| Duplicate chunk proposals per pass | 0 | 8 | 8 |
| Duplicate proposal rate before deduplication | 0% | 3.05% | 5.19% |
| Duplicate chunks after deduplication | 0 | 0 | 0 |
| Removed duplicate statements per pass | 0 | 1 | 1 |
| Mean selector time | 58.80 ms | 62.50 ms | 39.42 ms |
| P95 selector time | 78.29 ms | 79.85 ms | 50.68 ms |
| Mean expansion time | 0 ms | 4.97 ms | 4.63 ms |
| Mean total preparation time | 60.44 ms | 69.06 ms | 45.64 ms |

C retains genuinely unseen useful neighbors in these fixtures. Lower mean total
latency reflects fewer statement candidates: 14.80 ms below A and 23.42 ms below B.
Timing excludes model load, retrieval and generation; selector timing includes
statement extraction/deduplication/ranking, total timing also includes authority
resolution and expansion. This is not a private accuracy/completeness gain.

Novel additions are counted against the **entire** eligible input candidate pool,
not just the chosen seeds. Rediscovered IDs are counted separately. The private
diagnostic may still show zero novel neighbors if all valid nearby content is
already retrieved, or section/version/exclusion boundaries block it; a smaller seed
set cannot manufacture missing context or relax safety checks.

Revision files: app/retrieval/neighbors.py, app/config.py,
app/services/rag_service.py (configuration wiring only), app/evaluation/neighbors.py,
app/evaluation/synthetic_neighbors.py, scripts/evaluate_neighbor_expansion.py,
new tests/unit/test_neighbor_seed_selection.py and this document. No new edits to
generation, grounding, authority, relevance or existing acceptance thresholds.
Existing boilerplate changes and the user's evaluation report are preserved.

## Current Revision Test Results

Focused: **208 passed in 2.75 seconds**. Exactly one full offline run:
**571 passed, 0 failed, 1 existing expected failure in 80.91 seconds**, exit code zero.
The known Windows pytest-current cleanup warning (WinError 5) occurred after tests
completed. No private inputs, Ollama calls or private benchmarks were used. No commit.
The prior phase's test results below are historical, not this revision's outcome.

## Original A/B Measurement

Historical narrow-seed measurement from the preceding implementation phase;
the current runner produces the three-arm comparison above.

Ten synthetic controlled-seed cases: split facts, following exceptions, preceding
conditions, forward/backward fallback, overlapping seeds, table continuation,
section boundary, excluded footer and repeated statements. Both arms receive
exactly the same deterministic seed rankings. This is a context-completeness study,
**not a hybrid retrieval quality benchmark or a private accuracy claim**.

Three measured passes, warm local cross-encoder/ms-marco-MiniLM-L-6-v2, shared
between arms. No Ollama and no private inputs. One-time model loading is excluded.
Selector timing includes extraction/deduplication and ranking. Total preparation
timing includes authority, expansion and selector work; it excludes retrieval and
generation. Arm order alternates by pass to reduce ordering bias.

| Metric | Baseline | Expansion |
| --- | ---: | ---: |
| Raw Hit@1/3/5/10 | 100% / 100% / 100% / 100% | unchanged |
| Raw FullEvidence@5/10 | 10% / 10% | unchanged |
| Raw MRR@10 | 1.0 | unchanged |
| Candidate evidence-unit recall (macro) | 50% | 100% |
| Compact-pack evidence-unit recall (macro) | 50% | 100% |
| Cases with complete required units in pack | 10% | 100% |
| Expanded context complete@5/10, document order | 10% / 10% | 100% / 100% |
| Added chunks per 10-case pass | 0 | 15 |
| Chunk duplicate rate before deduplication | 0% | 7.14% |
| Chunk duplicate rate after deduplication | 0% | 0% |
| Removed duplicate statements per pass | 0 | 1 |
| Statement candidates per pass | 11 | 25 |
| Mean selector time | 8.70 ms | 12.37 ms |
| P95 selector time | 11.34 ms | 16.28 ms |
| Mean expansion time | 0 ms | 0.27 ms |
| Mean total preparation time | 8.85 ms | 12.78 ms |

Measured additional mean preparation time: **3.94 ms per case**. Duplicate rate
uses all per-seed proposals as its denominator. Unit recall compares controlled
synthetic factual units; table units include headers. Context complete@K is measured
after expansion in document order, and must not be reported as raw retrieval gain.
Pack completeness is not generated-answer or citation completeness.

## Original Phase Test Results

Final focused suite: **273 passed in 2.68 seconds**. Covers synthetic neighbor
rules, authority-before-selection, historical versions, standalone metadata
protection, manual REMOVE/KEEP interaction, shared selector identity, neighbor
citations, privacy-safe diagnostics, unchanged extractive rules and API integration.

Exactly one full offline suite was run: **555 passed, 1 failed, 1 existing expected
failure in 86.77 seconds**. The sole failure was an existing test's exact diagnostic
field allowlist, which did not yet include the new safe IDs/counts/timing fields.
The allowlist was updated without changing production behavior, then verified in
the successful final focused run above. No second full run was made, honoring the
explicit one-full-run limit. Do not describe this as a final all-green full run.

The known Windows pytest temp-directory cleanup warning (WinError 5 on
pytest-current) occurred at process exit in both full and focused runs. Focused
exit code was zero. Global git diff --check reports an existing trailing blank
line in the user's docs/EVALUATION_RESULTS.md; that file was left untouched.

## Original Phase Files

This phase modifies app/config.py, app/generation/service.py,
app/generation/evidence.py, app/services/rag_service.py,
scripts/evaluate_benchmark.py and scripts/diagnose_generation.py. It adds
app/retrieval/neighbors.py, app/evaluation/neighbors.py,
app/evaluation/synthetic_neighbors.py, scripts/evaluate_neighbor_expansion.py,
tests/unit/test_neighbor_expansion.py and this document. The existing
tests/unit/test_generation_rewrite_repair.py diagnostic allowlist is updated.
Earlier boilerplate experiment changes and the user's evaluation report are
preserved. No commit, private evaluation or Ollama call was made.

Reproduce the current three-arm comparison locally:

```powershell
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/evaluate_neighbor_expansion.py --repeats 3
```

## Privacy-Safe User-Run Diagnostics

Neighbor diagnostics contain case IDs, original chunk IDs, added/skipped/deduplicated
counts and timing only. New fields report authoritative_candidate_count,
non_seed_retained_count, non_seed_omitted_count, merged_candidate_count and
neighbor_rediscovered_count (unique IDs found during neighbor search that already
exist in the eligible pool). neighbor_added_count means novel IDs actually retained.
No question, answer, source path, numeric policy value or evidence text is printed.
The command below performs retrieval, existing authority resolution and expansion
diagnostics only. --check authority does not construct or contact Ollama.
This command was **not** executed against private inputs during implementation.

```powershell
# Run from the repository root.
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/diagnose_generation.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --manual-boilerplate-review evaluation/private/boilerplate_review.csv `
  --check authority --retrieval-config rrf_rerank `
  --top-k 12 --neighbor-expansion `
  --neighbor-seed-count 4 --neighbor-non-seed-count 8 `
  --max-expanded-chunks-total 24
```

## Limitations

Adjacency is not semantic relatedness; added context may be irrelevant, displace
units from the six-statement pack, or expose a genuine conflict and increase refusal.
Conservative section boundaries may miss legitimate cross-section rules. Default
ordinal distance two cannot recover distant evidence. Already-missing table headers
are not inferred. Chunk-level page provenance is preserved but not made more granular.
No private accuracy, answer completeness or citation-completeness improvement has
been measured. Production default remains disabled pending local user evaluation.
