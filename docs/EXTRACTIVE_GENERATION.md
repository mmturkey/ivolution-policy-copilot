# Extractive Evidence-ID Generation

Production default: `RAG_GENERATION_MODE=extractive`, or
`--generation-mode extractive` in the benchmark and safe diagnostic CLIs.
`freeform` explicitly enables the experimental legacy generation/repair path.
The older `evaluate_generation.py` remains an explicitly configured free-form
synthetic baseline; use `evaluate_extractive_generation.py` for the new comparison.

## Architecture And Contract

Deep retrieval -> authority/version resolution -> existing cross-encoder statement
ranking -> six bounded evidence units -> one local Llama ID selection -> vetoes and
deterministic completeness -> completed-evidence answerability -> exact-source
answer construction -> unchanged deterministic grounding. No retrieval algorithms,
weights, grounding thresholds, or authority rules changed. The selector still
borrows the retrieval reranker; no second encoder or verification LLM is loaded.

The model returns ONLY one of these forms:

```json
{"status":"answered","evidence_ids":["E2","E4"]}
```

```json
{"status":"refused","evidence_ids":[]}
```

`EvidenceSelectionGeneration` forbids additional fields and type coercion. Answered
requires IDs; refused requires none. At most eight IDs are allowed (the configured
pack normally contains six). IDs absent from the supplied pack fail closed.
Duplicates are deduplicated deterministically. Malformed output, arbitrary prose,
empty or incompatible selections never trigger a repair or a top-ranked fallback.
An extractive service without a selector fails closed without calling the model.

## Functions And Traceability

- `build_extractive_prompt(question, units)` labels the ranked units E1, E2, etc.
  It exposes only selected text and section context, treats those inputs as data,
  and asks for all directly answering units or refusal. No model prose is accepted.
- `select_evidence_ids(raw, units)` validates strict JSON, verifies membership,
  deduplicates choices, and returns every selected unit in original ranking order.
- `selection_is_relevant(question, selected, available)` is now veto-only.
  It checks membership and explicit incompatibilities, not positive relevance.
  Rank, abstention comparisons and question lexical overlap are not acceptance
  requirements. Explicit identifier, recognizable actor and condition conflicts
  remain vetoes. It makes no scoring call. See
  [the relevance audit and measurements](RELEVANCE_GUARD.md).
- `selection_answers_question(question, selected, available)` retains those vetoes
  and checks completed selected evidence using one additional batch on the existing
  encoder. Relative support comparisons and generic facet-aware subject controls
  reject unsupported selections without a rank-first requirement or absolute score
  cutoff. Operational scoring failures raise `GenerationError`, rather than earning
  refusal credit. See the [table correction](TABLE_ANSWERABILITY_REGRESSION.md).
- `construct_extractive_answer(units, authoritative_evidence)` verifies each unit
  against its own original chunk, joins source wording with newlines, verifies the
  full answer, and attaches deduplicated original chunk citations. Table rows keep
  column labels and values. Original filenames, pages, sections, and selected table
  metadata remain in the evidence representation. No E IDs become citation IDs.
- `GroundedGenerationService` performs this branch only after authority/conflict
  filtering and selection. It permits one generation call and no repair. Existing
  numeric/date/unit/value/polarity/citation checks and lexical threshold 0.65 remain.
  Neither semantic grounding scorer is supplied, even if an experimental semantic
  argument is configured. Historically applicable versions still use the existing
  authority logic; obsolete current-policy candidates cannot be reintroduced.
- `GroundedAnswer.statement_chunk_ids` is an internal ordered mapping, one original
  chunk ID per returned unit. It retains attribution when several units share one
  deduplicated citation. It is excluded from serialization. Public JSON/SSE schemas,
  authentication, Docker settings, and citation metadata fields are unchanged.
- The safe diagnostic reconstructs ID selections internally for claim diagnostics;
  it emits only the existing controlled reasons, booleans, scores, counts, timings,
  case IDs, and original chunk IDs. It never emits model responses or unit text.

## Actual Scripted Synthetic Comparison

The recorded comparison below predates the completed-evidence answerability gate.
It is historical experimental evidence, not the final official retest or a new
measurement of the current gate. See [final results](EVALUATION_RESULTS.md).

Run locally without Ollama, ML loading, or private data:

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_extractive_generation.py
```

Ten fixed cases: eight answerable and two refusal controls. Both modes use the same
evidence, questions, authority path and deterministic ranking stub. Model outputs
are scripted separately by contract. This measures backend behavior, NOT how often
Llama chooses correct IDs. Three deliberate free-form paraphrases fail the lexical
verifier; choosing their source units passes without modifying that verifier.

| Metric | Free-form | Extractive |
| --- | ---: | ---: |
| Status correctness | 6/10 (60%) | 9/10 (90%) |
| Generated answers | 4/8 | 7/8 |
| False-refusal rate | 4/8 (50%) | 1/8 (12.5%) |
| Refusal recall | 2/2 (100%) | 2/2 (100%) |
| Groundedness, generated answers | 4/4 (100%) | 7/7 (100%) |
| Citation validity, citations | 5/5 (100%) | 8/8 (100%) |
| Citation evidence match, cited answers | 4/4 (100%) | 7/7 (100%) |
| Citation completeness, cited answers | 3/4 (75%) | 6/7 (85.71%) |

Keep denominators in view: refusals have no generated claims/citations and are not
counted as perfect grounding. A deliberately refused answerable question remains
refused in both modes. A deliberately incomplete multi-part selection remains an
incomplete answer in both modes; status correctness alone does not detect this.

## Limitations

This is extraction, not entailment. Exact quotations can still be irrelevant or
incomplete answers. Concrete veto checks cannot establish an actor's applicability, a
condition's satisfaction, full question coverage, or equivalence of arbitrary
synonyms. Unrelated or wrong-rule selections without recognized incompatibilities
can pass the veto-only guard alone. The subsequent answerability gate rejects the
independently tested tiny-corpus unsupported selections; encoder false positives
and false refusals remain possible. Existing unit-boundary/context limitations remain: implied qualifications,
complex tables, and missing retrieved evidence can defeat selection. Source wording
may be less natural. Whole units are returned; no arithmetic or synthesis is added.
The API still exposes a deduplicated citation union, not a new per-sentence wire
schema; the precise ordered mapping is internal. No real-model/private improvement
is claimed. The two semantic-support experiments remain disabled.

## Verification And Changed Files

Initial extractive-phase focused run: **336 passed, 1 pre-existing xfailed**, 1.61 seconds.
That phase's full offline run: **380 passed, 0 failed, 1 pre-existing xfailed**, 102.61 seconds.
Both used `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. Pytest exited zero.
The known Windows `pytest-current` temporary-directory cleanup `WinError 5`
appeared at interpreter exit. These historical results predate the subsequent
[question-relevance audit and its latest test results](RELEVANCE_GUARD.md).

Files added or updated in this extractive phase (earlier evidence-selector work
remains intact):

- `app/generation/extractive.py` (new), `models.py`, `prompting.py`, `service.py`, `ollama.py`.
- `app/config.py`, `app/services/rag_service.py`.
- `app/evaluation/extractive_generation.py` (new scripted synthetic comparison).
- `scripts/evaluate_extractive_generation.py` (new), `evaluate_benchmark.py`, `diagnose_generation.py`, `evaluate_generation.py`, `test_local_generation.py`.
- `tests/unit/test_extractive_generation.py` (new), `test_api_service.py` (new compatibility assertions and explicit legacy mode).
- Existing free-form tests now select `generation_mode="freeform"` explicitly: `test_claim_grounding.py`, `test_cross_encoder_support.py`, `test_document_authority.py`, `test_evidence_selection.py`, `test_generation_diagnostics.py`, `test_generation_evaluation.py`, `test_generation_prompt_style.py`, `test_generation_rewrite_repair.py`, `test_generation_service.py`, `test_repair_candidate_fallback.py`, `test_semantic_grounding.py`.
- `docs/EXTRACTIVE_GENERATION.md` (new), `docs/EVIDENCE_FIRST.md`.

`app/generation/grounding.py`, retrieval implementations, API wire schemas,
Docker configuration, and dependencies were not changed. The pre-existing
`docs/EVALUATION_RESULTS.md` modification was neither read nor altered. No commit.

## Selected-Case Local Diagnostic

The benchmark and chunk JSONL paths below are user-supplied ignored files. They
do not ship with the repository. Provision local model caches and Ollama first.

The following is a local command template, not part of automated tests. Replace
`CASE-EXAMPLE` with an ID from your own locally prepared benchmark. Repeat
`--case-id` to include additional cases, such as answerable cases, a multi-evidence
case, and refusal controls. The diagnostic prints controlled metadata rather than
question text. It does not run ingestion or OCR.

```powershell
# Run from the repository root after preparing local inputs and model caches.
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:OLLAMA_TIMEOUT_SECONDS='300'
.\.venv\Scripts\python.exe scripts/diagnose_generation.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --check generation --generation-mode extractive --retrieval-config rrf_rerank `
  --top-k 12 --retrieval-depth 20 --evidence-statements 6 `
  --ollama-base-url http://localhost:11434 `
  --ollama-model llama3:8b-instruct-q4_K_M --case-id CASE-EXAMPLE
```

No private evaluation or Ollama run was performed while implementing this change.
