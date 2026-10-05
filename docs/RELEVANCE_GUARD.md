# Veto-Only Post-Selection Guard

## Current Rule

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

## Changed Files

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
