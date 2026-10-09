# Multilingual Retrieval Experiment

Run command examples from the repository root. The private benchmark, chunk JSONL,
and completed review CSV in the user-run examples are local prerequisites, not
shipped files. Download the required models before enabling offline mode.

## Scope

Dedicated opt-in retrieval-only CLI. Production dense/reranker defaults are unchanged.
No changes to generation, authority, grounding, relevance, extractive construction,
citation rules or the 0.65 threshold. Neighbor expansion is always OFF, including
when an unrelated service environment setting enables it. No Ollama is constructed
or called. No private documents/questions/results were inspected during development.

## Models and Setup

| Configuration | Dense | Reranker |
| --- | --- | --- |
| A | sentence-transformers/all-MiniLM-L6-v2 | cross-encoder/ms-marco-MiniLM-L-6-v2 |
| B | BAAI/bge-m3 | current MiniLM |
| C | current MiniLM | BAAI/bge-reranker-v2-m3 |
| D | BAAI/bge-m3 | BAAI/bge-reranker-v2-m3 |

Both BGE checkpoints work through the existing Sentence Transformers dependency;
FlagEmbedding and external inference/embedding APIs are not required. BGE-M3 uses
only its dense embedding representation here, not its sparse or multi-vector heads.
FAISS retains the existing L2-normalized inner-product indexing behavior.

Installed environment at inspection: sentence-transformers 5.1.1, transformers
4.57.6, torch 2.14.0, huggingface-hub 0.36.2 and optional psutil 7.2.2. No packages
were installed and no requirements files changed. Torch reports CPU-only execution.

Official model descriptions: [BGE-M3](https://huggingface.co/BAAI/bge-m3) and
[BGE reranker](https://huggingface.co/BAAI/bge-reranker-v2-m3).
Each large checkpoint is approximately 2.27 GB on disk, excluding tokenizers/cache
overhead. The official dense checkpoint is **pytorch_model.bin**, not
model.safetensors. The downloader handles both formats and verifies that a weight
file actually exists before reporting completion. Downloads are explicit and separate
from evaluation. Windows cache duplication can increase required disk space.

The user-provided local reranker weight was verified as readable and its SHA-256
matches the official file:
`d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286`.

Prepare trusted public model files only (no documents are sent):

```powershell
# Run from the repository root.
.\.venv\Scripts\python.exe scripts/download_multilingual_models.py
.\.venv\Scripts\python.exe scripts/download_multilingual_models.py --download --model BAAI/bge-m3
```

The default download/cache location is under ignored models/multilingual-cache,
with Xet staging under ignored models/multilingual-xet, avoiding the nearly-full
system-drive cache. For a missing reranker snapshot:

```powershell
.\.venv\Scripts\python.exe scripts/download_multilingual_models.py --download --model BAAI/bge-reranker-v2-m3
```

Complete manually downloaded folders models/bge-m3 and models/bge-reranker-v2-m3
are also supported without copying their weights. They must include config.json,
the weights and their tokenizer/model configuration files. Evaluation always uses
local_files_only=True and trust_remote_code=False, and never downloads weights.
Missing/incomplete models produce a controlled model_unavailable_offline reason;
load errors produce model_load_failed. Available A results can still be reported
when B/C/D are unavailable, with nonzero CLI exit status for a partial run. Missing
model results are not fabricated as zero accuracy.

## Fixed Pipeline

Every arm uses the same raw chunks and full BM25 corpus, retrieval depth 20,
RRF smoothing constant 60 and reranking candidate depth 20. Excluded boilerplate
is filtered/refilled through the existing CandidateFilteringRetriever before fusion,
not removed before indexing. Complete manual REMOVE/KEEP decisions use the existing
validation/binding logic. No authority or benchmark labels are modified; these are
raw retrieval metrics, not post-authority generation evidence metrics.

Rerankers emit single relevance logits; there is no probability/support threshold.
The experimental loader uses identity activation, a 512-token pair window and a
default batch size of four. MiniLM's existing default pair window is unchanged.
Dense models retain their native pooling and input windows. Very long texts can
still be truncated by model input windows; this is not a new chunking implementation.

## Tracked Synthetic Benchmark

evaluation/examples/multilingual_benchmark.jsonl contains 24 cases: six each for
English -> English, Arabic -> Arabic, English -> Arabic and Arabic -> English.
evaluation/examples/multilingual_chunks.jsonl contains 58 fictional evidence and
topic-related distractor chunks. The fixtures include paraphrased policy requests,
technical identifiers, mixed Latin/Arabic terminology, transliteration, numbers,
dates, negation and multi-chunk rules. No company content was used.

Only query normalization changes in the separate OFF/ON comparison: NFC Unicode
normalization, Arabic diacritic/tatweel removal and Alef-variant normalization.
No stemming, translation, synonym expansion or corpus rewriting. Digits, dates,
units, negation words and Latin technical identifiers remain intact. Indexes are
shared within an arm between OFF/ON so query normalization does not change corpus
statistics or document embeddings.

Language detection is a script heuristic, not a full linguistic classifier. Mixed
Arabic/Latin queries are reported as mixed; for direction grouping, Arabic-containing
prose is treated as Arabic. Gold evidence language is inferred locally from the
existing relevant chunk set; ambiguous multi-language sets are grouped separately.
Unanswerable cases remain outside Hit/MRR/FullEvidence denominators, with N/A
values if a group has no applicable cases. Labels are never rewritten.

Reproduce synthetic evaluation, sequential model pairs to bound resident memory:

```powershell
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/evaluate_multilingual_retrieval.py --synthetic --normalization both --aggregate-only
```

## Timing and Memory Interpretation

Index build and document embedding times are reported separately from model loading.
Query embedding, reranking and total retrieval mean latencies are measured around
actual local calls; total retrieval also includes BM25, filtering and RRF. P95 total
retrieval latency is reported. A fixed synthetic warmup is excluded. There is one
measured pass per normalization arm; timings are approximate on this shared machine,
not isolated hardware benchmarks. Tensor bytes estimate model parameters only.
Sampled peak process RSS is sampled at query boundaries, not a true transient peak.
No claim of GPU performance or a memory-independent large-model deployment is made.

## Measured Synthetic Results

Actual local CPU runs on the same 24 cases and 58 chunks. Percentages below are
retrieval metrics, not answer accuracy. Each language direction has only six cases.
The normalized and unnormalized A/C runs produced identical aggregate and
per-direction metrics;
different timings between passes do not imply a normalization benefit.

| Arm | Direction | Hit@1 | Hit@3 | Hit@5 | Hit@10 | Full@5 | Full@10 | MRR@10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | English -> English | 100% | 100% | 100% | 100% | 100% | 100% | 1.0000 |
| A | Arabic -> Arabic | 16.67% | 16.67% | 33.33% | 66.67% | 33.33% | 50% | 0.2444 |
| A | English -> Arabic | 16.67% | 33.33% | 33.33% | 33.33% | 16.67% | 16.67% | 0.2222 |
| A | Arabic -> English | 0% | 0% | 0% | 0% | 0% | 0% | 0.0000 |
| A | Overall | 33.33% | 37.50% | 41.67% | 50% | 37.50% | 41.67% | 0.3667 |
| C | English -> English | 100% | 100% | 100% | 100% | 100% | 100% | 1.0000 |
| C | Arabic -> Arabic | 100% | 100% | 100% | 100% | 100% | 100% | 1.0000 |
| C | English -> Arabic | 33.33% | 33.33% | 33.33% | 33.33% | 16.67% | 16.67% | 0.3333 |
| C | Arabic -> English | 0% | 0% | 0% | 0% | 0% | 0% | 0.0000 |
| C | Overall | 58.33% | 58.33% | 58.33% | 58.33% | 54.17% | 54.17% | 0.5833 |

C improved Arabic ranking, with no measured English-only regression, but cannot
recover gold evidence absent from its fixed fused candidate pool. Its remaining
cross-language misses demonstrate that reranking alone does not solve retrieval.

A separate synthetic check of A/C's shared fused Top-20 candidate pool confirmed:
gold evidence was present for 6/6 English -> English, 6/6 Arabic -> Arabic,
2/6 English -> Arabic and 0/6 Arabic -> English cases. Complete gold sets were
present for 6/6, 6/6, 1/6 and 0/6 respectively. This local check used no reranker
and was not included in the reported pipeline latency measurements.

| Arm | Normalization | Query embedding ms | Reranking ms | Total mean ms | Total P95 ms |
| --- | --- | ---: | ---: | ---: | ---: |
| A | OFF | 23.23 | 350.67 | 374.70 | 591.96 |
| A | ON | 18.49 | 382.28 | 401.72 | 600.66 |
| C | OFF | 34.10 | 7189.44 | 7225.06 | 11865.05 |
| C | ON | 49.91 | 10699.07 | 10751.36 | 12022.05 |

A index build: 2.505 seconds, including 1.422 seconds embedding. C index build:
0.789 seconds, including 0.787 seconds embedding. Model load was 142.501 seconds
for A and 2.083 seconds for C; these were sequential cold/warm runs, not comparable
startup benchmarks. A sampled RSS was about 0.64 GB; C about 2.07 GB. Parameter
storage estimates: MiniLM dense/reranker each about 90.85 MB, BGE reranker 2.271 GB.
Windows memory mapping and shared pages mean RSS need not equal tensor bytes.


B/D results with normalization OFF:

| Arm | Direction | Hit@1 | Hit@3 | Hit@5 | Hit@10 | Full@5 | Full@10 | MRR@10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B | Arabic -> Arabic | 16.67% | 16.67% | 50.00% | 100.00% | 33.33% | 100.00% | 0.3210 |
| B | Arabic -> English | 0.00% | 0.00% | 0.00% | 16.67% | 0.00% | 16.67% | 0.0185 |
| B | English -> Arabic | 16.67% | 33.33% | 83.33% | 100.00% | 50.00% | 100.00% | 0.3500 |
| B | English -> English | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 1.0000 |
| B | Overall | 33.33% | 37.50% | 58.33% | 79.17% | 45.83% | 79.17% | 0.4224 |
| D | Arabic -> Arabic | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 1.0000 |
| D | Arabic -> English | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 1.0000 |
| D | English -> Arabic | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 1.0000 |
| D | English -> English | 83.33% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.9167 |
| D | Overall | 95.83% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.9792 |

Normalization ON left D unchanged. B's Hit@K and FullEvidence@5 stayed unchanged,
but FullEvidence@10 fell from 79.17% to 75.00% (Arabic -> English: 16.67% to 0%).
B's MRR@10 changed from 0.4224 to 0.4240 (Arabic -> Arabic: 0.3210 to 0.3294;
Arabic -> English: 0.0185 to 0.0167); other directions were unchanged.
There is no demonstrated reason to recommend normalization for this set.

| Arm | Normalization | Query embedding ms | Reranking ms | Total mean ms | Total P95 ms |
| --- | --- | ---: | ---: | ---: | ---: |
| B | OFF | 593.60 | 1049.39 | 1645.39 | 1997.15 |
| B | ON | 587.42 | 995.58 | 1585.43 | 2113.24 |
| D | OFF | 592.31 | 10557.69 | 11152.18 | 12523.70 |
| D | ON | 578.28 | 10293.92 | 10874.48 | 12212.78 |

B index build: 20.996 seconds, including 20.863 seconds embedding; load 33.837
seconds. D index build: 21.146 seconds, including 21.142 seconds embedding; load
6.425 seconds. B sampled RSS was about 2.07 GB; D about 3.50 GB. Dense BGE parameter
storage is 2.271 GB; the two BGE models together are about 4.542 GB. Both large
checkpoints successfully loaded and ran locally. No new package was installed.

## Interpretation and Recommendation

Multilingual dense retrieval helped candidate coverage: B increased Hit@10 from
50% to 79.17% and FullEvidence@10 from 41.67% to 79.17%, but the English-trained
reranker left Arabic/cross-language evidence low in the final ranks. Multilingual
reranking alone improved Arabic -> Arabic Hit@1 from 16.67% to 100%, but C still
missed all Arabic -> English cases at Top-10. Both multilingual components were
needed for the strongest early-rank cross-language performance on these fixtures.

D reached overall Hit@1 95.83%, Hit@3/5/10 100%, FullEvidence@5/10 100% and MRR@10
0.9792. However, English -> English Hit@1 dropped from 100% to 83.33%: one of six
cases moved to rank two. Mean CPU query latency increased from about 0.375 seconds
for A to 11.152 seconds for D. This is a real English early-rank regression and a
substantial local resource cost, not an unqualified improvement.

Keep current production defaults. D is a promising opt-in research arm for Arabic
and cross-language coverage, but this small synthetic benchmark does not justify
production promotion, especially on this CPU-only machine. B has lower latency
than C/D but does not resolve Arabic -> English early-rank retrieval. No private
benchmark was run and no labels were tuned. Fixed-depth RRF can suppress candidates
present in only one retriever; that behavior is deliberately unchanged here.

Other limitations: six cases per direction, one synthetic corpus, no held-out
real-document claim, script-based language detection, model window truncation,
non-isolated sequential timings, and sampled rather than true peak memory.
Windows cache symlink support was unavailable during download, so caching may
consume extra disk. The nearly-full system drive remains an unrelated local warning.


## Verification

Focused offline tests: **67 passed in 17.48 seconds**, covering multilingual
adapters/configuration, baseline preservation, Arabic/mixed queries, normalization,
single-logit reranker handling, offline failures, safe output, existing fusion,
dense/reranking, post-retrieval boilerplate and manual review behavior.

One complete offline pytest run: **597 passed, 1 pre-existing xfailed, 0 failed in
333.45 seconds**. Both runs exited successfully. The known Windows WinError 5
pytest-current temporary-directory cleanup warning occurred at process exit;
it is not a failed assertion. No unrelated cache cleanup or permission change
was attempted. All four model-backed synthetic configurations completed for both
normalization modes. No private evaluation or Ollama inference was performed.

This phase added app/retrieval/multilingual.py, app/evaluation/multilingual.py,
scripts/evaluate_multilingual_retrieval.py, scripts/download_multilingual_models.py,
the two multilingual synthetic JSONL fixtures, tests/unit/test_multilingual_retrieval.py
and this document. The only newly edited existing file is .gitignore (two fixture
allowlist entries). Pre-existing neighbor/boilerplate changes and the user's
docs/EVALUATION_RESULTS.md changes were preserved. Global git diff --check still
reports that existing report's extra blank line at EOF; it was not edited here.
No model weights, generated private data or changes were committed.

## Private-Safe User-Run Comparison

No ingestion, PDF reads, Docling, OCR, neighbor expansion or generation. The CLI
reads pre-ingested chunks/benchmark internally only when the user runs it locally.
Output cases contain exactly case ID, detected query language, chunk IDs and retrieval
metrics; aggregate-only hides case rows. No questions, answers, expected terms,
notes, contexts, filenames, absolute paths or environment secrets are serialized.
Argument errors and exceptions are sanitized without echoing their input.

```powershell
# Run from the repository root.
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/evaluate_multilingual_retrieval.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --manual-boilerplate-review evaluation/private/boilerplate_review.csv `
  --configuration A --configuration B --configuration C --configuration D `
  --normalization both --aggregate-only
```

For the unchanged available baseline only, use --configuration A. All weights,
cache/staging files and generated private artifacts remain outside Git. Only the
two explicit synthetic JSONL filenames are newly exempted from .gitignore. No commit.
