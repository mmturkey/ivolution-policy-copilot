# Privacy-Safe Tail Diagnostic

Run commands from the repository root. The example private chunk JSONL must be
created by local ingestion first; it does not ship with the repository.

This is an observational tool, not a filter. It now describes the revised English
structural filter, without changing generation, grounding, authority, or relevance.
It loads existing local JSONL records; it does not run Docling, OCR, models,
retrieval, generation, or a benchmark.

## Run Yourself Locally

```powershell
# Run from the repository root.
.\.venv\Scripts\python.exe scripts/diagnose_tail_chunks.py `
  --chunks-file evaluation/private/real_chunks.jsonl
```

Output is JSONL: one row for each document's final three chunks (or fewer for
short documents), then an aggregate row. Only source basenames, controlled
labels, booleans, and counts are emitted. No paths, chunk IDs, questions, answers,
text, matched phrases, metadata values, or exception details are printed.
Do not share the input file. Filenames are explicitly allowed in this diagnostic,
but can themselves be sensitive; keep any saved output local and outside Git.

## Interpretation

- `distance_from_document_end` is zero for the final chunk, then one and two.
- Positive unique `chunk_index` ordinals establish order. Otherwise input order
  is used and reported. `word_count` uses Unicode word boundaries, not an ML tokenizer.
- `detected_language` mirrors the existing filter's document-wide language/script
  checks; this requires script statistics from the complete document. All footer,
  repetition, line, length, and metadata/header diagnostics inspect tail chunks only.
- `generic_indicators_fired` includes broad, generic substring signals and repetition
  within the tail. These are observations, NOT evidence that a chunk is expendable.
- `current_filter_excluded` reuses the existing footer predicate with the current
  language rules for Arabic and the shared structural guards for English; existing
  explicit exclusions are also respected. No input is changed.
- `english_structural_candidate` reports complete structural eligibility; the
  aggregate counts these candidates separately from generic phrase signals.
- `meaningful_header_context` protects any alphabetic section-path heading,
  Markdown heading, or explicit header-only flag, including context not repeated
  verbatim inside chunk text. `header_context_present` remains the inline-heading check.
- `retention_reasons` reports controlled guards such as `unmatched_lines`,
  `authority_metadata`, `structured_table`, `non_text_content`, `pipe_delimited_text`,
  and `unknown_language`. `matching_footer_line_count` and `unmatched_line_count`
  distinguish a pure footer from a contextualized or mixed chunk without showing lines.
  English retention reasons now use structural guards instead: `authority_metadata`,
  `meaningful_header_context`, `not_single_nonblank_line`, `over_character_limit`,
  `over_word_limit`, `table_or_pipe_content`, and `non_text_content`. Unmatched footer
  lines are observational only for English, not reasons to retain or exclude it.
- `metadata_only`, `header_only`, and `header_context_present` are conservative
  diagnostic heuristics, not authorization to remove anything.
- `content_type` and existing exclusion reasons are mapped to allowlisted names;
  arbitrary values are never copied into output. Character/line counts are counts only.
- Callers can explicitly supply `diagnose_tail_chunks(chunks, known_arabic_documents=["synthetic-arabic.pdf"])`.
  Basenames are matched exactly, without case sensitivity; no corpus-specific IDs are embedded.
  The CLI uses the default empty override list and document-wide language detection.
  For configured basenames, `known_arabic_document` is true and
  `positional_exclusion_allowed` is always false. If the current detector nevertheless
  infers English, `positional_safety_warning` exposes that discrepancy without changing
  production decisions. Other Arabic/mixed documents also disallow positional exclusion.
- Aggregate counts include detected English/Arabic/unknown language tails, known-Arabic
  tails, candidates per indicator, excluded chunks, retained candidates and their guards,
  character-length buckets, and controlled content-type distributions. Reason counts
  can overlap because one retained chunk may fail multiple guards.

## Why Zero Exclusions Is Possible

This section explains the previous phrase-based result, not the revised English rule.

The previous filter requires every nonempty line to fully match a narrow allowlist.
A contextual heading, an OCR variation, extra punctuation, or mixed prose can make
the entire chunk fail. Tables/metadata/non-text guards and unknown language can also
retain candidates. Shortness, repetition, and EOF position alone never exclude content.

An aggregate showing zero exclusions proves that no records were excluded, not which guard
caused that outcome. The exact local-input cause is unconfirmed until this local
diagnostic's safe output is reviewed. No private input was inspected to develop it.

## Earlier Proposed Rules (Not Implemented As Described)

1. For diagnostic-confirmed header-plus-footer chunks, ignore only exact contextual
   section-heading lines when classifying the retrieval copy; still require every
   remaining line to be footer content and retain all table/authority safeguards.
2. Require multiple independent footer signals, high footer-line coverage, and
   cross-chunk repetition. Protect any unmatched substantive rule/condition/value
   line; do not replace this protection with a blanket coverage threshold.
3. Apply narrow formatting normalization (whitespace, punctuation, page-number
   separators) before generic full-line matching. Arabic remains content-only;
   no rule would remove its last chunks merely because of their position.

These proposals remain unimplemented as described. Instead, the separate opt-in
filter now uses the user-specified English structural rule. Arabic is still content-only.
No production behavior is changed by running this diagnostic.
