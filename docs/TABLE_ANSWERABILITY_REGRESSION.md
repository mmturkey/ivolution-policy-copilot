# Table-path answerability regression

The affected table benchmark case was replayed once with the unchanged production
pipeline, the saved twelve-chunk retrieval sequence, cached production
cross-encoder, and the configured local model. The model returned an answered
selection with one evidence ID. The existing relevance and completeness checks
passed; the completed-evidence answerability gate refused with
`insufficient_question_support`. Fixed replays reuse that captured model decision;
no second live model call or full benchmark run was performed during diagnosis.
The separate final official retest subsequently verified the correction.

The original benchmark result lacks stage provenance. The targeted replay
reproduces the refusal and identifies its source; it does not reconstruct an
unsaved historical model response.

## Stage evidence

There was one question component and one completed selected unit. The unit was a
list item referring to a table, rather than a structured table row. No table
projection was applied and no joint-evidence window existed. This was not a loss
of row/header relationships in a selected table representation.

| Measurement | Before | After |
| --- | ---: | ---: |
| Selected text score | -6.522780 | -6.522780 |
| Text with structural headings | -9.181659 | -9.181659 |
| Content-free reference 1 | -11.228611 | -11.228611 |
| Content-free reference 2 | -10.831078 | -10.831078 |
| Content-free reference 3 | -10.332212 | -10.332212 |
| Absent-subject structural control | -5.516356 | Not applicable |
| Gate decision | Refuse | Answer |

The text score exceeded the strongest reference. The refusal came from the
absent-subject contrast: its gain was 3.665302, greater than the structural
full-question margin of 2.046952 over the least competitive reference.

Generic request-facet wording was incorrectly counted as part of a novel compound
subject. Removing that wording changed the requested relation, making the
counterfactual an unreliable absent-subject control for terse evidence. Heading
dilution contributed to the failed contrast, but adding table context cannot fix
this particular path: the selected unit contains no table rows.

## Minimal correction

`_without_absent_subject` reuses the existing `evidence_facets` recognizer when
identifying novel subject words and when masking the question. Generic request
facets cannot form an absent subject and remain present in a masked question.
No intent vocabulary or domain terms were added. Genuine novel topic phrases
still trigger the same contrast, and every question component still needs a
selected evidence window scoring above every content-free reference.

The scoring comparisons, thresholds, evidence representations, retrieval,
authority/version resolution, completeness, prompts, query decomposition,
grounding, citations, comparison/history paths and operational-error handling
are unchanged. There is no additional LLM call or encoder batch. The fixed
single-case replay passes normal grounding and returns the same selected unit
as the previous answered benchmark result. This restores its previous answer;
it does not claim improved table-value coverage or citation completeness.

A draft that independently accepted either evidence view's absent-subject
contrast was rejected during development because the real tiny-corpus lexical
trap became answered. That draft was reverted before the final correction.

## Public synthetic reproduction

The public gardening fixture has three labeled categories, definitions, watering
intervals and plant groups. Runtime tests exercise direct and paraphrased row
questions, broad classification, unrelated questions, lexical overlap traps,
a compound question with only one supported component, and a compound question
with both components supported. The partly supported compound refuses.

A separate selected prose pointer to the gardening table reproduces the actual
failure mode with the cached production encoder. The frozen original subject
heuristic refuses it; the corrected heuristic answers it. It uses public garden
content rather than private benchmark wording or identifiers.

The cached-encoder validation uses production BM25 retrieval, cross-encoder
reranking, evidence selection, coverage, answerability and grounding with an
injected ID-only generator. All 31 checks pass: seven table cases, the prose
pointer reproduction, seven tiny-corpus cases, and sixteen existing public
positive relevance selections. The three tiny-corpus negatives remain refused:
unrelated business, unrelated general-world, and the lexical-overlap trap.

## Verification and remaining risk

Focused table/answerability/relevance/completeness and generation runtime tests:
**388 passed in 2.72 seconds** during final commit preparation. Full offline
pytest: **1,011 passed, 1 pre-existing xfailed** in 92.13 seconds.
`git diff --check` passed, and `pip check` in the retained validated fresh host
environment reported no broken requirements. Both suites used
`HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. Public diagnostics contain no
private question, selected evidence text, filename or case identifier; private
stage traces and validation artifacts remain ignored.

Retrieval metrics have no changed implementation path. Answerability decisions
can change when generic request facets previously formed a spurious subject;
unseen encoder false positives and false refusals remain possible.

The final official retest passed all 35 status decisions: **27/27 answerable
cases answered**, **8/8 expected refusals**, **100% status accuracy**, and
**0% false refusals**, compared with 97.14% status accuracy and 3.70% false
refusals in the temporary regressed run. The affected table case recovered;
there were no newly refused cases and no status changes from the original good
baseline. Groundedness and citation validity were both 100%, with zero
infrastructure, generation, or retrieval errors.

Retrieval quality remained unchanged. Citation evidence match (77.78%) and
completeness (51.85%) returned to the original baseline; this is recovery rather
than a quality improvement. Query decomposition and neighbor expansion remained
off. The tiny-corpus checks above independently validate unsupported-query
behavior; the official benchmark does not exercise it. See
[final evaluation results](EVALUATION_RESULTS.md) for timing, configuration,
input-stability hashes, and the three-run comparison.


Files changed for this task:

- `app/generation/answerability.py`: subject-word classification and masking.
- `tests/unit/test_answerability.py`: generic request facets, preserved intent in
  controls, and a terse selected list item referring to a table.
- `tests/integration/test_table_answerability.py`: seven public table scenarios.
- `docs/RELEVANCE_GUARD.md`: documents the functional query wording rule.
- `docs/TABLE_ANSWERABILITY_REGRESSION.md`: this sanitized diagnosis and report.

Pre-existing workspace edits were preserved. Private stage traces and local
synthetic encoder validation artifacts remain ignored.
