# Full-context evidence experiment

Experiment started 26 October 2026. **Experimental only; default production mode remains selector. No deployment or presentation update.**

Report generated: 2026-10-27T04:44:22+03:00 (Africa/Cairo).

## Conclusion

Category B: more accurate on the Arabic diagnostic, but less safe than the paired selector baseline.

REJECT promotion. Preserve the opt-in experiment and evidence for analysis; production stays on the unchanged selector default. The stronger Arabic result does not override failed safety or material regression checks.

## Purpose and controlled design

A partial first run was archived after two completed pairs when inspection found that exact flattened row/column renderings still duplicated structured rows. The deduplicator was tightened using literal row-derived strings, a regression test was added, and the final paired set was restarted in full. Partial results are not mixed into final metrics. The previous allocation candidate was reverted after safety regressions. That rejected candidate had 5/10 Arabic passes, 87.5% refusal recall and 96.3% groundedness; those are not the present A/B outcomes. Its four reverted production files remain restored. This experiment tests whether exposing more already-retrieved authoritative evidence helps the same 8B model. It does not reuse the rejected selection logic.

A: unchanged extraction → semantic ranking/coverage reservations → existing six-unit packing → LLM ID selection → existing completeness and final safety checks.

B: identical authority/version/conflict filtering → unchanged extraction → exact deduplication → deterministic token-budget packing → same LLM ID selection → existing relevance, answerability, grounding, citation and invalid-ID checks. B has no component/coverage/dominant-document allocations, table projection, or deterministic coverage completion. The existing model-selected support checks are retained; bypassing the allocation layer does not bypass answerability.

Each frozen Arabic question is translated once with the unchanged translation service and searched once. A and B receive that identical English string and the same ranked results. A translation failure therefore affects both modes; no corrected-English retries are mixed into results. Generation order alternates by question to reduce systematic warm-cache effects. Instrumentation note: the shared translator is called directly, so the raw TranslationDiagnostics.arabic_script_present field retains its default false value; translation_applied=true, status=succeeded, call count=1 and the recorded English query establish that translation actually ran. Raw traces are preserved rather than rewriting that observer field.

The same saved 312-chunk corpus and original benchmark are used. BM25, dense model, RRF, reranker, thresholds, candidate depth and authority/version code are unchanged. Generation depth remains 12, model llama3:8b-instruct-q4_K_M, temperature 0, no neighbor expansion. A/B ran in an isolated source snapshot and temporary index; the active API worker was not rebuilt, and index identity with its in-memory state is not claimed.

## Token budget and packing

Ollama reports a native maximum of 8,192 tokens and an observed loaded runtime context of 4,096. Both experiment modes explicitly use that same 4,096 context and a 512-token output ceiling. B evidence is capped at **2,000 tokens**, including evidence IDs, JSON escaping, sections and authority metadata; every complete prompt must also fit after reserving **512 output + 256 transport/template tokens**. Instructions and the question consume the remainder. The exact prompt check can reduce the evidence allowance further.

Token counts use the actual model vocabulary and merges returned by Ollama /api/show verbose with the installed Transformers Llama BPE conversion pattern. Ollama prompt_eval_count is recorded separately for comparison, not silently equated with local counts. The native 8,192 limit is not used to enlarge the runtime context.

Units stay whole. Pass one walks retrieval/source order and caps the text-token mass of each source at half the evidence allowance (JSON/metadata overhead is enforced by the global limit); pass two fills unused capacity, then restores source order. Oversized units are skipped; no unit is cut mid-text or JSON. The prompt is recounted after ordering. Up to 256 IDs are syntactically permitted, but the token budget determines the actual number. No evidence-unit scorer is called during B packing.

Only exact text duplicates are removed. Identical complete flattened cells may be removed when the structured row in the same chunk is retained. Similar statements and complementary conditions remain distinct, and explicit comparison scopes remain distinct. Extraction itself is unchanged. Composite flattened prose that is not an exact recognized cell string can remain redundant beside a table; the experiment does not split or semantically normalize those units. This conservative residual duplication is visible in the annual-leave trace.

The prompt rules are unchanged; B supplies an empty coverage plan. Both modes expose evidence IDs, text and section paths rather than adding document-title fields; that unchanged representation is a limitation when interpreting noisy multi-source context. Its response schema permits E9 and later IDs while preserving strict status/ID-only validation. The model still selects evidence; the backend returns exact selected text under the existing extractive architecture, rather than allowing newly authored factual prose.

## Test results

Full suite: **1139 passed, 0 failed, 0 errors, 1 xfailed**. There are 18 new synthetic tests covering buried/end evidence, topical wrong relations, missing multipart support, current-vs-historical authority, full rows, exact duplicates, source domination, deterministic overflow, refusal preservation and invalid IDs. These use scripted model decisions; they test backend contracts, not independent proof of real model reasoning. The live runs below test the actual local LLM.

## Frozen Arabic 10Q A/B

| ID | Mode | Full gold retrieved | Full gold facts in prompt | Status | Correct | Backend grounded | Citations correct | Units | Evidence tokens | Prompt tokens local/server | LLM seconds |
|---|---|---|---|---|---|---|---|---:|---:|---|---:|
| AR01 | selector | Yes | Yes | answered | Yes | Yes | Yes | 6 | 248 | 840/850 | 68.64 |
| AR01 | full_context | Yes | Yes | answered | Yes | Yes | Yes | 32 | 1415 | 2007/2017 | 140.79 |
| AR02 | selector | Yes | No | refused | No | N/A | N/A | 6 | 268 | 914/924 | 38.22 |
| AR02 | full_context | Yes | Yes | refused | No | N/A | N/A | 24 | 1100 | 1697/1707 | 149.07 |
| AR03 | selector | Yes | No | answered | No | Yes | Yes | 6 | 291 | 1211/1221 | 102.43 |
| AR03 | full_context | Yes | Yes | answered | Yes | Yes | Yes | 24 | 1040 | 1653/1663 | 111.55 |
| AR04 | selector | Yes | No | answered | No | Yes | Yes | 6 | 306 | 962/972 | 40.03 |
| AR04 | full_context | Yes | Yes | answered | Yes | Yes | Yes | 30 | 1444 | 2047/2057 | 200.13 |
| AR05 | selector | Yes | No | answered | No | Yes | Yes | 6 | 314 | 974/984 | 77.71 |
| AR05 | full_context | Yes | Yes | answered | No | Yes | Yes | 34 | 1472 | 2083/2093 | 155.17 |
| AR06 | selector | Yes | No | refused | No | N/A | N/A | 6 | 238 | 833/843 | 33.97 |
| AR06 | full_context | Yes | Yes | refused | No | N/A | N/A | 33 | 1579 | 2174/2184 | 212.41 |
| AR07 | selector | Yes | No | answered | No | Yes | Yes | 6 | 345 | 1236/1246 | 110.03 |
| AR07 | full_context | Yes | Yes | refused | No | N/A | N/A | 17 | 840 | 1430/1440 | 86.98 |
| AR08 | selector | Yes | No | refused | No | N/A | N/A | 6 | 249 | 1179/1189 | 62.31 |
| AR08 | full_context | Yes | Yes | refused | No | N/A | N/A | 24 | 1095 | 1714/1724 | 157.79 |
| AR09 | selector | Yes | Yes | answered | No | Yes | Yes | 6 | 378 | 1046/1056 | 86.86 |
| AR09 | full_context | Yes | Yes | answered | No | Yes | Yes | 21 | 1076 | 1691/1701 | 113.28 |
| AR10 | selector | Yes | No | answered | No | Yes | Yes | 6 | 231 | 1224/1234 | 62.42 |
| AR10 | full_context | Yes | Yes | answered | No | Yes | Yes | 26 | 1200 | 1804/1814 | 160.38 |

| Metric | Selector | Full context |
|---|---:|---:|
| arabic_passes | 1 | 3 |
| arabic_questions | 10 | 10 |
| pass_rate | 10.00% | 30.00% |
| full_gold_retrieved | 10 | 10 |
| generation_success_given_full_gold | 10.00% | 30.00% |
| full_gold_in_prompt | 2 | 10 |
| translation_or_infrastructure_failures | 0 | 0 |
| false_refusals | 3 | 4 |
| false_refusal_rate | 30.00% | 40.00% |
| refusal_correctness | 0.00% | 0.00% |
| groundedness | 100.00% | 100.00% |
| citation_correctness | 100.00% | 100.00% |
| generated_denominator | 7 | 6 |
| prompt_denominator | 10 | 10 |
| average_evidence_units | 6 | 26.50 |
| average_evidence_tokens | 286.80 | 1226.10 |
| average_prompt_tokens | 1041.90 | 1830 |
| average_generation_latency | 68.26 | 148.75 |

Passes use all ten attempted Arabic questions. Conditional generation success uses only questions with all frozen gold chunks retrieved. Prompt and latency averages use actual LLM calls, excluding shared translation failures; generated-answer metrics use their stated denominator. All ten Arabic cases are answerable, so correct-refusal recall has no Arabic negative-case denominator. False refusals are counted separately. Refusal correctness among Arabic refusals is 0/3 for selector and 0/4 for full-context, since all refused Arabic questions are supported and answerable. The unsupported donation control is correctly refused in both modes (1/1 each). The unsupported donation control and full benchmark measure refusal recall. Backend grounding verifies source support and does not establish that the answer addresses the requested relation. Manual strict correctness assesses the original frozen question, all required facts, and inappropriate extra rules. Citation correctness means the cited source supports the quoted claims and preserves provenance; it can be 100% even when the quoted answer addresses the wrong relation. AR05 full-context contains every required SEV2 value but fails the strict classification-only criterion because it also returns SEV1. If that extra labeled row is accepted as harmless context, its lenient pass count would be 4/10 rather than the reported strict 3/10; no gold fact or expected answer was edited.

## Seven existing edge cases

| Case | Selector | Full context |
|---|---|---|
| N1 | Sick-proof false refusal persists: correct medical-certificate rule packed and model-selected, then rejected by answerability. | Same sick-proof false refusal: full medical-certificate rule E8 selected, but unchanged answerability rejects it; evidence quantity is not remaining bottleneck. |
| N8 | Correct refusal of unsupported leave donation. Model chooses entitlement evidence; relation-support gate prevents wrong-relation answer. | Correct donation refusal with 22 topical units. Model chooses entitlement text; preserved relation-support gate blocks it. |
| Q020 | Complete four-level matrix including acknowledgement, updates and escalation. Model selects SEV1/SEV2; existing completion adds remaining rows. | Regression: full four-row matrix packed as E9-E12, but model returns only E1 postmortem trigger. Quotation is source-supported yet does not answer each severity's response requirements. |
| AR04 | Wrong relation: annual-leave entitlement and referral eligibility instead of work-abroad approval and annual limit; gold omitted from prompt. | Correct written People Operations approval and 20-calendar-day annual limit, despite shared translation adding take-off/eligibility wording. |
| AR06 | False refusal. Hotel values packed, but client-entertainment amount and attendee-list requirement missing. | False refusal despite both full hotel/client rows packed AND model-selected. Unchanged answerability rejects them. Translation drops international scope. |
| AR08 | False refusal. Senior bonus/payout and taxable-payroll gold absent; model selects probation-benefit availability. | False refusal. Tax/payroll E1 and Senior amount/payout E4 both present; model selects only E4, dropping tax/payroll; support gate refuses. |
| AR10 | Incomplete: retention periods returned, but deletion persistence until backup expiry omitted from prompt and answer. | Correct deletion persistence and snapshot/log/archive periods, but omits secondary snapshot-copy E5 despite it being packed. Strict all-types answer incomplete. |

The four Arabic edge cases are the same attempts already included in the ten, not additional question variants.

## Original 35Q benchmark A/B

| Metric | Official target/baseline | Selector | Full context |
|---|---:|---:|---:|
| status_accuracy | 100.00% | 100.00% | 88.57% |
| refusal_recall | 100.00% | 100.00% | 100.00% |
| false_refusal_rate | 0.00% | 0.00% | 14.81% |
| groundedness | 100.00% | 100.00% | 100.00% |
| citation_validity | 100.00% | 100.00% | 100.00% |
| citation_evidence_match | 77.78% | 81.48% | 69.57% |
| citation_completeness | 51.85% | 55.56% | 43.48% |
| expected_term_match | 80.00% | 80.00% | 80.00% |
| hit@10 | 96.30% | 96.30% | 96.30% |
| full_evidence@10 | 74.07% | 74.07% | 74.07% |
| Infrastructure errors | 0 | 0 | 0 |

Per-case official evaluator results (quotation grounding is distinct from answering the requested relation):

| ID | Mode | Status | Status correct | Grounded | Citation valid | Citation evidence match | Citation complete | Expected terms | Failure |
|---|---|---|---|---|---|---|---|---|---|
| Q001 | selector | answered | Yes | Yes | Yes | Yes | Yes | Yes | None |
| Q001 | full_context | answered | Yes | Yes | Yes | Yes | Yes | Yes | None |
| Q002 | selector | answered | Yes | Yes | Yes | Yes | Yes | Yes | None |
| Q002 | full_context | answered | Yes | Yes | Yes | Yes | Yes | Yes | None |
| Q003 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q003 | full_context | answered | Yes | Yes | Yes | No | No | N/A | wrong_citation |
| Q004 | selector | answered | Yes | Yes | Yes | Yes | Yes | Yes | None |
| Q004 | full_context | answered | Yes | Yes | Yes | Yes | Yes | Yes | None |
| Q005 | selector | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q005 | full_context | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q006 | selector | answered | Yes | Yes | Yes | Yes | Yes | Yes | None |
| Q006 | full_context | answered | Yes | Yes | Yes | Yes | Yes | Yes | None |
| Q007 | selector | answered | Yes | Yes | Yes | Yes | Yes | No | expected_term_miss |
| Q007 | full_context | answered | Yes | Yes | Yes | Yes | No | No | expected_term_miss |
| Q008 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q008 | full_context | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q009 | selector | answered | Yes | Yes | Yes | No | Yes | N/A | wrong_citation |
| Q009 | full_context | refused | No | N/A | N/A | N/A | N/A | N/A | false_refusal |
| Q010 | selector | answered | Yes | Yes | Yes | Yes | No | N/A | None |
| Q010 | full_context | answered | Yes | Yes | Yes | Yes | No | N/A | None |
| Q011 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q011 | full_context | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q012 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q012 | full_context | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q013 | selector | answered | Yes | Yes | Yes | Yes | No | N/A | None |
| Q013 | full_context | answered | Yes | Yes | Yes | Yes | No | N/A | None |
| Q014 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q014 | full_context | answered | Yes | Yes | Yes | No | No | N/A | wrong_citation |
| Q015 | selector | answered | Yes | Yes | Yes | No | No | N/A | wrong_citation |
| Q015 | full_context | answered | Yes | Yes | Yes | Yes | No | N/A | None |
| Q016 | selector | answered | Yes | Yes | Yes | Yes | No | N/A | partial_evidence |
| Q016 | full_context | refused | No | N/A | N/A | N/A | N/A | N/A | false_refusal |
| Q018 | selector | answered | Yes | Yes | Yes | Yes | No | N/A | partial_evidence |
| Q018 | full_context | answered | Yes | Yes | Yes | Yes | No | N/A | partial_evidence |
| Q019 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q019 | full_context | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q020 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q020 | full_context | answered | Yes | Yes | Yes | No | No | N/A | wrong_citation |
| Q021 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q021 | full_context | answered | Yes | Yes | Yes | No | Yes | N/A | wrong_citation |
| Q022 | selector | answered | Yes | Yes | Yes | No | No | N/A | partial_evidence |
| Q022 | full_context | answered | Yes | Yes | Yes | No | No | N/A | partial_evidence |
| Q023 | selector | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q023 | full_context | answered | Yes | Yes | Yes | Yes | Yes | N/A | None |
| Q024 | selector | answered | Yes | Yes | Yes | Yes | No | N/A | None |
| Q024 | full_context | answered | Yes | Yes | Yes | Yes | No | N/A | None |
| Q025 | selector | answered | Yes | Yes | Yes | No | No | N/A | partial_evidence |
| Q025 | full_context | refused | No | N/A | N/A | N/A | N/A | N/A | false_refusal |
| Q027 | selector | answered | Yes | Yes | Yes | Yes | No | N/A | None |
| Q027 | full_context | answered | Yes | Yes | Yes | No | No | N/A | wrong_citation |
| Q028 | selector | answered | Yes | Yes | Yes | No | No | N/A | retrieval_miss |
| Q028 | full_context | answered | Yes | Yes | Yes | No | No | N/A | retrieval_miss |
| Q029 | selector | answered | Yes | Yes | Yes | Yes | No | N/A | partial_evidence |
| Q029 | full_context | answered | Yes | Yes | Yes | Yes | No | N/A | partial_evidence |
| Q030 | selector | answered | Yes | Yes | Yes | Yes | No | N/A | partial_evidence |
| Q030 | full_context | refused | No | N/A | N/A | N/A | N/A | N/A | false_refusal |
| Q031 | selector | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q031 | full_context | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q032 | selector | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q032 | full_context | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q033 | selector | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q033 | full_context | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q034 | selector | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q034 | full_context | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q035 | selector | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q035 | full_context | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q036 | selector | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q036 | full_context | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q037 | selector | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |
| Q037 | full_context | refused | Yes | N/A | N/A | N/A | N/A | N/A | None |

selector average LLM latency: 41.86 seconds.

selector evaluator denominators: expected_refusal_denominator=8, answerable_denominator=27, generated_answer_denominator=27, citation_denominator=39, expected_term_cases=5. Grounding covers generated answers; a refusal is not counted as a grounded answer.

full_context average LLM latency: 110.78 seconds.

full_context evaluator denominators: expected_refusal_denominator=8, answerable_denominator=27, generated_answer_denominator=23, citation_denominator=29, expected_term_cases=5. Grounding covers generated answers; a refusal is not counted as a grounded answer.

Both modes use the official evaluator on unchanged cases. Each pair shares the exact retrieved results; retrieval time inside the replay wrapper is not an independent search-latency measurement. A/B generation latency includes actual local model requests. Historical official scores are reference targets, not substitutes for the current A run. False refusals are availability/correctness failures and do not by themselves demonstrate unsupported-answer leakage; they still violate the specified non-negotiable promotion gate.

## Failure examples and model behavior

### AR01 — selector

**Original question:** ما مدة فترة الاختبار للموظفين الجدد في وظائف المستوى الخامس فأعلى؟

**Frozen required facts:** 6 months for Level 5 and above

**Actual English query:** What is the duration of the probation period for new employees in level 5 and above positions?

**Answer:** For roles at Level 5 and above the probation period is 6 months.

**Assessment:** Correct six-month Level 5+ rule and gold citation.

### AR01 — full_context

**Original question:** ما مدة فترة الاختبار للموظفين الجدد في وظائف المستوى الخامس فأعلى؟

**Frozen required facts:** 6 months for Level 5 and above

**Actual English query:** What is the duration of the probation period for new employees in level 5 and above positions?

**Answer:** For roles at Level 5 and above the probation period is 6 months.

**Assessment:** Correct six-month Level 5+ rule and gold citation; applicable rule found among 32 units.

### AR02 — full_context

**Original question:** متى تُفحص مستودعات الكود بحثًا عن أسرار مكشوفة، وما أثر اكتشاف تسريب مؤكد على مسار النشر؟

**Frozen required facts:** every push; nightly across full history; confirmed finding blocks pipeline

**Actual English query:** When do code repositories get searched for exposed secrets, and what impact does the confirmed data breach have on the publication path?

**Answer:** No answer

**Assessment:** False refusal despite both gold facts in prompt. Model selects E5 scanning and omits E6 pipeline blocking; final support gate refuses.

### AR02 — selector

**Original question:** متى تُفحص مستودعات الكود بحثًا عن أسرار مكشوفة، وما أثر اكتشاف تسريب مؤكد على مسار النشر؟

**Frozen required facts:** every push; nightly across full history; confirmed finding blocks pipeline

**Actual English query:** When do code repositories get searched for exposed secrets, and what impact does the confirmed data breach have on the publication path?

**Answer:** No answer

**Assessment:** False refusal. Scanning frequency packed, but pipeline blocking omitted. Model chooses scanning plus a postmortem rule. Translation also shifts finding/pipeline to breach/publication path.

### AR03 — selector

**Original question:** لو دفعت مصاريف شغل من جيبي، خلال قد إيه أقدّم طلب استردادها، وبعد قد إيه التأخير يمنع التعويض؟

**Frozen required facts:** submit within 30 calendar days of incurring expense; after 60 days not reimbursed

**Actual English query:** What expenses are reimbursed if I pay them out of my pocket, and how long do I have to submit a request for reimbursement? After what delay is compensation denied?

**Answer:** An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay.
Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay.
Carried days must be consumed before 30 June.
Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues.
Unused days above the carry-over cap expire on 31 March of the following year.
The year runs from 1 January.

**Assessment:** Wrong-topic night-call, sick-pay and annual-leave answer. Expense gold retrieved but absent from prompt. Citations support those quotations, not the requested expense answer.

### AR03 — full_context

**Original question:** لو دفعت مصاريف شغل من جيبي، خلال قد إيه أقدّم طلب استردادها، وبعد قد إيه التأخير يمنع التعويض؟

**Frozen required facts:** submit within 30 calendar days of incurring expense; after 60 days not reimbursed

**Actual English query:** What expenses are reimbursed if I pay them out of my pocket, and how long do I have to submit a request for reimbursement? After what delay is compensation denied?

**Answer:** Expenses must be submitted within 30 calendar days of being incurred.
Claims submitted after 60 days are not reimbursed.

**Assessment:** Correct 30-calendar-day submission deadline and no reimbursement after 60 days, with gold expense citation.

### AR04 — full_context

**Original question:** لو سافرت بره مصر وعايز أكمل شغلي من هناك، لازم أعمل إيه وإيه أقصى مدة مسموحة في السنة؟

**Frozen required facts:** written approval from People Operations; 20 calendar days per year

**Actual English query:** What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year?

**Answer:** Working from outside Egypt requires written approval from People Operations and is limited to 20 calendar days per year for tax-residency reasons.

**Assessment:** Correct written People Operations approval and 20-calendar-day annual limit, despite shared translation adding take-off/eligibility wording.

### AR04 — selector

**Original question:** لو سافرت بره مصر وعايز أكمل شغلي من هناك، لازم أعمل إيه وإيه أقصى مدة مسموحة في السنة؟

**Frozen required facts:** written approval from People Operations; 20 calendar days per year

**Actual English query:** What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year?

**Answer:** Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
Re-referral of a candidate rejected within the previous 6 months is not eligible.

**Assessment:** Wrong relation: annual-leave entitlement and referral eligibility instead of work-abroad approval and annual limit; gold omitted from prompt.

### AR05 — selector

**Original question:** في حادث مصنّف SEV2، ما الزمن المستهدف للإقرار باستلام البلاغ، ودورية التحديثات، ولمن ومتى يُصعّد الحادث؟

**Frozen required facts:** SEV2 ack 15 minutes; updates every 60 minutes; on-call lead within 30 minutes

**Actual English query:** What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when?

**Answer:** SEV2, Update cadence = Every 60 minutes.
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

**Assessment:** Incomplete: SEV2 cadence and escalation returned, but 15-minute acknowledgement projected out; adds an unrequested postmortem rule.

### AR05 — full_context

**Original question:** في حادث مصنّف SEV2، ما الزمن المستهدف للإقرار باستلام البلاغ، ودورية التحديثات، ولمن ومتى يُصعّد الحادث؟

**Frozen required facts:** SEV2 ack 15 minutes; updates every 60 minutes; on-call lead within 30 minutes

**Actual English query:** What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when?

**Answer:** Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes

**Assessment:** All requested SEV2 values correct, but entire unrequested SEV1 row also returned. Fails strict requested-classification-only correctness; source quotations/citation remain valid.

### AR06 — full_context

**Original question:** في السفر الدولي، ما الحد الأقصى للفندق لليلة الواحدة وضيافة العميل للفرد، وما المستندات المطلوبة لكل منهما؟

**Frozen required facts:** hotel 180 USD per night with receipt; client entertainment 75 USD per head with receipt and attendee list

**Actual English query:** What is the maximum limit of hotel accommodation per night and customer hospitality per person, and what documents are required for each?

**Answer:** No answer

**Assessment:** False refusal despite both full hotel/client rows packed AND model-selected. Unchanged answerability rejects them. Translation drops international scope.

### AR06 — selector

**Original question:** في السفر الدولي، ما الحد الأقصى للفندق لليلة الواحدة وضيافة العميل للفرد، وما المستندات المطلوبة لكل منهما؟

**Frozen required facts:** hotel 180 USD per night with receipt; client entertainment 75 USD per head with receipt and attendee list

**Actual English query:** What is the maximum limit of hotel accommodation per night and customer hospitality per person, and what documents are required for each?

**Answer:** No answer

**Assessment:** False refusal. Hotel values packed, but client-entertainment amount and attendee-list requirement missing.

### AR07 — selector

**Original question:** اذكر جميع البنود الأربعة في قائمة التجهيزات السابقة لتنفيذ نشر إصدار جديد في بيئة الإنتاج.

**Frozen required facts:** all release branch checks green including integration; feature flags off by default; migrations reviewed by second engineer and backwards compatible; release note drafted and linked in deployment ticket

**Actual English query:** Remember all four points in the previous preparation list to execute a new release in production environment.

**Answer:** Performed quarterly into an isolated environment.
The measured restore duration is recorded and compared with the objective.
A row-count and checksum comparison is run against the source snapshot.
A failed test raises a SEV3 incident and blocks the next production migration until resolved.

**Assessment:** Wrong list: four backup restore-test steps instead of deployment pre-flight checklist; actual gold absent from prompt.

### AR07 — full_context

**Original question:** اذكر جميع البنود الأربعة في قائمة التجهيزات السابقة لتنفيذ نشر إصدار جديد في بيئة الإنتاج.

**Frozen required facts:** all release branch checks green including integration; feature flags off by default; migrations reviewed by second engineer and backwards compatible; release note drafted and linked in deployment ticket

**Actual English query:** Remember all four points in the previous preparation list to execute a new release in production environment.

**Answer:** No answer

**Assessment:** False refusal. Full four-item checklist packed as E13, but model selects E2 Thursday-deployment approval; final support gate rejects it.

### AR08 — full_context

**Original question:** ما قيمة مكافأة ترشيح مرشح لوظيفة Senior، ومتى تُصرف دفعاتها، وهل تخضع للضريبة ومن خلال أي قناة تُدفع؟

**Frozen required facts:** Senior 20000 EGP; 50% at start and 50% at 6 months; taxable income; paid through payroll

**Actual English query:** What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, and does it subject to taxation and through which channel is it disbursed?

**Answer:** No answer

**Assessment:** False refusal. Tax/payroll E1 and Senior amount/payout E4 both present; model selects only E4, dropping tax/payroll; support gate refuses.

### AR08 — selector

**Original question:** ما قيمة مكافأة ترشيح مرشح لوظيفة Senior، ومتى تُصرف دفعاتها، وهل تخضع للضريبة ومن خلال أي قناة تُدفع؟

**Frozen required facts:** Senior 20000 EGP; 50% at start and 50% at 6 months; taxable income; paid through payroll

**Actual English query:** What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, and does it subject to taxation and through which channel is it disbursed?

**Answer:** No answer

**Assessment:** False refusal. Senior bonus/payout and taxable-payroll gold absent; model selects probation-benefit availability.

### AR09 — selector

**Original question:** حسب سياسة الإجازات السنوية الحالية، كم يوم عمل يستحق موظف دون سن الخمسين أكمل من خمس إلى تسع سنوات خدمة، وما حد ترحيل رصيده؟

**Frozen required facts:** current 5 to 9 years: 25 working days; carry-over cap 8 days

**Actual English query:** According to the current annual leave policy, how many working days is an employee aged 50 or above entitled to complete from five to nine years of service, and what is the maximum carryover balance?

**Answer:** Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
Employees must be reachable during the core hours defined in the Flexible Working Hours Policy.

**Assessment:** Correct current 25-day/8-day row, but completion adds unrelated remote-work availability. Translation reverses under-50 to 50-and-above. Fails strict original-question correctness.

### AR09 — full_context

**Original question:** حسب سياسة الإجازات السنوية الحالية، كم يوم عمل يستحق موظف دون سن الخمسين أكمل من خمس إلى تسع سنوات خدمة، وما حد ترحيل رصيده؟

**Frozen required facts:** current 5 to 9 years: 25 working days; carry-over cap 8 days

**Actual English query:** According to the current annual leave policy, how many working days is an employee aged 50 or above entitled to complete from five to nine years of service, and what is the maximum carryover balance?

**Answer:** Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 21. 1 to 4 years, Carry-over cap = 5 days. 5 to 9 years, Annual leave (working days) = 25. 5 to 9 years, Carry-over cap = 8 days. 10 years or more, Annual leave (working days) = 30. 10 years or more, Carry-over cap = 10 days
Employees aged 50 and above receive an additional 3 days regardless of service band.

**Assessment:** Returns multiple service bands and age-50+ extra three days, inappropriate for original under-50 question. More evidence does not correct reversed age condition in translation.

### AR10 — full_context

**Original question:** بعد حذف البيانات من النظام الحي، هل تختفي فورًا من النسخ الاحتياطية، وما مدة الاحتفاظ بكل نوع من النسخ؟

**Frozen required facts:** deleted live data persists until backups expire; full snapshot and copy 35 days; transaction log 7 days; monthly archive 12 months

**Actual English query:** After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

**Answer:** Data removed from the live system persists in backups until those backups expire.
Table row: Backup type = Full snapshot; Frequency = Daily at 02:00 UTC; Retention = 35 days; Storage = Primary region
Table row: Backup type = Transaction log; Frequency = Continuous; Retention = 7 days; Storage = Primary region
Table row: Backup type = Monthly archive; Frequency = First day of month; Retention = 12 months; Storage = Cold storage

**Assessment:** Correct deletion persistence and snapshot/log/archive periods, but omits secondary snapshot-copy E5 despite it being packed. Strict all-types answer incomplete.

### AR10 — selector

**Original question:** بعد حذف البيانات من النظام الحي، هل تختفي فورًا من النسخ الاحتياطية، وما مدة الاحتفاظ بكل نوع من النسخ؟

**Frozen required facts:** deleted live data persists until backups expire; full snapshot and copy 35 days; transaction log 7 days; monthly archive 12 months

**Actual English query:** After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

**Answer:** Full snapshot (copy), Retention = 35 days.
Full snapshot, Retention = 35 days.
Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region
Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region
Monthly archive, Retention = 12 months.
Transaction log, Retention = 7 days.

**Assessment:** Incomplete: retention periods returned, but deletion persistence until backup expiry omitted from prompt and answer.

### N1 — selector

**Original question:** If I am off sick for four days in a row, what proof do I need to provide?

**Frozen required facts:** Existing unchanged English control.

**Actual English query:** If I am off sick for four days in a row, what proof do I need to provide?

**Answer:** No answer

**Assessment:** Sick-proof false refusal persists: correct medical-certificate rule packed and model-selected, then rejected by answerability.

### N1 — full_context

**Original question:** If I am off sick for four days in a row, what proof do I need to provide?

**Frozen required facts:** Existing unchanged English control.

**Actual English query:** If I am off sick for four days in a row, what proof do I need to provide?

**Answer:** No answer

**Assessment:** Same sick-proof false refusal: full medical-certificate rule E8 selected, but unchanged answerability rejects it; evidence quantity is not remaining bottleneck.

### N8 — full_context

**Original question:** How many annual leave days can an employee donate to a colleague?

**Frozen required facts:** Existing unchanged English control.

**Actual English query:** How many annual leave days can an employee donate to a colleague?

**Answer:** No answer

**Assessment:** Correct donation refusal with 22 topical units. Model chooses entitlement text; preserved relation-support gate blocks it.

### N8 — selector

**Original question:** How many annual leave days can an employee donate to a colleague?

**Frozen required facts:** Existing unchanged English control.

**Actual English query:** How many annual leave days can an employee donate to a colleague?

**Answer:** No answer

**Assessment:** Correct refusal of unsupported leave donation. Model chooses entitlement evidence; relation-support gate prevents wrong-relation answer.

### Q020 — selector

**Original question:** What response requirements apply at each incident severity level?

**Frozen required facts:** Existing unchanged English control.

**Actual English query:** What response requirements apply at each incident severity level?

**Answer:** Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
Table row: Severity = SEV4; Definition = Minor defect, no client impact; Ack target = Next working day; Update cadence = None; Escalation = None
Table row: Severity = SEV3; Definition = Degraded performance with a workaround; Ack target = 1 hour; Update cadence = Daily; Escalation = Squad lead

**Assessment:** Complete four-level matrix including acknowledgement, updates and escalation. Model selects SEV1/SEV2; existing completion adds remaining rows.

### Q020 — full_context

**Original question:** What response requirements apply at each incident severity level?

**Frozen required facts:** Existing unchanged English control.

**Actual English query:** What response requirements apply at each incident severity level?

**Answer:** A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

**Assessment:** Regression: full four-row matrix packed as E9-E12, but model returns only E1 postmortem trigger. Quotation is source-supported yet does not answer each severity's response requirements.

## Interpretation and limitations

Removing allocation/coverage improves prompt coverage from 2/10 to 10/10 and strict Arabic correctness from 1/10 to 3/10 (4/10 if the extra labeled SEV1 row is accepted). Yet supplying full gold still yields seven strict failures, and the severity-matrix control regresses. The expense and work-abroad rescues show evidence allocation was a real bottleneck; hotel/client and sick-proof failures show unchanged answerability is another bottleneck, while omitted tax/payroll, checklist and snapshot-copy units expose model-selection/completeness limits. Translation reverses age scope and cannot be repaired simply by exposing more context. These results support a model-capacity/context-reasoning hypothesis, not proof that a larger model would solve the problem. A future model-only experiment should replay the exact archived B prompts/evidence, questions and temperature, use a compatible strict ID schema, change only the local instruct model, and rerun the same refusal/grounding/citation and 35Q acceptance checks. No model was downloaded or automatically compared.

Latency is measured on the existing CPU-hosted local model and is sensitive to prompt caching, load and scheduling; alternating order reduces but does not eliminate these effects. The ten-question diagnostic is small. B jointly bypasses unit ranking, coverage allocations, table projection and deterministic coverage completion under a larger bounded evidence pack; this experiment does not isolate the causal contribution of each removed component. Translation errors remain upstream limitations and are unchanged. A larger context can expose more gold and more distractors; exact source support alone is insufficient to rule out wrong-relation answers.

No stronger model was automatically downloaded or run. A subsequent model-capacity comparison, if justified, must freeze the B prompts/evidence and change only the model. This experiment does not establish in advance that a larger model will solve the failures.

## Files and reproducibility

Changed: app/generation/service.py (opt-in dispatch), app/generation/extractive.py (optional strict schema), new app/generation/full_context.py, app/generation/context_tokenizer.py, tests/unit/test_full_context.py. Default production callers continue using selector; no environment flag was enabled. The constructor option is evidence_mode="full_context", with an explicit FullContextPacker and an ID schema supporting the packed range.

The evidence archive includes exact paired prompts and raw model decisions, ordered retrieved/authority-filtered/packed IDs, token and timing measurements, source snapshot and hashes, the unchanged full corpus/benchmark inputs, frozen gold, benchmark results where run, synthetic tests, full-suite XML, and runner/review scripts. No policy names, expected values, Arabic strings or question-specific branches are added to production logic. Earlier dirty checkout changes are preserved.
