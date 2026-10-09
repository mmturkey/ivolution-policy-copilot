# Local Private Boilerplate Review

Run commands from the repository root. The example chunk JSONL and benchmark are
user-supplied local inputs; the CSV and audit report are generated locally. None
of these private files ship with the repository.

The CSV contains complete chunk text and must remain private. It is Git-ignored;
the exporter also checks that its output is inside `evaluation/private`, ignored,
and untracked. It refuses to overwrite an existing review. No review text is
printed to console. No service receives document content.

## Export

```powershell
# Run from the repository root.
.\.venv\Scripts\python.exe scripts/export_boilerplate_review.py `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --output evaluation/private/boilerplate_review.csv
```

Only chunks excluded by the current filter are exported. This includes any
content-based Arabic exclusions outside the final three chunks. All requested
columns are included and `manual_decision` starts blank. Export prints a count only;
the row count depends on your local inputs.

Personally inspect the local CSV and edit ONLY `manual_decision`:

- `REMOVE`: exclude this chunk from evaluation candidates, not from the raw indexes.
- `KEEP`: retain this chunk, overriding automatic or existing exclusion flags.
- Blank: validation and evaluation stop; no decision is inferred.

Use uppercase values. Surrounding whitespace in decisions is ignored. All other
cells must remain unchanged. The CSV uses UTF-8 with a BOM, standard quoting, and
multiline fields. Import spreadsheet columns as TEXT to avoid automatic conversion
of IDs/dates and execution of formula-like source text. Full text is intentionally
preserved, not escaped or shortened. Do not commit, upload, or share this CSV.

## Validate All Decisions

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_manual_boilerplate_review.py `
  --review-file evaluation/private/boilerplate_review.csv `
  --chunks-file evaluation/private/real_chunks.jsonl
```

To check a known row count, optionally add `--expected-count` with the count returned
by your export. Validation checks the schema, unique IDs, allowed decisions, absence
of blanks, and binding to the current candidate contents/metadata. It prints only
controlled status/reason labels and aggregate counts. It performs no retrieval,
benchmark evaluation, OCR, or generation. A changed filter/input or edited content
requires a fresh export under a new ignored private CSV name; do not overwrite an
existing decision file.

## Retrieval-Only Evaluation

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe scripts/evaluate_benchmark.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --mode retrieval --skip-generation `
  --manual-boilerplate-review evaluation/private/boilerplate_review.csv
```

Manual review is mutually exclusive with `--filter-boilerplate`, requires existing
chunks, and is restricted to retrieval-only evaluation. Raw chunks and files are
unchanged. By default both indexes include ALL chunks. Candidate wrappers exclude
ONLY `REMOVE` records and refill before RRF/reranking; `KEEP` and other records remain
eligible. The summary includes `raw_chunk_count`,
`manually_removed_count`, `manually_kept_count`, and `indexed_chunk_count`.
It also retains the existing aggregate retrieval metrics and ignored detailed-result
output behavior. Do not share or commit detailed private results.

The default `--boilerplate-filter-stage post-retrieval` preserves BM25 corpus
statistics. For comparison only, use `--boilerplate-filter-stage pre-index` to
reproduce the earlier index-removal experiment. Validation reports full indexed
count and the separate `retrieval_eligible_chunk_count`; it does not build indexes.

No IDs are hardcoded into production. No generation, grounding, authority,
relevance, or threshold behavior is changed. Synthetic focused validation passed
85 tests; no private review file or benchmark was accessed during implementation.

## Metadata-Only Gold Evidence Audit

```powershell
.\.venv\Scripts\python.exe scripts/audit_boilerplate_gold.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --output evaluation/private/boilerplate_gold_audit.txt
```

This compares gold IDs against the CURRENT automatic filter, not manual decisions.
Console and the ignored private TXT contain identical JSONL metadata: case ID,
required/acceptable overlap type, overlapping chunk IDs, and overlap count, followed
by aggregate counts. Gold aggregates count unique chunk IDs separately per type;
affected cases are unique across both types. No question, answer, chunk text,
filenames, or paths are printed or stored in the report. Benchmark labels and chunk
inputs are never changed. Missing gold IDs cause a sanitized failure rather than
an incomplete audit. Existing output is not overwritten; use a new ignored private
TXT filename for another run. No Ollama, retrieval, or benchmark execution occurs.

Synthetic audit/filter verification passed 49 focused tests. No private audit input
was accessed during implementation; the real report is created when you run locally.
