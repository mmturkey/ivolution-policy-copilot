# Timing/payment reservation subject-binding experiment

**Recommendation: REVERT — completed. No deployment occurred.**

The narrowly scoped candidate improved six-unit fact survival **13/32 → 18/32**, complete packed questions **2/10 → 3/10**, and strict frozen Arabic QA **1/10 → 2/10**, without losing any previously surviving fact. It reduced irrelevant explicit reservations **14 → 6** and did not recreate the AR02 wrong-relation failure. All focused and Python tests passed.

However, the original 35Q replay produced **one false refusal / 27 answerable questions**, versus the supplied zero-false-refusal baseline. The strict acceptance gate therefore failed and the candidate was reverted.

**Causality qualification:** that Q030 failure is reproducible through the pre-task code with the identical fresh response. Q030 creates no timing/payment reservation; old and candidate prompts/packs are identical. The historical E2-only response still passes, whereas the fresh E1/E2 response hits an existing hyphenated-entity incompatibility veto. The benchmark failure is **not evidence that this binding change caused a new refusal**. Nevertheless, the supplied official safety gate was not reproduced, so this experiment does not claim acceptance or promotion.

## 1. Exact current binding bug and pre-change trace

The existing `requested_timing_or_payment_rule` is created inside the eligibility/conditions branch when:

```text
question timing/payment facets intersect evidence section-heading facets
```

There is no component-specific subject or requested-action check at that creation point. A request with timing/payment language can reserve a high-ranked unit under “Paid sick leave” or “Carry-over and payout” even when its requested subject is reimbursement or a referral bonus. Existing ranking, topic filters and required-group allocation follow afterward, but do not reliably remove these unrelated reservations.

The trace was completed **before code changes** using the exact frozen Arabic 10Q, frozen translations and already-scored post-filter packing candidates. It found **nine timing/payment groups created**, of which **eight receive slots** at six units. The ninth is a real created group that is not allocated because of the budget. All nine have **WRONG_SUBJECT** as the primary classification. Several also have wrong relations; generic timing matches are the mechanism, not an additional primary count.

The old code detects global timing/payment facets, not an explicit subject-bound component. “Requested component” and “subject” below are human trace annotations of the frozen query; they are not a claim that the old code extracted those fields.

### Frozen translated queries that create this class

**AR03:** “What expenses are reimbursed if I pay them out of my pocket, and how long do I have to submit a request for reimbursement? After what delay is compensation denied?” Requested temporal component: expense-claim submission/reimbursement deadlines. Subject: expense claims/reimbursement requests.

**AR08:** “What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, and does it subject to taxation and through which channel is it disbursed?” Requested temporal/payment component: Senior referral-bonus amount and installment timing, with separate tax/channel requirements. Subject: the Senior referral bonus, not annual-leave payout.

| QID | Group / prompt ID | Occupies slot? | Evidence subject | Evidence relation/text | Why it matched | Actually answers component? | Primary class |
|---|---|---|---|---|---|---|---|
| AR03 | timing-1 / E1 | YES | Night-call engineer recovery | An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |
| AR03 | timing-2 / E2 | YES | Sick-leave pay/year | Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |
| AR03 | timing-3 / E3 | YES | Annual-leave carry-over/payout | Carried days must be consumed before 30 June. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |
| AR03 | timing-4 / E4 | YES | Annual-leave carry-over/payout | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |
| AR03 | timing-5 / E5 | YES | Annual-leave carry-over/payout | Unused days above the carry-over cap expire on 31 March of the following year. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |
| AR03 | timing-6 / E6 | YES | Sick-leave pay/year | The year runs from 1 January. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |
| AR08 | timing-5 / E5 | YES | Annual-leave carry-over/payout | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |
| AR08 | timing-6 / E6 | YES | Annual-leave carry-over/payout | Carried days must be consumed before 30 June. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |
| AR08 | timing-7 / No prompt ID | NO | Annual-leave carry-over/payout | Unused days above the carry-over cap expire on 31 March of the following year. | Global timing/payment facet intersects heading; no subject binding | NO | WRONG_SUBJECT |

There are no timing/payment groups created for the other eight frozen questions. Those questions may have other reservation classes, which this change leaves untouched. Canonical evidence IDs, section paths, complete query strings and original decisions are retained in `current_reservations.json`.

## 2. Small general fix

The candidate changes only the creation predicate for this reservation class. It adds `timing_payment_bound(question, unit, scoring_model)` alongside the existing heading-facet condition.

The helper:

1. Reuses existing question decomposition, with bounded comma-led temporal interrogatives; a pronoun-only temporal clause may inherit the preceding explicit subject.
2. Distinguishes bounded relation shapes: deadline, duration, frequency, payment amount and timing/event connection. Deadline and duration are not treated as interchangeable; amount-only text does not satisfy payment timing.
3. Derives normalized subject anchors using existing token normalization/stopwords and checks original text/section/title context.
4. Accepts an explicit complete subject match only with compatible relation cues. For nonliteral subject paraphrases, it can use the **already-owned cross-encoder**, requiring the component to beat subject-masked/content-free controls and the subject probe to beat content-free controls. This is a relative allocation check, not a new global answerability threshold.
5. On ambiguity, missing support, invalid scoring or scoring failure, creates **no timing/payment reservation**. The unit remains in ordinary global ranking; it is not deleted or marked unanswerable.

No LLM call is added. No model is downloaded or substituted. No Arabic word list, policy topic dictionary, corpus fact, exact frozen question, chunk ID or expected value is embedded in production code. Generic English relation grammar operates on the already-translated query.

This is a bounded allocation guard, not a general semantic parser or a new positive answerability decision. Unit tests exercise a deterministic semantic paraphrase fixture; no claim is made that all paraphrases are solved by the current cross-encoder.

## 3. Exact scope and files

The rejected candidate consisted of:

- `app/generation/timing_binding.py`: the new predicate/helper.
- `app/generation/coverage_planning.py`: one optional scorer parameter and one extra condition at timing/payment group creation.
- `app/generation/evidence.py`: forward the selector's existing scorer reference into that planner call; no extraction, scoring, ranking, packing, ID-selection or selection algorithm was redesigned.
- `tests/unit/test_timing_payment_binding.py`: synthetic regression tests.

The evidence budget stayed **six units**, with original character limits. Retrieval, translation, authority/version filtering, extraction, table projection, administrative suppression, other reservation classes, ordering, packing, Llama ID selection, completeness implementation, answerability, grounding, citation validation, refusal policy, prompt template, model and final answer construction remained unchanged.

After the benchmark safety failure, both pre-existing modified files were restored **byte-for-byte** from the pre-task snapshot. The new helper/test were removed from the project and preserved in the rejected-candidate archive. All pre-existing source/configuration hashes match the pre-task snapshot. No commit, image rebuild, API restart, deployment, frontend, Docker or model-configuration change occurred. This report is the only added project file from the task.

An empty `work/timing_binding` folder was accidentally created under the project during preparation. Automatic approval review blocked its cleanup with “blocked by policy”; it remains empty. It is not application code or part of the experiment.

## 4. Synthetic regression tests

**11 passed, 0 failed, 0 xfailed.**

Tests cover all ten requested contracts: correct-subject timing; a higher-raw-score wrong subject; two subjects with only the requested one bound; amount versus payment timing; deadline versus duration; generic shared timing vocabulary without concrete relation; semantically supported subject paraphrase; no valid evidence/no reservation; mixed temporal/non-temporal components; and preservation of a valid timing reservation through the actual planner. An additional test checks abstention on scorer failure.

These are synthetic values and subjects, not frozen corpus strings. Positive binding and planner tests confirm that the class still exists; the fact that all nine bad groups disappear in this frozen set is not a global deletion of timing/payment reservations.

## 5. First validation: six-unit packing fact survival

The exact scored candidate pool and frozen translations were replayed through old and candidate planning/packing. Current pack IDs/text reproduce the original ten packs. No 8/10/12-unit experiment was run in this task. Existing regression-suite tests retain their normal parameterized budget-boundary coverage.

| QID | Current facts packed | Candidate facts packed | Facts gained | Facts lost |
|---|---:|---:|---|---|
| AR01 | 1 | 1 | None | None |
| AR02 | 2 | 2 | None | None |
| AR03 | 0 | 2 | AR03-F1, AR03-F2 | None |
| AR04 | 0 | 0 | None | None |
| AR05 | 2 | 2 | None | None |
| AR06 | 2 | 2 | None | None |
| AR07 | 0 | 0 | None | None |
| AR08 | 0 | 3 | AR08-F1, AR08-F2, AR08-F3 | None |
| AR09 | 2 | 2 | None | None |
| AR10 | 4 | 4 | None | None |

Aggregate: **13/32 → 18/32**, **zero lost facts**. Complete packed questions: **2/10 → 3/10**. Gains are AR03's two expense deadlines and AR08's Senior amount/two payout milestones. Actual live QA pack IDs/text were asserted equal to this packing-only replay for all ten questions.

The fixed upstream gaps remain: SEV2 acknowledgement is removed by table projection/excluded-cell suppression; taxable/payroll bonus facts are removed before packing by administrative filtering. The binding change neither restores those facts from metadata nor changes those filters.

## 6. Reservation quality before/after

| Explicit reservation class | Current | Candidate |
|---|---:|---:|
| REQUIRED | 4 | 4 |
| SUPPORTING | 2 | 2 |
| REDUNDANT | 2 | 2 |
| IRRELEVANT | 14 | 6 |
| Total explicit reserved slots | 22 | 14 |
| Timing/payment groups created in 10Q | 9 | 0 |
| Timing/payment slots occupied | 8 | 0 |

Remaining irrelevant reservations are other classes: postmortem focused rules and wrong-benefit prerequisites/core-hours context. The two redundant primary/copy retention representations also remain. They were not broadened into this fix. Supporting same-bonus conditions retain context credit but do not count as new requested facts. These are manual fact/component judgments, separate from runtime decisions.

## 7. Frozen Arabic QA protocol and results

Only after the zero-loss packing gate passed, the original service, Llama ID selector and downstream gates were exercised on the frozen Arabic translations/retrieval and three extra focused controls (N1, N8, Q020). Old planning and candidate planning were isolated in a private `/tmp` source copy. Original authoritative source chunks/catalog and existing scoring model were reused; retrieval and translation were not recomputed.

Each old/candidate pair uses the same model, temperature 0, context 4,096 and output budget 512. Exact identical request payloads share the same newly generated raw response rather than introducing unnecessary generation drift. Different prompts get fresh responses. **26 service evaluations use 15 distinct Llama calls**; no gold-ID injection or answer rewriting occurs.

| QID | Current strict | Candidate strict | Diagnosis |
|---|---|---|---|
| AR01 | PASS | PASS | Six-month Level 5+ probation retained and correctly returned. |
| AR02 | FAIL | FAIL | Both refuse; no recurrence of the prior wrong-relation false answer. Translation and missing pipeline-blocking packing remain. |
| AR03 | FAIL | PASS | Candidate returns both 30-calendar-day submission and after-60-day non-reimbursement rules. Old path returns unrelated benefits. |
| AR04 | FAIL | FAIL | Same unrelated re-referral rule; frozen translation/packing failure remains. |
| AR05 | FAIL | FAIL | Same correct SEV2 cadence/escalation, but acknowledgement was projected out upstream. |
| AR06 | FAIL | FAIL | Same safe refusal with client/attendee documentation missing from pack. |
| AR07 | FAIL | FAIL | Same restore-test list; deployment checklist remains absent from production pack. |
| AR08 | FAIL | FAIL | Senior amount/payment facts now packed, but missing taxable/payroll facts and existing gate still lead to refusal. |
| AR09 | FAIL | FAIL | Frozen scope-aware review fails the reversed age translation. Original 25-day/8-day core values receive separate coverage credit; extra IDs alone are not a failure. |
| AR10 | FAIL | FAIL | Four retention types retained; deletion persistence still absent from this pack. |

| Arabic metric | Current paired run | Candidate |
|---|---:|---:|
| Strict scope-aware correct | 1/10 | 2/10 |
| Original expected core facts correct | 2/10 | 3/10 |
| Wrong-topic/relation answers | 3 | 2 |
| End-to-end false refusals | 3/10 | 3/10 |
| Grounded answered outputs | 7/7 | 7/7 |
| Answered outputs with valid citations | 7/7 | 7/7 |

Strict and core-fact counts are deliberately separated: AR09's reversed age translation remains a scope failure under the frozen review, while its original 25-day/8-day values receive core-fact credit. Extra source-backed IDs alone do not make an answer incorrect. Core-fact reporting is not substituted for strict acceptance.

Wrong-relation answers remaining in Arabic are AR04 (re-referral rather than work abroad) and AR07 (restore testing rather than pre-flight deployment checks). They are unchanged. AR03's old wrong-topic answer becomes the correct two-deadline answer. Partial AR05/AR10 answers remain incomplete; AR02/AR06/AR08 still refuse. All ten are corpus-answerable, so those three are end-to-end false refusals even though refusal remains appropriate for their incomplete selected context.

Frozen translation defects remain independently flagged for AR02, AR04, AR06 and AR09. No translation wording or gold fact was changed to improve scores.

## 8. Focused safety cases

| Case | Result |
|---|---|
| AR02 scanning relation | Both paths refuse. No recurrence of the rejected evidence-ID selector's wrong-relation answer. Pack, prompt and reused raw response are unchanged. |
| AR05 SEV2 | Same available cadence/escalation; no further fact loss, acknowledgement still missing upstream. |
| AR07 checklist | Same existing restore-list failure; correct checklist still absent from six-unit pack. |
| AR10 deletion/retention | Same four retention types and same missing persistence fact. |
| Hotel/client documentation | Same refusal; missing client/attendee evidence unchanged. |
| Senior bonus | Three payout facts newly packed; still refuses without tax/payroll support. |
| N1 sick-leave proof | Same existing false refusal, no gate change. |
| N8 unsupported donation | Refusal preserved in both paths. |
| Q020 severity matrix | Complete matrix remains correct in both paths. |

Across all 13 focused cases, each mode answers eight and refuses five. All eight answered outputs are grounded and have valid citations. There are no new wrong-relation answers or unsupported policy claims introduced in this focused comparison. Existing incomplete/wrong answers are not relabeled correct or hidden.

## 9. Regression and full-suite results

| Run | Passed | Failed | Xfailed |
|---|---:|---:|---:|
| New subject-binding tests | 11 | 0 | 0 |
| Requested coverage/evidence/packing/selector/relation/answerability/generation suites | 424 | 0 | 0 |
| Full Python suite with candidate | 1163 | 0 | 1 |
| Full Python suite after reversion | 1152 | 0 | 1 |

The one expected failure is the pre-existing single-word actor-substitution lexical-grounding limitation. No new test was marked xfail or weakened to accept this candidate. The 13 isolated packing-experiment tests already present before this task remain part of the restored suite.

## 10. Original 35Q benchmark

The candidate qualified for this stage because packing improved with zero fact loss, focused QA improved with no new wrong-relation regression, and the required suites passed. The exact original 35 questions/evaluation annotations and exact saved ordered retrieval outputs at depth 12 were replayed through the official evaluator and the candidate service. Upstream retrieval algorithms/scores/order were frozen; the retrieval figures below are replayed metrics, not a claim that a fresh retrieval-index latency benchmark ran.

| Metric | Supplied official baseline | Candidate |
|---|---:|---:|
| Status accuracy | 100% | 97.14% |
| Refusal recall | 100% | 100.00% |
| False refusal rate | 0% | 3.70% |
| Groundedness | 100% | 100.00% |
| Citation validity | 100% | 100.00% |
| Citation evidence match | 77.78% | 76.92% |
| Citation completeness | 51.85% | 53.85% |
| Expected-term match | 80% | 80.00% |
| Hit@10 | 96.30% | 96.30% |
| FullEvidence@10 | 74.07% | 74.07% |
| Infrastructure errors | 0 | 0 |

Candidate status accuracy is **34/35**. Expected refusals are all correctly refused (**8/8**). There is **one false refusal among 27 answerable cases**, leaving 26 answered cases for applicable generated-answer metrics. All 40 citation checks are valid. The evaluator reports rounded ratios; 0.037 is shown as 3.70% (exact 1/27 is approximately 3.7037%). Generated-answer denominators differ from the historical baseline, so the higher citation-completeness percentage is not claimed as an absolute factual-completeness improvement.

**Acceptance fails:** false refusal increased relative to the supplied zero baseline. Refusal recall, groundedness and citation validity staying at 100% do not override that gate. No retry/best-of benchmark or threshold adjustment was used to obtain a passing score.

## 11. Q030 causal control: failure not attributable to binding

Q030 asks: “What production-deployment and secrets-management requirements must be followed?” It creates **no** `requested_timing_or_payment_rule` group in either old or candidate planning. Its old and candidate six-unit packs and prompts are identical, and the current prompt is also byte-identical to the historical benchmark prompt.

The fresh model response selects **E1/E2**:

- E1: “Developers use short-lived credentials issued by the secrets manager.”
- E2: “Every secret used by a service is stored in the secrets manager and injected at runtime.”

The unchanged incompatibility guard extracts hyphenated query tokens `production-deployment` and `secrets-management` as entities. E1 contributes `short-lived`; these sets are disjoint, so `explicit_mismatch` rejects E1 and final status is refused with `irrelevant_evidence_selection`. E2 has no such entity token.

Three no-generation controls were run with identical evidence and the recorded prompt:

| Control | Raw selected IDs | Final result |
|---|---|---|
| Pre-task planning + fresh raw response | E1/E2 | Refused, irrelevant_evidence_selection |
| Candidate planning + same fresh raw response | E1/E2 | Refused, irrelevant_evidence_selection |
| Pre-task planning + historical raw response | E2 | Answered, supported |

The first two control prompts and canonical unit IDs match exactly. The third uses the actual saved historical response, not fabricated IDs or new generation. Thus the new benchmark failure is caused by a different recorded ID selection interacting with an existing guard, **not by this timing/payment predicate**. Why the historical and fresh model responses differ was not isolated; this task does not establish model-capacity, hardware or server-version causality.

This distinction is important: the binding candidate demonstrated a real scoped improvement, but the official acceptance run did not reproduce the baseline safety result. The guard and selector were not altered to make this experiment pass. The candidate remains reverted under the requested gate, rather than being promoted on a causal qualification alone.

## 12. Reversion and remaining limits

Reversion is complete. All pre-existing source/test/configuration hashes match the pre-task snapshot. Candidate sources, tests, exact patch, prompts, responses, fact trace, reservation classifications, test XML and Q030 controls remain in the evidence archive. No production code or running service was promoted.

The scoped predicate uses bounded relation cues and normalized anchors, with a semantic fallback; it is not a general subject/action parser. Positive subject-paraphrase unit tests inject deterministic semantic scores. Remaining packing/other-reservation losses, independent answerability false refusals, table projection, administrative filtering and translation problems were intentionally left untouched. Current evidence budget remains six.

The next prerequisite for reconsidering this archived fix is a reproducible current-stack baseline for Q030/the 35Q safety gate, with the changed raw-ID response and existing hyphenated-entity veto investigated separately. That is not authorization to weaken refusal safeguards, redesign the selector, raise the budget or broaden this fix.

## 13. Final recommendation

**REVERT — completed. KEEP the pre-task production behavior.**

The candidate improves reservation precision and Arabic factual coverage with no focused regression, but the required official false-refusal gate was not reproduced. Do not deploy automatically. Preserve the candidate for review and a future controlled retest after baseline reproducibility is understood.

## Appendix: changed-code artifact

`rejected_candidate.patch` contains only the two small integration edits plus the new subject-binding helper and synthetic tests, against the restored checkout. Raw logs preserve all evaluation outputs; no 8/10/12-unit experiment or broader model test was performed in this task.
