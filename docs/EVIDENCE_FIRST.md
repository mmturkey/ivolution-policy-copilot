# Evidence-First Generation

Generation now retrieves a deeper candidate pool (12 chunks by default), resolves
document authority and conflicts, then selects a compact pack of six statements.
The local cross-encoder ranks question/evidence relevance only. It is not a
grounding classifier and its scores never enter the final support decision.

## Flow

1. Existing BM25/dense/RRF/reranking produces the candidate pool. Ranking algorithms
   and model weights are unchanged.
2. The existing authority catalogue uses all available metadata, including chunks
   outside the retrieved pool. Unresolved conflicts stop before selection.
3. `extract_evidence_units` produces prose sentences, bullet/list items with their
   introduction, and structured table rows with column names. Known headings are
   not standalone evidence. Adjacent explicit qualifications stay attached.
4. `StatementEvidenceSelector` borrows the reranker's `scoring_model`. It performs
   one batched prediction over question/unit pairs. It never constructs an encoder.
5. Rank determines selection. Near ties within 0.25 raw-score units prefer less
   represented documents/chunks. There is no hard document quota or score cutoff.
   The pack contains at most six statements by default, at most eight if configured,
   and at most 6,000 statement characters. Overlong units are counted and omitted
   whole; no truncated assertion is passed as evidence.
6. `project_evidence` creates selected-only chunk views, retaining original chunk
   IDs, filenames, paths, pages and sections. Selected table metadata contains only
   selected rows. Input chunks are not mutated. A multi-page chunk retains its
   full original page list; the selector never invents sentence-level page precision.
7. Production generation uses [extractive evidence IDs](EXTRACTIVE_GENERATION.md).
   The model selects whole units; the backend returns their exact wording and
   original chunk citations. Hidden text cannot rescue unsupported claims.
   Experimental free-form generation and its bounded repair also use these views.

No extra LLM call is added. Extractive generation uses at most one call and no
repair. Only explicit experimental free-form mode permits the existing repair
call. Selection failure is a controlled refusal, not a fallback to the
whole candidate pool. The production grounding implementation is untouched:
lexical threshold 0.65, mandatory existing value/number/date/unit/polarity checks,
authority filtering and citation validation. Both semantic support experiments
remain disabled by default and have not been enabled by this feature.

## Configuration And Reuse

- API: `RAG_GENERATION_CANDIDATE_DEPTH=12`, `RAG_EVIDENCE_MAX_STATEMENTS=6`.
- Benchmark: `--generation-depth 12 --evidence-statements 6`.
- Diagnostic: `--top-k 12 --evidence-statements 6`.
- Keep retrieval candidate depth at least as large as the generation depth.
- API index state atomically retains the selector and the reranker's shared model.
- Benchmarks reuse an existing reranker even when a different pipeline retriever
  is selected. A non-reranked-only configuration creates its single selector model.
- Extractive services require a selector; missing selection fails closed without
  generation. Only explicit experimental free-form services can omit the selector.
- `RAG_GENERATION_MODE=extractive` and CLI `--generation-mode extractive` are the
  defaults. `freeform` explicitly selects the experimental legacy path.

## Retrieval Measurement

Benchmark retrieval reports now include Hit@10 and FullEvidence@10 alongside the
existing @1/3/5 values. Unanswerable cases remain outside all retrieval denominators.
`mrr` and the legacy failure summary retain the top-five cutoff; `mrr@10` is an
additional JSON metric. Retrieval algorithms are not modified. Increasing the
candidate output limit must retain the ranking prefix for comparable @1/3/5 scores.

Generation-stage latency includes selection; its selection component is also
reported separately. Safe diagnostics expose only counts, timing, chunk IDs and
existing controlled statuses/reasons, and evaluate the actual selected pack.

## Synthetic Measurement

The source-controlled fixture in `app/evaluation/evidence_selection.py` contains
11 manually labelled cases. It covers factual/paraphrased questions, lexical and
wrong-rule distractors, multi-chunk answers, tables, versions, unrelated distractors,
actors, conditions/exceptions and lists. It does not read private files.

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_evidence_selection.py `
  --report docs/EVIDENCE_SELECTION_SYNTHETIC.md
```

The baseline uses whole top-five authoritative chunks, expanding statements in
document order for statement Recall@K. The selector uses the same ranked candidate
pool and ranks individual units. FullEvidence@5/@8, multi-evidence coverage,
whole-context coverage, context size and warm selection latency are all reported.
See [actual measurements](EVIDENCE_SELECTION_SYNTHETIC.md).

An initial synthetic trial incorrectly filtered raw scores at zero. It obtained
Recall@5 0.7727 versus baseline 1.0000, full context coverage 0.7273 and multi-evidence
FullEvidence@8 0.6667. It discarded legitimate paraphrase, current-version and list
evidence. That cutoff was removed because raw reranker scores are not calibrated.
The final implementation uses ranking and budget alone. No private labels or case
IDs were used in this correction; the same synthetic labels were retained.

## Limitations

Sentence splitting is heuristic. Implicit cross-sentence conditions, pronouns,
nested lists, caption-dependent units and complex table headers can still need
larger context. Retrieval depth cannot recover evidence absent from its candidate
pool. A budget can drop required low-ranked evidence. When candidates are scarce,
irrelevant statements can remain in the pack; ranking does not prove answerability.
The unchanged lexical verifier still has known false refusals and false positives.
Synthetic ranking results do not establish private generation accuracy. No Ollama
or private benchmark was run for this implementation.

## Changed Files

- `app/generation/evidence.py`, `service.py`, `prompting.py`
- `app/config.py`, `app/services/rag_service.py`
- `app/evaluation/benchmark.py`, `reporting.py`, `evidence_selection.py`
- `scripts/evaluate_benchmark.py`, `diagnose_generation.py`, `evaluate_evidence_selection.py`
- `tests/unit/test_evidence_selection.py`, `test_generation_rewrite_repair.py`
- `docs/EVIDENCE_FIRST.md`, `docs/EVIDENCE_SELECTION_SYNTHETIC.md`

The existing modified `docs/EVALUATION_RESULTS.md` was not read or changed.
