# Question Support and Post-Selection Vetoes

## Current Rule

Retrieving or quoting evidence does not establish that it answers the question.
After the existing topic/explicit-conflict vetoes and deterministic completeness
expansion, extractive generation checks the **completed selected evidence** with
the existing statement-ranking cross-encoder, in one additional batch. No extra
LLM call, model load, retrieval change or authority change is introduced.

Each explicit question component needs support from at least one selected window.
Windows include individual units and joint units from the same document and
comparison scope, allowing complementary facts to support a component together.
Unselected candidates cannot rescue a wrong selection. Joint windows exceeding
the encoder context are skipped; smaller complete windows remain available.

Selected text and text with document/section headings are alternative views.
Their better score must exceed all three generic content-free response scores.
Multiple reference wordings avoid relying on one arbitrary response at the
encoder's low-score floor. Headings can represent structural topics without
requiring the statement to repeat the question, while a text-only view protects
paraphrases whose score is diluted by filenames or headings.

For an unrepresented compound subject (an adjacent run of two or more novel
non-function words), a counterfactual removes unmatched query wording. Absence
alone does not veto a paraphrase. The gain from removing that wording must not
exceed the contextual full question's gain over the least competitive
content-free reference. This relative contrast rejects evidence matching only
generic shared words while allowing normal score gains from shortening broad
questions. A recognized positive structural topic match disables this
counterfactual, but still requires the question-support comparison.

The existing generic request-facet recognizer also identifies functional query
wording when constructing the absent-subject control. Such words cannot form
an absent topic phrase and remain present in a masked question. This prevents a
terse table reference or row from being penalized simply for expressing the
requested relation without repeating generic query wording. Novel topic phrases
still trigger the unchanged contrast. No vocabulary, score cutoff, table exemption,
extra scoring pair or source fact is added.

This is **not** the historical lead-rank guard: no selected unit must rank first,
no individual unit must independently answer the whole question, repeated query
identifiers are not required, and there is no absolute score cutoff. Standard
English function words and existing generic intent words form the masking
vocabulary; there are no domain synonyms, corpus terms, question strings or case
IDs in the implementation.

Insufficient support refuses before extractive answer construction. Encoder
exceptions or unusable scores raise the existing operational `GenerationError`
instead of earning semantic refusal credit. Explicit model refusal, generator
errors, retrieval-error bookkeeping, authority/version resolution, completeness,
factual grounding, citation checks and API reason mapping retain their behavior.

Synthetic tiny-corpus validation covers supported, unrelated business, unrelated
general-world, lexical-overlap, paraphrase, broad/list, and eligibility/timing
questions. The cached production encoder rejects the three unsupported cases
and accepts the four supported cases; all 16 existing public positive relevance
selections also pass. These are development regressions, not a held-out guarantee.
The final official 35-case retest answered all 27 answerable cases and correctly
refused all eight expected refusals. A temporary table-path false refusal had
reduced status accuracy to 97.14%; the generic facet-aware correction restored
100% status accuracy and 0% false refusals. The affected table case recovered,
with no newly refused cases. Retrieval quality stayed unchanged and citation
completeness returned to the original 51.85% baseline, rather than improving.
See [final results](EVALUATION_RESULTS.md) and the
[table diagnosis](TABLE_ANSWERABILITY_REGRESSION.md).

The official cohort does not exercise tiny-corpus answerability; its success
does not establish that the independently tested unsupported-query fix remains
correct. Remaining risks are encoder misclassification, false refusals for
untested paraphrases/long contexts, and the additional encoder-batch latency.

Final commit-preparation validation: **388 focused tests passed**; full offline
pytest completed with **1,011 passed and 1 pre-existing xfailed**. The validated
fresh host environment passed `pip check`, and `git diff --check` passed.

## Historical Veto-Only Rule

The following rule and synthetic comparison describe the previous implementation;
their recorded metrics are preserved, not recomputed for the current gate.

Positive responsiveness belongs to retrieval, unchanged authority/version filtering,
cross-encoder statement ranking, the compact evidence pack and the LLM's explicit
choice of evidence IDs. The post-selection guard does NOT re-establish relevance.

`selection_is_relevant(question, selected, available)` retains its interface name
but a true result means only **no concrete veto was found**. It now checks:

- Selected unit IDs and contents must match the supplied authoritative pack.
- Explicit identifiers on both sides must not conflict. An absent identifier is
  not itself a mismatch: complementary units need not repeat it.
- Recognizable explicit actors must not differ.
- Existing concrete condition contrasts (with/without approval or receipts,
  personal/business or domestic/international travel) must not conflict.
- A request specifically for prohibited activities cannot be answered by an
  explicitly permitted rule. A negative answer to a yes/no question is allowed.

For an explicitly multi-part question, a unit may be compatible with any part.
This is not proof of complete coverage or correct assignment to a particular part.
Role/condition parsing remains deliberately bounded, not general semantic analysis.

Removed production requirements: rank #1, beating an abstention comparator, lexical
question overlap, and absolute cross-encoder score cutoffs. There is no extra
post-selection scoring/tokenization call, model load, repair, or generation call.
The upstream six-unit selection and LLM refusal behavior are unchanged. Ranks are
reported in the synthetic comparison only as diagnostic metadata.

## Retained Safety

Strict ID parsing still rejects unknown IDs and arbitrary model prose. Authority
and version filtering remain before selection; removed candidates cannot re-enter
through the guard. Impossible citation mappings fail closed. The backend still
returns exact selected source text, preserving table headers and original citations.
The final verifier retains lexical threshold 0.65 and numeric, value, date/unit,
polarity and citation checks. Semantic factual support remains disabled. No model
refusal is converted into an answer. No authority or factual-grounding code changed.

## Synthetic A/B/C Comparison

All original 26 cases and labels were retained. Three positive cases add lower-ranked
valid evidence, complementary claims and complementary units without repeated IDs.
The 29 cases contain 16 positives and 13 negatives. Tests separately cover invalid
evidence IDs, forged/out-of-pack units, impossible citations and model refusals.

- A: frozen lexical-anchor guard.
- B: frozen lead-rank/abstention guard, now isolated in evaluation-only code.
- C: production veto-only guard, with no scorer dependency.

All three see the same synthetic selections and packs. The existing cached local
`cross-encoder/ms-marco-MiniLM-L-6-v2` supplies pack rankings and B's comparisons.
A and B preserve their historical logic; neither runs as production post-selection
validation. No private data, case IDs, Ollama calls or threshold tuning were used.

| Guard | Precision | Recall | FP | FN |
| --- | ---: | ---: | ---: | ---: |
| A lexical | 57.14% | 75.00% | 9 | 4 |
| B lead-rank/abstention | 100.00% | 81.25% | 0 | 3 |
| C veto-only | 72.73% | 100.00% | 6 | 0 |

These measure the guard against fixed selected units, NOT live LLM/pipeline accuracy.
The small synthetic development set is not held-out calibration. C removes the
observed kind of false-negative gate but is NOT uniformly better: it permits six
wrong-rule, unrelated, shared-vocabulary or multi-part distractor selections without
recognized concrete conflicts. Upstream selection must prevent those mistakes.
A grounded quotation may still fail to answer a question. The tests explicitly
record this limitation rather than disguising a positive gate as a veto.

See [the generated report](RELEVANCE_SYNTHETIC.md). Reproduce locally without Ollama:

```powershell
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/evaluate_question_relevance.py `
  --report docs/RELEVANCE_SYNTHETIC.md
```

## Historical Verification and Changed Files

Verification: focused suite **334 passed in 2.09 seconds**. One full offline pytest
run completed with **422 passed, 0 failed, 1 pre-existing xfailed in 100.09 seconds**.
Both used `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. Exit code was zero;
the known Windows `pytest-current` cleanup `WinError 5` warning occurred at exit.
No production code changed after the full test run.

- `app/generation/relevance.py`: removes scoring; checks concrete vetoes only.
- `app/generation/evidence.py`: delegates without passing a scorer.
- `app/evaluation/relevance_baseline.py`: frozen historical B (new).
- `app/evaluation/question_relevance.py`: A/B/C comparison and three added positives.
- `app/evaluation/extractive_generation.py`: removes obsolete scripted comparator scoring.
- `scripts/evaluate_question_relevance.py`: reports all three variants and limitations.
- `tests/unit/test_question_relevance.py`: preserves historical B tests as baseline tests.
- `tests/unit/test_relevance_veto.py`: new production regressions, including known FP behavior.
- `tests/unit/test_extractive_generation.py`: retains wrong-ID veto, moves unrelated behavior into the explicit veto-only limitation test.
- `docs/EXTRACTIVE_GENERATION.md`, this audit and the synthetic report.

API/SSE, Docker, ingestion and retrieval implementations remain unchanged by this
step. Existing user changes, including ingestion and evaluation documentation,
were left untouched. No private material was inspected. No commit was created.

The same [safe six-case user-run command](EXTRACTIVE_GENERATION.md#safe-six-case-local-diagnostic)
still applies, with `OLLAMA_TIMEOUT_SECONDS=300` and `llama3:8b-instruct-q4_K_M`.
