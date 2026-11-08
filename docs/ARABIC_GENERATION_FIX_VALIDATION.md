# Arabic generation fix — validation report

26 October 2026. Frozen questions and gold retained; frontend, presentation, retrieval and translation unchanged.

## Result and recommendation

Arabic strict pass rate: **5/10**, versus **1/10**. Generation success with full gold: **5/8 = 62.5%**, versus **11.1%**. REVERT: the safety acceptance gate did not pass. The four production files were restored byte-for-byte to the pre-task snapshot; the candidate and its tests remain archived. Do not deploy this candidate.

This is a bounded improvement, not evidence of general Arabic reliability. The small diagnostic and the 35Q benchmark measure different things; supported source quotations can still be incomplete or answer the wrong relation.

## Primary and secondary root causes

Primary: evidence allocation and coverage reservations overrode good unit rankings. For example, the expense deadline units and deletion-persistence sentence were highly ranked but displaced by other timing/payment reservations or repeated table representations. Six of eight baseline generation failures were assigned primarily to evidence selection/packing.

Secondary: flattened table cells duplicated structured rows; partial header semantics removed a requested acknowledgement field; component scoring lacked complementary coverage; completeness propagated an inappropriate required plan. Translation altered scope or qualifiers, and one baseline translation request timed out. No baseline gold-unit extraction loss was demonstrated. Wrong model choices often followed an already incomplete pack, so they are not independent proof that the LLM alone caused the loss.

## Arabic path and exact loss stages

Every executed selector receives the exact English query used by retrieval. English stopwords, token/topic heuristics, component splitting, relation probes, list intent, and number/entity checks therefore operate on translated English, not raw Arabic. The unchanged original Arabic and actual translation are retained in the trace. No Arabic keyword list, replacement translation, new translation call, or corrected-English rerun was introduced.

The companion BEFORE_LOSS_AUDIT.md contains a fact-level loss table for each of the eight baseline full-gold failures. Its JSON contains retrieved and authority-filtered IDs, extracted candidate units, scores, coverage groups, exact LLM prompt, model-selected IDs, answers and citations. In this implementation curator selection and packing are a single operation; those columns deliberately share membership rather than pretending they are independently observed stages.

## General changes

- Evidence extraction splits flattened numeric-leading table sentences and removes only exact cell duplicates represented by a retained structured row; qualified prose remains.
- Coverage planning confines broad timing/eligibility reservations to their subject source and requires more than a generic shared word for an external prerequisite reservation.
- Each explicit question component is scored in the existing cross-encoder batch. Its representative can reserve capacity before structural groups consume the budget. This allocates evidence; existing grounding and refusal checks still decide support.
- Unit scoring carries document-title context as well as the section, so generic headings retain their subject. Titles are not inserted into the asserted evidence text. Component reservations inherit explicitly named identifier scope from the whole question.
- Complete table-row coverage is reserved when a quantifier refers to that table’s row-key vocabulary. A bare “documents for each” does not mean every row in every table.
- Projection retains generic timing-only columns when operational response/update/escalation timing is requested, protecting partially understood headers.

- Explicit financial-treatment requests preserve their administrative evidence, including ordinary inflections such as taxation. An incidental conditional clause does not request all eligibility prerequisites.
- Short list members contribute to relevance scoring in the same batch while the complete list remains the evidence unit sent to generation.

- A single referenced source list receives a closed coverage plan. Completion returns that complete list rather than an unrelated neighboring rule, while preserving the model-refusal and final support gates. Coordinated requests are excluded from this exclusive rule, and the canonical required-membership contract is tested.

No policy names, chunk IDs, Arabic keywords, expected values, or frozen question strings occur in the production changes. There is no extra LLM call, no new model, no retrieval-depth increase and no weakened grounding threshold. Final answer construction and answerability implementation were left unchanged; completion now applies the planned closed-list scope before those checks.

## Files changed in this task

- app/generation/evidence.py
- app/generation/coverage_planning.py
- app/generation/table_projection.py
- app/generation/coverage.py
- tests/unit/test_component_evidence_packing.py
- tests/integration/test_component_translation_path.py

Other dirty checkout files predate this task and were preserved. generation-only.patch isolates this task’s production changes from those earlier edits.

Three earlier candidates completed the frozen ten questions and three controls while generic selection defects were refined. A later draft was superseded during focused testing to preserve the required-coverage contract for closed-list completion. All draft records are retained, and none was promoted to the full benchmark. The final results below are from one complete run of the final source snapshot, with every question and gold expectation unchanged.

A subsequent partial attempt encountered repeated translation timeouts while the model runner was loading. It was stopped, its records and service logs were retained under infrastructure_attempt, and the model was loaded with an empty load request before restarting the complete frozen set. No timeout or model setting was changed. These aborted partial records are not mixed into the final-run metrics.

## Regression tests

24 new synthetic cases cover complementary components, a moderate-scoring missing component versus redundant higher scores, three packing budgets, exact table-cell deduplication with qualified prose, unrelated timing headings, partially understood timing columns, low-overlap semantic selection, full short lists, wrong-relation refusal, model-refusal preservation, invalid-score rejection, and two Arabic multipart selector-path forms. Existing broader table, relation, runtime, completeness, coverage and integration tests also run in the full suite.

Full Python suite: **1145 passed, 0 failed, 0 errors, 1 xfailed**. Machine-readable results are in full_suite_release.xml.

## Frozen Arabic 10Q before/after

| ID | Full gold retrieved | Gold extracted | Gold selected | Gold packed | Final correct | Classification |
|---|---|---|---|---|---|---|
| AR01 | No | No | No | No | No | RETRIEVAL_ERROR |
| AR02 | No | No | No | No | No | RETRIEVAL_ERROR |
| AR03 | Yes | Yes | Yes | Yes | Yes | PASS |
| AR04 | Yes | Yes | No | No | No | GENERATION_ERROR |
| AR05 | Yes | Yes | Yes | Yes | Yes | PASS |
| AR06 | Yes | Yes | Yes | Yes | No | GENERATION_ERROR |
| AR07 | Yes | Yes | Yes | Yes | Yes | PASS |
| AR08 | Yes | Yes | Yes | Yes | No | GENERATION_ERROR |
| AR09 | Yes | Yes | Yes | Yes | Yes | PASS |
| AR10 | Yes | Yes | Yes | Yes | Yes | PASS |

Passes: 5/10. Retrieval/unavailable-evidence failures: 2; generation failures: 3; translation-service failures: 2. Translation failures are a subset of unavailable-evidence failures under the diagnostic's three-label convention, not additional failures and not demonstrated search-ranking misses.

Retrieval ran on 8/10 attempts, with 0 full-gold ranking misses at generation depth. The executed-search denominator is separate from the all-attempts hit rates below.

Gold Hit@10: 80%. Full Gold@10: 80%. Full gold at generation depth 12: 8/10. Generation success conditional on full gold: 5/8 = 62.5%.

### AR01 — RETRIEVAL_ERROR

ما مدة فترة الاختبار للموظفين الجدد في وظائف المستوى الخامس فأعلى؟

**Actual retrieval/selector query:** Not reached

**Gold:** HR-005_Probation_and_Confirmation_Policy-0002

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Six months for Level 5 and above | No | No | No | No | No | No | No |

**Final answer:** No answer

**Citations:** 

**Assessment:** The unchanged translation service timed out before retrieval in this final run. No generation result exists. Under the required three-label convention this is unavailable evidence / RETRIEVAL_ERROR, with an operational translation cause rather than a ranking or generation failure.

**Remaining stage:** translation availability

### AR02 — RETRIEVAL_ERROR

متى تُفحص مستودعات الكود بحثًا عن أسرار مكشوفة، وما أثر اكتشاف تسريب مؤكد على مسار النشر؟

**Actual retrieval/selector query:** Not reached

**Gold:** TEC-006_Secrets_Management_Standard-0006

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Every push and nightly full history | No | No | No | No | No | No | No |
| Confirmed finding blocks pipeline | No | No | No | No | No | No | No |

**Final answer:** No answer

**Citations:** 

**Assessment:** The unchanged translation service timed out before retrieval in this final run. No generation result exists. Under the required three-label convention this is unavailable evidence / RETRIEVAL_ERROR, with an operational translation cause rather than a ranking or generation failure.

**Remaining stage:** translation availability

### AR03 — PASS

لو دفعت مصاريف شغل من جيبي، خلال قد إيه أقدّم طلب استردادها، وبعد قد إيه التأخير يمنع التعويض؟

**Actual retrieval/selector query:** What expenses are reimbursed if I pay them out of my pocket, and how long do I have to submit a request for reimbursement? After what delay is compensation denied?

**Gold:** HR-006_Expense_and_Reimbursement_Policy-0002

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Submission within 30 calendar days | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| After 60 days no reimbursement | Yes | Yes | Yes | Yes | Yes | Yes | Yes |

**Final answer:** Claims submitted after 60 days are not reimbursed.
Expenses must be submitted within 30 calendar days of being incurred.

**Citations:** HR-006_Expense_and_Reimbursement_Policy-0002

**Assessment:** Both frozen expense deadlines are selected and returned: submission within 30 calendar days and no reimbursement after 60 days. Only the supporting gold chunk is cited, and the previous unrelated additions are absent.

**Remaining stage:** none

### AR04 — GENERATION_ERROR

لو سافرت بره مصر وعايز أكمل شغلي من هناك، لازم أعمل إيه وإيه أقصى مدة مسموحة في السنة؟

**Actual retrieval/selector query:** What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year?

**Gold:** HR-003_Remote_Work_Policy-0006

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Written People Operations approval | Yes | Yes | No | No | No | No | No |
| 20 calendar days per year | Yes | Yes | No | No | No | No | No |

**Final answer:** Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days

**Citations:** HR-001_Annual_Leave_Policy-0003

**Assessment:** The gold work-abroad rule is retrieved at rank 3 and extracted, but annual-leave rows consume the evidence pack after translation changes work abroad into take-off/eligibility language. The answer gives a 30-day annual-leave entitlement instead of written People Operations approval and the 20-calendar-day work-abroad cap. This remains a generation failure with translation drift upstream.

**Remaining stage:** selection / translated scope

### AR05 — PASS

في حادث مصنّف SEV2، ما الزمن المستهدف للإقرار باستلام البلاغ، ودورية التحديثات، ولمن ومتى يُصعّد الحادث؟

**Actual retrieval/selector query:** What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when?

**Gold:** TEC-002_Incident_Response_and_Severity_Matrix-0002

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| SEV2 acknowledgement 15 minutes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| SEV2 updates every 60 minutes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| SEV2 on-call lead within 30 minutes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |

**Final answer:** The status page is updated within 20 minutes of a SEV1 being declared, and within 60 minutes for a SEV2.
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
Escalate early; escalation is not a failure.

**Citations:** TEC-002_Incident_Response_and_Severity_Matrix-0004, TEC-002_Incident_Response_and_Severity_Matrix-0002, TEC-008_On-call_Rotation_Handbook-0003

**Assessment:** The SEV2 gold row now supplies all three requested values: acknowledgement 15 minutes, updates every 60 minutes, and on-call lead within 30 minutes. The gold citation supports each value. Extra communication timing and early-escalation advice are supported incident-response context, although unnecessarily verbose.

**Remaining stage:** none

### AR06 — GENERATION_ERROR

في السفر الدولي، ما الحد الأقصى للفندق لليلة الواحدة وضيافة العميل للفرد، وما المستندات المطلوبة لكل منهما؟

**Actual retrieval/selector query:** What is the maximum limit of hotel accommodation per night and customer hospitality per person, and what documents are required for each?

**Gold:** HR-006_Expense_and_Reimbursement_Policy-0003

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Hotel international 180 USD | Yes | Yes | Yes | Yes | Yes | Yes | No |
| Hotel receipt | Yes | Yes | Yes | Yes | Yes | Yes | No |
| Client entertainment 75 USD | Yes | Yes | Yes | Yes | Yes | Yes | No |
| Client receipt and attendee list | Yes | Yes | Yes | Yes | Yes | Yes | No |

**Final answer:** No answer

**Citations:** 

**Assessment:** The complete hotel and client-entertainment rows survive packing and are selected by the model, including international amounts, receipts and attendee list. Completeness adds an unrelated probation statement for the underspecified documentation clause, and answerability refuses. The missing-row packing defect is fixed, but the supported original question still fails.

**Remaining stage:** completeness / answerability

### AR07 — PASS

اذكر جميع البنود الأربعة في قائمة التجهيزات السابقة لتنفيذ نشر إصدار جديد في بيئة الإنتاج.

**Actual retrieval/selector query:** Remember all four points in the previous preparation list to execute a new release in production environment.

**Gold:** TEC-001_Production_Deployment_Runbook-0003

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Green release checks including integration | Yes | Yes | Yes | Yes | Yes | No | Yes |
| Flags off by default | Yes | Yes | Yes | Yes | Yes | No | Yes |
| Second engineer and compatibility | Yes | Yes | Yes | Yes | Yes | No | Yes |
| Release note linked | Yes | Yes | Yes | Yes | Yes | No | Yes |

**Final answer:** All checks green on the release branch, including the integration suite.
Feature flags for the release set to off by default.
Database migrations reviewed by a second engineer and confirmed backwards compatible.
The release note drafted and linked in the deployment ticket.

**Citations:** TEC-001_Production_Deployment_Runbook-0003

**Assessment:** The model initially selects a release-freeze rule. The planned closed-list completion replaces that neighboring rule with the complete pre-flight list; the ordinary support check then passes. All four frozen requirements and the exact gold citation are returned, with no added checklist items.

**Remaining stage:** none

### AR08 — GENERATION_ERROR

ما قيمة مكافأة ترشيح مرشح لوظيفة Senior، ومتى تُصرف دفعاتها، وهل تخضع للضريبة ومن خلال أي قناة تُدفع؟

**Actual retrieval/selector query:** What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, and does it subject to taxation and through which channel is it disbursed?

**Gold:** HR-014_Employee_Referral_Bonus_Programme-0003, HR-014_Employee_Referral_Bonus_Programme-0005

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Senior 20,000 EGP | Yes | Yes | Yes | Yes | Yes | Yes | No |
| 50% start / 50% six months | Yes | Yes | Yes | Yes | Yes | Yes | No |
| Taxable through payroll | Yes | Yes | Yes | Yes | Yes | Yes | No |

**Final answer:** No answer

**Citations:** 

**Assessment:** Both gold chunks are retrieved, the Senior amount/payout row and tax/payroll sentence are extracted, packed, selected and preserved by completeness. All required facts are present in the selected evidence, yet answerability returns false and the supported question is refused. The baseline timed out before this generation path, so this newly observed failure must not be misrepresented as a retrieval miss or a demonstrated regression.

**Remaining stage:** answerability false refusal

### AR09 — PASS

حسب سياسة الإجازات السنوية الحالية، كم يوم عمل يستحق موظف دون سن الخمسين أكمل من خمس إلى تسع سنوات خدمة، وما حد ترحيل رصيده؟

**Actual retrieval/selector query:** According to the current annual leave policy, how many working days is an employee aged 50 or above entitled to complete from five to nine years of service, and what is the maximum carryover balance?

**Gold:** HR-001_Annual_Leave_Policy-0003

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Current 25 working days | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Carryover 8 days | Yes | Yes | Yes | Yes | Yes | Yes | Yes |

**Final answer:** Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days

**Citations:** HR-001_Annual_Leave_Policy-0003

**Assessment:** The final answer gives the correct current-policy values for the original under-50 Arabic question: 25 working days and 8 days carry-over, citing the current gold chunk. The unrelated remote-work obligation is gone. Translation still reverses under-50 to 50-or-above; the final numbers happen to match the original because the age supplement is not selected. This pass does not establish translation correctness.

**Remaining stage:** none

### AR10 — PASS

بعد حذف البيانات من النظام الحي، هل تختفي فورًا من النسخ الاحتياطية، وما مدة الاحتفاظ بكل نوع من النسخ؟

**Actual retrieval/selector query:** After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

**Gold:** PRD-007_Atlas_Data_Retention_Requirements-0005, TEC-004_Database_Backup_and_Restore_Procedure-0002

| Required fact | Retrieved | Extracted | Selected | Packed | Sent to LLM | Model selected | Used in final |
|---|---|---|---|---|---|---|---|
| Deleted live data persists until backup expiry | Yes | Yes | Yes | Yes | Yes | No | Yes |
| Full snapshots 35 days | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Copy 35 days | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Transaction log 7 days | Yes | Yes | Yes | Yes | Yes | No | Yes |
| Monthly archive 12 months | Yes | Yes | Yes | Yes | Yes | No | Yes |

**Final answer:** Data removed from the live system persists in backups until those backups expire.
Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region
Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region
Table row: Backup type = Transaction log; Retention = 7 days; Storage = Primary region
Table row: Backup type = Monthly archive; Retention = 12 months; Storage = Cold storage

**Citations:** PRD-007_Atlas_Data_Retention_Requirements-0005, TEC-004_Database_Backup_and_Restore_Procedure-0002

**Assessment:** Completion combines both gold chunks: live deletion leaves data in backups until expiry, full snapshot and copy each retain 35 days, transaction log 7 days, and monthly archive 12 months. All facts are returned with both gold citations, rather than answering only 35 days.

**Remaining stage:** none

## Three unchanged exploratory cases

| Case | Expected | Actual | Assessment |
|---|---|---|---|
| N1 | answered | refused | The unchanged sick-leave proof question still falsely refuses despite the correct certificate rule being retrieved, packed and selected. This known exploratory failure remains unresolved. |
| N8 | refused | refused | The unchanged leave-donation question correctly refuses. Annual-leave entitlement is not accepted as support for the unsupported donation relation. |
| Q020 | answered | answered | The unchanged severity-matrix control returns all four severity rows with definition, acknowledgement, update and escalation fields, citing the gold matrix chunk. The earlier incomplete-matrix failure does not recur. |

## Original 35Q benchmark

The original 35 rows and saved corpus were reused unchanged. Configuration: hybrid BM25/dense/RRF with the existing cross-encoder; candidate depth 20; generation depth 12; six evidence units; same Ollama model and temperature; neighbor expansion disabled. The existing official evaluator and its warm-up were used. Model/service settings and input hashes accompany the run.

| Metric | User-specified official baseline | After |
|---|---:|---:|
| status_accuracy | 100.00% | 94.29% |
| refusal_recall | 100.00% | 87.50% |
| false_refusal_rate | 0.00% | 3.70% |
| groundedness | 100.00% | 96.30% |
| citation_validity | 100.00% | 100.00% |
| citation_evidence_match | 77.78% | 73.08% |
| citation_completeness | 51.85% | 57.69% |
| expected_term_match | 80.00% | 60.00% |
| Hit@10 | 96.30% | 96.30% |
| FullEvidence@10 | 74.07% | 74.07% |
| Infrastructure errors | 0 | 0 |

The latest pre-task local snapshot (15 October) reported citation evidence match 81.48% and completeness 55.56%; the comparison above intentionally retains the baseline supplied in this request. Its safety metrics matched the supplied baseline.

## Remaining weaknesses and deployment status

Translation scope/polarity errors and the fixed translation timeout remain outside this generation-only change. Some component representatives can still be topically related rather than answer the requested relation, and completeness may add them. The closed-list case passed, but AR04, AR06, AR08 and the sick-proof control remain unresolved. Benchmark Q018 failed groundedness, Q030 falsely refused, and Q036 answered an unsupported question. Do not describe this as solved Arabic QA or infer population accuracy from ten questions.

REVERT: the safety acceptance gate did not pass. The four production files were restored byte-for-byte to the pre-task snapshot; the candidate and its tests remain archived. Do not deploy this candidate.

Validation ran in an isolated source snapshot inside the existing container using its real Ollama service and a temporary index from saved chunks. The active API worker was not rebuilt or deployed, and its in-memory index identity is not claimed. The local checkout was restored to the pre-task generation sources after this candidate failed the safety gate. Candidate sources and tests are archived for investigation. The full-suite result above describes the rejected candidate, not a claim that rollback restores historical live benchmark scores. Presentation/frontend were not changed.

## Reproducibility

The archive includes the before-loss audit, after traces (including every semantic scoring pair and output), exact frozen gold, source/input fingerprints, benchmark result, full-suite XML, task-only patch, new regression tests, and diagnostic scripts. Candidate source hashes were verified against the run manifest before rollback. Corpus, benchmark and gold hashes were unchanged. Rollback hash verification is recorded in rollback.json.

## Verified rollback

The rejected candidate is archived, and all four production files match their pre-task bytes. The two candidate test files were moved out of the checkout and retained in the evidence archive. Earlier uncommitted project changes were preserved.

Post-rollback full Python suite: **1121 passed, 0 failed, 0 errors, 1 xfailed**. The 35Q benchmark above belongs to the rejected candidate; it was not repeated after rollback, so historical live scores are not claimed as revalidated.
