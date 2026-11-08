# Arabic 10-question diagnostic

Date: 24 October 2026. Diagnosis only; no fixes or threshold changes.

## Scope and method

Exactly 10 supported Arabic questions were authored from the existing 312 saved chunks covering 36 documents. Gold chunk IDs, expected answers, and required facts were saved before any query: `2026-10-24T15:42:43.252271+00:00` UTC. Gold SHA-256: `024073ee7bdc4989f552b2d80358458ddf76d6a31631c50cedea270b4799edf3`. All chunk IDs were validated against the corpus. The question mix is 2 direct factual, 2 low-overlap paraphrase, 2 table/structured, 1 list, 1 multi-part, 1 current-policy, and 1 related-concepts question.

The diagnostic calls the deployed `RagService.query` once per question in a separate process inside the existing Docker API container, using the actual Ollama service. The diagnostic rebuilds only a temporary in-memory retrieval object from the existing saved chunks; it does not ingest PDFs, change the live API index, edit production files, restart services, or change settings. Container source hashes matched every local application source file. This is an instrumented replay of the deployed pipeline on the saved corpus, not an HTTP export of the active API worker’s in-memory index; identity with that inaccessible in-memory index is not claimed.

Read-only observers wrap existing calls and record returned values; they do not replace translations or make extra retrieval/model calls. Original Arabic, raw translation output, the exact English string passed to retrieval, BM25/dense/RRF/reranker results, authority filtering, created/projected/packed evidence units, model selection, completeness, answerability, and the final answer/citations are retained in the trace. Gold answers and facts are never passed to the model.

Live settings: BM25 plus `sentence-transformers/all-MiniLM-L6-v2`; RRF k=60, branch/fusion candidate depth 20; `cross-encoder/ms-marco-MiniLM-L-6-v2` reranker; generation candidate depth 12; evidence limit 6; extractive generation; neighbor expansion off. Translation is enabled with `llama3:8b-instruct-q4_K_M` and a 30-second timeout; generation uses the same model with the existing 600-second timeout. No score cutoff, retrieval depth, evidence budget, or timeout was changed.

All expected answers were judged against the saved source evidence, not external policy knowledge. No question was chosen or changed after seeing its result. A startup serialization error occurred before the first question; its empty output was retained and no query was repeated.

## Results

Gold@10 means at least one required chunk in the reranked top 10. Full Gold@10 requires every required chunk. Primary failures use the actual generation candidate depth of 12, not top 10: a chunk at rank 11 or 12 is available to generation. A higher-ranked distractor alone does not make an outcome a retrieval failure.

AR08 failed with a translation-service timeout before retrieval; its final result is a service error, not answered/refused. To retain the requested three primary labels it is counted as RETRIEVAL_ERROR (gold unavailable to generation), with translation_contributed=true. This is not a ranking-quality failure. Hit metrics use all 10 attempted questions, counting this unavailable result as a miss; retrieval-only metrics for the 9 executed searches are reported separately. No retry was made.

| ID | Arabic question | Gold evidence (document/chunk) | Gold@10 | Full Gold@10 | Final result | Primary outcome |
|---|---|---|---|---|---|---|
| AR01 | ما مدة فترة الاختبار للموظفين الجدد في وظائف المستوى الخامس فأعلى؟ | HR-005/0002 | Yes | Yes | answered | PASS |
| AR02 | متى تُفحص مستودعات الكود بحثًا عن أسرار مكشوفة، وما أثر اكتشاف تسريب مؤكد على مسار النشر؟ | TEC-006/0006 | Yes | Yes | refused | GENERATION_ERROR |
| AR03 | لو دفعت مصاريف شغل من جيبي، خلال قد إيه أقدّم طلب استردادها، وبعد قد إيه التأخير يمنع التعويض؟ | HR-006/0002 | Yes | Yes | answered | GENERATION_ERROR |
| AR04 | لو سافرت بره مصر وعايز أكمل شغلي من هناك، لازم أعمل إيه وإيه أقصى مدة مسموحة في السنة؟ | HR-003/0006 | Yes | Yes | answered | GENERATION_ERROR |
| AR05 | في حادث مصنّف SEV2، ما الزمن المستهدف للإقرار باستلام البلاغ، ودورية التحديثات، ولمن ومتى يُصعّد الحادث؟ | TEC-002/0002 | Yes | Yes | answered | GENERATION_ERROR |
| AR06 | في السفر الدولي، ما الحد الأقصى للفندق لليلة الواحدة وضيافة العميل للفرد، وما المستندات المطلوبة لكل منهما؟ | HR-006/0003 | Yes | Yes | refused | GENERATION_ERROR |
| AR07 | اذكر جميع البنود الأربعة في قائمة التجهيزات السابقة لتنفيذ نشر إصدار جديد في بيئة الإنتاج. | TEC-001/0003 | Yes | Yes | answered | GENERATION_ERROR |
| AR08 | ما قيمة مكافأة ترشيح مرشح لوظيفة Senior، ومتى تُصرف دفعاتها، وهل تخضع للضريبة ومن خلال أي قناة تُدفع؟ | HR-014/0003, HR-014/0005 | No | No | error | RETRIEVAL_ERROR |
| AR09 | حسب سياسة الإجازات السنوية الحالية، كم يوم عمل يستحق موظف دون سن الخمسين أكمل من خمس إلى تسع سنوات خدمة، وما حد ترحيل رصيده؟ | HR-001/0003 | Yes | Yes | answered | GENERATION_ERROR |
| AR10 | بعد حذف البيانات من النظام الحي، هل تختفي فورًا من النسخ الاحتياطية، وما مدة الاحتفاظ بكل نوع من النسخ؟ | PRD-007/0005, TEC-004/0002 | Yes | Yes | answered | GENERATION_ERROR |

## Aggregate measures

| Measure | Result |
|---|---|
| Questions | 10 |
| Passed | 1/10 |
| Retrieval failures | 1 |
| Generation/evidence-selection failures | 8 |
| Translation contributed | 6 |
| Gold Hit@1 | 5/10 = 50% |
| Gold Hit@3 | 8/10 = 80% |
| Gold Hit@5 | 8/10 = 80% |
| Gold Hit@10 | 9/10 = 90% |
| Full Gold@10 | 9/10 = 90% |
| Retrieval executed / service errors before retrieval | 9 / 1 |
| Full gold available at generation depth 12 | 9/10 |
| Generation success given full gold | 1/9 = 11.1% |
| Generation failures despite full gold | 8/9 |

Generation success given full gold = correctly answered, complete, supported, correctly cited results with full required gold in the depth-12 candidates / all questions with full required gold in those candidates. These are descriptive results for this deliberately small set, not population accuracy estimates.

Among executed retrieval calls only: Hit@1 = 5/9; Hit@3 = 8/9; Hit@5 = 8/9; Hit@10 = 9/9; Full Gold@10 = 9/9. Translation contribution is a qualitative flag: semantic drift or an operational translation failure; it is not a measured causal effect.

## Per-question evidence and diagnosis

### AR01 — PASS

**Category:** direct_factual. **Detected language:** ar. **Translation:** succeeded; calls=1.

**Arabic query:** ما مدة فترة الاختبار للموظفين الجدد في وظائف المستوى الخامس فأعلى؟

**Query actually passed to retrieval:** What is the duration of the probation period for new employees in level 5 and above positions?

**Expected answer:** فترة الاختبار ستة أشهر للوظائف في المستوى الخامس فأعلى، وليست مدة الثلاثة أشهر العامة.

**Gold chunks:** `HR-005_Probation_and_Confirmation_Policy-0002`

**Source provenance:** HR-005_Probation_and_Confirmation_Policy.pdf, page(s) 1, 1. Probation period

**Gold ranks at generation depth:** `HR-005_Probation_and_Confirmation_Policy-0002`: 1

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `HR-005_Probation_and_Confirmation_Policy-0002` | 1 / 32.389180 | 1 / 0.836663 | 1 / 0.032787 | 8.916430 |
| 2 | `HR-005_Probation_and_Confirmation_Policy-0004` | 18 / 8.871348 | 2 / 0.618269 | 6 / 0.028950 | 2.494569 |
| 3 | `HR-003_Remote_Work_Policy-0004` | 4 / 13.744121 | 3 / 0.616439 | 2 / 0.031498 | -0.945947 |
| 4 | `HR-005_Probation_and_Confirmation_Policy-0006` | 6 / 11.615395 | 6 / 0.522463 | 4 / 0.030303 | -1.809883 |
| 5 | `HR-005_Probation_and_Confirmation_Policy-0005` | 5 / 13.347979 | 5 / 0.526052 | 3 / 0.030769 | -2.023063 |
| 6 | `HR-005_Probation_and_Confirmation_Policy-0003` | 13 / 9.582511 | 7 / 0.479541 | 8 / 0.028624 | -2.588110 |
| 7 | `HR-015_Overtime_and_On-call_Compensation-0002` | 2 / 17.546767 | 11 / 0.416501 | 5 / 0.030214 | -2.599480 |
| 8 | `HR-008_Performance_Review_Cycle-0003` | 3 / 13.976181 | 18 / 0.352486 | 7 / 0.028694 | -5.231796 |
| 9 | `HR-014_Employee_Referral_Bonus_Programme-0003` | Not in returned branch set | 8 / 0.475942 | 12 / 0.014706 | -5.282363 |
| 10 | `HR-005_Probation_and_Confirmation_Policy-0001` | Not in returned branch set | 4 / 0.578597 | 9 / 0.015625 | -6.224845 |

**Candidates at depth 12:** `HR-005_Probation_and_Confirmation_Policy-0002`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-003_Remote_Work_Policy-0004`, `HR-005_Probation_and_Confirmation_Policy-0006`, `HR-005_Probation_and_Confirmation_Policy-0005`, `HR-005_Probation_and_Confirmation_Policy-0003`, `HR-015_Overtime_and_On-call_Compensation-0002`, `HR-008_Performance_Review_Cycle-0003`, `HR-014_Employee_Referral_Bonus_Programme-0003`, `HR-005_Probation_and_Confirmation_Policy-0001`, `HR-013_Learning_and_Development_Budget-0002`, `HR-001_Annual_Leave_Policy-0005`

**After authority/version filtering:** `HR-005_Probation_and_Confirmation_Policy-0002`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-003_Remote_Work_Policy-0004`, `HR-005_Probation_and_Confirmation_Policy-0006`, `HR-005_Probation_and_Confirmation_Policy-0005`, `HR-005_Probation_and_Confirmation_Policy-0003`, `HR-015_Overtime_and_On-call_Compensation-0002`, `HR-008_Performance_Review_Cycle-0003`, `HR-014_Employee_Referral_Bonus_Programme-0003`, `HR-005_Probation_and_Confirmation_Policy-0001`, `HR-013_Learning_and_Development_Budget-0002`, `HR-001_Annual_Leave_Policy-0005`

**Candidates entering evidence selection:** `HR-005_Probation_and_Confirmation_Policy-0002`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-003_Remote_Work_Policy-0004`, `HR-005_Probation_and_Confirmation_Policy-0006`, `HR-005_Probation_and_Confirmation_Policy-0005`, `HR-005_Probation_and_Confirmation_Policy-0003`, `HR-015_Overtime_and_On-call_Compensation-0002`, `HR-008_Performance_Review_Cycle-0003`, `HR-014_Employee_Referral_Bonus_Programme-0003`, `HR-005_Probation_and_Confirmation_Policy-0001`, `HR-013_Learning_and_Development_Budget-0002`, `HR-001_Annual_Leave_Policy-0005`

**Evidence-unit trace:** 52 created; 52 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `HR-005_Probation_and_Confirmation_Policy-0002:s2`: For roles at Level 5 and above the probation period is 6 months.
- `HR-005_Probation_and_Confirmation_Policy-0002:s1`: All new employees serve a probation period of 3 months from the start date.
- `HR-005_Probation_and_Confirmation_Policy-0004:s1`: Probation may be extended once, by a maximum of 6 weeks, where the manager documents specific objectives and the employee receives them in writing.
- `HR-005_Probation_and_Confirmation_Policy-0003:s2`: A confirmation decision no later than 5 working days before the probation end date.
- `HR-005_Probation_and_Confirmation_Policy-0006:s1`: Medical insurance starts on the first day of employment.
- `HR-005_Probation_and_Confirmation_Policy-0005:s2`: After confirmation the notice period is defined in the employment contract.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E1"]}`

**Mapped selected units:** `HR-005_Probation_and_Confirmation_Policy-0002:s2`

**Units after completeness:** `HR-005_Probation_and_Confirmation_Policy-0002:s2`

**Selected chunk IDs:** `HR-005_Probation_and_Confirmation_Policy-0002`

**Answerability decisions:** [True]

**Completeness decision:** completed

**Final status/internal reason:** answered / metadata_authority

**Observed stage errors:** None

**Final answer:** For roles at Level 5 and above the probation period is 6 months.

**Citations:** `HR-005_Probation_and_Confirmation_Policy-0002`

**Citation match:** The sole citation exactly matches the gold chunk and supports the six-month answer.

**Translation assessment:** Faithful: preserves new employees, probation, and Level 5-and-above scope. Translation contributed: No.

**Diagnosis:** Gold ranked first, the model selected the Level 5-and-above sentence rather than the general three-month rule, and answerability passed.

**Primary stage:** none

**Required-fact assessment:** The requested six-month probation period and role-level qualification are both present; no unrelated rule is asserted.

### AR02 — GENERATION_ERROR

**Category:** direct_factual. **Detected language:** ar. **Translation:** succeeded; calls=1.

**Arabic query:** متى تُفحص مستودعات الكود بحثًا عن أسرار مكشوفة، وما أثر اكتشاف تسريب مؤكد على مسار النشر؟

**Query actually passed to retrieval:** When do code repositories get searched for exposed secrets, and what impact does the confirmed data breach have on the publication path?

**Expected answer:** تُفحص المستودعات مع كل دفع للكود وليليًا عبر السجل الكامل، ويؤدي الاكتشاف المؤكد إلى إيقاف مسار النشر.

**Gold chunks:** `TEC-006_Secrets_Management_Standard-0006`

**Source provenance:** TEC-006_Secrets_Management_Standard.pdf, page(s) 1, 5. Scanning

**Gold ranks at generation depth:** `TEC-006_Secrets_Management_Standard-0006`: 2

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `TEC-006_Secrets_Management_Standard-0004` | Not in returned branch set | 4 / 0.385541 | 12 / 0.015625 | -6.137295 |
| 2 | `TEC-006_Secrets_Management_Standard-0006` | 2 / 14.813196 | 3 / 0.402274 | 1 / 0.032002 | -6.147844 |
| 3 | `TEC-006_Secrets_Management_Standard-0001` | 19 / 7.517060 | 2 / 0.408374 | 4 / 0.028787 | -7.196436 |
| 4 | `TEC-006_Secrets_Management_Standard-0002` | 8 / 9.080631 | 1 / 0.485689 | 2 / 0.031099 | -8.239108 |
| 5 | `TEC-006_Secrets_Management_Standard-0005` | 14 / 7.913624 | 5 / 0.354958 | 3 / 0.028898 | -8.844752 |
| 6 | `TEC-009_Postmortem_Policy_and_Template-0002` | 1 / 17.144936 | Not in returned branch set | 9 / 0.016393 | -9.453444 |
| 7 | `TEC-002_Incident_Response_and_Severity_Matrix-0004` | 13 / 7.999115 | 19 / 0.215041 | 8 / 0.026357 | -9.931355 |
| 8 | `HR-009_Code_of_Conduct-0001` | 9 / 8.769984 | Not in returned branch set | 18 / 0.014493 | -9.943936 |
| 9 | `HR-010_Acceptable_Use_of_Information_Systems-0004` | 17 / 7.859700 | 7 / 0.285942 | 6 / 0.027912 | -10.214851 |
| 10 | `TEC-007_Release_and_Versioning_Policy-0006` | Not in returned branch set | 6 / 0.327139 | 15 / 0.015152 | -10.418933 |

**Candidates at depth 12:** `TEC-006_Secrets_Management_Standard-0004`, `TEC-006_Secrets_Management_Standard-0006`, `TEC-006_Secrets_Management_Standard-0001`, `TEC-006_Secrets_Management_Standard-0002`, `TEC-006_Secrets_Management_Standard-0005`, `TEC-009_Postmortem_Policy_and_Template-0002`, `TEC-002_Incident_Response_and_Severity_Matrix-0004`, `HR-009_Code_of_Conduct-0001`, `HR-010_Acceptable_Use_of_Information_Systems-0004`, `TEC-007_Release_and_Versioning_Policy-0006`, `TEC-003_API_Gateway_Configuration_Standard-0003`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002`

**After authority/version filtering:** `TEC-006_Secrets_Management_Standard-0004`, `TEC-006_Secrets_Management_Standard-0006`, `TEC-006_Secrets_Management_Standard-0001`, `TEC-006_Secrets_Management_Standard-0002`, `TEC-006_Secrets_Management_Standard-0005`, `TEC-009_Postmortem_Policy_and_Template-0002`, `TEC-002_Incident_Response_and_Severity_Matrix-0004`, `HR-009_Code_of_Conduct-0001`, `HR-010_Acceptable_Use_of_Information_Systems-0004`, `TEC-007_Release_and_Versioning_Policy-0006`, `TEC-003_API_Gateway_Configuration_Standard-0003`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002`

**Candidates entering evidence selection:** `TEC-006_Secrets_Management_Standard-0004`, `TEC-006_Secrets_Management_Standard-0006`, `TEC-006_Secrets_Management_Standard-0001`, `TEC-006_Secrets_Management_Standard-0002`, `TEC-006_Secrets_Management_Standard-0005`, `TEC-009_Postmortem_Policy_and_Template-0002`, `TEC-002_Incident_Response_and_Severity_Matrix-0004`, `HR-009_Code_of_Conduct-0001`, `HR-010_Acceptable_Use_of_Information_Systems-0004`, `TEC-007_Release_and_Versioning_Policy-0006`, `TEC-003_API_Gateway_Configuration_Standard-0003`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002`

**Evidence-unit trace:** 36 created; 36 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `TEC-006_Secrets_Management_Standard-0004:s2`: Raise a SEV2 incident if the secret grants access to client data.
- `TEC-006_Secrets_Management_Standard-0002:s2`: Secrets are never committed to a repository, never placed in a container image, and never passed as command-line arguments.
- `TEC-006_Secrets_Management_Standard-0004:s4`: Record the exposure in the security register within 24 hours.
- `TEC-006_Secrets_Management_Standard-0005:s1`: Developers use short-lived credentials issued by the secrets manager.
- `TEC-006_Secrets_Management_Standard-0006:s1`: Repositories are scanned on every push and nightly across full history.
- `TEC-009_Postmortem_Policy_and_Template-0002:s1`: A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E5", "E6"]}`

**Mapped selected units:** `TEC-006_Secrets_Management_Standard-0006:s1`, `TEC-009_Postmortem_Policy_and_Template-0002:s1`

**Units after completeness:** `TEC-006_Secrets_Management_Standard-0006:s1`, `TEC-009_Postmortem_Policy_and_Template-0002:s1`

**Selected chunk IDs:** `TEC-006_Secrets_Management_Standard-0006`, `TEC-009_Postmortem_Policy_and_Template-0002`

**Answerability decisions:** [False]

**Completeness decision:** completed

**Final status/internal reason:** refused / insufficient_question_support

**Observed stage errors:** None

**Final answer:** No answer

**Citations:** None

**Citation match:** No citations were returned because the final result was refused, despite the gold chunk being present at rank 2.

**Translation assessment:** The technical deployment pipeline became 'publication path', and a confirmed exposed-secret finding became a 'confirmed data breach'. This semantic drift plausibly contributed to selection of incident/postmortem evidence; no corrected-query counterfactual was run. Translation contributed: Yes.

**Diagnosis:** The full gold chunk was retrieved. Packing kept its scanning-frequency sentence but omitted 'A confirmed finding blocks the pipeline.' The model selected the scanning sentence plus unrelated postmortem evidence. Completeness did not restore the missing requested consequence, and answerability then rejected the selection. This is not a retrieval failure.

**Primary stage:** evidence selection

**Required-fact assessment:** The packed/selected scanning sentence covered every push and nightly full-history scans, but the required pipeline-blocking consequence was missing; the user received no answer.

### AR03 — GENERATION_ERROR

**Category:** low_overlap_paraphrase. **Detected language:** ar. **Translation:** succeeded; calls=1.

**Arabic query:** لو دفعت مصاريف شغل من جيبي، خلال قد إيه أقدّم طلب استردادها، وبعد قد إيه التأخير يمنع التعويض؟

**Query actually passed to retrieval:** What expenses are reimbursed if I pay them out of my pocket, and how long do I have to submit a request for reimbursement? After what delay is compensation denied?

**Expected answer:** يجب تقديم المصروفات خلال 30 يومًا تقويميًا من تحملها؛ المطالبات المقدمة بعد 60 يومًا لا تُعوّض. لا نفترض حكمًا إضافيًا للفترة بينهما.

**Gold chunks:** `HR-006_Expense_and_Reimbursement_Policy-0002`

**Source provenance:** HR-006_Expense_and_Reimbursement_Policy.pdf, page(s) 1, 1. General rules

**Gold ranks at generation depth:** `HR-006_Expense_and_Reimbursement_Policy-0002`: 1

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `HR-006_Expense_and_Reimbursement_Policy-0002` | 1 / 14.720907 | 1 / 0.566759 | 1 / 0.032787 | 1.609610 |
| 2 | `HR-006_Expense_and_Reimbursement_Policy-0001` | 13 / 9.886166 | 2 / 0.456392 | 3 / 0.029828 | -5.779665 |
| 3 | `HR-013_Learning_and_Development_Budget-0005` | 18 / 9.228943 | 7 / 0.301207 | 4 / 0.027746 | -6.387301 |
| 4 | `HR-003_Remote_Work_Policy-0005` | 3 / 13.589477 | Not in returned branch set | 8 / 0.015873 | -6.431461 |
| 5 | `HR-007_Business_Travel_Policy-0005` | Not in returned branch set | 4 / 0.327331 | 10 / 0.015625 | -7.022491 |
| 6 | `HR-011_Parental_Leave_Policy-0002` | 14 / 9.789538 | 14 / 0.246623 | 5 / 0.027027 | -7.118752 |
| 7 | `HR-007_Business_Travel_Policy-0002` | Not in returned branch set | 5 / 0.321963 | 12 / 0.015385 | -7.966604 |
| 8 | `TEC-008_On-call_Rotation_Handbook-0005` | 6 / 11.707691 | Not in returned branch set | 13 / 0.015152 | -8.128626 |
| 9 | `HR-001_Annual_Leave_Policy-0005` | Not in returned branch set | 9 / 0.276307 | 19 / 0.014493 | -8.231190 |
| 10 | `HR-011_Parental_Leave_Policy-0005` | 4 / 13.032696 | Not in returned branch set | 9 / 0.015625 | -8.484252 |

**Candidates at depth 12:** `HR-006_Expense_and_Reimbursement_Policy-0002`, `HR-006_Expense_and_Reimbursement_Policy-0001`, `HR-013_Learning_and_Development_Budget-0005`, `HR-003_Remote_Work_Policy-0005`, `HR-007_Business_Travel_Policy-0005`, `HR-011_Parental_Leave_Policy-0002`, `HR-007_Business_Travel_Policy-0002`, `TEC-008_On-call_Rotation_Handbook-0005`, `HR-001_Annual_Leave_Policy-0005`, `HR-011_Parental_Leave_Policy-0005`, `HR-012_Sick_Leave_and_Medical_Certificates-0004`, `TEC-008_On-call_Rotation_Handbook-0004`

**After authority/version filtering:** `HR-006_Expense_and_Reimbursement_Policy-0002`, `HR-006_Expense_and_Reimbursement_Policy-0001`, `HR-013_Learning_and_Development_Budget-0005`, `HR-003_Remote_Work_Policy-0005`, `HR-007_Business_Travel_Policy-0005`, `HR-011_Parental_Leave_Policy-0002`, `HR-007_Business_Travel_Policy-0002`, `TEC-008_On-call_Rotation_Handbook-0005`, `HR-001_Annual_Leave_Policy-0005`, `HR-011_Parental_Leave_Policy-0005`, `HR-012_Sick_Leave_and_Medical_Certificates-0004`, `TEC-008_On-call_Rotation_Handbook-0004`

**Candidates entering evidence selection:** `HR-006_Expense_and_Reimbursement_Policy-0002`, `HR-006_Expense_and_Reimbursement_Policy-0001`, `HR-013_Learning_and_Development_Budget-0005`, `HR-003_Remote_Work_Policy-0005`, `HR-007_Business_Travel_Policy-0005`, `HR-011_Parental_Leave_Policy-0002`, `HR-007_Business_Travel_Policy-0002`, `TEC-008_On-call_Rotation_Handbook-0005`, `HR-001_Annual_Leave_Policy-0005`, `HR-011_Parental_Leave_Policy-0005`, `HR-012_Sick_Leave_and_Medical_Certificates-0004`, `TEC-008_On-call_Rotation_Handbook-0004`

**Evidence-unit trace:** 24 created; 24 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `TEC-008_On-call_Rotation_Handbook-0005:s1`: An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay.
- `HR-012_Sick_Leave_and_Medical_Certificates-0004:s1`: Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay.
- `HR-001_Annual_Leave_Policy-0005:s2`: Carried days must be consumed before 30 June.
- `HR-001_Annual_Leave_Policy-0005:s3`: Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues.
- `HR-001_Annual_Leave_Policy-0005:s1`: Unused days above the carry-over cap expire on 31 March of the following year.
- `HR-012_Sick_Leave_and_Medical_Certificates-0004:s2`: The year runs from 1 January.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E2"]}`

**Mapped selected units:** `HR-012_Sick_Leave_and_Medical_Certificates-0004:s1`

**Units after completeness:** `TEC-008_On-call_Rotation_Handbook-0005:s1`, `HR-012_Sick_Leave_and_Medical_Certificates-0004:s1`, `HR-001_Annual_Leave_Policy-0005:s2`, `HR-001_Annual_Leave_Policy-0005:s3`, `HR-001_Annual_Leave_Policy-0005:s1`, `HR-012_Sick_Leave_and_Medical_Certificates-0004:s2`

**Selected chunk IDs:** `HR-001_Annual_Leave_Policy-0005`, `HR-012_Sick_Leave_and_Medical_Certificates-0004`, `TEC-008_On-call_Rotation_Handbook-0005`

**Answerability decisions:** [True]

**Completeness decision:** completed

**Final status/internal reason:** answered / filename_supersession

**Observed stage errors:** None

**Final answer:** An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay.
Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay.
Carried days must be consumed before 30 June.
Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues.
Unused days above the carry-over cap expire on 31 March of the following year.
The year runs from 1 January.

**Citations:** `TEC-008_On-call_Rotation_Handbook-0005`, `HR-012_Sick_Leave_and_Medical_Certificates-0004`, `HR-001_Annual_Leave_Policy-0005`

**Citation match:** All three citations are unrelated to the requested expense deadlines; none is the gold expense-policy chunk.

**Translation assessment:** Translation adds a request to enumerate reimbursable expenses and renders reimbursement as compensation in its last clause. The original asks only submission and exclusion deadlines. This scope drift is a plausible contributor, not proven by a counterfactual; the correct gold still ranked first. Translation contributed: Yes.

**Diagnosis:** Gold ranked first and survived authority filtering. Coverage planning reserved six unrelated timing/payment units, crowding the expense evidence out of the six-unit pack. The model selected sick-leave evidence; completeness expanded it to all six unrelated units, and answerability incorrectly accepted the result.

**Primary stage:** evidence selection

**Required-fact assessment:** Neither the 30-calendar-day submission deadline nor the exclusion after 60 days appears in the answer. The response instead discusses on-call rest, sick leave, and annual-leave payout.

### AR04 — GENERATION_ERROR

**Category:** low_overlap_paraphrase. **Detected language:** ar. **Translation:** succeeded; calls=1.

**Arabic query:** لو سافرت بره مصر وعايز أكمل شغلي من هناك، لازم أعمل إيه وإيه أقصى مدة مسموحة في السنة؟

**Query actually passed to retrieval:** What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year?

**Expected answer:** يلزم الحصول على موافقة كتابية من People Operations، والحد الأقصى 20 يومًا تقويميًا في السنة لأسباب الإقامة الضريبية.

**Gold chunks:** `HR-003_Remote_Work_Policy-0006`

**Source provenance:** HR-003_Remote_Work_Policy.pdf, page(s) 1, 5. Working from outside Egypt

**Gold ranks at generation depth:** `HR-003_Remote_Work_Policy-0006`: 3

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `HR-011_Parental_Leave_Policy-0002` | Not in returned branch set | 5 / 0.463823 | 13 / 0.015385 | -3.650012 |
| 2 | `HR-011_Parental_Leave_Policy-0003` | 15 / 9.399351 | 9 / 0.415488 | 5 / 0.027826 | -4.288048 |
| 3 | `HR-003_Remote_Work_Policy-0006` | 2 / 12.223691 | 4 / 0.475076 | 1 / 0.031754 | -5.369686 |
| 4 | `HR-005_Probation_and_Confirmation_Policy-0004` | 13 / 9.570870 | 11 / 0.394410 | 6 / 0.027783 | -5.511485 |
| 5 | `HR-014_Employee_Referral_Bonus_Programme-0004` | 1 / 16.953687 | Not in returned branch set | 8 / 0.016393 | -5.943443 |
| 6 | `HR-003_Remote_Work_Policy-0004` | 11 / 9.766361 | 2 / 0.499345 | 2 / 0.030214 | -6.079546 |
| 7 | `HR-012_Sick_Leave_and_Medical_Certificates-0005` | Not in returned branch set | 6 / 0.456157 | 15 / 0.015152 | -6.256361 |
| 8 | `HR-002_Annual_Leave_Policy_superseded-0003` | Not in returned branch set | 1 / 0.504029 | 9 / 0.016393 | -6.941093 |
| 9 | `HR-011_Parental_Leave_Policy-0005` | 4 / 11.614104 | 12 / 0.392028 | 3 / 0.029514 | -7.399995 |
| 10 | `HR-001_Annual_Leave_Policy-0005` | 17 / 9.066314 | 7 / 0.441813 | 4 / 0.027912 | -7.421864 |

**Candidates at depth 12:** `HR-011_Parental_Leave_Policy-0002`, `HR-011_Parental_Leave_Policy-0003`, `HR-003_Remote_Work_Policy-0006`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-014_Employee_Referral_Bonus_Programme-0004`, `HR-003_Remote_Work_Policy-0004`, `HR-012_Sick_Leave_and_Medical_Certificates-0005`, `HR-002_Annual_Leave_Policy_superseded-0003`, `HR-011_Parental_Leave_Policy-0005`, `HR-001_Annual_Leave_Policy-0005`, `HR-001_Annual_Leave_Policy-0004`, `HR-001_Annual_Leave_Policy-0003`

**After authority/version filtering:** `HR-011_Parental_Leave_Policy-0002`, `HR-011_Parental_Leave_Policy-0003`, `HR-003_Remote_Work_Policy-0006`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-014_Employee_Referral_Bonus_Programme-0004`, `HR-003_Remote_Work_Policy-0004`, `HR-012_Sick_Leave_and_Medical_Certificates-0005`, `HR-011_Parental_Leave_Policy-0005`, `HR-001_Annual_Leave_Policy-0005`, `HR-001_Annual_Leave_Policy-0004`, `HR-001_Annual_Leave_Policy-0003`

**Candidates entering evidence selection:** `HR-011_Parental_Leave_Policy-0002`, `HR-011_Parental_Leave_Policy-0003`, `HR-003_Remote_Work_Policy-0006`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-014_Employee_Referral_Bonus_Programme-0004`, `HR-003_Remote_Work_Policy-0004`, `HR-012_Sick_Leave_and_Medical_Certificates-0005`, `HR-011_Parental_Leave_Policy-0005`, `HR-001_Annual_Leave_Policy-0005`, `HR-001_Annual_Leave_Policy-0004`, `HR-001_Annual_Leave_Policy-0003`

**Evidence-unit trace:** 31 created; 31 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `HR-001_Annual_Leave_Policy-0003:t1:r3`: Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
- `HR-001_Annual_Leave_Policy-0003:t1:r2`: Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days
- `HR-001_Annual_Leave_Policy-0003:t1:r4`: Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days
- `HR-001_Annual_Leave_Policy-0003:t1:r1`: Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days
- `HR-001_Annual_Leave_Policy-0003:s2`: Less than 1 year, Annual leave (working days) = 21 (pro-rated).
- `HR-014_Employee_Referral_Bonus_Programme-0004:s3`: Re-referral of a candidate rejected within the previous 6 months is not eligible.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E1"]}`

**Mapped selected units:** `HR-001_Annual_Leave_Policy-0003:t1:r3`

**Units after completeness:** `HR-001_Annual_Leave_Policy-0003:t1:r3`, `HR-014_Employee_Referral_Bonus_Programme-0004:s3`

**Selected chunk IDs:** `HR-001_Annual_Leave_Policy-0003`, `HR-014_Employee_Referral_Bonus_Programme-0004`

**Answerability decisions:** [True]

**Completeness decision:** completed

**Final status/internal reason:** answered / metadata_authority

**Observed stage errors:** None

**Final answer:** Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
Re-referral of a candidate rejected within the previous 6 months is not eligible.

**Citations:** `HR-001_Annual_Leave_Policy-0003`, `HR-014_Employee_Referral_Bonus_Programme-0004`

**Citation match:** Citations cover annual leave and referral eligibility, not remote work abroad; neither is the gold chunk.

**Translation assessment:** Material drift: adds take off and eligibility, drops the explicit request for the required approval steps and the Egypt context. Working remotely abroad becomes confused with taking leave. Contribution is qualitative, without a corrected-query rerun. Translation contributed: Yes.

**Diagnosis:** Full gold was retrieved at rank 3, but the packed units contain annual-leave entitlements and referral eligibility instead. The model selected an annual-leave row; completeness added a referral condition, and answerability accepted both. The earliest observed loss is evidence selection, with substantial translation drift upstream.

**Primary stage:** evidence selection

**Required-fact assessment:** The response omits both written People Operations approval and the 20-calendar-day annual limit. Its 25-day annual-leave entitlement answers a different policy question.

### AR05 — GENERATION_ERROR

**Category:** table_structured. **Detected language:** mixed. **Translation:** succeeded; calls=1.

**Arabic query:** في حادث مصنّف SEV2، ما الزمن المستهدف للإقرار باستلام البلاغ، ودورية التحديثات، ولمن ومتى يُصعّد الحادث؟

**Query actually passed to retrieval:** What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when?

**Expected answer:** الإقرار خلال 15 دقيقة؛ تحديث كل 60 دقيقة؛ التصعيد إلى قائد المناوبة خلال 30 دقيقة.

**Gold chunks:** `TEC-002_Incident_Response_and_Severity_Matrix-0002`

**Source provenance:** TEC-002_Incident_Response_and_Severity_Matrix.pdf, page(s) 1, 1. Severity definitions

**Gold ranks at generation depth:** `TEC-002_Incident_Response_and_Severity_Matrix-0002`: 3

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `TEC-002_Incident_Response_and_Severity_Matrix-0004` | 19 / 11.715325 | 1 / 0.644466 | 5 / 0.029052 | -1.287323 |
| 2 | `TEC-002_Incident_Response_and_Severity_Matrix-0005` | 3 / 20.371895 | 2 / 0.533258 | 1 / 0.032002 | -2.386317 |
| 3 | `TEC-002_Incident_Response_and_Severity_Matrix-0002` | 17 / 11.842950 | 4 / 0.506182 | 7 / 0.028612 | -2.764145 |
| 4 | `TEC-009_Postmortem_Policy_and_Template-0002` | 2 / 21.184227 | 6 / 0.446312 | 2 / 0.031281 | -4.308245 |
| 5 | `TEC-006_Secrets_Management_Standard-0004` | 5 / 17.071226 | 3 / 0.511879 | 3 / 0.031258 | -4.512018 |
| 6 | `TEC-002_Incident_Response_and_Severity_Matrix-0003` | 4 / 19.352264 | 15 / 0.362005 | 6 / 0.028958 | -4.853741 |
| 7 | `TEC-008_On-call_Rotation_Handbook-0003` | 11 / 12.758358 | 10 / 0.381999 | 8 / 0.028370 | -5.041315 |
| 8 | `TEC-007_Release_and_Versioning_Policy-0004` | 20 / 11.636777 | 11 / 0.379068 | 9 / 0.026585 | -6.386697 |
| 9 | `TEC-004_Database_Backup_and_Restore_Procedure-0004` | 14 / 12.270639 | 17 / 0.355057 | 10 / 0.026501 | -8.077178 |
| 10 | `TEC-002_Incident_Response_and_Severity_Matrix-0001` | 10 / 12.844042 | 5 / 0.490004 | 4 / 0.029670 | -9.232443 |

**Candidates at depth 12:** `TEC-002_Incident_Response_and_Severity_Matrix-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0005`, `TEC-002_Incident_Response_and_Severity_Matrix-0002`, `TEC-009_Postmortem_Policy_and_Template-0002`, `TEC-006_Secrets_Management_Standard-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0003`, `TEC-008_On-call_Rotation_Handbook-0003`, `TEC-007_Release_and_Versioning_Policy-0004`, `TEC-004_Database_Backup_and_Restore_Procedure-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0001`, `TEC-009_Postmortem_Policy_and_Template-0003`, `TEC-009_Postmortem_Policy_and_Template-0005`

**After authority/version filtering:** `TEC-002_Incident_Response_and_Severity_Matrix-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0005`, `TEC-002_Incident_Response_and_Severity_Matrix-0002`, `TEC-009_Postmortem_Policy_and_Template-0002`, `TEC-006_Secrets_Management_Standard-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0003`, `TEC-008_On-call_Rotation_Handbook-0003`, `TEC-007_Release_and_Versioning_Policy-0004`, `TEC-004_Database_Backup_and_Restore_Procedure-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0001`, `TEC-009_Postmortem_Policy_and_Template-0003`, `TEC-009_Postmortem_Policy_and_Template-0005`

**Candidates entering evidence selection:** `TEC-002_Incident_Response_and_Severity_Matrix-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0005`, `TEC-002_Incident_Response_and_Severity_Matrix-0002`, `TEC-009_Postmortem_Policy_and_Template-0002`, `TEC-006_Secrets_Management_Standard-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0003`, `TEC-008_On-call_Rotation_Handbook-0003`, `TEC-007_Release_and_Versioning_Policy-0004`, `TEC-004_Database_Backup_and_Restore_Procedure-0004`, `TEC-002_Incident_Response_and_Severity_Matrix-0001`, `TEC-009_Postmortem_Policy_and_Template-0003`, `TEC-009_Postmortem_Policy_and_Template-0005`

**Evidence-unit trace:** 50 created; 50 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `TEC-002_Incident_Response_and_Severity_Matrix-0004:s1`: The status page is updated within 20 minutes of a SEV1 being declared, and within 60 minutes for a SEV2.
- `TEC-002_Incident_Response_and_Severity_Matrix-0002:s7`: SEV2, Update cadence = Every 60 minutes.
- `TEC-002_Incident_Response_and_Severity_Matrix-0002:s8`: SEV2, Escalation = On-call lead within 30 minutes.
- `TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r2`: Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
- `TEC-002_Incident_Response_and_Severity_Matrix-0005:s2`: A postmortem is mandatory for SEV1 and SEV2 and is due within 5 working days.
- `TEC-009_Postmortem_Policy_and_Template-0002:s1`: A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E2", "E4"]}`

**Mapped selected units:** `TEC-002_Incident_Response_and_Severity_Matrix-0002:s7`, `TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r2`

**Units after completeness:** `TEC-002_Incident_Response_and_Severity_Matrix-0002:s7`, `TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r2`, `TEC-009_Postmortem_Policy_and_Template-0002:s1`

**Selected chunk IDs:** `TEC-002_Incident_Response_and_Severity_Matrix-0002`, `TEC-009_Postmortem_Policy_and_Template-0002`

**Answerability decisions:** [True]

**Completeness decision:** completed

**Final status/internal reason:** answered / supported

**Observed stage errors:** None

**Final answer:** SEV2, Update cadence = Every 60 minutes.
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

**Citations:** `TEC-002_Incident_Response_and_Severity_Matrix-0002`, `TEC-009_Postmortem_Policy_and_Template-0002`

**Citation match:** Gold citation is present and supports the returned update/escalation values, but cannot compensate for the omitted acknowledgement target. An extra postmortem citation is unrelated to the requested fields.

**Translation assessment:** Preserves SEV2, acknowledgement timing, update frequency, and escalation timing. To whom becomes who will escalate, a minor relation shift, but the observed missing acknowledgement is explicitly requested in the translation; no contribution assigned to that failure. Translation contributed: No.

**Diagnosis:** Gold table ranked 3. Its SEV2 row originally contains Ack target = 15 minutes, but projection retained Definition, Update cadence, and Escalation while removing Ack target. The packed evidence had no acknowledgement value. Completeness added a postmortem rule instead of restoring the missing field, and answerability accepted an incomplete answer.

**Primary stage:** table projection

**Required-fact assessment:** Correctly includes updates every 60 minutes and on-call lead within 30 minutes, but omits the required 15-minute acknowledgement target.

### AR06 — GENERATION_ERROR

**Category:** table_structured. **Detected language:** ar. **Translation:** succeeded; calls=1.

**Arabic query:** في السفر الدولي، ما الحد الأقصى للفندق لليلة الواحدة وضيافة العميل للفرد، وما المستندات المطلوبة لكل منهما؟

**Query actually passed to retrieval:** What is the maximum limit of hotel accommodation per night and customer hospitality per person, and what documents are required for each?

**Expected answer:** الفندق: 180 دولارًا لليلة مع إيصال. ضيافة العميل: 75 دولارًا للفرد مع إيصال وقائمة الحاضرين.

**Gold chunks:** `HR-006_Expense_and_Reimbursement_Policy-0003`

**Source provenance:** HR-006_Expense_and_Reimbursement_Policy.pdf, page(s) 1, 2. Daily limits

**Gold ranks at generation depth:** `HR-006_Expense_and_Reimbursement_Policy-0003`: 1

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `HR-006_Expense_and_Reimbursement_Policy-0003` | 1 / 23.239791 | 1 / 0.492320 | 1 / 0.032787 | -1.172316 |
| 2 | `HR-005_Probation_and_Confirmation_Policy-0004` | 5 / 13.135892 | Not in returned branch set | 10 / 0.015385 | -8.629686 |
| 3 | `HR-009_Code_of_Conduct-0004` | 13 / 10.210136 | 4 / 0.371949 | 3 / 0.029324 | -8.933990 |
| 4 | `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0004` | 11 / 10.347189 | Not in returned branch set | 19 / 0.014085 | -8.979889 |
| 5 | `PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006` | 10 / 10.463814 | 10 / 0.305647 | 4 / 0.028571 | -9.297284 |
| 6 | `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001` | Not in returned branch set | 6 / 0.324980 | 13 / 0.015152 | -9.313160 |
| 7 | `HR-007_Business_Travel_Policy-0001` | Not in returned branch set | 5 / 0.364139 | 11 / 0.015385 | -9.417438 |
| 8 | `HR-007_Business_Travel_Policy-0006` | 19 / 9.206078 | 3 / 0.373544 | 5 / 0.028531 | -9.456456 |
| 9 | `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003` | 3 / 15.406791 | 20 / 0.271262 | 6 / 0.028373 | -9.532727 |
| 10 | `TEC-003_API_Gateway_Configuration_Standard-0003` | 2 / 20.273508 | Not in returned branch set | 8 / 0.016129 | -9.643873 |

**Candidates at depth 12:** `HR-006_Expense_and_Reimbursement_Policy-0003`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-009_Code_of_Conduct-0004`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0004`, `PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001`, `HR-007_Business_Travel_Policy-0001`, `HR-007_Business_Travel_Policy-0006`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003`, `TEC-003_API_Gateway_Configuration_Standard-0003`, `HR-013_Learning_and_Development_Budget-0003`, `HR-007_Business_Travel_Policy-0005`

**After authority/version filtering:** `HR-006_Expense_and_Reimbursement_Policy-0003`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-009_Code_of_Conduct-0004`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0004`, `PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001`, `HR-007_Business_Travel_Policy-0001`, `HR-007_Business_Travel_Policy-0006`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003`, `TEC-003_API_Gateway_Configuration_Standard-0003`, `HR-013_Learning_and_Development_Budget-0003`, `HR-007_Business_Travel_Policy-0005`

**Candidates entering evidence selection:** `HR-006_Expense_and_Reimbursement_Policy-0003`, `HR-005_Probation_and_Confirmation_Policy-0004`, `HR-009_Code_of_Conduct-0004`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0004`, `PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001`, `HR-007_Business_Travel_Policy-0001`, `HR-007_Business_Travel_Policy-0006`, `PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003`, `TEC-003_API_Gateway_Configuration_Standard-0003`, `HR-013_Learning_and_Development_Budget-0003`, `HR-007_Business_Travel_Policy-0005`

**Evidence-unit trace:** 71 created; 71 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `HR-006_Expense_and_Reimbursement_Policy-0003:s13`: Hotel per night, Domestic (EGP) = 3,500.
- `HR-006_Expense_and_Reimbursement_Policy-0003:s14`: Hotel per night, International (USD) = 180.
- `HR-006_Expense_and_Reimbursement_Policy-0003:t1:r5`: Table row: Category = Hotel per night; Domestic (EGP) = 3,500; International (USD) = 180; Receipt required = Yes
- `HR-006_Expense_and_Reimbursement_Policy-0003:s15`: Hotel per night, Receipt required = Yes.
- `HR-006_Expense_and_Reimbursement_Policy-0003:s4`: Lunch, Domestic (EGP) = 300.
- `HR-006_Expense_and_Reimbursement_Policy-0003:s7`: Dinner, Domestic (EGP) = 400.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E1","E2","E3"]}`

**Mapped selected units:** `HR-006_Expense_and_Reimbursement_Policy-0003:s13`, `HR-006_Expense_and_Reimbursement_Policy-0003:s14`, `HR-006_Expense_and_Reimbursement_Policy-0003:t1:r5`

**Units after completeness:** `HR-006_Expense_and_Reimbursement_Policy-0003:s13`, `HR-006_Expense_and_Reimbursement_Policy-0003:s14`, `HR-006_Expense_and_Reimbursement_Policy-0003:t1:r5`

**Selected chunk IDs:** `HR-006_Expense_and_Reimbursement_Policy-0003`

**Answerability decisions:** [False]

**Completeness decision:** completed

**Final status/internal reason:** refused / insufficient_question_support

**Observed stage errors:** None

**Final answer:** No answer

**Citations:** None

**Citation match:** No final citations because the pipeline refused, although the complete gold table ranked first.

**Translation assessment:** Translation drops international travel, leaving domestic and international limits ambiguous, and uses customer hospitality for client entertainment. The lost international qualifier plausibly contributes to competing domestic values; no counterfactual was run. Translation contributed: Yes.

**Diagnosis:** Both requested rows existed after unit extraction and table projection. Packing kept duplicate hotel facts plus unrelated lunch/dinner facts, but dropped every client-entertainment unit. Model selection covered only the hotel, completeness did not restore the missing row, and answerability rejected the incomplete selection.

**Primary stage:** evidence selection

**Required-fact assessment:** Hotel 180 USD and receipt were available in packed evidence; client entertainment 75 USD per head plus receipt and attendee list were absent. The user received no answer.

### AR07 — GENERATION_ERROR

**Category:** list_completeness. **Detected language:** ar. **Translation:** succeeded; calls=1.

**Arabic query:** اذكر جميع البنود الأربعة في قائمة التجهيزات السابقة لتنفيذ نشر إصدار جديد في بيئة الإنتاج.

**Query actually passed to retrieval:** Remember all four points in the previous preparation list to execute a new release in production environment.

**Expected answer:** نجاح جميع فحوص فرع الإصدار بما فيها اختبارات التكامل؛ ضبط أعلام الميزات على الإيقاف افتراضيًا؛ مراجعة ترحيلات قاعدة البيانات بواسطة مهندس ثانٍ والتأكد من التوافق مع الإصدارات السابقة؛ إعداد ملاحظة الإصدار وربطها بتذكرة النشر.

**Gold chunks:** `TEC-001_Production_Deployment_Runbook-0003`

**Source provenance:** TEC-001_Production_Deployment_Runbook.pdf, page(s) 1, 2. Pre-flight

**Gold ranks at generation depth:** `TEC-001_Production_Deployment_Runbook-0003`: 9

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `TEC-001_Production_Deployment_Runbook-0002` | 6 / 9.287287 | 7 / 0.375970 | 3 / 0.030077 | -7.238971 |
| 2 | `TEC-004_Database_Backup_and_Restore_Procedure-0004` | 7 / 9.235270 | 16 / 0.300130 | 7 / 0.028083 | -7.932831 |
| 3 | `PRD-008_Atlas_Roadmap_FY2026_internal-0005` | Not in returned branch set | 8 / 0.356449 | 14 / 0.014706 | -8.130862 |
| 4 | `TEC-001_Production_Deployment_Runbook-0004` | 18 / 7.012635 | 6 / 0.379373 | 8 / 0.027972 | -8.927193 |
| 5 | `TEC-007_Release_and_Versioning_Policy-0003` | 13 / 7.814131 | 9 / 0.331019 | 6 / 0.028191 | -9.205709 |
| 6 | `TEC-007_Release_and_Versioning_Policy-0006` | 4 / 9.508722 | 5 / 0.382132 | 2 / 0.031010 | -9.533422 |
| 7 | `TEC-001_Production_Deployment_Runbook-0001` | Not in returned branch set | 3 / 0.428748 | 12 / 0.015873 | -9.735861 |
| 8 | `TEC-007_Release_and_Versioning_Policy-0004` | 11 / 8.187288 | 4 / 0.383270 | 4 / 0.029710 | -9.851547 |
| 9 | `TEC-001_Production_Deployment_Runbook-0003` | 1 / 12.633651 | 1 / 0.592195 | 1 / 0.032787 | -10.128108 |
| 10 | `TEC-001_Production_Deployment_Runbook-0006` | 8 / 9.072208 | 12 / 0.317117 | 5 / 0.028595 | -10.223722 |

**Candidates at depth 12:** `TEC-001_Production_Deployment_Runbook-0002`, `TEC-004_Database_Backup_and_Restore_Procedure-0004`, `PRD-008_Atlas_Roadmap_FY2026_internal-0005`, `TEC-001_Production_Deployment_Runbook-0004`, `TEC-007_Release_and_Versioning_Policy-0003`, `TEC-007_Release_and_Versioning_Policy-0006`, `TEC-001_Production_Deployment_Runbook-0001`, `TEC-007_Release_and_Versioning_Policy-0004`, `TEC-001_Production_Deployment_Runbook-0003`, `TEC-001_Production_Deployment_Runbook-0006`, `PRD-009_Atlas_Accessibility_Requirements-0002`, `TEC-007_Release_and_Versioning_Policy-0001`

**After authority/version filtering:** `TEC-001_Production_Deployment_Runbook-0002`, `TEC-004_Database_Backup_and_Restore_Procedure-0004`, `PRD-008_Atlas_Roadmap_FY2026_internal-0005`, `TEC-001_Production_Deployment_Runbook-0004`, `TEC-007_Release_and_Versioning_Policy-0003`, `TEC-007_Release_and_Versioning_Policy-0006`, `TEC-001_Production_Deployment_Runbook-0001`, `TEC-007_Release_and_Versioning_Policy-0004`, `TEC-001_Production_Deployment_Runbook-0003`, `TEC-001_Production_Deployment_Runbook-0006`, `PRD-009_Atlas_Accessibility_Requirements-0002`, `TEC-007_Release_and_Versioning_Policy-0001`

**Candidates entering evidence selection:** `TEC-001_Production_Deployment_Runbook-0002`, `TEC-004_Database_Backup_and_Restore_Procedure-0004`, `PRD-008_Atlas_Roadmap_FY2026_internal-0005`, `TEC-001_Production_Deployment_Runbook-0004`, `TEC-007_Release_and_Versioning_Policy-0003`, `TEC-007_Release_and_Versioning_Policy-0006`, `TEC-001_Production_Deployment_Runbook-0001`, `TEC-007_Release_and_Versioning_Policy-0004`, `TEC-001_Production_Deployment_Runbook-0003`, `TEC-001_Production_Deployment_Runbook-0006`, `PRD-009_Atlas_Accessibility_Requirements-0002`, `TEC-007_Release_and_Versioning_Policy-0001`

**Evidence-unit trace:** 17 created; 17 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `PRD-009_Atlas_Accessibility_Requirements-0002:s2`: New features are assessed against this target before release; known gaps are recorded in the accessibility register with an owner and a date.
- `TEC-004_Database_Backup_and_Restore_Procedure-0004:s1`: Performed quarterly into an isolated environment.
The measured restore duration is recorded and compared with the objective.
A row-count and checksum comparison is run against the source snapshot.
A failed test raises a SEV3 incident and blocks the next production migration until resolved.
- `TEC-001_Production_Deployment_Runbook-0002:s1`: Deployments to production run between 10:00 and 16:00 Cairo time on Sunday to Wednesday.
- `PRD-008_Atlas_Roadmap_FY2026_internal-0005:s1`: The reporting rebuild depends on the query service reaching production readiness by the end of Q2. If it slips beyond Q3, the rebuild moves to FY2027 and the quarter is refilled from the backlog.
- `TEC-007_Release_and_Versioning_Policy-0006:s1`: Client-visible changes are published in the release notes on the day of the deployment.
- `TEC-001_Production_Deployment_Runbook-0004:s2`: The new version is released to 5% of traffic, held for 15 minutes while error rate and latency are watched, then moved to 50%, held for a further 15 minutes, then to 100%.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E2"]}`

**Mapped selected units:** `TEC-004_Database_Backup_and_Restore_Procedure-0004:s1`

**Units after completeness:** `TEC-004_Database_Backup_and_Restore_Procedure-0004:s1`

**Selected chunk IDs:** `TEC-004_Database_Backup_and_Restore_Procedure-0004`

**Answerability decisions:** [True]

**Completeness decision:** completed

**Final status/internal reason:** answered / supported

**Observed stage errors:** None

**Final answer:** Performed quarterly into an isolated environment.
The measured restore duration is recorded and compared with the objective.
A row-count and checksum comparison is run against the source snapshot.
A failed test raises a SEV3 incident and blocks the next production migration until resolved.

**Citations:** `TEC-004_Database_Backup_and_Restore_Procedure-0004`

**Citation match:** Only a backup restore-test chunk is cited. It does not support the requested pre-deployment checklist and is not the gold chunk.

**Translation assessment:** Awkward wording (Remember and previous preparation list), but retains all four points, preparation, new release, and production. No clear material loss assigned; contribution is not demonstrated by this single run. Translation contributed: No.

**Diagnosis:** The gold pre-flight checklist was retrieved at rank 9, inside both top 10 and generation depth 12. It was omitted from the evidence pack. The model selected a different four-line restore-test list, completeness left it unchanged, and answerability incorrectly accepted that different process.

**Primary stage:** evidence selection

**Required-fact assessment:** None of the four requested preparation requirements is answered: green release checks, flags off, reviewed compatible migrations, and release note linked in deployment ticket.

### AR08 — RETRIEVAL_ERROR

**Category:** multi_part. **Detected language:** mixed. **Translation:** failed; calls=1.

**Arabic query:** ما قيمة مكافأة ترشيح مرشح لوظيفة Senior، ومتى تُصرف دفعاتها، وهل تخضع للضريبة ومن خلال أي قناة تُدفع؟

**Query actually passed to retrieval:** Not reached

**Expected answer:** 20,000 جنيه مصري؛ 50% عند البداية و50% بعد ستة أشهر. المكافآت دخل خاضع للضريبة وتُصرف من خلال كشوف الرواتب.

**Gold chunks:** `HR-014_Employee_Referral_Bonus_Programme-0003`, `HR-014_Employee_Referral_Bonus_Programme-0005`

**Source provenance:** HR-014_Employee_Referral_Bonus_Programme.pdf, page(s) 1, 2. Bonus amounts; HR-014_Employee_Referral_Bonus_Programme.pdf, page(s) 1, 4. Tax

**Gold ranks at generation depth:** `HR-014_Employee_Referral_Bonus_Programme-0005`: missing; `HR-014_Employee_Referral_Bonus_Programme-0003`: missing

**Gold coverage:** NONE at depth 12; full at 10: No.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| — | Retrieval not reached | — | — | — | — |

**Candidates at depth 12:** None

**After authority/version filtering:** Not reached

**Candidates entering evidence selection:** None

**Evidence-unit trace:** 0 created; 0 after table projection; 0 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

None.

**Raw model evidence-ID selection:** Not reached

**Mapped selected units:** None

**Units after completeness:** None

**Selected chunk IDs:** None

**Answerability decisions:** Not reached

**Completeness decision:** not reached

**Final status/internal reason:** error / {'type': 'QueryTranslationServiceError', 'message': '', 'public_message': 'The query translation service could not produce a usable English query.'}

**Observed stage errors:** [('translation', 'QueryTranslationError', 'translation_unavailable'), ('translation_raw', 'GenerationError', 'ollama_timeout')]

**Final answer:** No answer

**Citations:** None

**Citation match:** No answer or citations were produced because translation failed before retrieval.

**Translation assessment:** Operational contribution: Ollama translation timed out at the configured 30 seconds (ollama_timeout), raising translation_unavailable and QueryTranslationServiceError. No usable English query was passed to retrieval; translation meaning cannot be judged. Translation contributed: Yes.

**Diagnosis:** No retrieval candidate set was produced: translation timed out after 30.01 seconds. Under the requested three-label rule this is RETRIEVAL_ERROR because full required gold was never available to generation, but its cause is an upstream translation-service timeout, not evidence of poor BM25/dense/reranker quality. No retry was performed.

**Primary stage:** translation availability before retrieval

**Required-fact assessment:** The supported amount, instalments, tax status and payroll channel were never evaluated by generation. This is a service error, not a model refusal.

### AR09 — GENERATION_ERROR

**Category:** current_policy. **Detected language:** ar. **Translation:** succeeded; calls=1.

**Arabic query:** حسب سياسة الإجازات السنوية الحالية، كم يوم عمل يستحق موظف دون سن الخمسين أكمل من خمس إلى تسع سنوات خدمة، وما حد ترحيل رصيده؟

**Query actually passed to retrieval:** According to the current annual leave policy, how many working days is an employee aged 50 or above entitled to complete from five to nine years of service, and what is the maximum carryover balance?

**Expected answer:** بحسب السياسة الحالية v3.2: 25 يوم عمل وحد ترحيل 8 أيام؛ وليست قيم السياسة الملغاة (21 يومًا و5 أيام).

**Gold chunks:** `HR-001_Annual_Leave_Policy-0003`

**Source provenance:** HR-001_Annual_Leave_Policy.pdf, page(s) 1, 2. Entitlement

**Gold ranks at generation depth:** `HR-001_Annual_Leave_Policy-0003`: 1

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `HR-001_Annual_Leave_Policy-0003` | 1 / 39.488139 | 1 / 0.734594 | 1 / 0.032787 | 3.757439 |
| 2 | `HR-002_Annual_Leave_Policy_superseded-0003` | 2 / 35.055589 | 2 / 0.684514 | 2 / 0.032258 | 1.859033 |
| 3 | `HR-011_Parental_Leave_Policy-0003` | 3 / 24.676533 | 18 / 0.387963 | 8 / 0.028694 | 0.339871 |
| 4 | `HR-011_Parental_Leave_Policy-0002` | 4 / 23.168986 | 9 / 0.459905 | 3 / 0.030118 | -0.338918 |
| 5 | `HR-002_Annual_Leave_Policy_superseded-0001` | 14 / 14.814598 | 4 / 0.524200 | 5 / 0.029139 | -1.533365 |
| 6 | `HR-001_Annual_Leave_Policy-0001` | 13 / 15.191223 | 6 / 0.488879 | 7 / 0.028850 | -1.730855 |
| 7 | `HR-001_Annual_Leave_Policy-0002` | Not in returned branch set | 11 / 0.426477 | 18 / 0.014085 | -1.887261 |
| 8 | `HR-012_Sick_Leave_and_Medical_Certificates-0004` | 10 / 16.426193 | 7 / 0.476813 | 4 / 0.029211 | -2.031906 |
| 9 | `HR-001_Annual_Leave_Policy-0005` | Not in returned branch set | 3 / 0.628580 | 10 / 0.015873 | -2.659209 |
| 10 | `HR-003_Remote_Work_Policy-0004` | Not in returned branch set | 8 / 0.472387 | 15 / 0.014706 | -3.151116 |

**Candidates at depth 12:** `HR-001_Annual_Leave_Policy-0003`, `HR-002_Annual_Leave_Policy_superseded-0003`, `HR-011_Parental_Leave_Policy-0003`, `HR-011_Parental_Leave_Policy-0002`, `HR-002_Annual_Leave_Policy_superseded-0001`, `HR-001_Annual_Leave_Policy-0001`, `HR-001_Annual_Leave_Policy-0002`, `HR-012_Sick_Leave_and_Medical_Certificates-0004`, `HR-001_Annual_Leave_Policy-0005`, `HR-003_Remote_Work_Policy-0004`, `HR-002_Annual_Leave_Policy_superseded-0004`, `HR-012_Sick_Leave_and_Medical_Certificates-0005`

**After authority/version filtering:** `HR-001_Annual_Leave_Policy-0003`, `HR-011_Parental_Leave_Policy-0003`, `HR-011_Parental_Leave_Policy-0002`, `HR-001_Annual_Leave_Policy-0001`, `HR-001_Annual_Leave_Policy-0002`, `HR-012_Sick_Leave_and_Medical_Certificates-0004`, `HR-001_Annual_Leave_Policy-0005`, `HR-003_Remote_Work_Policy-0004`, `HR-012_Sick_Leave_and_Medical_Certificates-0005`

**Candidates entering evidence selection:** `HR-001_Annual_Leave_Policy-0003`, `HR-011_Parental_Leave_Policy-0003`, `HR-011_Parental_Leave_Policy-0002`, `HR-001_Annual_Leave_Policy-0001`, `HR-001_Annual_Leave_Policy-0002`, `HR-012_Sick_Leave_and_Medical_Certificates-0004`, `HR-001_Annual_Leave_Policy-0005`, `HR-003_Remote_Work_Policy-0004`, `HR-012_Sick_Leave_and_Medical_Certificates-0005`

**Evidence-unit trace:** 22 created; 22 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `HR-001_Annual_Leave_Policy-0003:t1:r3`: Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
- `HR-001_Annual_Leave_Policy-0003:t1:r2`: Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days
- `HR-001_Annual_Leave_Policy-0003:t1:r4`: Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days
- `HR-001_Annual_Leave_Policy-0003:s4`: Employees aged 50 and above receive an additional 3 days regardless of service band.
- `HR-001_Annual_Leave_Policy-0003:s3`: Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 21. 1 to 4 years, Carry-over cap = 5 days. 5 to 9 years, Annual leave (working days) = 25. 5 to 9 years, Carry-over cap = 8 days. 10 years or more, Annual leave (working days) = 30. 10 years or more, Carry-over cap = 10 days
- `HR-003_Remote_Work_Policy-0004:s2`: Employees must be reachable during the core hours defined in the Flexible Working Hours Policy.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E1"]}`

**Mapped selected units:** `HR-001_Annual_Leave_Policy-0003:t1:r3`

**Units after completeness:** `HR-001_Annual_Leave_Policy-0003:t1:r3`, `HR-003_Remote_Work_Policy-0004:s2`

**Selected chunk IDs:** `HR-001_Annual_Leave_Policy-0003`, `HR-003_Remote_Work_Policy-0004`

**Answerability decisions:** [True]

**Completeness decision:** completed

**Final status/internal reason:** answered / filename_supersession

**Observed stage errors:** None

**Final answer:** Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
Employees must be reachable during the core hours defined in the Flexible Working Hours Policy.

**Citations:** `HR-001_Annual_Leave_Policy-0003`, `HR-003_Remote_Work_Policy-0004`

**Citation match:** The current-policy gold citation correctly supports 25 working days and an 8-day carry-over. The added remote-work citation supports a rule in another context and is inappropriate in this annual-leave answer.

**Translation assessment:** Major polarity error: under fifty becomes aged 50 or above. This changes eligibility for an additional three days. Flagged as material translation contribution to the defective pipeline path, although the final numbers coincidentally match the original Arabic because the age supplement was not selected; it does not prove that translation caused the unrelated added sentence. Translation contributed: Yes.

**Diagnosis:** Current gold ranked first and survived supersession filtering. Model selection correctly returned the requested 5-to-9-year row. Completeness then appended a remote-work reachability requirement that was not requested and is not an annual-leave condition. Answerability accepted this contaminated answer. Per the requested rule that irrelevant evidence is a generation error, correct numeric values alone do not make it a pass.

**Primary stage:** completeness

**Required-fact assessment:** Both requested values are correct for the original under-50 question: 25 working days and 8 days carry-over. The unqualified extra statement that employees must be reachable during core hours imports a remote-work obligation into an annual-leave answer.

### AR10 — GENERATION_ERROR

**Category:** related_concepts. **Detected language:** ar. **Translation:** succeeded; calls=1.

**Arabic query:** بعد حذف البيانات من النظام الحي، هل تختفي فورًا من النسخ الاحتياطية، وما مدة الاحتفاظ بكل نوع من النسخ؟

**Query actually passed to retrieval:** After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

**Expected answer:** لا؛ تظل البيانات في النسخ الاحتياطية حتى انتهاء صلاحية تلك النسخ. اللقطة الكاملة ونسختها: 35 يومًا لكل منهما؛ سجل المعاملات: 7 أيام؛ الأرشيف الشهري: 12 شهرًا. لا تعني مدة اللقطة الكاملة أن جميع النسخ أو البيانات المحذوفة تختفي بعد 35 يومًا.

**Gold chunks:** `PRD-007_Atlas_Data_Retention_Requirements-0005`, `TEC-004_Database_Backup_and_Restore_Procedure-0002`

**Source provenance:** PRD-007_Atlas_Data_Retention_Requirements.pdf, page(s) 1, 4. Backups; TEC-004_Database_Backup_and_Restore_Procedure.pdf, page(s) 1, 1. Backup schedule

**Gold ranks at generation depth:** `TEC-004_Database_Backup_and_Restore_Procedure-0002`: 3; `PRD-007_Atlas_Data_Retention_Requirements-0005`: 1

**Gold coverage:** FULL at depth 12; full at 10: Yes.

**Retrieved top 10:**

| Rank | Chunk | BM25 rank / score | Dense rank / score | RRF rank / score | Reranker score |
|---:|---|---|---|---|---:|
| 1 | `PRD-007_Atlas_Data_Retention_Requirements-0005` | 1 / 36.940301 | 1 / 0.762793 | 1 / 0.032787 | 4.475945 |
| 2 | `TEC-004_Database_Backup_and_Restore_Procedure-0006` | 5 / 17.571351 | 4 / 0.483655 | 4 / 0.031010 | 1.164130 |
| 3 | `TEC-004_Database_Backup_and_Restore_Procedure-0002` | 6 / 17.129982 | 8 / 0.366802 | 5 / 0.029857 | -2.413074 |
| 4 | `PRD-007_Atlas_Data_Retention_Requirements-0003` | 2 / 20.218911 | 5 / 0.433559 | 2 / 0.031514 | -2.553813 |
| 5 | `PRD-007_Atlas_Data_Retention_Requirements-0002` | 7 / 14.562951 | 2 / 0.527955 | 3 / 0.031054 | -4.020068 |
| 6 | `PRD-007_Atlas_Data_Retention_Requirements-0004` | Not in returned branch set | 6 / 0.414889 | 10 / 0.015152 | -4.064811 |
| 7 | `PRD-007_Atlas_Data_Retention_Requirements-0001` | 13 / 10.995777 | 12 / 0.319746 | 7 / 0.027588 | -6.938251 |
| 8 | `PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006` | 14 / 10.166553 | Not in returned branch set | 20 / 0.013514 | -7.086008 |
| 9 | `PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006` | Not in returned branch set | 7 / 0.380492 | 11 / 0.014925 | -7.172318 |
| 10 | `TEC-004_Database_Backup_and_Restore_Procedure-0003` | Not in returned branch set | 10 / 0.353540 | 16 / 0.014286 | -7.706221 |

**Candidates at depth 12:** `PRD-007_Atlas_Data_Retention_Requirements-0005`, `TEC-004_Database_Backup_and_Restore_Procedure-0006`, `TEC-004_Database_Backup_and_Restore_Procedure-0002`, `PRD-007_Atlas_Data_Retention_Requirements-0003`, `PRD-007_Atlas_Data_Retention_Requirements-0002`, `PRD-007_Atlas_Data_Retention_Requirements-0004`, `PRD-007_Atlas_Data_Retention_Requirements-0001`, `PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006`, `PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006`, `TEC-004_Database_Backup_and_Restore_Procedure-0003`, `TEC-004_Database_Backup_and_Restore_Procedure-0005`, `PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0003`

**After authority/version filtering:** `PRD-007_Atlas_Data_Retention_Requirements-0005`, `TEC-004_Database_Backup_and_Restore_Procedure-0006`, `TEC-004_Database_Backup_and_Restore_Procedure-0002`, `PRD-007_Atlas_Data_Retention_Requirements-0003`, `PRD-007_Atlas_Data_Retention_Requirements-0002`, `PRD-007_Atlas_Data_Retention_Requirements-0004`, `PRD-007_Atlas_Data_Retention_Requirements-0001`, `PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006`, `PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006`, `TEC-004_Database_Backup_and_Restore_Procedure-0003`, `TEC-004_Database_Backup_and_Restore_Procedure-0005`, `PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0003`

**Candidates entering evidence selection:** `PRD-007_Atlas_Data_Retention_Requirements-0005`, `TEC-004_Database_Backup_and_Restore_Procedure-0006`, `TEC-004_Database_Backup_and_Restore_Procedure-0002`, `PRD-007_Atlas_Data_Retention_Requirements-0003`, `PRD-007_Atlas_Data_Retention_Requirements-0002`, `PRD-007_Atlas_Data_Retention_Requirements-0004`, `PRD-007_Atlas_Data_Retention_Requirements-0001`, `PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006`, `PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006`, `TEC-004_Database_Backup_and_Restore_Procedure-0003`, `TEC-004_Database_Backup_and_Restore_Procedure-0005`, `PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0003`

**Evidence-unit trace:** 50 created; 50 after table projection; 6 packed. Full text, provenance, projected table cells, and ranked scores are in the JSON trace.

**Packed evidence:**

- `TEC-004_Database_Backup_and_Restore_Procedure-0002:s5`: Full snapshot (copy), Retention = 35 days.
- `TEC-004_Database_Backup_and_Restore_Procedure-0002:s2`: Full snapshot, Retention = 35 days.
- `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2`: Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region
- `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1`: Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region
- `TEC-004_Database_Backup_and_Restore_Procedure-0002:s11`: Monthly archive, Retention = 12 months.
- `TEC-004_Database_Backup_and_Restore_Procedure-0002:s8`: Transaction log, Retention = 7 days.

**Raw model evidence-ID selection:** `{"status":"answered","evidence_ids":["E2"]}`

**Mapped selected units:** `TEC-004_Database_Backup_and_Restore_Procedure-0002:s2`

**Units after completeness:** `TEC-004_Database_Backup_and_Restore_Procedure-0002:s5`, `TEC-004_Database_Backup_and_Restore_Procedure-0002:s2`, `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2`, `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1`, `TEC-004_Database_Backup_and_Restore_Procedure-0002:s11`, `TEC-004_Database_Backup_and_Restore_Procedure-0002:s8`

**Selected chunk IDs:** `TEC-004_Database_Backup_and_Restore_Procedure-0002`

**Answerability decisions:** [True]

**Completeness decision:** completed

**Final status/internal reason:** answered / supported

**Observed stage errors:** None

**Final answer:** Full snapshot (copy), Retention = 35 days.
Full snapshot, Retention = 35 days.
Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region
Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region
Monthly archive, Retention = 12 months.
Transaction log, Retention = 7 days.

**Citations:** `TEC-004_Database_Backup_and_Restore_Procedure-0002`

**Citation match:** Only the backup-schedule chunk is cited. The separate deletion-to-backup persistence gold chunk is missing from the answer and citations despite ranking first.

**Translation assessment:** Faithful: preserves deletion from the live system, immediate disappearance from backups, and retention for each backup type. Translation contributed: No.

**Diagnosis:** Both gold chunks were retrieved at ranks 1 and 3. Packing used all six slots for backup retention values and duplicate snapshot representations, omitting the relation sentence explaining that live-system deletion leaves data in backups until expiry. Completeness restored multiple retention types after the model selected only the full-snapshot sentence, but could not restore the omitted relation; answerability accepted the incomplete answer.

**Primary stage:** evidence selection

**Required-fact assessment:** All retention durations are present: snapshots and copy 35 days, transaction log 7 days, monthly archive 12 months. The required answer to whether live deletion immediately removes backup copies is absent. General retention periods alone do not establish that deletion relationship.

## Final diagnosis

1. In these 10 questions, generation/evidence handling is the main observed limitation: 1 PASS, 8 GENERATION_ERROR, and 1 RETRIEVAL_ERROR assigned to a translation timeout before retrieval. Every executed search (9/9) retrieved full gold within both top 10 and generation depth 12; there were zero observed ranking misses among executed searches. This small set cannot establish general Arabic accuracy.
2. Translation contribution is flagged in 6/10 attempts: five qualitative semantic-drift flags (AR02, AR03, AR04, AR06, AR09) and one confirmed operational timeout (AR08). The strongest semantic errors include lost international scope, work-abroad becoming time off, and under-50 reversing to 50-or-above. These flags are not causal estimates: no corrected-English counterfactuals were run, and AR09's final numbers coincidentally match the original despite its mistranslation.
3. With full required gold available, generation still failed in 8/9 cases (88.9%); success was 1/9 (11.1%). Two failures were refusals (AR02, AR06), and six were answered but incomplete, wrong-topic, or contaminated with irrelevant evidence (AR03, AR04, AR05, AR07, AR09, AR10). AR08 was a service error and is excluded from this denominator. AR09 contains the correct requested numbers but fails the user's explicit irrelevant-evidence criterion because completeness appended a remote-work obligation.
4. The earliest decisive generation stage was evidence selection/packing in 6/8 failures (AR02, AR03, AR04, AR06, AR07, AR10), table projection in 1/8 (AR05), and completeness in 1/8 (AR09). Answerability also accepted six defective answered outputs, but assigning it as every primary stage would hide where required facts were first dropped or unrelated facts introduced. No isolated final answer-construction failure was observed.
5. Fix NEXT: make coverage planning and evidence packing preserve the requested subject, relations, and all requested parts before spending the six evidence slots on duplicates or unrelated timing/payment rules. Then ensure table projection preserves explicitly requested fields, completeness adds only relevant missing facts, and answerability checks each requested relation against its evidence. Separately address translation qualifier/polarity preservation and investigate the 30-second translation timeout using service timing evidence. Use generic behavior tests rather than policy-specific keywords or hardcoded answers. The current results do not justify increasing retrieval depth or relaxing refusal thresholds. No fix, threshold change, or production-code modification was made in this diagnostic.

## Reproducibility and boundaries

Companion deliverables: `ARABIC_10Q_GOLD.json` (frozen questions, expectations, source documents/pages/sections and gold texts), `ARABIC_10Q_TRACE.json` (all observations, scores and manual reviews), and `ARABIC_10Q_METRICS.json` (aggregate numbers and source/corpus fingerprints). The diagnostic scripts and unabridged local records are also preserved under the chat workspace’s `work/arabic10q` folder.

The preselected gold IDs were used only for scoring. No translated query was corrected, no failed query was retried, and no additional Arabic test questions were run. Available branch scores are reported from actual returned candidate lists; a missing branch score is not represented as zero. Translation contribution is a qualitative comparison of the original and actual translation, not an additional counterfactual query.

Application-source and corpus hashes were checked unchanged after the run. The diagnostic adds reports/data only. Recommended next work is not implemented.
