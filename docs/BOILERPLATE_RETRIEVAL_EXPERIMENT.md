# Opt-in Footer Retrieval Experiment

Run command examples from the repository root. Private benchmark/chunk inputs and
manual-review CSVs referenced below must be prepared locally and do not ship with
the repository. Offline retrieval commands require populated model caches.

## Post-Retrieval Revision

The enabled experiment now defaults to post-retrieval filtering with refill.
BM25/dense constructors retain every supplied chunk, regardless of annotations.
The benchmark places candidate wrappers around both retrievers BEFORE RRF and
reranking. Each wrapper removes flagged IDs, deduplicates, and requests deeper
ranked prefixes until it has the requested valid count or the corpus is exhausted.
Accepted results retain their score, chunk ID, text, and metadata; only rank is
renumbered for the compact candidate list. RRF/reranking logic is unchanged.
Therefore excluded candidates never reach the enabled pipeline's reranker,
evidence selector, or generation context. Generation/grounding/authority/relevance
code and threshold 0.65 remain unchanged. Automatic filtering is still opt-in.

`--boilerplate-filter-stage post-retrieval` is the enabled default. `pre-index` is
retained ONLY for explicit evaluation comparisons; the evaluator materializes a
smaller list before building indexes in that mode. Baseline uses no wrappers and
no removals. The table below uses the current structural synthetic fixtures,
not the older phrase-based corpus later in this document.

Ten identical synthetic questions, 35 retained raw chunks, 17 known-noise chunks.
Index counts: baseline 35, pre-index 18, post-retrieval 35. Known noise still indexed
post-retrieval is 17, but zero noise reached final Top-10 results in all four
filtered pipelines. Synthetic accidental substantive exclusions were zero; this
does not remove the known short-uncontextualized-sentence classifier risk.

Hit columns give @1/@3/@5/@10 (%); Full gives @5/@10 (%). Counts sum per-retriever,
per-question events: the same ID can contribute in both BM25 and dense or across
questions, but is counted only once within one wrapper search, including refill.
`Refilled` counts valid results beyond the initial raw Top-K prefix. Pre-index
removes 17 indexed records but has zero query-time removal/refill events.

| Variant | Retriever | Hit | Full | MRR@10 | Removed | Refilled | Mean/p95 latency (ms) |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| Baseline | BM25 | 70/90/90/90 | 90/90 | 0.800000 | 0 | 0 | 0.109/0.129 |
| Pre-index | BM25 | 70/90/90/90 | 90/90 | 0.800000 | 0 | 0 | 0.092/0.109 |
| Post-retrieval | BM25 | 70/90/90/90 | 90/90 | 0.800000 | 41 | 19 | 0.227/0.265 |
| Baseline | Dense | 40/100/100/100 | 100/100 | 0.683333 | 0 | 0 | 7.746/9.996 |
| Pre-index | Dense | 40/100/100/100 | 100/100 | 0.683333 | 0 | 0 | 7.502/8.544 |
| Post-retrieval | Dense | 40/100/100/100 | 100/100 | 0.683333 | 18 | 9 | 11.192/28.038 |
| Baseline | RRF | 70/100/100/100 | 100/100 | 0.850000 | 0 | 0 | 7.525/9.174 |
| Pre-index | RRF | 70/100/100/100 | 100/100 | 0.850000 | 0 | 0 | 7.996/8.962 |
| Post-retrieval | RRF | 70/100/100/100 | 100/100 | 0.850000 | 323 | 82 | 15.251/18.670 |
| Baseline | RRF + reranker | 50/100/100/100 | 100/100 | 0.750000 | 0 | 0 | 133.094/163.063 |
| Pre-index | RRF + reranker | 50/100/100/100 | 100/100 | 0.750000 | 0 | 0 | 135.216/148.060 |
| Post-retrieval | RRF + reranker | 50/100/100/100 | 100/100 | 0.750000 | 323 | 82 | 143.879/158.065 |

Measured offline using shared cached MiniLM embedding/cross-encoder instances.
Model loading: 5.44 s. Index building, baseline/pre/post: 240.47/101.79/196.84 ms.
Annotation: 0.86 ms. One warm query pass per configuration; cache/order effects
confound timing comparisons. No measured Hit/Full/MRR improvements in this run.
The small synthetic corpus does not reproduce or validate the private ranking
regression. Preserving corpus statistics does NOT preserve fused rankings after
candidate removal: valid rank positions and the fused candidate pool still change.
Refill can add query encoding/search overhead and returns fewer candidates when
too few valid chunks remain. Existing Latin-only BM25 Arabic limitations remain.

### Private Retrieval-Only A/B

Verification: 133 focused tests passed in 2.41 seconds. One complete offline
pytest run passed 521 tests with 1 expected failure and no failures in 91.04 seconds.
The known Windows temp-directory cleanup warning occurred after completion;
pytest returned exit code 0. No private input, Ollama, or private benchmark was run.

Run locally yourself to compare the earlier and new paths using the SAME manual
decisions. No Ollama calls; stdout contains aggregate metrics/counts only.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
foreach ($stage in @('pre-index', 'post-retrieval')) {
  .\.venv\Scripts\python.exe scripts/evaluate_benchmark.py `
    --benchmark evaluation/private/benchmark.jsonl `
    --chunks-file evaluation/private/real_chunks.jsonl `
    --manual-boilerplate-review evaluation/private/boilerplate_review.csv `
    --mode retrieval --skip-generation --retrieval-config rrf_rerank `
    --boilerplate-filter-stage $stage
  if ($LASTEXITCODE -ne 0) { break }
}
```

Omit both filtering options for the unfiltered baseline. The existing ignored
detailed-result output behavior is unchanged. Never commit or share private files.

## Structural Revision

The English rule now requires ALL of: final-three position, text content, no table
or pipe content, no authority/metadata-only content, no meaningful header context,
exactly one nonblank line, at most 80 characters, and at most 12 Unicode words.
No footer phrase or repetition is required. Any alphabetic section-path heading,
Markdown heading, or explicit header-only flag is conservatively meaningful context.
Labeled/structured authority metadata and explicit version/replacement markers are
protected. Arabic/mixed-Arabic remains content-based; unknown languages are retained.
The feature is still disabled by default. Raw ingestion records remain unchanged.

Important limitation: a short legitimate sentence without any context/protection
can satisfy the structural rule and be excluded. Synthetic tests explicitly show
this risk; it must not be described as semantically safe or enabled universally.
The fixture now uses invented single-line imprints with no inherited section context.
The historical phrase-based A/B measurements below predate this revision and used
different fixtures; they are NOT measurements of the revised structural filter.

Revision verification: 118 focused tests passed in 0.63 seconds. One full offline
pytest run passed 485 tests with 1 expected failure and no failures in 92.97 seconds.
The known Windows temp-directory cleanup warning occurred afterward; exit code was 0.
No private chunks, PDFs, benchmark, or Ollama were accessed for this revision.

## Scope And Defaults

Automatic detection is disabled by default. Enable it only for an explicit
benchmark experiment with `--filter-boilerplate`. No generation, grounding,
authority, relevance, or threshold settings were changed.

`mark_boilerplate()` returns the complete chunk list. It adds boolean
`retrieval_excluded` and a controlled `retrieval_exclusion_reason` to proven
footer candidates without changing input records. The benchmark marks a local
in-memory copy; it does not overwrite an ingestion JSONL file. Both index builders
previously omitted explicitly flagged chunks before tokenization/embedding; the
post-retrieval revision above replaces that behavior. Existing ingestion
output and the complete authority catalogue remain available unchanged. RRF and
reranking algorithms are unchanged.

## Historical Phrase-Based Detection (Superseded For English)

- Group by original source path and filename; use positive unique `chunk_index`
  ordinals when available, otherwise preserve the supplied ingestion order.
- For English documents, consider only the final three chunks AND require content
  proof. English is inferred from Latin-only alphabetic content or explicit
  English language metadata, unless Arabic is present.
- Arabic script or Arabic language metadata makes the document content-only,
  including mixed Arabic/English documents. No filename IDs or private phrases
  are hardcoded. Arabic substantive tail chunks are not positional candidates.
- Every nonempty line must fully match the generic footer allowlist: page numbering,
  confidentiality/internal-use markers, rights/copyright notices, labeled email or
  website contacts, or bare document-control/revision/uncontrolled-copy markers.
  Arabic confidentiality, internal-use, rights, and page-number markers are included.
- Structured tables, non-text chunks, pipe-delimited text, structured document
  metadata, and labeled authority metadata are protected. A mixed footer/rule
  chunk is retained. Repetition, shortness, and EOF position are never sufficient.
- English exclusions have reason `tail_boilerplate`; Arabic/content-only exclusions
  have reason `content_boilerplate`. Existing explicit exclusions are respected;
  only a literal boolean `True` excludes a chunk.

This is a deliberately narrow allowlist, not a universal boilerplate classifier.
Unknown footer phrases, OCR-damaged footers, and footers combined with headings
may remain indexed. Callers without ordinals must supply ingestion order.

## Historical Synthetic A/B Results

Measured offline with the existing local MiniLM embedding and cross-encoder models,
reused between configurations. Ten identical gold-labeled questions, including one
multi-evidence question and one Arabic question; 35 invented chunks. No PDFs,
private documents, Ollama, or external inference services were used.

| Measure | Baseline | Filtered |
| --- | ---: | ---: |
| Raw retained chunks | 35 | 35 |
| Indexed chunks | 35 | 18 |
| Known noise indexed | 17 | 0 |
| Known noise removed | 0% | 100% |
| Accidental substantive exclusions | 0 | 0 |
| Index build time, models already loaded | 250.88 ms | 111.58 ms |
| Annotation time | 0 ms | 0.49 ms |

Hit columns below give @1 / @3 / @5 / @10. Full-evidence columns give @5 / @10.

| Retriever | Baseline Hit (%) | Filtered Hit (%) | Baseline Full (%) | Filtered Full (%) |
| --- | --- | --- | --- | --- |
| BM25 | 70 / 90 / 90 / 90 | 70 / 90 / 90 / 90 | 90 / 90 | 90 / 90 |
| Dense | 40 / 80 / 100 / 100 | 40 / 100 / 100 / 100 | 100 / 100 | 100 / 100 |
| RRF | 50 / 100 / 100 / 100 | 70 / 100 / 100 / 100 | 100 / 100 | 100 / 100 |
| RRF + reranker | 50 / 100 / 100 / 100 | 50 / 100 / 100 / 100 | 100 / 100 | 100 / 100 |

| Retriever | Baseline mean / p95 latency (ms) | Filtered mean / p95 latency (ms) | Noise fraction in Top-10, baseline / filtered |
| --- | --- | --- | --- |
| BM25 | 0.124 / 0.163 | 0.093 / 0.117 | 58.89% / 0% |
| Dense | 7.458 / 9.424 | 7.651 / 9.586 | 49% / 0% |
| RRF | 8.071 / 10.363 | 7.906 / 9.537 | 55% / 0% |
| RRF + reranker | 121.330 / 219.643 | 137.405 / 152.478 | 47% / 0% |

Shared model loading took 6.85 seconds, excluded from index timings. The baseline
build occurred first, so first-use/cache effects confound indexing speed comparisons.
This was one warm query pass, not a robust latency benchmark. Reranking mean latency
increased despite fewer indexed chunks; do not claim universal speed improvements.
Noise fractions use returned slots, so BM25's empty Arabic results have no slots.

The existing BM25 tokenizer is Latin-only and fails the Arabic synthetic query.
The existing dense encoder is not a dedicated multilingual model. Neither was
changed. Synthetic recall gains and zero synthetic false exclusions do not establish
private-corpus safety or justify enabling the filter in production.

## Run Locally

Verification: the focused filter, BM25, dense, benchmark, and authority suite passed
83 tests. One complete offline pytest run passed 450 tests with 1 expected failure
and no failures in 90.30 seconds. The known Windows `pytest-current` temp-directory
cleanup warning appeared at interpreter exit; pytest still returned exit code 0.

Synthetic-only A/B, requiring the existing cached models:

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_boilerplate.py
```

The runner enforces offline model loading and prints aggregate results only.

For an opt-in private retrieval-only run, execute locally yourself:

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe scripts/evaluate_benchmark.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --mode retrieval --skip-generation --filter-boilerplate
```

The benchmark prints aggregate metrics and indexing counts only. Detailed local
results retain the existing ignored output-directory behavior; do not share or
commit those files. Omit `--filter-boilerplate` for the default baseline.
