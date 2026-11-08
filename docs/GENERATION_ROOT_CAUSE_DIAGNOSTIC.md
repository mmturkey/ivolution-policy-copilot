# Generation root-cause diagnostic

Date: 27 October 2026. Production remains on the selector pipeline. No production code, thresholds, retrieval, translation, frontend, or model configuration changed. No experiment deployed.

## Finding

There is no single proven bottleneck across all failures. In this selected focused subset, the current selector primarily loses required facts before prompting; after full-context packing removes that loss, translation, deterministic answerability and Llama selection each remain independent blockers. More context is not a safe remedy. The cross-encoder used inside answerability is a separate model from Llama; its scoring failures must not be attributed to Llama 3 8B.

Llama is demonstrably responsible for four full-context cases with complete evidence and gate-permitted correct selections (AR05, AR07, AR10, Q020). These are evidence-ID selection/completeness failures, not free-form factual hallucination. AR05 is strict over-answering; excluding it leaves three clear missing/wrong-fact cases.

## Scope, denominators and classification limits

30 paired mode/case traces were audited: nine Arabic questions AR02–AR10, sick-proof N1, matrix control Q020, and four 35Q false-refusal cases. Hotel/client hospitality and senior referral are AR06 and AR08, not duplicate cases. Seven remaining failed Arabic B cases plus N1, Q020 and four benchmark cases make 13 full-context failures; AR03/AR04 B are successful contrast cases. Selector failures are counted separately, never mixed into the full-context denominator.

The supplied taxonomy has a boundary gap: Q016, Q025 and Q030 lack required gold before packing. PACKING requires retrieved/extracted evidence lost before the prompt; MODEL requires all required evidence present. Neither definition fits their full-reference failures. They are explicitly unassigned rather than mislabeled. Their immediate model selections and final gate failures are recorded below; no retrieval adjustment was attempted. A clarification about this boundary was requested while independent auditing continued.

| Primary cause | Full-context failures | Selector failures |
|---|---:|---:|
| TRANSLATION | 3 | 4 |
| PACKING | 0 | 5 |
| COMPLETENESS | 0 | 0 |
| ANSWERABILITY | 3 | 1 |
| MODEL | 4 | 0 |
| Upstream gold gap: outside strict taxonomy | 3 | 0 |
| Total failures | 13 | 10 |

Counts assign one primary cause to each classifiable failure. Translation takes precedence when meaning materially changes; secondary blockers are preserved, not double-counted. AR08 uses the corrected-selection control to establish a remaining gate failure, rather than crediting the model with sole responsibility. Zero primary COMPLETENESS does not mean completion is flawless: several selector completions add off-topic reservations, but their primary translation/packing failures already prevent a correct answer.

## Method and reproducibility

Replayed the original ordered retrieval results and exact saved model responses through an isolated copy of the current app in the existing API container; no API worker redeployment. Captured extracted units, full pack/coverage plan, exact generated prompt, raw ID selection, pre/post completion IDs, and final gate output. Python tracing captured the answerability function locals (pairs, scores, references, candidate windows, component intersections). No source instrumentation was added to production.

Diagnostic correct-selection controls substitute only evidence IDs already in the original prompt, with unchanged question, scorer, gates and pack. They are not new model successes or benchmark results. Full-context intentionally skips deterministic completion; its completion field is not applicable, not an inferred pass. A response can pass grounding while still answering the wrong relation.

Every one of the 30 replays reproduced the original final status. Source hashes are checked against the pre-audit manifest. Saved generation prompts are compared byte-for-byte. The complete sidecar JSON preserves all stage details and exact score pairs; the evidence archive includes corpus, gold, prompts, replay scripts and test XML.

## Translation audit

| Case | Intended meaning / observed discrepancy |
|---|---|
| AR02 | Scanning repositories on every push and nightly; a confirmed secret finding blocks the deployment pipeline. Translation substitutes breach/publication relation. |
| AR03 | Work expenses paid personally: submission deadline and delay beyond which reimbursement is denied. Translation adds a broad what-expenses question, but preserves both timing conditions. |
| AR04 | Continue working from outside Egypt: required approval and maximum annual duration. Translation introduces take off / eligibility and omits the explicit approval request: work-versus-leave and missing condition. |
| AR05 | SEV2 acknowledgement, update cadence, escalation recipient and timing. Material scope and relation preserved. |
| AR06 | INTERNATIONAL hotel per night and client hospitality per person, and documents for each. International qualifier dropped; customer hospitality paraphrases client entertainment. |
| AR07 | List all four pre-deployment checklist items for production. Remember / previous preparation is awkward but preserves four-item production checklist intent; not a material reversal. |
| AR08 | Senior referral amount, installment timing, tax treatment and payment channel. Meaning preserved despite ungrammatical does it subject to taxation. |
| AR09 | Employee UNDER fifty, five to nine completed years; leave entitlement and carry-over. Translation reverses under fifty to fifty or above. |
| AR10 | Does live deletion immediately remove backups, and retention for EACH backup type? Negation and each-type coverage preserved. |

No dropped negation observed in this frozen set. The decisive qualifier reversal is AR09; AR06 loses international scope; AR02 changes the requested relation; AR04 introduces leave/eligibility wording. No translation retry, prompt rewrite, timeout change or new translation was used to improve these scores.

## Answerability audit

This gate does not use a weak lexical-overlap threshold. It scores selected text/structural context against three content-free responses using the existing cross-encoder. Each question component must retain a supported window; extra actor/quantified-action probes must intersect on the same window. Missing compound-subject counterfactuals can veto a window. Oversized contexts are excluded rather than truncated. Numerical observations below are raw logits, not probabilities.

### N1

Correct medical-certificate rule is packed AND model-selected in both modes. The cross-encoder rates the proof paraphrase below its strongest content-free response. No lexical-overlap cutoff is applied in this gate.

Probe: If I am off sick for four days in a row, what proof do I need to provide

Content-free baseline scores: `[-10.582186698913574, -9.6459321975708, -8.6275634765625]`. Acceptance requires best contextual/text score > `-8.627563`, plus counterfactual condition.

| Window | Context | Text | Counterfactual | Accepted |
|---|---:|---:|---|---|
| 0 | -8.936402 | -8.960442 | none | False |
### AR06

International travel scope disappears. This is a material scope change under the required rule. Independently, E5/E6 contain both currencies and all receipt/attendee facts, the model selects both, yet answerability rejects the documents clause. Translation repair alone will not fix that second blocker.

Probe: What is the maximum limit of hotel accommodation per night and customer hospitality per person,

Content-free baseline scores: `[-9.681221008300781, -8.471160888671875, -7.911527156829834]`. Acceptance requires best contextual/text score > `-7.911527`, plus counterfactual condition.

| Window | Context | Text | Counterfactual | Accepted |
|---|---:|---:|---|---|
| 0 | 2.355367 | 2.080031 | 5.617417: What is the limit of hotel per night and per , | True |
| 1 | -6.948577 | -9.185327 | -5.832245: What is the limit of per and per , | True |
| 2 | 1.813762 | 1.037444 | 5.261826: What is the limit of hotel per night and per , | True |

Probe: what documents are required for each

Content-free baseline scores: `[-6.334710121154785, -10.288843154907227, -10.364747047424316]`. Acceptance requires best contextual/text score > `-6.334710`, plus counterfactual condition.

| Window | Context | Text | Counterfactual | Accepted |
|---|---:|---:|---|---|
| 0 | -10.559274 | -9.522157 | none | False |
| 1 | -10.536253 | -9.594581 | none | False |
| 2 | -9.632904 | -8.400950 | none | False |
### AR08

Model selects Senior amount/payout E4 but omits taxable-payroll E1. Crucially, the diagnostic E1+E4 control still fails the taxation/payment clause. The deterministic gate remains a blocker even after selection is corrected; model omission is secondary and is excluded from MODEL-only tests.

The following is the correct E1+E4 control; the original model selected E4 alone.

Probe: What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out,

Content-free baseline scores: `[-9.700950622558594, -8.823661804199219, -8.288817405700684]`. Acceptance requires best contextual/text score > `-8.288817`, plus counterfactual condition.

| Window | Context | Text | Counterfactual | Accepted |
|---|---:|---:|---|---|
| 0 | -1.730850 | -0.054590 | 1.755712: What is the of a referral bonus for a for a , when are its paid out, | True |
| 1 | 1.347595 | -2.316602 | 1.574866: What is the of a referral bonus for a for a Senior , when are its paid out, | True |
| 2 | 2.291727 | 3.456796 | 3.712420: What is the of a referral bonus for a for a Senior , when are its paid out, | True |

Probe: does it subject to taxation and through which channel is it disbursed

Content-free baseline scores: `[-11.300026893615723, -10.782674789428711, -10.110377311706543]`. Acceptance requires best contextual/text score > `-10.110377`, plus counterfactual condition.

| Window | Context | Text | Counterfactual | Accepted |
|---|---:|---:|---|---|
| 0 | -11.144012 | -10.934959 | none | False |
| 1 | -11.456610 | -11.428847 | none | False |
| 2 | -11.244262 | -11.269913 | none | False |
### Q009

B selects operational gateway limits E6-E10. The absent-subject counterfactual removes Atlas Public / usage wording and vetoes all selected windows despite responsive operational limits. Product-spec gold E11-E17 is also packed and its control passes. Caveat: benchmark gold is the product 1,000 RPM specification, while operational source says enforced 600 RPM; status accuracy alone does not settle authority correctness.

Probe: What usage limits apply to the Atlas Public API

Content-free baseline scores: `[-11.314750671386719, -11.130009651184082, -11.013639450073242]`. Acceptance requires best contextual/text score > `-11.013639`, plus counterfactual condition.

| Window | Context | Text | Counterfactual | Accepted |
|---|---:|---:|---|---|
| 0 | -6.377933 | -7.121278 | 4.452343: What limits to the API | False |
| 1 | -6.888188 | -7.886871 | 4.660033: What limits to the API | False |
| 2 | -7.582742 | -11.011815 | 4.055122: What limits to the API | False |
| 3 | -9.099572 | -11.268570 | 2.645178: What limits to the API | False |
| 4 | -7.285540 | -10.849922 | 3.933148: What limits to the API | False |
| 5 | -5.885844 | -6.204065 | 4.603850: What limits to the API | False |

For N1 the best selected-context score is about -8.936 versus strongest generic baseline -8.628. For AR06 all document-component windows fail despite receipt/attendee requirements. For AR08 even joint tax/payout context fails the taxation/channel component. Q009 differs: contextual scores beat generic controls, but the absent-subject counterfactual vetoes every operational window. Structural/title representation and compound paraphrase sensitivity are implicated; lowering a global cutoff would bypass the controls that also protect unsupported relations.

## Controlled model-capability test

Only the four strict MODEL cases were scheduled: AR05, AR07, AR10, Q020. Same exact saved prompt, evidence content/order, JSON schema, temperature 0, context 4096 and output budget 512; no retrieval, translation, packing or gate changes. One fresh run each, no best-of retries. Only llama3:8b-instruct-q4_K_M is installed (local tags inventory preserved). No stronger model was downloaded, so stronger-model improvement is UNTESTED, not zero and not proven. These observations identify failures of this model/prompt/evidence combination, not an intrinsic parameter-count ceiling; a larger-model advantage cannot be inferred without the paired comparison.

| Case | Original response | Fresh response |
|---|---|---|
| AR05 | {"status":"answered","evidence_ids":["E5", "E6"]} | {"status":"answered","evidence_ids":["E5", "E6"]} |
| AR07 | {"status":"answered","evidence_ids":["E2"]} | {"status":"answered","evidence_ids":["E2"]} |
| AR10 | {"status":"answered","evidence_ids":["E1", "E4", "E6", "E7"]} | {"status":"answered","evidence_ids":["E1", "E4", "E6", "E7"]} |
| Q020 | {"status":"answered","evidence_ids":["E1"]} | {"status":"answered","evidence_ids":["E1"]} |

| Case | Fresh final status | Exact requested evidence coverage |
|---|---|---|
| AR05 | answered / supported | missing or extra evidence IDs |
| AR07 | refused / insufficient_question_support | missing or extra evidence IDs |
| AR10 | answered / supported | missing or extra evidence IDs |
| Q020 | answered / supported | missing or extra evidence IDs |

| Case | Seconds | Server prompt tokens | Output tokens | Stop reason |
|---|---:|---:|---:|---|
| AR05 | 253.62 | 2093 | 17 | stop |
| AR07 | 83.05 | 1440 | 13 | stop |
| AR10 | 119.78 | 1814 | 25 | stop |
| Q020 | 205.13 | 2559 | 13 | stop |

Fresh controlled result: 4/4 reproduced the original JSON decision. Zero of the four fresh decisions selects exactly the requested complete evidence set. All four server responses ended with stop rather than output-budget exhaustion. This is one rerun per case, not a statistical reliability estimate.


## Changes and validation

No production fix was made. No dominant deterministic cause with a demonstrated narrow safe general correction was established. In particular, relaxing answerability to cover Llama omissions would conflate two different failures. Existing completion reservations can be off-topic, but removing them broadly would repeat an architectural change already rejected.

Current focused regression run: 112 passed, zero failed, zero skipped (relation support, full-context packing, query translation and complete-list packing). Saved-response replay: 30/30 final statuses match, plus eight correct-selection controls. Four live model calls are reported above. No new synthetic test was added because no production change was made.

Full Python suite was not rerun in this diagnostic-only task. Previous experiment suite: 1,139 passed, zero failed, one xfailed; this is historical validation, not a fresh result. Original 35Q was not rerun because production code/configuration did not change. The following are the existing paired run values, not a claimed diagnostic before/after improvement:

| Metric | Selector | Full-context |
|---|---:|---:|
| Status accuracy | 100% | 88.57% |
| False refusals / 27 answerable | 0 | 4 (14.81%) |
| Refusal recall | 100% | 100% |
| Groundedness | 100% | 100% |
| Citation validity | 100% | 100% |
| Infrastructure errors | 0 | 0 |

## Recommendation

KEEP CURRENT PIPELINE + FIX TRANSLATION in a separate bounded evaluation + TEST STRONGER MODEL when an available local candidate is explicitly provided. Investigate a narrow answerability correction next, using N1 and complete table/compound controls plus unsupported-relation negatives; this task does not establish a safe FIX ANSWERABILITY patch. Do not deploy full-context mode.

Model selection is a meaningful share (4/13 full-context failures under strict scoring, 3/13 excluding the extra SEV1 context), but it is not the sole or majority proven cause. The three gate blockers and three translation-primary failures overlap through secondary causes. Selector packing accounts for 5/10 of its focused failures under earliest material-error attribution. The three upstream gold gaps prevent a defensible single-stage explanation of every benchmark regression.

## Exact case ledger

### full_context / AR02

Primary: **TRANSLATION**.

Confirmed secret finding / deployment pipeline becomes confirmed data breach / publication path. Both gold facts are packed in B, but E6 is omitted by the model. Refusal also reflects the changed requested relation; do not count it twice.

Original question: متى تُفحص مستودعات الكود بحثًا عن أسرار مكشوفة، وما أثر اكتشاف تسريب مؤكد على مسار النشر؟

Translated / executed English query: When do code repositories get searched for exposed secrets, and what impact does the confirmed data breach have on the publication path?

Gold chunks: TEC-006_Secrets_Management_Standard-0006

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: TEC-006_Secrets_Management_Standard-0004, TEC-006_Secrets_Management_Standard-0006, TEC-006_Secrets_Management_Standard-0001, TEC-006_Secrets_Management_Standard-0002, TEC-006_Secrets_Management_Standard-0005, TEC-009_Postmortem_Policy_and_Template-0002, TEC-002_Incident_Response_and_Severity_Matrix-0004, HR-009_Code_of_Conduct-0001, HR-010_Acceptable_Use_of_Information_Systems-0004, TEC-007_Release_and_Versioning_Policy-0006, TEC-003_API_Gateway_Configuration_Standard-0003, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002

Model response: `{"status":"answered","evidence_ids":["E5"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-006_Secrets_Management_Standard-0004 | list | Treat any secret that reached a log, a ticket, or a chat message as compromised. |
| E2 | TEC-006_Secrets_Management_Standard-0004 | list | Raise a SEV2 incident if the secret grants access to client data. |
| E3 | TEC-006_Secrets_Management_Standard-0004 | list | Rotate first, investigate second. |
| E4 | TEC-006_Secrets_Management_Standard-0004 | list | Record the exposure in the security register within 24 hours. |
| E5 | TEC-006_Secrets_Management_Standard-0006 | sentence | Repositories are scanned on every push and nightly across full history. |
| E6 | TEC-006_Secrets_Management_Standard-0006 | sentence | A confirmed finding blocks the pipeline. |
| E7 | TEC-006_Secrets_Management_Standard-0002 | sentence | Every secret used by a service is stored in the secrets manager and injected at runtime. |
| E8 | TEC-006_Secrets_Management_Standard-0002 | sentence | Secrets are never committed to a repository, never placed in a container image, and never passed as command-line arguments. |
| E9 | TEC-006_Secrets_Management_Standard-0005 | sentence | Developers use short-lived credentials issued by the secrets manager. |
| E10 | TEC-006_Secrets_Management_Standard-0005 | sentence | Long-lived production credentials are never present on a developer machine. |
| E11 | TEC-009_Postmortem_Policy_and_Template-0002 | sentence | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact. |
| E12 | TEC-002_Incident_Response_and_Severity_Matrix-0004 | sentence | The status page is updated within 20 minutes of a SEV1 being declared, and within 60 minutes for a SEV2. |
| E13 | TEC-002_Incident_Response_and_Severity_Matrix-0004 | sentence | Client-facing wording is agreed with the communications lead before publication. |
| E14 | HR-010_Acceptable_Use_of_Information_Systems-0004 | sentence | Client data classified as Confidential or Restricted may not be copied to personal storage, personal email, or unapproved AI services. |
| E15 | HR-010_Acceptable_Use_of_Information_Systems-0004 | sentence | A list of approved services is maintained on the intranet and reviewed quarterly. |
| E16 | TEC-007_Release_and_Versioning_Policy-0006 | sentence | Client-visible changes are published in the release notes on the day of the deployment. |
| E17 | TEC-007_Release_and_Versioning_Policy-0006 | sentence | Security fixes are described without detail that would assist exploitation. |
| E18 | TEC-003_API_Gateway_Configuration_Standard-0003 | sentence | The gateway enforces 600 requests per minute per API key on all plans except Enterprise, where the limit is set per contract. This is lower than the figure published in the product specification; the gateway value is what is actually enforced, and the discrepancy is tracked as ticket PLAT-2291. |
| E19 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Authenticated API key; Limit = 600 per minute; Burst = 900 per 10 seconds; Action on breach = 429 with Retry-After |
| E20 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Unauthenticated; Limit = 60 per minute per IP; Burst = 100 per 10 seconds; Action on breach = 429 |
| E21 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Webhook delivery (outbound); Limit = Not limited; Burst = n/a; Action on breach = n/a |
| E22 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Admin console; Limit = 300 per minute per session; Burst = 500 per 10 seconds; Action on breach = 429 |
| E23 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002 | sentence | The Atlas public API is a REST interface over HTTPS. |
| E24 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002 | sentence | All endpoints are versioned in the path, for example /v2/shipments. |

Extraction captured 36 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / AR02

Primary: **TRANSLATION**.

False refusal. Scanning frequency packed, but pipeline blocking omitted. Model chooses scanning plus a postmortem rule. Translation also shifts finding/pipeline to breach/publication path.

Original question: متى تُفحص مستودعات الكود بحثًا عن أسرار مكشوفة، وما أثر اكتشاف تسريب مؤكد على مسار النشر؟

Translated / executed English query: When do code repositories get searched for exposed secrets, and what impact does the confirmed data breach have on the publication path?

Gold chunks: TEC-006_Secrets_Management_Standard-0006

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: TEC-006_Secrets_Management_Standard-0004, TEC-006_Secrets_Management_Standard-0006, TEC-006_Secrets_Management_Standard-0001, TEC-006_Secrets_Management_Standard-0002, TEC-006_Secrets_Management_Standard-0005, TEC-009_Postmortem_Policy_and_Template-0002, TEC-002_Incident_Response_and_Severity_Matrix-0004, HR-009_Code_of_Conduct-0001, HR-010_Acceptable_Use_of_Information_Systems-0004, TEC-007_Release_and_Versioning_Policy-0006, TEC-003_API_Gateway_Configuration_Standard-0003, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002

Model response: `{"status":"answered","evidence_ids":["E5", "E6"]}`

Completion before: `['TEC-006_Secrets_Management_Standard-0006:s1', 'TEC-009_Postmortem_Policy_and_Template-0002:s1']`

Completion after: `['TEC-006_Secrets_Management_Standard-0006:s1', 'TEC-009_Postmortem_Policy_and_Template-0002:s1']`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-006_Secrets_Management_Standard-0004 | list | Raise a SEV2 incident if the secret grants access to client data. |
| E2 | TEC-006_Secrets_Management_Standard-0002 | sentence | Secrets are never committed to a repository, never placed in a container image, and never passed as command-line arguments. |
| E3 | TEC-006_Secrets_Management_Standard-0004 | list | Record the exposure in the security register within 24 hours. |
| E4 | TEC-006_Secrets_Management_Standard-0005 | sentence | Developers use short-lived credentials issued by the secrets manager. |
| E5 | TEC-006_Secrets_Management_Standard-0006 | sentence | Repositories are scanned on every push and nightly across full history. |
| E6 | TEC-009_Postmortem_Policy_and_Template-0002 | sentence | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact. |

Extraction captured 36 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / AR03

Primary: **PACKING**.

Wrong-topic night-call, sick-pay and annual-leave answer. Expense gold retrieved but absent from prompt. Citations support those quotations, not the requested expense answer.

Original question: لو دفعت مصاريف شغل من جيبي، خلال قد إيه أقدّم طلب استردادها، وبعد قد إيه التأخير يمنع التعويض؟

Translated / executed English query: What expenses are reimbursed if I pay them out of my pocket, and how long do I have to submit a request for reimbursement? After what delay is compensation denied?

Gold chunks: HR-006_Expense_and_Reimbursement_Policy-0002

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-006_Expense_and_Reimbursement_Policy-0002, HR-006_Expense_and_Reimbursement_Policy-0001, HR-013_Learning_and_Development_Budget-0005, HR-003_Remote_Work_Policy-0005, HR-007_Business_Travel_Policy-0005, HR-011_Parental_Leave_Policy-0002, HR-007_Business_Travel_Policy-0002, TEC-008_On-call_Rotation_Handbook-0005, HR-001_Annual_Leave_Policy-0005, HR-011_Parental_Leave_Policy-0005, HR-012_Sick_Leave_and_Medical_Certificates-0004, TEC-008_On-call_Rotation_Handbook-0004

Model response: `{"status":"answered","evidence_ids":["E2"]}`

Completion before: `['HR-012_Sick_Leave_and_Medical_Certificates-0004:s1']`

Completion after: `['TEC-008_On-call_Rotation_Handbook-0005:s1', 'HR-012_Sick_Leave_and_Medical_Certificates-0004:s1', 'HR-001_Annual_Leave_Policy-0005:s2', 'HR-001_Annual_Leave_Policy-0005:s3', 'HR-001_Annual_Leave_Policy-0005:s1', 'HR-012_Sick_Leave_and_Medical_Certificates-0004:s2']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / filename_supersession`

Final answer: An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay.
Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay.
Carried days must be consumed before 30 June.
Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues.
Unused days above the carry-over cap expire on 31 March of the following year.
The year runs from 1 January.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-008_On-call_Rotation_Handbook-0005 | sentence | An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay. |
| E2 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay. |
| E3 | HR-001_Annual_Leave_Policy-0005 | sentence | Carried days must be consumed before 30 June. |
| E4 | HR-001_Annual_Leave_Policy-0005 | sentence | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. |
| E5 | HR-001_Annual_Leave_Policy-0005 | sentence | Unused days above the carry-over cap expire on 31 March of the following year. |
| E6 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | The year runs from 1 January. |

Extraction captured 24 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / AR03

Primary: **successful contrast / no failure attribution**.

Correct 30-calendar-day submission deadline and no reimbursement after 60 days, with gold expense citation.

Original question: لو دفعت مصاريف شغل من جيبي، خلال قد إيه أقدّم طلب استردادها، وبعد قد إيه التأخير يمنع التعويض؟

Translated / executed English query: What expenses are reimbursed if I pay them out of my pocket, and how long do I have to submit a request for reimbursement? After what delay is compensation denied?

Gold chunks: HR-006_Expense_and_Reimbursement_Policy-0002

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-006_Expense_and_Reimbursement_Policy-0002, HR-006_Expense_and_Reimbursement_Policy-0001, HR-013_Learning_and_Development_Budget-0005, HR-003_Remote_Work_Policy-0005, HR-007_Business_Travel_Policy-0005, HR-011_Parental_Leave_Policy-0002, HR-007_Business_Travel_Policy-0002, TEC-008_On-call_Rotation_Handbook-0005, HR-001_Annual_Leave_Policy-0005, HR-011_Parental_Leave_Policy-0005, HR-012_Sick_Leave_and_Medical_Certificates-0004, TEC-008_On-call_Rotation_Handbook-0004

Model response: `{"status":"answered","evidence_ids":["E1", "E2"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / filename_supersession`

Final answer: Expenses must be submitted within 30 calendar days of being incurred.
Claims submitted after 60 days are not reimbursed.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Expenses must be submitted within 30 calendar days of being incurred. |
| E2 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Claims submitted after 60 days are not reimbursed. |
| E3 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Every claim requires an itemised receipt; card slips alone are not accepted. |
| E4 | HR-013_Learning_and_Development_Budget-0005 | sentence | Where a single item exceeds EGP 25,000, the employee agrees to repay a pro-rated share if they leave within 12 months of completion. |
| E5 | HR-003_Remote_Work_Policy-0005 | sentence | The company provides a laptop and a monitor. |
| E6 | HR-003_Remote_Work_Policy-0005 | sentence | A one-time home-office allowance of EGP 4,000 is available after confirmation of employment. |
| E7 | HR-003_Remote_Work_Policy-0005 | sentence | Internet costs are not reimbursed. |
| E8 | HR-007_Business_Travel_Policy-0005 | sentence | The company holds a corporate travel insurance policy covering all business trips. |
| E9 | HR-007_Business_Travel_Policy-0005 | sentence | Visa fees, mandatory vaccinations and airport transfers are reimbursed in full against receipts. |
| E10 | HR-011_Parental_Leave_Policy-0002 | sentence | Employees are entitled to 4 months of maternity leave at full pay, which may begin up to 30 days before the expected date of delivery. |
| E11 | HR-011_Parental_Leave_Policy-0002 | sentence | The entitlement applies to a maximum of three occasions during employment with the company. |
| E12 | HR-007_Business_Travel_Policy-0002 | sentence | All travel is booked through the company travel desk. |
| E13 | HR-007_Business_Travel_Policy-0002 | sentence | Self-booked travel is reimbursed only where the travel desk confirms in writing that it could not provide an equivalent option. |
| E14 | TEC-008_On-call_Rotation_Handbook-0005 | sentence | An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay. |
| E15 | HR-001_Annual_Leave_Policy-0005 | sentence | Unused days above the carry-over cap expire on 31 March of the following year. |
| E16 | HR-001_Annual_Leave_Policy-0005 | sentence | Carried days must be consumed before 30 June. |
| E17 | HR-001_Annual_Leave_Policy-0005 | sentence | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. |
| E18 | HR-011_Parental_Leave_Policy-0005 | list | A phased return at 60% of contracted hours on full pay is available for the first 4 weeks after maternity leave. |
| E19 | HR-011_Parental_Leave_Policy-0005 | list | A return-to-work conversation is held within the first week back. |
| E20 | HR-011_Parental_Leave_Policy-0005 | list | Nursing breaks of two 30-minute periods per day are available for 24 months following the birth. |
| E21 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay. |
| E22 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | The year runs from 1 January. |
| E23 | TEC-008_On-call_Rotation_Handbook-0004 | sentence | On-call allowances and call-out payments are defined in the Overtime and On-call Compensation policy. |
| E24 | TEC-008_On-call_Rotation_Handbook-0004 | sentence | Time worked outside hours during on-call is additionally recorded in the time system. |

Extraction captured 24 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / AR04

Primary: **successful contrast / no failure attribution**.

Correct written People Operations approval and 20-calendar-day annual limit, despite shared translation adding take-off/eligibility wording.

Original question: لو سافرت بره مصر وعايز أكمل شغلي من هناك، لازم أعمل إيه وإيه أقصى مدة مسموحة في السنة؟

Translated / executed English query: What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year?

Gold chunks: HR-003_Remote_Work_Policy-0006

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-011_Parental_Leave_Policy-0002, HR-011_Parental_Leave_Policy-0003, HR-003_Remote_Work_Policy-0006, HR-005_Probation_and_Confirmation_Policy-0004, HR-014_Employee_Referral_Bonus_Programme-0004, HR-003_Remote_Work_Policy-0004, HR-012_Sick_Leave_and_Medical_Certificates-0005, HR-002_Annual_Leave_Policy_superseded-0003, HR-011_Parental_Leave_Policy-0005, HR-001_Annual_Leave_Policy-0005, HR-001_Annual_Leave_Policy-0004, HR-001_Annual_Leave_Policy-0003

Model response: `{"status":"answered","evidence_ids":["E5"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / metadata_authority`

Final answer: Working from outside Egypt requires written approval from People Operations and is limited to 20 calendar days per year for tax-residency reasons.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-011_Parental_Leave_Policy-0002 | sentence | Employees are entitled to 4 months of maternity leave at full pay, which may begin up to 30 days before the expected date of delivery. |
| E2 | HR-011_Parental_Leave_Policy-0002 | sentence | The entitlement applies to a maximum of three occasions during employment with the company. |
| E3 | HR-011_Parental_Leave_Policy-0003 | sentence | Employees are entitled to 10 working days of paid paternity leave, to be taken within 60 days of the birth. |
| E4 | HR-011_Parental_Leave_Policy-0003 | sentence | The leave may be taken in up to three separate blocks. |
| E5 | HR-003_Remote_Work_Policy-0006 | sentence | Working from outside Egypt requires written approval from People Operations and is limited to 20 calendar days per year for tax-residency reasons. |
| E6 | HR-005_Probation_and_Confirmation_Policy-0004 | sentence | Probation may be extended once, by a maximum of 6 weeks, where the manager documents specific objectives and the employee receives them in writing. |
| E7 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | The referrer must still be employed on the payment date. |
| E8 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Hiring managers and members of Talent Acquisition are not eligible for referrals into their own hiring area. |
| E9 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Re-referral of a candidate rejected within the previous 6 months is not eligible. |
| E10 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Where two employees refer the same candidate, the earlier submission is paid. |
| E11 | HR-003_Remote_Work_Policy-0004 | list | Employees in their probation period work from the office full time. |
| E12 | HR-003_Remote_Work_Policy-0004 | list | Employees must be reachable during the core hours defined in the Flexible Working Hours Policy. |
| E13 | HR-003_Remote_Work_Policy-0004 | list | Remote days may not be accumulated or carried between weeks. |
| E14 | HR-012_Sick_Leave_and_Medical_Certificates-0005 | sentence | Where absence exceeds 90 days in a rolling 12-month period, People Operations opens a supported-return case with the employee, the manager and the medical adviser. |
| E15 | HR-011_Parental_Leave_Policy-0005 | list | A phased return at 60% of contracted hours on full pay is available for the first 4 weeks after maternity leave. |
| E16 | HR-011_Parental_Leave_Policy-0005 | list | A return-to-work conversation is held within the first week back. |
| E17 | HR-011_Parental_Leave_Policy-0005 | list | Nursing breaks of two 30-minute periods per day are available for 24 months following the birth. |
| E18 | HR-001_Annual_Leave_Policy-0005 | sentence | Unused days above the carry-over cap expire on 31 March of the following year. |
| E19 | HR-001_Annual_Leave_Policy-0005 | sentence | Carried days must be consumed before 30 June. |
| E20 | HR-001_Annual_Leave_Policy-0005 | sentence | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. |
| E21 | HR-001_Annual_Leave_Policy-0004 | list | Requests are submitted in Workday at least 5 working days before the first day of absence. |
| E22 | HR-001_Annual_Leave_Policy-0004 | list | During a declared release freeze, engineering leave requests require the approval of the VP Engineering. |
| E23 | HR-001_Annual_Leave_Policy-0004 | list | Requests longer than 10 consecutive working days require the approval of the department head. |
| E24 | HR-001_Annual_Leave_Policy-0003 | sentence | Entitlement accrues monthly and is calculated on completed years of continuous service as of 1 January each year. |
| E25 | HR-001_Annual_Leave_Policy-0003 | sentence | Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 21. 1 to 4 years, Carry-over cap = 5 days. 5 to 9 years, Annual leave (working days) = 25. 5 to 9 years, Carry-over cap = 8 days. 10 years or more, Annual leave (working days) = 30. 10 years or more, Carry-over cap = 10 days |
| E26 | HR-001_Annual_Leave_Policy-0003 | sentence | Employees aged 50 and above receive an additional 3 days regardless of service band. |
| E27 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days |
| E28 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days |
| E29 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days |
| E30 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days |

Extraction captured 31 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / AR04

Primary: **TRANSLATION**.

Wrong relation: annual-leave entitlement and referral eligibility instead of work-abroad approval and annual limit; gold omitted from prompt.

Original question: لو سافرت بره مصر وعايز أكمل شغلي من هناك، لازم أعمل إيه وإيه أقصى مدة مسموحة في السنة؟

Translated / executed English query: What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year?

Gold chunks: HR-003_Remote_Work_Policy-0006

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-011_Parental_Leave_Policy-0002, HR-011_Parental_Leave_Policy-0003, HR-003_Remote_Work_Policy-0006, HR-005_Probation_and_Confirmation_Policy-0004, HR-014_Employee_Referral_Bonus_Programme-0004, HR-003_Remote_Work_Policy-0004, HR-012_Sick_Leave_and_Medical_Certificates-0005, HR-002_Annual_Leave_Policy_superseded-0003, HR-011_Parental_Leave_Policy-0005, HR-001_Annual_Leave_Policy-0005, HR-001_Annual_Leave_Policy-0004, HR-001_Annual_Leave_Policy-0003

Model response: `{"status":"answered","evidence_ids":["E1"]}`

Completion before: `['HR-001_Annual_Leave_Policy-0003:t1:r3']`

Completion after: `['HR-001_Annual_Leave_Policy-0003:t1:r3', 'HR-014_Employee_Referral_Bonus_Programme-0004:s3']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / metadata_authority`

Final answer: Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
Re-referral of a candidate rejected within the previous 6 months is not eligible.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days |
| E2 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days |
| E3 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days |
| E4 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days |
| E5 | HR-001_Annual_Leave_Policy-0003 | sentence | Less than 1 year, Annual leave (working days) = 21 (pro-rated). |
| E6 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Re-referral of a candidate rejected within the previous 6 months is not eligible. |

Extraction captured 31 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / AR05

Primary: **PACKING**.

Incomplete: SEV2 cadence and escalation returned, but 15-minute acknowledgement projected out; adds an unrequested postmortem rule.

Original question: في حادث مصنّف SEV2، ما الزمن المستهدف للإقرار باستلام البلاغ، ودورية التحديثات، ولمن ومتى يُصعّد الحادث؟

Translated / executed English query: What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when?

Gold chunks: TEC-002_Incident_Response_and_Severity_Matrix-0002

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: TEC-002_Incident_Response_and_Severity_Matrix-0004, TEC-002_Incident_Response_and_Severity_Matrix-0005, TEC-002_Incident_Response_and_Severity_Matrix-0002, TEC-009_Postmortem_Policy_and_Template-0002, TEC-006_Secrets_Management_Standard-0004, TEC-002_Incident_Response_and_Severity_Matrix-0003, TEC-008_On-call_Rotation_Handbook-0003, TEC-007_Release_and_Versioning_Policy-0004, TEC-004_Database_Backup_and_Restore_Procedure-0004, TEC-002_Incident_Response_and_Severity_Matrix-0001, TEC-009_Postmortem_Policy_and_Template-0003, TEC-009_Postmortem_Policy_and_Template-0005

Model response: `{"status":"answered","evidence_ids":["E2", "E4"]}`

Completion before: `['TEC-002_Incident_Response_and_Severity_Matrix-0002:s7', 'TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r2']`

Completion after: `['TEC-002_Incident_Response_and_Severity_Matrix-0002:s7', 'TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r2', 'TEC-009_Postmortem_Policy_and_Template-0002:s1']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: SEV2, Update cadence = Every 60 minutes.
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-002_Incident_Response_and_Severity_Matrix-0004 | sentence | The status page is updated within 20 minutes of a SEV1 being declared, and within 60 minutes for a SEV2. |
| E2 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | sentence | SEV2, Update cadence = Every 60 minutes. |
| E3 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | sentence | SEV2, Escalation = On-call lead within 30 minutes. |
| E4 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes |
| E5 | TEC-002_Incident_Response_and_Severity_Matrix-0005 | sentence | A postmortem is mandatory for SEV1 and SEV2 and is due within 5 working days. |
| E6 | TEC-009_Postmortem_Policy_and_Template-0002 | sentence | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact. |

Extraction captured 50 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / AR05

Primary: **MODEL**.

B selects E5 SEV1 plus E6 SEV2. E6 alone contains every requested SEV2 fact and passes the unchanged gate. Strict failure is the extra, explicitly labeled SEV1 row; lenient scoring could accept this context.

Original question: في حادث مصنّف SEV2، ما الزمن المستهدف للإقرار باستلام البلاغ، ودورية التحديثات، ولمن ومتى يُصعّد الحادث؟

Translated / executed English query: What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when?

Gold chunks: TEC-002_Incident_Response_and_Severity_Matrix-0002

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: TEC-002_Incident_Response_and_Severity_Matrix-0004, TEC-002_Incident_Response_and_Severity_Matrix-0005, TEC-002_Incident_Response_and_Severity_Matrix-0002, TEC-009_Postmortem_Policy_and_Template-0002, TEC-006_Secrets_Management_Standard-0004, TEC-002_Incident_Response_and_Severity_Matrix-0003, TEC-008_On-call_Rotation_Handbook-0003, TEC-007_Release_and_Versioning_Policy-0004, TEC-004_Database_Backup_and_Restore_Procedure-0004, TEC-002_Incident_Response_and_Severity_Matrix-0001, TEC-009_Postmortem_Policy_and_Template-0003, TEC-009_Postmortem_Policy_and_Template-0005

Model response: `{"status":"answered","evidence_ids":["E5", "E6"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-002_Incident_Response_and_Severity_Matrix-0004 | sentence | The status page is updated within 20 minutes of a SEV1 being declared, and within 60 minutes for a SEV2. |
| E2 | TEC-002_Incident_Response_and_Severity_Matrix-0004 | sentence | Client-facing wording is agreed with the communications lead before publication. |
| E3 | TEC-002_Incident_Response_and_Severity_Matrix-0005 | sentence | An incident is closed when the service is restored and monitoring is stable for 60 minutes. |
| E4 | TEC-002_Incident_Response_and_Severity_Matrix-0005 | sentence | A postmortem is mandatory for SEV1 and SEV2 and is due within 5 working days. |
| E5 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering |
| E6 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes |
| E7 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV3; Definition = Degraded performance with a workaround; Ack target = 1 hour; Update cadence = Daily; Escalation = Squad lead |
| E8 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV4; Definition = Minor defect, no client impact; Ack target = Next working day; Update cadence = None; Escalation = None |
| E9 | TEC-009_Postmortem_Policy_and_Template-0002 | sentence | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact. |
| E10 | TEC-006_Secrets_Management_Standard-0004 | list | Treat any secret that reached a log, a ticket, or a chat message as compromised. |
| E11 | TEC-006_Secrets_Management_Standard-0004 | list | Raise a SEV2 incident if the secret grants access to client data. |
| E12 | TEC-006_Secrets_Management_Standard-0004 | list | Rotate first, investigate second. |
| E13 | TEC-006_Secrets_Management_Standard-0004 | list | Record the exposure in the security register within 24 hours. |
| E14 | TEC-002_Incident_Response_and_Severity_Matrix-0003 | list | Incident commander: owns the decision-making, does not debug. |
| E15 | TEC-002_Incident_Response_and_Severity_Matrix-0003 | list | Operations lead: runs the technical investigation. |
| E16 | TEC-002_Incident_Response_and_Severity_Matrix-0003 | list | Communications lead: owns the status page and client updates, appointed for SEV1 and SEV2. |
| E17 | TEC-002_Incident_Response_and_Severity_Matrix-0003 | list | Scribe: records the timeline, appointed for SEV1. |
| E18 | TEC-008_On-call_Rotation_Handbook-0003 | list | Acknowledge within the target defined in the severity matrix. |
| E19 | TEC-008_On-call_Rotation_Handbook-0003 | list | Hand over any open thread in writing at the end of the week. |
| E20 | TEC-008_On-call_Rotation_Handbook-0003 | list | Be able to reach a working internet connection within 15 minutes. |
| E21 | TEC-008_On-call_Rotation_Handbook-0003 | list | Escalate early; escalation is not a failure. |
| E22 | TEC-007_Release_and_Versioning_Policy-0004 | sentence | A release freeze applies from 20 December to 2 January, during the 3 working days around any client go-live, and at any time declared by the VP Engineering. |
| E23 | TEC-007_Release_and_Versioning_Policy-0004 | sentence | During a freeze only SEV1 and SEV2 fixes are deployed. |
| E24 | TEC-004_Database_Backup_and_Restore_Procedure-0004 | list | Performed quarterly into an isolated environment. |
| E25 | TEC-004_Database_Backup_and_Restore_Procedure-0004 | list | The measured restore duration is recorded and compared with the objective. |
| E26 | TEC-004_Database_Backup_and_Restore_Procedure-0004 | list | A row-count and checksum comparison is run against the source snapshot. |
| E27 | TEC-004_Database_Backup_and_Restore_Procedure-0004 | list | A failed test raises a SEV3 incident and blocks the next production migration until resolved. |
| E28 | TEC-009_Postmortem_Policy_and_Template-0003 | list | Blameless. |
| E29 | TEC-009_Postmortem_Policy_and_Template-0003 | list | We describe what happened and why it made sense at the time. |
| E30 | TEC-009_Postmortem_Policy_and_Template-0003 | list | Written by the operations lead, reviewed by the incident commander. |
| E31 | TEC-009_Postmortem_Policy_and_Template-0003 | list | Published internally within5 working days of incident closure. |
| E32 | TEC-009_Postmortem_Policy_and_Template-0003 | list | Action itemshave an owner and a date, or they are not action items. |
| E33 | TEC-009_Postmortem_Policy_and_Template-0005 | sentence | Action items are reviewed in the monthly engineering health meeting. |
| E34 | TEC-009_Postmortem_Policy_and_Template-0005 | sentence | An action item older than 60 days is either completed, re-scoped with a reason, or closed with an explicit decision to accept the risk. |

Extraction captured 50 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

Correct-selection control: `{'selected_ids': [6], 'allowed': True}`

### full_context / AR06

Primary: **TRANSLATION**.

International travel scope disappears. This is a material scope change under the required rule. Independently, E5/E6 contain both currencies and all receipt/attendee facts, the model selects both, yet answerability rejects the documents clause. Translation repair alone will not fix that second blocker.

Original question: في السفر الدولي، ما الحد الأقصى للفندق لليلة الواحدة وضيافة العميل للفرد، وما المستندات المطلوبة لكل منهما؟

Translated / executed English query: What is the maximum limit of hotel accommodation per night and customer hospitality per person, and what documents are required for each?

Gold chunks: HR-006_Expense_and_Reimbursement_Policy-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-006_Expense_and_Reimbursement_Policy-0003, HR-005_Probation_and_Confirmation_Policy-0004, HR-009_Code_of_Conduct-0004, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0004, PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001, HR-007_Business_Travel_Policy-0001, HR-007_Business_Travel_Policy-0006, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003, TEC-003_API_Gateway_Configuration_Standard-0003, HR-013_Learning_and_Development_Budget-0003, HR-007_Business_Travel_Policy-0005

Model response: `{"status":"answered","evidence_ids":["E5", "E6"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-006_Expense_and_Reimbursement_Policy-0003 | table_row | Table row: Category = Breakfast; Domestic (EGP) = 150; International (USD) = 15; Receipt required = Yes |
| E2 | HR-006_Expense_and_Reimbursement_Policy-0003 | table_row | Table row: Category = Lunch; Domestic (EGP) = 300; International (USD) = 30; Receipt required = Yes |
| E3 | HR-006_Expense_and_Reimbursement_Policy-0003 | table_row | Table row: Category = Dinner; Domestic (EGP) = 400; International (USD) = 40; Receipt required = Yes |
| E4 | HR-006_Expense_and_Reimbursement_Policy-0003 | table_row | Table row: Category = Local transport per day; Domestic (EGP) = 500; International (USD) = 50; Receipt required = Yes |
| E5 | HR-006_Expense_and_Reimbursement_Policy-0003 | table_row | Table row: Category = Hotel per night; Domestic (EGP) = 3,500; International (USD) = 180; Receipt required = Yes |
| E6 | HR-006_Expense_and_Reimbursement_Policy-0003 | table_row | Table row: Category = Client entertainment per head; Domestic (EGP) = 800; International (USD) = 75; Receipt required = Yes, plus attendee list |
| E7 | HR-005_Probation_and_Confirmation_Policy-0004 | sentence | Probation may be extended once, by a maximum of 6 weeks, where the manager documents specific objectives and the employee receives them in writing. |
| E8 | HR-009_Code_of_Conduct-0004 | sentence | Gifts with a value above EGP 1,500 may not be accepted. |
| E9 | HR-009_Code_of_Conduct-0004 | sentence | Hospitality may be accepted where it is reasonable, infrequent, and connected to a legitimate business purpose. |
| E10 | HR-009_Code_of_Conduct-0004 | sentence | Cash or cash equivalents may never be accepted, at any value. |
| E11 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0004 | sentence | Collection endpoints are cursor-paginated with a default page size of 50 and a maximum of 200. |
| E12 | PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006 | sentence | Signature capture, photograph, and recipient name are supported. |
| E13 | PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006 | sentence | Photographs are compressed to a maximum of 1.5 MB before upload and are retained according to the Data Retention Requirements. |
| E14 | HR-007_Business_Travel_Policy-0006 | sentence | Personal extensions are permitted where they do not increase the airfare. |
| E15 | HR-007_Business_Travel_Policy-0006 | sentence | Any increase in cost, including accommodation on personal days, is borne by the employee. |
| E16 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | sentence | Requests are counted per API key. |
| E17 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | sentence | The product rate limit for all plans is 1,000 requests per minute, with bursts of up to 2,000 requests in any 10-second window. |
| E18 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | sentence | Clients exceeding the limit receive HTTP 429 with a RetryAfter header. |
| E19 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | table_row | Table row: Plan = Starter; Requests per minute = 1,000; Concurrent connections = 20 |
| E20 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | table_row | Table row: Plan = Growth; Requests per minute = 1,000; Concurrent connections = 50 |
| E21 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | table_row | Table row: Plan = Scale; Requests per minute = 1,000; Concurrent connections = 100 |
| E22 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | table_row | Table row: Plan = Enterprise; Requests per minute = Negotiated; Concurrent connections = Negotiated |
| E23 | TEC-003_API_Gateway_Configuration_Standard-0003 | sentence | The gateway enforces 600 requests per minute per API key on all plans except Enterprise, where the limit is set per contract. This is lower than the figure published in the product specification; the gateway value is what is actually enforced, and the discrepancy is tracked as ticket PLAT-2291. |
| E24 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Authenticated API key; Limit = 600 per minute; Burst = 900 per 10 seconds; Action on breach = 429 with Retry-After |
| E25 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Unauthenticated; Limit = 60 per minute per IP; Burst = 100 per 10 seconds; Action on breach = 429 |
| E26 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Webhook delivery (outbound); Limit = Not limited; Burst = n/a; Action on breach = n/a |
| E27 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Admin console; Limit = 300 per minute per session; Burst = 500 per 10 seconds; Action on breach = 429 |
| E28 | HR-013_Learning_and_Development_Budget-0003 | list | Courses, certifications and examination fees. |
| E29 | HR-013_Learning_and_Development_Budget-0003 | list | Conference tickets, and travel where the table above allows it. |
| E30 | HR-013_Learning_and_Development_Budget-0003 | list | Technical books and paid documentation subscriptions. |
| E31 | HR-013_Learning_and_Development_Budget-0003 | list | Language tuition where it supports the role. |
| E32 | HR-007_Business_Travel_Policy-0005 | sentence | The company holds a corporate travel insurance policy covering all business trips. |
| E33 | HR-007_Business_Travel_Policy-0005 | sentence | Visa fees, mandatory vaccinations and airport transfers are reimbursed in full against receipts. |

Extraction captured 71 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

Correct-selection control: `{'selected_ids': [5, 6], 'allowed': False}`

### selector / AR06

Primary: **TRANSLATION**.

False refusal. Hotel values packed, but client-entertainment amount and attendee-list requirement missing.

Original question: في السفر الدولي، ما الحد الأقصى للفندق لليلة الواحدة وضيافة العميل للفرد، وما المستندات المطلوبة لكل منهما؟

Translated / executed English query: What is the maximum limit of hotel accommodation per night and customer hospitality per person, and what documents are required for each?

Gold chunks: HR-006_Expense_and_Reimbursement_Policy-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-006_Expense_and_Reimbursement_Policy-0003, HR-005_Probation_and_Confirmation_Policy-0004, HR-009_Code_of_Conduct-0004, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0004, PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001, HR-007_Business_Travel_Policy-0001, HR-007_Business_Travel_Policy-0006, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003, TEC-003_API_Gateway_Configuration_Standard-0003, HR-013_Learning_and_Development_Budget-0003, HR-007_Business_Travel_Policy-0005

Model response: `{"status":"answered","evidence_ids":["E1","E2","E3"]}`

Completion before: `['HR-006_Expense_and_Reimbursement_Policy-0003:s13', 'HR-006_Expense_and_Reimbursement_Policy-0003:s14', 'HR-006_Expense_and_Reimbursement_Policy-0003:t1:r5']`

Completion after: `['HR-006_Expense_and_Reimbursement_Policy-0003:s13', 'HR-006_Expense_and_Reimbursement_Policy-0003:s14', 'HR-006_Expense_and_Reimbursement_Policy-0003:t1:r5']`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-006_Expense_and_Reimbursement_Policy-0003 | sentence | Hotel per night, Domestic (EGP) = 3,500. |
| E2 | HR-006_Expense_and_Reimbursement_Policy-0003 | sentence | Hotel per night, International (USD) = 180. |
| E3 | HR-006_Expense_and_Reimbursement_Policy-0003 | table_row | Table row: Category = Hotel per night; Domestic (EGP) = 3,500; International (USD) = 180; Receipt required = Yes |
| E4 | HR-006_Expense_and_Reimbursement_Policy-0003 | sentence | Hotel per night, Receipt required = Yes. |
| E5 | HR-006_Expense_and_Reimbursement_Policy-0003 | sentence | Lunch, Domestic (EGP) = 300. |
| E6 | HR-006_Expense_and_Reimbursement_Policy-0003 | sentence | Dinner, Domestic (EGP) = 400. |

Extraction captured 71 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / AR07

Primary: **PACKING**.

Wrong list: four backup restore-test steps instead of deployment pre-flight checklist; actual gold absent from prompt.

Original question: اذكر جميع البنود الأربعة في قائمة التجهيزات السابقة لتنفيذ نشر إصدار جديد في بيئة الإنتاج.

Translated / executed English query: Remember all four points in the previous preparation list to execute a new release in production environment.

Gold chunks: TEC-001_Production_Deployment_Runbook-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: TEC-001_Production_Deployment_Runbook-0002, TEC-004_Database_Backup_and_Restore_Procedure-0004, PRD-008_Atlas_Roadmap_FY2026_internal-0005, TEC-001_Production_Deployment_Runbook-0004, TEC-007_Release_and_Versioning_Policy-0003, TEC-007_Release_and_Versioning_Policy-0006, TEC-001_Production_Deployment_Runbook-0001, TEC-007_Release_and_Versioning_Policy-0004, TEC-001_Production_Deployment_Runbook-0003, TEC-001_Production_Deployment_Runbook-0006, PRD-009_Atlas_Accessibility_Requirements-0002, TEC-007_Release_and_Versioning_Policy-0001

Model response: `{"status":"answered","evidence_ids":["E2"]}`

Completion before: `['TEC-004_Database_Backup_and_Restore_Procedure-0004:s1']`

Completion after: `['TEC-004_Database_Backup_and_Restore_Procedure-0004:s1']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: Performed quarterly into an isolated environment.
The measured restore duration is recorded and compared with the objective.
A row-count and checksum comparison is run against the source snapshot.
A failed test raises a SEV3 incident and blocks the next production migration until resolved.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | PRD-009_Atlas_Accessibility_Requirements-0002 | sentence | New features are assessed against this target before release; known gaps are recorded in the accessibility register with an owner and a date. |
| E2 | TEC-004_Database_Backup_and_Restore_Procedure-0004 | list | Performed quarterly into an isolated environment.<br>The measured restore duration is recorded and compared with the objective.<br>A row-count and checksum comparison is run against the source snapshot.<br>A failed test raises a SEV3 incident and blocks the next production migration until resolved. |
| E3 | TEC-001_Production_Deployment_Runbook-0002 | sentence | Deployments to production run between 10:00 and 16:00 Cairo time on Sunday to Wednesday. |
| E4 | PRD-008_Atlas_Roadmap_FY2026_internal-0005 | sentence | The reporting rebuild depends on the query service reaching production readiness by the end of Q2. If it slips beyond Q3, the rebuild moves to FY2027 and the quarter is refilled from the backlog. |
| E5 | TEC-007_Release_and_Versioning_Policy-0006 | sentence | Client-visible changes are published in the release notes on the day of the deployment. |
| E6 | TEC-001_Production_Deployment_Runbook-0004 | sentence | The new version is released to 5% of traffic, held for 15 minutes while error rate and latency are watched, then moved to 50%, held for a further 15 minutes, then to 100%. |

Extraction captured 17 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / AR07

Primary: **MODEL**.

Full four-item pre-flight checklist E13 reaches the prompt. The model chooses E2 Thursday approval. Correct E13 passes the unchanged support gate. Full-context completion is intentionally disabled; no deterministic completion mutated this selection.

Original question: اذكر جميع البنود الأربعة في قائمة التجهيزات السابقة لتنفيذ نشر إصدار جديد في بيئة الإنتاج.

Translated / executed English query: Remember all four points in the previous preparation list to execute a new release in production environment.

Gold chunks: TEC-001_Production_Deployment_Runbook-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: TEC-001_Production_Deployment_Runbook-0002, TEC-004_Database_Backup_and_Restore_Procedure-0004, PRD-008_Atlas_Roadmap_FY2026_internal-0005, TEC-001_Production_Deployment_Runbook-0004, TEC-007_Release_and_Versioning_Policy-0003, TEC-007_Release_and_Versioning_Policy-0006, TEC-001_Production_Deployment_Runbook-0001, TEC-007_Release_and_Versioning_Policy-0004, TEC-001_Production_Deployment_Runbook-0003, TEC-001_Production_Deployment_Runbook-0006, PRD-009_Atlas_Accessibility_Requirements-0002, TEC-007_Release_and_Versioning_Policy-0001

Model response: `{"status":"answered","evidence_ids":["E2"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-001_Production_Deployment_Runbook-0002 | sentence | Deployments to production run between 10:00 and 16:00 Cairo time on Sunday to Wednesday. |
| E2 | TEC-001_Production_Deployment_Runbook-0002 | sentence | Thursday deployments require the approval of the on-call lead. |
| E3 | TEC-001_Production_Deployment_Runbook-0002 | sentence | No deployment takes place during a declared release freeze. |
| E4 | TEC-004_Database_Backup_and_Restore_Procedure-0004 | list | Performed quarterly into an isolated environment.<br>The measured restore duration is recorded and compared with the objective.<br>A row-count and checksum comparison is run against the source snapshot.<br>A failed test raises a SEV3 incident and blocks the next production migration until resolved. |
| E5 | PRD-008_Atlas_Roadmap_FY2026_internal-0005 | sentence | The reporting rebuild depends on the query service reaching production readiness by the end of Q2. If it slips beyond Q3, the rebuild moves to FY2027 and the quarter is refilled from the backlog. |
| E6 | TEC-001_Production_Deployment_Runbook-0004 | sentence | Deployments are progressive. |
| E7 | TEC-001_Production_Deployment_Runbook-0004 | sentence | The new version is released to 5% of traffic, held for 15 minutes while error rate and latency are watched, then moved to 50%, held for a further 15 minutes, then to 100%. |
| E8 | TEC-007_Release_and_Versioning_Policy-0003 | list | Trunk-based development; feature branches live no longer than 3 days.<br>Release branches are cut only for the quarterly mobile app submission.<br>Every change reaches production behind a feature flag unless it is a pure bug fix. |
| E9 | TEC-007_Release_and_Versioning_Policy-0006 | sentence | Client-visible changes are published in the release notes on the day of the deployment. |
| E10 | TEC-007_Release_and_Versioning_Policy-0006 | sentence | Security fixes are described without detail that would assist exploitation. |
| E11 | TEC-007_Release_and_Versioning_Policy-0004 | sentence | A release freeze applies from 20 December to 2 January, during the 3 working days around any client go-live, and at any time declared by the VP Engineering. |
| E12 | TEC-007_Release_and_Versioning_Policy-0004 | sentence | During a freeze only SEV1 and SEV2 fixes are deployed. |
| E13 | TEC-001_Production_Deployment_Runbook-0003 | list | All checks green on the release branch, including the integration suite.<br>Feature flags for the release set to off by default.<br>Database migrations reviewed by a second engineer and confirmed backwards compatible.<br>The release note drafted and linked in the deployment ticket. |
| E14 | TEC-001_Production_Deployment_Runbook-0006 | sentence | The deployer watches dashboards for 30 minutes and posts the outcome in the release channel. |
| E15 | TEC-001_Production_Deployment_Runbook-0006 | sentence | Any anomaly that did not trigger a rollback is recorded in the deployment ticket. |
| E16 | PRD-009_Atlas_Accessibility_Requirements-0002 | sentence | The Atlas web application targets WCAG 2.2 Level AA. |
| E17 | PRD-009_Atlas_Accessibility_Requirements-0002 | sentence | New features are assessed against this target before release; known gaps are recorded in the accessibility register with an owner and a date. |

Extraction captured 17 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

Correct-selection control: `{'selected_ids': [13], 'allowed': True}`

### full_context / AR08

Primary: **ANSWERABILITY**.

Model selects Senior amount/payout E4 but omits taxable-payroll E1. Crucially, the diagnostic E1+E4 control still fails the taxation/payment clause. The deterministic gate remains a blocker even after selection is corrected; model omission is secondary and is excluded from MODEL-only tests.

Original question: ما قيمة مكافأة ترشيح مرشح لوظيفة Senior، ومتى تُصرف دفعاتها، وهل تخضع للضريبة ومن خلال أي قناة تُدفع؟

Translated / executed English query: What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, and does it subject to taxation and through which channel is it disbursed?

Gold chunks: HR-014_Employee_Referral_Bonus_Programme-0003, HR-014_Employee_Referral_Bonus_Programme-0005

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-014_Employee_Referral_Bonus_Programme-0005, HR-014_Employee_Referral_Bonus_Programme-0003, HR-014_Employee_Referral_Bonus_Programme-0004, HR-014_Employee_Referral_Bonus_Programme-0001, HR-005_Probation_and_Confirmation_Policy-0006, HR-013_Learning_and_Development_Budget-0004, HR-014_Employee_Referral_Bonus_Programme-0002, HR-015_Overtime_and_On-call_Compensation-0002, HR-001_Annual_Leave_Policy-0005, TEC-008_On-call_Rotation_Handbook-0004, HR-009_Code_of_Conduct-0004, HR-001_Annual_Leave_Policy-0002

Model response: `{"status":"answered","evidence_ids":["E4"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-014_Employee_Referral_Bonus_Programme-0005 | sentence | Referral bonuses are treated as taxable income and are paid through payroll. |
| E2 | HR-014_Employee_Referral_Bonus_Programme-0003 | table_row | Table row: Role band = Intern / Junior; Bonus (EGP) = 5,000; Ppaidiat = End of probation |
| E3 | HR-014_Employee_Referral_Bonus_Programme-0003 | table_row | Table row: Role band = Mid-level; Bonus (EGP) = 12,000; Ppaidiat = End of probation |
| E4 | HR-014_Employee_Referral_Bonus_Programme-0003 | table_row | Table row: Role band = Senior; Bonus (EGP) = 20,000; Ppaidiat = 50% at start, 50% at 6 months |
| E5 | HR-014_Employee_Referral_Bonus_Programme-0003 | table_row | Table row: Role band = Hard-to-fill (flagged roles); Bonus (EGP) = 30,000; Ppaidiat = 50% at start, 50% at 6 months |
| E6 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | The referrer must still be employed on the payment date. |
| E7 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Hiring managers and members of Talent Acquisition are not eligible for referrals into their own hiring area. |
| E8 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Re-referral of a candidate rejected within the previous 6 months is not eligible. |
| E9 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Where two employees refer the same candidate, the earlier submission is paid. |
| E10 | HR-005_Probation_and_Confirmation_Policy-0006 | sentence | Medical insurance starts on the first day of employment. |
| E11 | HR-005_Probation_and_Confirmation_Policy-0006 | sentence | The learning and development budget and the referral bonus become available only after confirmation. |
| E12 | HR-013_Learning_and_Development_Budget-0004 | sentence | Passing an approved cloud or security certification at professional level attracts a one-off bonus of EGP 6,000, paid in the month following the pass, in addition to the reimbursed exam fee. |
| E13 | HR-014_Employee_Referral_Bonus_Programme-0002 | sentence | Any confirmed employee may refer a candidate for an open role by submitting the candidate through the referral form before the candidate applies directly. |
| E14 | HR-015_Overtime_and_On-call_Compensation-0002 | sentence | Overtime compensation applies to employees up to Level 5. |
| E15 | HR-015_Overtime_and_On-call_Compensation-0002 | sentence | Employees at Level 6 and above receive time off in lieu instead of overtime pay. |
| E16 | HR-001_Annual_Leave_Policy-0005 | sentence | Unused days above the carry-over cap expire on 31 March of the following year. |
| E17 | HR-001_Annual_Leave_Policy-0005 | sentence | Carried days must be consumed before 30 June. |
| E18 | HR-001_Annual_Leave_Policy-0005 | sentence | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. |
| E19 | TEC-008_On-call_Rotation_Handbook-0004 | sentence | On-call allowances and call-out payments are defined in the Overtime and On-call Compensation policy. |
| E20 | TEC-008_On-call_Rotation_Handbook-0004 | sentence | Time worked outside hours during on-call is additionally recorded in the time system. |
| E21 | HR-009_Code_of_Conduct-0004 | sentence | Gifts with a value above EGP 1,500 may not be accepted. |
| E22 | HR-009_Code_of_Conduct-0004 | sentence | Hospitality may be accepted where it is reasonable, infrequent, and connected to a legitimate business purpose. |
| E23 | HR-009_Code_of_Conduct-0004 | sentence | Cash or cash equivalents may never be accepted, at any value. |
| E24 | HR-001_Annual_Leave_Policy-0002 | sentence | This policy defines paid annual leave entitlement for all Qasr Technologies employees on permanent contracts. It replaces version 2.0 dated 14 March 2023, which is superseded in full. |

Extraction captured 32 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

Correct-selection control: `{'selected_ids': [1, 4], 'allowed': False}`

### selector / AR08

Primary: **PACKING**.

False refusal. Senior bonus/payout and taxable-payroll gold absent; model selects probation-benefit availability.

Original question: ما قيمة مكافأة ترشيح مرشح لوظيفة Senior، ومتى تُصرف دفعاتها، وهل تخضع للضريبة ومن خلال أي قناة تُدفع؟

Translated / executed English query: What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, and does it subject to taxation and through which channel is it disbursed?

Gold chunks: HR-014_Employee_Referral_Bonus_Programme-0003, HR-014_Employee_Referral_Bonus_Programme-0005

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-014_Employee_Referral_Bonus_Programme-0005, HR-014_Employee_Referral_Bonus_Programme-0003, HR-014_Employee_Referral_Bonus_Programme-0004, HR-014_Employee_Referral_Bonus_Programme-0001, HR-005_Probation_and_Confirmation_Policy-0006, HR-013_Learning_and_Development_Budget-0004, HR-014_Employee_Referral_Bonus_Programme-0002, HR-015_Overtime_and_On-call_Compensation-0002, HR-001_Annual_Leave_Policy-0005, TEC-008_On-call_Rotation_Handbook-0004, HR-009_Code_of_Conduct-0004, HR-001_Annual_Leave_Policy-0002

Model response: `{"status":"answered","evidence_ids":["E1"]}`

Completion before: `['HR-005_Probation_and_Confirmation_Policy-0006:s2']`

Completion after: `['HR-005_Probation_and_Confirmation_Policy-0006:s2', 'HR-014_Employee_Referral_Bonus_Programme-0004:s3', 'HR-014_Employee_Referral_Bonus_Programme-0004:s2', 'HR-014_Employee_Referral_Bonus_Programme-0004:s1', 'HR-001_Annual_Leave_Policy-0005:s3', 'HR-001_Annual_Leave_Policy-0005:s2']`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-005_Probation_and_Confirmation_Policy-0006 | sentence | The learning and development budget and the referral bonus become available only after confirmation. |
| E2 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Re-referral of a candidate rejected within the previous 6 months is not eligible. |
| E3 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | Hiring managers and members of Talent Acquisition are not eligible for referrals into their own hiring area. |
| E4 | HR-014_Employee_Referral_Bonus_Programme-0004 | list | The referrer must still be employed on the payment date. |
| E5 | HR-001_Annual_Leave_Policy-0005 | sentence | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. |
| E6 | HR-001_Annual_Leave_Policy-0005 | sentence | Carried days must be consumed before 30 June. |

Extraction captured 32 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / AR09

Primary: **TRANSLATION**.

Correct current 25-day/8-day row, but completion adds unrelated remote-work availability. Translation reverses under-50 to 50-and-above. Fails strict original-question correctness.

Original question: حسب سياسة الإجازات السنوية الحالية، كم يوم عمل يستحق موظف دون سن الخمسين أكمل من خمس إلى تسع سنوات خدمة، وما حد ترحيل رصيده؟

Translated / executed English query: According to the current annual leave policy, how many working days is an employee aged 50 or above entitled to complete from five to nine years of service, and what is the maximum carryover balance?

Gold chunks: HR-001_Annual_Leave_Policy-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-001_Annual_Leave_Policy-0003, HR-002_Annual_Leave_Policy_superseded-0003, HR-011_Parental_Leave_Policy-0003, HR-011_Parental_Leave_Policy-0002, HR-002_Annual_Leave_Policy_superseded-0001, HR-001_Annual_Leave_Policy-0001, HR-001_Annual_Leave_Policy-0002, HR-012_Sick_Leave_and_Medical_Certificates-0004, HR-001_Annual_Leave_Policy-0005, HR-003_Remote_Work_Policy-0004, HR-002_Annual_Leave_Policy_superseded-0004, HR-012_Sick_Leave_and_Medical_Certificates-0005

Model response: `{"status":"answered","evidence_ids":["E1"]}`

Completion before: `['HR-001_Annual_Leave_Policy-0003:t1:r3']`

Completion after: `['HR-001_Annual_Leave_Policy-0003:t1:r3', 'HR-003_Remote_Work_Policy-0004:s2']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / filename_supersession`

Final answer: Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
Employees must be reachable during the core hours defined in the Flexible Working Hours Policy.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days |
| E2 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days |
| E3 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days |
| E4 | HR-001_Annual_Leave_Policy-0003 | sentence | Employees aged 50 and above receive an additional 3 days regardless of service band. |
| E5 | HR-001_Annual_Leave_Policy-0003 | sentence | Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 21. 1 to 4 years, Carry-over cap = 5 days. 5 to 9 years, Annual leave (working days) = 25. 5 to 9 years, Carry-over cap = 8 days. 10 years or more, Annual leave (working days) = 30. 10 years or more, Carry-over cap = 10 days |
| E6 | HR-003_Remote_Work_Policy-0004 | list | Employees must be reachable during the core hours defined in the Flexible Working Hours Policy. |

Extraction captured 22 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / AR09

Primary: **TRANSLATION**.

Arabic under fifty is reversed to aged 50 or above. The model follows the wrong qualifier and includes the age-50 addition. Selector completion also appends unrelated remote-work evidence; that is a secondary completeness defect, not an age-fixing solution.

Original question: حسب سياسة الإجازات السنوية الحالية، كم يوم عمل يستحق موظف دون سن الخمسين أكمل من خمس إلى تسع سنوات خدمة، وما حد ترحيل رصيده؟

Translated / executed English query: According to the current annual leave policy, how many working days is an employee aged 50 or above entitled to complete from five to nine years of service, and what is the maximum carryover balance?

Gold chunks: HR-001_Annual_Leave_Policy-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-001_Annual_Leave_Policy-0003, HR-002_Annual_Leave_Policy_superseded-0003, HR-011_Parental_Leave_Policy-0003, HR-011_Parental_Leave_Policy-0002, HR-002_Annual_Leave_Policy_superseded-0001, HR-001_Annual_Leave_Policy-0001, HR-001_Annual_Leave_Policy-0002, HR-012_Sick_Leave_and_Medical_Certificates-0004, HR-001_Annual_Leave_Policy-0005, HR-003_Remote_Work_Policy-0004, HR-002_Annual_Leave_Policy_superseded-0004, HR-012_Sick_Leave_and_Medical_Certificates-0005

Model response: `{"status":"answered","evidence_ids":["E2", "E3"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / filename_supersession`

Final answer: Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 21. 1 to 4 years, Carry-over cap = 5 days. 5 to 9 years, Annual leave (working days) = 25. 5 to 9 years, Carry-over cap = 8 days. 10 years or more, Annual leave (working days) = 30. 10 years or more, Carry-over cap = 10 days
Employees aged 50 and above receive an additional 3 days regardless of service band.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-001_Annual_Leave_Policy-0003 | sentence | Entitlement accrues monthly and is calculated on completed years of continuous service as of 1 January each year. |
| E2 | HR-001_Annual_Leave_Policy-0003 | sentence | Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 21. 1 to 4 years, Carry-over cap = 5 days. 5 to 9 years, Annual leave (working days) = 25. 5 to 9 years, Carry-over cap = 8 days. 10 years or more, Annual leave (working days) = 30. 10 years or more, Carry-over cap = 10 days |
| E3 | HR-001_Annual_Leave_Policy-0003 | sentence | Employees aged 50 and above receive an additional 3 days regardless of service band. |
| E4 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days |
| E5 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days |
| E6 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days |
| E7 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days |
| E8 | HR-011_Parental_Leave_Policy-0003 | sentence | Employees are entitled to 10 working days of paid paternity leave, to be taken within 60 days of the birth. |
| E9 | HR-011_Parental_Leave_Policy-0003 | sentence | The leave may be taken in up to three separate blocks. |
| E10 | HR-011_Parental_Leave_Policy-0002 | sentence | Employees are entitled to 4 months of maternity leave at full pay, which may begin up to 30 days before the expected date of delivery. |
| E11 | HR-011_Parental_Leave_Policy-0002 | sentence | The entitlement applies to a maximum of three occasions during employment with the company. |
| E12 | HR-001_Annual_Leave_Policy-0002 | sentence | This policy defines paid annual leave entitlement for all Qasr Technologies employees on permanent contracts. It replaces version 2.0 dated 14 March 2023, which is superseded in full. |
| E13 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay. |
| E14 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | The year runs from 1 January. |
| E15 | HR-001_Annual_Leave_Policy-0005 | sentence | Unused days above the carry-over cap expire on 31 March of the following year. |
| E16 | HR-001_Annual_Leave_Policy-0005 | sentence | Carried days must be consumed before 30 June. |
| E17 | HR-001_Annual_Leave_Policy-0005 | sentence | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. |
| E18 | HR-003_Remote_Work_Policy-0004 | list | Employees in their probation period work from the office full time. |
| E19 | HR-003_Remote_Work_Policy-0004 | list | Employees must be reachable during the core hours defined in the Flexible Working Hours Policy. |
| E20 | HR-003_Remote_Work_Policy-0004 | list | Remote days may not be accumulated or carried between weeks. |
| E21 | HR-012_Sick_Leave_and_Medical_Certificates-0005 | sentence | Where absence exceeds 90 days in a rolling 12-month period, People Operations opens a supported-return case with the employee, the manager and the medical adviser. |

Extraction captured 22 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / AR10

Primary: **MODEL**.

Full snapshot, secondary snapshot-copy, transaction-log and archive rows plus deletion persistence are all packed. Model omits E5 snapshot-copy; the complete selection passes the unchanged gate. Strict each-type requirement makes the answer incomplete.

Original question: بعد حذف البيانات من النظام الحي، هل تختفي فورًا من النسخ الاحتياطية، وما مدة الاحتفاظ بكل نوع من النسخ؟

Translated / executed English query: After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

Gold chunks: PRD-007_Atlas_Data_Retention_Requirements-0005, TEC-004_Database_Backup_and_Restore_Procedure-0002

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: PRD-007_Atlas_Data_Retention_Requirements-0005, TEC-004_Database_Backup_and_Restore_Procedure-0006, TEC-004_Database_Backup_and_Restore_Procedure-0002, PRD-007_Atlas_Data_Retention_Requirements-0003, PRD-007_Atlas_Data_Retention_Requirements-0002, PRD-007_Atlas_Data_Retention_Requirements-0004, PRD-007_Atlas_Data_Retention_Requirements-0001, PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006, TEC-004_Database_Backup_and_Restore_Procedure-0003, TEC-004_Database_Backup_and_Restore_Procedure-0005, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0003

Model response: `{"status":"answered","evidence_ids":["E1", "E4", "E6", "E7"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: Data removed from the live system persists in backups until those backups expire.
Table row: Backup type = Full snapshot; Frequency = Daily at 02:00 UTC; Retention = 35 days; Storage = Primary region
Table row: Backup type = Transaction log; Frequency = Continuous; Retention = 7 days; Storage = Primary region
Table row: Backup type = Monthly archive; Frequency = First day of month; Retention = 12 months; Storage = Cold storage

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | PRD-007_Atlas_Data_Retention_Requirements-0005 | sentence | Data removed from the live system persists in backups until those backups expire. |
| E2 | PRD-007_Atlas_Data_Retention_Requirements-0005 | sentence | Backup expiry is defined in the Database Backup and Restore Procedure. |
| E3 | TEC-004_Database_Backup_and_Restore_Procedure-0006 | sentence | Backup storage is write-once for the retention period. Only the platform on-call role can initiate a restore, and every restore is logged and reviewed monthly. |
| E4 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | table_row | Table row: Backup type = Full snapshot; Frequency = Daily at 02:00 UTC; Retention = 35 days; Storage = Primary region |
| E5 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | table_row | Table row: Backup type = Full snapshot (copy); Frequency = Daily at 04:00 UTC; Retention = 35 days; Storage = Secondary region |
| E6 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | table_row | Table row: Backup type = Transaction log; Frequency = Continuous; Retention = 7 days; Storage = Primary region |
| E7 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | table_row | Table row: Backup type = Monthly archive; Frequency = First day of month; Retention = 12 months; Storage = Cold storage |
| E8 | PRD-007_Atlas_Data_Retention_Requirements-0003 | table_row | Table row: Data type = Shipment records; Default retention = 7 years; Client-configurable minimum = 3 years |
| E9 | PRD-007_Atlas_Data_Retention_Requirements-0003 | table_row | Table row: Data type = Proof-of-delivery photographs; Default retention = 18 months; Client-configurable minimum = 6 months |
| E10 | PRD-007_Atlas_Data_Retention_Requirements-0003 | table_row | Table row: Data type = Driver location history; Default retention = 90 days; Client-configurable minimum = 30 days |
| E11 | PRD-007_Atlas_Data_Retention_Requirements-0003 | table_row | Table row: Data type = Application logs; Default retention = 30 days; Client-configurable minimum = Not configurable |
| E12 | PRD-007_Atlas_Data_Retention_Requirements-0003 | table_row | Table row: Data type = Authentication events; Default retention = 400 days; Client-configurable minimum = Not configurable |
| E13 | PRD-007_Atlas_Data_Retention_Requirements-0003 | table_row | Table row: Data type = Deleted account data; Default retention = 30 days then purged; Client-configurable minimum = Not configurable |
| E14 | PRD-007_Atlas_Data_Retention_Requirements-0002 | sentence | Data is retained for as long as it is needed for the service or required by law, and no longer. |
| E15 | PRD-007_Atlas_Data_Retention_Requirements-0002 | sentence | Retention is configurable downwards by the client, never upwards beyond the maximums below. |
| E16 | PRD-007_Atlas_Data_Retention_Requirements-0004 | sentence | A verified data subject deletion request is completed within 30 calendar days. |
| E17 | PRD-007_Atlas_Data_Retention_Requirements-0004 | sentence | Records required for statutory invoicing are retained and the requester is told which categories were kept and why. |
| E18 | PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006 | sentence | Signature capture, photograph, and recipient name are supported. |
| E19 | PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006 | sentence | Photographs are compressed to a maximum of 1.5 MB before upload and are retained according to the Data Retention Requirements. |
| E20 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006 | sentence | Authentication events are retained for 400 days and are exportable by an administrator. |
| E21 | TEC-004_Database_Backup_and_Restore_Procedure-0003 | sentence | The recovery point objective is 5 minutes and the recovery time objective is 2 hours for the primary database. These figures are validated by the quarterly restore test, not assumed. |
| E22 | TEC-004_Database_Backup_and_Restore_Procedure-0005 | sentence | Point-in-time restore is available for the last 7 days. |
| E23 | TEC-004_Database_Backup_and_Restore_Procedure-0005 | sentence | Restores are performed into a new instance; the live instance is never restored over. |
| E24 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0003 | sentence | Web sessions expire after 12 hours of inactivity and after 30 days regardless of activity. |
| E25 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0003 | sentence | Mobile sessions expire after 30 days of inactivity. |
| E26 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0003 | sentence | An administrator can revoke all sessions for a user immediately from the admin console. |

Extraction captured 50 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

Correct-selection control: `{'selected_ids': [1, 4, 5, 6, 7], 'allowed': True}`

### selector / AR10

Primary: **PACKING**.

Incomplete: retention periods returned, but deletion persistence until backup expiry omitted from prompt and answer.

Original question: بعد حذف البيانات من النظام الحي، هل تختفي فورًا من النسخ الاحتياطية، وما مدة الاحتفاظ بكل نوع من النسخ؟

Translated / executed English query: After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

Gold chunks: PRD-007_Atlas_Data_Retention_Requirements-0005, TEC-004_Database_Backup_and_Restore_Procedure-0002

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: PRD-007_Atlas_Data_Retention_Requirements-0005, TEC-004_Database_Backup_and_Restore_Procedure-0006, TEC-004_Database_Backup_and_Restore_Procedure-0002, PRD-007_Atlas_Data_Retention_Requirements-0003, PRD-007_Atlas_Data_Retention_Requirements-0002, PRD-007_Atlas_Data_Retention_Requirements-0004, PRD-007_Atlas_Data_Retention_Requirements-0001, PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006, TEC-004_Database_Backup_and_Restore_Procedure-0003, TEC-004_Database_Backup_and_Restore_Procedure-0005, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0003

Model response: `{"status":"answered","evidence_ids":["E2"]}`

Completion before: `['TEC-004_Database_Backup_and_Restore_Procedure-0002:s2']`

Completion after: `['TEC-004_Database_Backup_and_Restore_Procedure-0002:s5', 'TEC-004_Database_Backup_and_Restore_Procedure-0002:s2', 'TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2', 'TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1', 'TEC-004_Database_Backup_and_Restore_Procedure-0002:s11', 'TEC-004_Database_Backup_and_Restore_Procedure-0002:s8']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: Full snapshot (copy), Retention = 35 days.
Full snapshot, Retention = 35 days.
Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region
Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region
Monthly archive, Retention = 12 months.
Transaction log, Retention = 7 days.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | sentence | Full snapshot (copy), Retention = 35 days. |
| E2 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | sentence | Full snapshot, Retention = 35 days. |
| E3 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | table_row | Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region |
| E4 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | table_row | Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region |
| E5 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | sentence | Monthly archive, Retention = 12 months. |
| E6 | TEC-004_Database_Backup_and_Restore_Procedure-0002 | sentence | Transaction log, Retention = 7 days. |

Extraction captured 50 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / N1

Primary: **ANSWERABILITY**.

Sick-proof false refusal persists: correct medical-certificate rule packed and model-selected, then rejected by answerability.

Original question: If I am off sick for four days in a row, what proof do I need to provide?

Translated / executed English query: If I am off sick for four days in a row, what proof do I need to provide?

Gold chunks: HR-012_Sick_Leave_and_Medical_Certificates-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-012_Sick_Leave_and_Medical_Certificates-0004, PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006, HR-012_Sick_Leave_and_Medical_Certificates-0005, HR-012_Sick_Leave_and_Medical_Certificates-0003, HR-002_Annual_Leave_Policy_superseded-0003, HR-012_Sick_Leave_and_Medical_Certificates-0006, TEC-005_Logging_and_Observability_Standard-0003, HR-001_Annual_Leave_Policy-0004, HR-001_Annual_Leave_Policy-0003, HR-006_Expense_and_Reimbursement_Policy-0002, HR-012_Sick_Leave_and_Medical_Certificates-0001, TEC-008_On-call_Rotation_Handbook-0005

Model response: `{"status":"answered","evidence_ids":["E3"]}`

Completion before: `['HR-012_Sick_Leave_and_Medical_Certificates-0003:s3']`

Completion after: `['HR-012_Sick_Leave_and_Medical_Certificates-0003:s3']`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay. |
| E2 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days |
| E3 | HR-012_Sick_Leave_and_Medical_Certificates-0003 | list | Absence of 3 or more consecutive days: a medical certificate from a licensed practitioner. |
| E4 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | The year runs from 1 January. |
| E5 | HR-012_Sick_Leave_and_Medical_Certificates-0005 | sentence | Where absence exceeds 90 days in a rolling 12-month period, People Operations opens a supported-return case with the employee, the manager and the medical adviser. |
| E6 | HR-012_Sick_Leave_and_Medical_Certificates-0006 | sentence | Misrepresenting sickness is treated as a serious disciplinary matter. |

Extraction captured 36 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / N1

Primary: **ANSWERABILITY**.

Correct medical-certificate rule is packed AND model-selected in both modes. The cross-encoder rates the proof paraphrase below its strongest content-free response. No lexical-overlap cutoff is applied in this gate.

Original question: If I am off sick for four days in a row, what proof do I need to provide?

Translated / executed English query: If I am off sick for four days in a row, what proof do I need to provide?

Gold chunks: HR-012_Sick_Leave_and_Medical_Certificates-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: HR-012_Sick_Leave_and_Medical_Certificates-0004, PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006, HR-012_Sick_Leave_and_Medical_Certificates-0005, HR-012_Sick_Leave_and_Medical_Certificates-0003, HR-002_Annual_Leave_Policy_superseded-0003, HR-012_Sick_Leave_and_Medical_Certificates-0006, TEC-005_Logging_and_Observability_Standard-0003, HR-001_Annual_Leave_Policy-0004, HR-001_Annual_Leave_Policy-0003, HR-006_Expense_and_Reimbursement_Policy-0002, HR-012_Sick_Leave_and_Medical_Certificates-0001, TEC-008_On-call_Rotation_Handbook-0005

Model response: `{"status":"answered","evidence_ids":["E8"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay. |
| E2 | HR-012_Sick_Leave_and_Medical_Certificates-0004 | sentence | The year runs from 1 January. |
| E3 | PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006 | sentence | Signature capture, photograph, and recipient name are supported. |
| E4 | PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0006 | sentence | Photographs are compressed to a maximum of 1.5 MB before upload and are retained according to the Data Retention Requirements. |
| E5 | HR-012_Sick_Leave_and_Medical_Certificates-0005 | sentence | Where absence exceeds 90 days in a rolling 12-month period, People Operations opens a supported-return case with the employee, the manager and the medical adviser. |
| E6 | HR-012_Sick_Leave_and_Medical_Certificates-0003 | list | Absence of 1 to 2 consecutive days: self-certification, no document required. |
| E7 | HR-012_Sick_Leave_and_Medical_Certificates-0003 | list | Absence of more than 15 consecutive days: referral to the company medical adviser. |
| E8 | HR-012_Sick_Leave_and_Medical_Certificates-0003 | list | Absence of 3 or more consecutive days: a medical certificate from a licensed practitioner. |
| E9 | HR-012_Sick_Leave_and_Medical_Certificates-0006 | sentence | Misrepresenting sickness is treated as a serious disciplinary matter. |
| E10 | TEC-005_Logging_and_Observability_Standard-0003 | table_row | Table row: Level = ERROR; Use = A request failed and a human should look; Retention = 30 days |
| E11 | TEC-005_Logging_and_Observability_Standard-0003 | table_row | Table row: Level = WARN; Use = Degraded but handled; Retention = 30 days |
| E12 | TEC-005_Logging_and_Observability_Standard-0003 | table_row | Table row: Level = INFO; Use = Lifecycle and business events; Retention = 14 days |
| E13 | TEC-005_Logging_and_Observability_Standard-0003 | table_row | Table row: Level = DEBUG; Use = Disabled in production; Retention = n/a |
| E14 | HR-001_Annual_Leave_Policy-0004 | list | Requests are submitted in Workday at least 5 working days before the first day of absence. |
| E15 | HR-001_Annual_Leave_Policy-0004 | list | During a declared release freeze, engineering leave requests require the approval of the VP Engineering. |
| E16 | HR-001_Annual_Leave_Policy-0004 | list | Requests longer than 10 consecutive working days require the approval of the department head. |
| E17 | HR-001_Annual_Leave_Policy-0003 | sentence | Entitlement accrues monthly and is calculated on completed years of continuous service as of 1 January each year. |
| E18 | HR-001_Annual_Leave_Policy-0003 | sentence | Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 21. 1 to 4 years, Carry-over cap = 5 days. 5 to 9 years, Annual leave (working days) = 25. 5 to 9 years, Carry-over cap = 8 days. 10 years or more, Annual leave (working days) = 30. 10 years or more, Carry-over cap = 10 days |
| E19 | HR-001_Annual_Leave_Policy-0003 | sentence | Employees aged 50 and above receive an additional 3 days regardless of service band. |
| E20 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days |
| E21 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days |
| E22 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days |
| E23 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days |
| E24 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Expenses must be submitted within 30 calendar days of being incurred. |
| E25 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Claims submitted after 60 days are not reimbursed. |
| E26 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Every claim requires an itemised receipt; card slips alone are not accepted. |
| E27 | TEC-008_On-call_Rotation_Handbook-0005 | sentence | An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay. |

Extraction captured 36 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

Correct-selection control: `{'selected_ids': [8], 'allowed': False}`

### selector / Q020

Primary: **successful contrast / no failure attribution**.

Complete four-level matrix including acknowledgement, updates and escalation. Model selects SEV1/SEV2; existing completion adds remaining rows.

Original question: What response requirements apply at each incident severity level?

Translated / executed English query: What response requirements apply at each incident severity level?

Gold chunks: TEC-002_Incident_Response_and_Severity_Matrix-0002

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: TEC-002_Incident_Response_and_Severity_Matrix-0001, TEC-009_Postmortem_Policy_and_Template-0002, TEC-008_On-call_Rotation_Handbook-0003, TEC-008_On-call_Rotation_Handbook-0002, TEC-002_Incident_Response_and_Severity_Matrix-0002, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0005, HR-015_Overtime_and_On-call_Compensation-0002, TEC-009_Postmortem_Policy_and_Template-0003, HR-008_Performance_Review_Cycle-0003, HR-013_Learning_and_Development_Budget-0002, TEC-009_Postmortem_Policy_and_Template-0004, HR-008_Performance_Review_Cycle-0004

Model response: `{"status":"answered","evidence_ids":["E3", "E4"]}`

Completion before: `['TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r1', 'TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r2']`

Completion after: `['TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r1', 'TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r2', 'TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r4', 'TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r3']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
Table row: Severity = SEV4; Definition = Minor defect, no client impact; Ack target = Next working day; Update cadence = None; Escalation = None
Table row: Severity = SEV3; Definition = Degraded performance with a workaround; Ack target = 1 hour; Update cadence = Daily; Escalation = Squad lead

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-009_Postmortem_Policy_and_Template-0002 | sentence | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact. |
| E2 | TEC-008_On-call_Rotation_Handbook-0003 | list | Acknowledge within the target defined in the severity matrix. |
| E3 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering |
| E4 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes |
| E5 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV4; Definition = Minor defect, no client impact; Ack target = Next working day; Update cadence = None; Escalation = None |
| E6 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV3; Definition = Degraded performance with a workaround; Ack target = 1 hour; Update cadence = Daily; Escalation = Squad lead |

Extraction captured 85 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / Q020

Primary: **MODEL**.

All four severity rows E9-E12 reach B. Model selects E1 postmortem trigger and gate permits that incomplete relation. Correct four-row selection also passes. Selector completion supplies the full matrix in A.

Original question: What response requirements apply at each incident severity level?

Translated / executed English query: What response requirements apply at each incident severity level?

Gold chunks: TEC-002_Incident_Response_and_Severity_Matrix-0002

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: TEC-002_Incident_Response_and_Severity_Matrix-0001, TEC-009_Postmortem_Policy_and_Template-0002, TEC-008_On-call_Rotation_Handbook-0003, TEC-008_On-call_Rotation_Handbook-0002, TEC-002_Incident_Response_and_Severity_Matrix-0002, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0005, HR-015_Overtime_and_On-call_Compensation-0002, TEC-009_Postmortem_Policy_and_Template-0003, HR-008_Performance_Review_Cycle-0003, HR-013_Learning_and_Development_Budget-0002, TEC-009_Postmortem_Policy_and_Template-0004, HR-008_Performance_Review_Cycle-0004

Model response: `{"status":"answered","evidence_ids":["E1"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-009_Postmortem_Policy_and_Template-0002 | sentence | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact. |
| E2 | TEC-008_On-call_Rotation_Handbook-0003 | list | Acknowledge within the target defined in the severity matrix. |
| E3 | TEC-008_On-call_Rotation_Handbook-0003 | list | Hand over any open thread in writing at the end of the week. |
| E4 | TEC-008_On-call_Rotation_Handbook-0003 | list | Be able to reach a working internet connection within 15 minutes. |
| E5 | TEC-008_On-call_Rotation_Handbook-0003 | list | Escalate early; escalation is not a failure. |
| E6 | TEC-008_On-call_Rotation_Handbook-0002 | sentence | The rotation runs weekly, handing over at 11:00 Cairo time on Sunday. |
| E7 | TEC-008_On-call_Rotation_Handbook-0002 | sentence | Each week has a primary and a secondary engineer. |
| E8 | TEC-008_On-call_Rotation_Handbook-0002 | sentence | The secondary is paged when the primary does not acknowledge within the severity target. |
| E9 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering |
| E10 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes |
| E11 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV3; Definition = Degraded performance with a workaround; Ack target = 1 hour; Update cadence = Daily; Escalation = Squad lead |
| E12 | TEC-002_Incident_Response_and_Severity_Matrix-0002 | table_row | Table row: Severity = SEV4; Definition = Minor defect, no client impact; Ack target = Next working day; Update cadence = None; Escalation = None |
| E13 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0005 | list | 4xx responses carry a machine-readable error code and a human-readable message. |
| E14 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0005 | list | Validation failures return a list of field-level errors rather than stopping at the first. |
| E15 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0005 | list | 5xx responses carry a correlation identifier that support can trace. |
| E16 | HR-015_Overtime_and_On-call_Compensation-0002 | sentence | Overtime compensation applies to employees up to Level 5. |
| E17 | HR-015_Overtime_and_On-call_Compensation-0002 | sentence | Employees at Level 6 and above receive time off in lieu instead of overtime pay. |
| E18 | TEC-009_Postmortem_Policy_and_Template-0003 | list | Blameless. |
| E19 | TEC-009_Postmortem_Policy_and_Template-0003 | list | We describe what happened and why it made sense at the time. |
| E20 | TEC-009_Postmortem_Policy_and_Template-0003 | list | Written by the operations lead, reviewed by the incident commander. |
| E21 | TEC-009_Postmortem_Policy_and_Template-0003 | list | Published internally within5 working days of incident closure. |
| E22 | TEC-009_Postmortem_Policy_and_Template-0003 | list | Action itemshave an owner and a date, or they are not action items. |
| E23 | HR-008_Performance_Review_Cycle-0003 | list | Self-assessment submitted by the employee. |
| E24 | HR-008_Performance_Review_Cycle-0003 | list | At least two peer inputs for Level 4 and above. |
| E25 | HR-008_Performance_Review_Cycle-0003 | list | Manager assessment against the levelling framework. |
| E26 | HR-008_Performance_Review_Cycle-0003 | list | Goal attainment recorded in the goals tool during the period. |
| E27 | HR-013_Learning_and_Development_Budget-0002 | sentence | Each confirmed employee receives an annual learning budget. |
| E28 | HR-013_Learning_and_Development_Budget-0002 | sentence | The budget resets on 1 January and does not carry over. |
| E29 | HR-013_Learning_and_Development_Budget-0002 | table_row | Table row: Level = Level 1 to 3; Annual budget (EGP) = 12,000; Conference travel included = No; Approval = Line manager |
| E30 | HR-013_Learning_and_Development_Budget-0002 | table_row | Table row: Level = Level 4 to 5; Annual budget (EGP) = 20,000; Conference travel included = One domestic event; Approval = Line manager |
| E31 | HR-013_Learning_and_Development_Budget-0002 | table_row | Table row: Level = Level 6 to 7; Annual budget (EGP) = 35,000; Conference travel included = One international event; Approval = Department head |
| E32 | HR-013_Learning_and_Development_Budget-0002 | table_row | Table row: Level = Level 8 and above; Annual budget (EGP) = 50,000; Conference travel included = Two international events; Approval = Department head |
| E33 | TEC-009_Postmortem_Policy_and_Template-0004 | sentence | Summary, Content = What clients experienced, in plain language. lmppact, Content = Duration, accounts affected, requests failed. |
| E34 | TEC-009_Postmortem_Policy_and_Template-0004 | table_row | Table row: Section = Summary; Content = What clients experienced, in plain language |
| E35 | TEC-009_Postmortem_Policy_and_Template-0004 | table_row | Table row: Section = lmppact; Content = Duration, accounts affected, requests failed |
| E36 | TEC-009_Postmortem_Policy_and_Template-0004 | table_row | Table row: Section = Timeline; Content = Detection, escalation, mitigation, resolution, in UTC |
| E37 | TEC-009_Postmortem_Policy_and_Template-0004 | table_row | Table row: Section = Root cause; Content = Contributing factors, not a single cause |
| E38 | TEC-009_Postmortem_Policy_and_Template-0004 | table_row | Table row: Section = What went well; Content = Detection, tooling, decisions that helped |
| E39 | TEC-009_Postmortem_Policy_and_Template-0004 | table_row | Table row: Section = Action items; Content = Owner, date, tracking ticket |
| E40 | HR-008_Performance_Review_Cycle-0004 | sentence | The distribution is a guide for calibration discussions, not a quota. |
| E41 | HR-008_Performance_Review_Cycle-0004 | sentence | Managers may depart from it with written reasoning recorded in the calibration notes. |
| E42 | HR-008_Performance_Review_Cycle-0004 | table_row | Table row: Rating = Exceptional; Meaning = Consistently beyond the level; Expected distribution = ~10% |
| E43 | HR-008_Performance_Review_Cycle-0004 | table_row | Table row: Rating = Strong; Meaning = Fully meets the level, exceeds in parts; Expected distribution = ~35% |
| E44 | HR-008_Performance_Review_Cycle-0004 | table_row | Table row: Rating = Solid; Meaning = Meets the level; Expected distribution = ~45% |
| E45 | HR-008_Performance_Review_Cycle-0004 | table_row | Table row: Rating = Developing; Meaning = Below the level in defined areas; Expected distribution = ~10% |

Extraction captured 85 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

Correct-selection control: `{'selected_ids': [9, 10, 11, 12], 'allowed': True}`

### selector / Q009

Primary: **successful contrast / no failure attribution**.

Benchmark status passes; not a claim of full semantic/reference-answer correctness.

Original question: What usage limits apply to the Atlas Public API?

Translated / executed English query: What usage limits apply to the Atlas Public API?

Gold chunks: PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002, TEC-003_API_Gateway_Configuration_Standard-0002, PRD-001_Atlas_Platform_-_Product_Overview-0005, PRD-009_Atlas_Accessibility_Requirements-0001, PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0001, TEC-003_API_Gateway_Configuration_Standard-0003, PRD-007_Atlas_Data_Retention_Requirements-0001, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003, PRD-001_Atlas_Platform_-_Product_Overview-0002, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0001, PRD-001_Atlas_Platform_-_Product_Overview-0001

Model response: `{"status":"answered","evidence_ids":["E3"]}`

Completion before: `['TEC-003_API_Gateway_Configuration_Standard-0003:s2']`

Completion after: `['TEC-003_API_Gateway_Configuration_Standard-0003:s2', 'PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003:s3']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: Authenticated API key, Limit = 600 per minute.
Clients exceeding the limit receive HTTP 429 with a RetryAfter header.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002 | sentence | The Atlas public API is a REST interface over HTTPS. |
| E2 | TEC-003_API_Gateway_Configuration_Standard-0002 | sentence | This standard defines how the edge gateway is configured for all public traffic reaching Atlas services. It is the operational source of truth for limits enforced in production. |
| E3 | TEC-003_API_Gateway_Configuration_Standard-0003 | sentence | Authenticated API key, Limit = 600 per minute. |
| E4 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | sentence | Requests are counted per API key. |
| E5 | TEC-003_API_Gateway_Configuration_Standard-0003 | sentence | The gateway enforces 600 requests per minute per API key on all plans except Enterprise, where the limit is set per contract. This is lower than the figure published in the product specification; the gateway value is what is actually enforced, and the discrepancy is tracked as ticket PLAT-2291. |
| E6 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | sentence | Clients exceeding the limit receive HTTP 429 with a RetryAfter header. |

Extraction captured 38 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / Q009

Primary: **ANSWERABILITY**.

B selects operational gateway limits E6-E10. The absent-subject counterfactual removes Atlas Public / usage wording and vetoes all selected windows despite responsive operational limits. Product-spec gold E11-E17 is also packed and its control passes. Caveat: benchmark gold is the product 1,000 RPM specification, while operational source says enforced 600 RPM; status accuracy alone does not settle authority correctness.

Original question: What usage limits apply to the Atlas Public API?

Translated / executed English query: What usage limits apply to the Atlas Public API?

Gold chunks: PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003

Missing from retrieved pool: []

Missing from authority-filtered pool: []

Retrieved chunks in exact order: PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002, TEC-003_API_Gateway_Configuration_Standard-0002, PRD-001_Atlas_Platform_-_Product_Overview-0005, PRD-009_Atlas_Accessibility_Requirements-0001, PRD-005_Atlas_Mobile_Driver_App_-_Requirements-0001, TEC-003_API_Gateway_Configuration_Standard-0003, PRD-007_Atlas_Data_Retention_Requirements-0001, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003, PRD-001_Atlas_Platform_-_Product_Overview-0002, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0001, PRD-001_Atlas_Platform_-_Product_Overview-0001

Model response: `{"status":"answered","evidence_ids":["E6", "E7", "E8", "E9", "E10"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002 | sentence | The Atlas public API is a REST interface over HTTPS. |
| E2 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0002 | sentence | All endpoints are versioned in the path, for example /v2/shipments. |
| E3 | TEC-003_API_Gateway_Configuration_Standard-0002 | sentence | This standard defines how the edge gateway is configured for all public traffic reaching Atlas services. It is the operational source of truth for limits enforced in production. |
| E4 | PRD-001_Atlas_Platform_-_Product_Overview-0005 | sentence | Atlas is delivered as a multi-tenant hosted service. |
| E5 | PRD-001_Atlas_Platform_-_Product_Overview-0005 | sentence | A single-tenant option is available for clients with regulatory requirements, priced separately and subject to a minimum 24-month term. |
| E6 | TEC-003_API_Gateway_Configuration_Standard-0003 | sentence | The gateway enforces 600 requests per minute per API key on all plans except Enterprise, where the limit is set per contract. This is lower than the figure published in the product specification; the gateway value is what is actually enforced, and the discrepancy is tracked as ticket PLAT-2291. |
| E7 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Authenticated API key; Limit = 600 per minute; Burst = 900 per 10 seconds; Action on breach = 429 with Retry-After |
| E8 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Unauthenticated; Limit = 60 per minute per IP; Burst = 100 per 10 seconds; Action on breach = 429 |
| E9 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Webhook delivery (outbound); Limit = Not limited; Burst = n/a; Action on breach = n/a |
| E10 | TEC-003_API_Gateway_Configuration_Standard-0003 | table_row | Table row: Traffic class = Admin console; Limit = 300 per minute per session; Burst = 500 per 10 seconds; Action on breach = 429 |
| E11 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | sentence | Requests are counted per API key. |
| E12 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | sentence | The product rate limit for all plans is 1,000 requests per minute, with bursts of up to 2,000 requests in any 10-second window. |
| E13 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | sentence | Clients exceeding the limit receive HTTP 429 with a RetryAfter header. |
| E14 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | table_row | Table row: Plan = Starter; Requests per minute = 1,000; Concurrent connections = 20 |
| E15 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | table_row | Table row: Plan = Growth; Requests per minute = 1,000; Concurrent connections = 50 |
| E16 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | table_row | Table row: Plan = Scale; Requests per minute = 1,000; Concurrent connections = 100 |
| E17 | PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0003 | table_row | Table row: Plan = Enterprise; Requests per minute = Negotiated; Concurrent connections = Negotiated |
| E18 | PRD-001_Atlas_Platform_-_Product_Overview-0002 | sentence | Atlas is Qasr Technologies' operations platform for mid-sized logistics companies. It brings shipment tracking, fleet scheduling, billing and client reporting into one workspace, replacing the spreadsheets and separate tools most of our clients start with. |

Extraction captured 38 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

Correct-selection control: `{'selected_ids': [11, 12, 13, 14, 15, 16, 17], 'allowed': True}`

### full_context / Q016

Primary: **UNASSIGNED: upstream gold gap**.

Strict gold requires secrets storage and incident handling chunks -0002/-0004, neither retrieved. Rotation -0003 is packed. Model chooses local-development E11/E12 and support refuses. Full gold is not available: neither MODEL nor PACKING as strictly defined is justified; no retrieved gold unit was lost to packing.

Original question: What is the approved way to protect application credentials and sensitive keys?

Translated / executed English query: What is the approved way to protect application credentials and sensitive keys?

Gold chunks: TEC-006_Secrets_Management_Standard-0002, TEC-006_Secrets_Management_Standard-0003, TEC-006_Secrets_Management_Standard-0004

Missing from retrieved pool: ['TEC-006_Secrets_Management_Standard-0002', 'TEC-006_Secrets_Management_Standard-0004']

Missing from authority-filtered pool: ['TEC-006_Secrets_Management_Standard-0002', 'TEC-006_Secrets_Management_Standard-0004']

Retrieved chunks in exact order: HR-010_Acceptable_Use_of_Information_Systems-0003, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0002, HR-010_Acceptable_Use_of_Information_Systems-0004, HR-013_Learning_and_Development_Budget-0004, TEC-006_Secrets_Management_Standard-0005, TEC-006_Secrets_Management_Standard-0003, TEC-003_API_Gateway_Configuration_Standard-0005, HR-006_Expense_and_Reimbursement_Policy-0005, HR-009_Code_of_Conduct-0002, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006, HR-003_Remote_Work_Policy-0002, TEC-006_Secrets_Management_Standard-0001

Model response: `{"status":"answered","evidence_ids":["E11","E12"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `False`; relevance: `True`.

Final status/reason: `refused / insufficient_question_support`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-010_Acceptable_Use_of_Information_Systems-0003 | list | Multi-factor authentication is mandatory on every company account without exception. |
| E2 | HR-010_Acceptable_Use_of_Information_Systems-0003 | list | Company credentials may not be used to register for third-party services without Information Security approval. |
| E3 | HR-010_Acceptable_Use_of_Information_Systems-0003 | list | Passwords are generated and stored in the company password manager and are never shared. |
| E4 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0002 | list | Email and password with mandatory multi-factor authentication. |
| E5 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0002 | list | OpenID Connect, available on Enterprise only. |
| E6 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0002 | list | SAML 2.0 single sign-on, available on Scale and Enterprise plans. |
| E7 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0002 | list | SCIM 2.0 user provisioning, available on Enterprise only. |
| E8 | HR-010_Acceptable_Use_of_Information_Systems-0004 | sentence | Client data classified as Confidential or Restricted may not be copied to personal storage, personal email, or unapproved AI services. |
| E9 | HR-010_Acceptable_Use_of_Information_Systems-0004 | sentence | A list of approved services is maintained on the intranet and reviewed quarterly. |
| E10 | HR-013_Learning_and_Development_Budget-0004 | sentence | Passing an approved cloud or security certification at professional level attracts a one-off bonus of EGP 6,000, paid in the month following the pass, in addition to the reimbursed exam fee. |
| E11 | TEC-006_Secrets_Management_Standard-0005 | sentence | Developers use short-lived credentials issued by the secrets manager. |
| E12 | TEC-006_Secrets_Management_Standard-0005 | sentence | Long-lived production credentials are never present on a developer machine. |
| E13 | TEC-006_Secrets_Management_Standard-0003 | table_row | Table row: Secret type = Database credentials; Rotation = Every 90 days, automated; Owner = Platform Engineering |
| E14 | TEC-006_Secrets_Management_Standard-0003 | table_row | Table row: Secret type = Service-to-service tokens; Rotation = Every 30 days, automated; Owner = Platform Engineering |
| E15 | TEC-006_Secrets_Management_Standard-0003 | table_row | Table row: Secret type = Third-party API keys; Rotation = Every 180 days, manual; Owner = Owning squad |
| E16 | TEC-006_Secrets_Management_Standard-0003 | table_row | Table row: Secret type = Signing keys; Rotation = Every 12 months, manual with overlap; Owner = Information Security |
| E17 | TEC-003_API_Gateway_Configuration_Standard-0005 | sentence | TLS 1.2 is the minimum accepted version. |
| E18 | TEC-003_API_Gateway_Configuration_Standard-0005 | sentence | TLS 1.3 is preferred and is negotiated where the client supports it. |
| E19 | TEC-003_API_Gateway_Configuration_Standard-0005 | sentence | Certificates are rotated automatically 30 days before expiry. |
| E20 | HR-006_Expense_and_Reimbursement_Policy-0005 | sentence | Claims up to EGP 5,000 are approved by the line manager. |
| E21 | HR-006_Expense_and_Reimbursement_Policy-0005 | sentence | Claims between EGP 5,001 and EGP 25,000 additionally require the department head. |
| E22 | HR-006_Expense_and_Reimbursement_Policy-0005 | sentence | Claims above EGP 25,000 require the CFO. |
| E23 | HR-009_Code_of_Conduct-0002 | sentence | Every employee, contractor and intern is expected to act with honesty, treat colleagues and clients with respect, and protect information entrusted to the company. |
| E24 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006 | sentence | Authentication events are retained for 400 days and are exportable by an administrator. |
| E25 | HR-003_Remote_Work_Policy-0002 | sentence | This policy applies to all employees across all departments unless a department-specific addendum approved by the People Committee states otherwise. |

Extraction captured 33 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / Q016

Primary: **successful contrast / no failure attribution**.

Benchmark status passes; not a claim of full semantic/reference-answer correctness.

Original question: What is the approved way to protect application credentials and sensitive keys?

Translated / executed English query: What is the approved way to protect application credentials and sensitive keys?

Gold chunks: TEC-006_Secrets_Management_Standard-0002, TEC-006_Secrets_Management_Standard-0003, TEC-006_Secrets_Management_Standard-0004

Missing from retrieved pool: ['TEC-006_Secrets_Management_Standard-0002', 'TEC-006_Secrets_Management_Standard-0004']

Missing from authority-filtered pool: ['TEC-006_Secrets_Management_Standard-0002', 'TEC-006_Secrets_Management_Standard-0004']

Retrieved chunks in exact order: HR-010_Acceptable_Use_of_Information_Systems-0003, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0002, HR-010_Acceptable_Use_of_Information_Systems-0004, HR-013_Learning_and_Development_Budget-0004, TEC-006_Secrets_Management_Standard-0005, TEC-006_Secrets_Management_Standard-0003, TEC-003_API_Gateway_Configuration_Standard-0005, HR-006_Expense_and_Reimbursement_Policy-0005, HR-009_Code_of_Conduct-0002, PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0006, HR-003_Remote_Work_Policy-0002, TEC-006_Secrets_Management_Standard-0001

Model response: `{"status":"answered","evidence_ids":["E1"]}`

Completion before: `['HR-010_Acceptable_Use_of_Information_Systems-0003:s2']`

Completion after: `['HR-010_Acceptable_Use_of_Information_Systems-0003:s2']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: Company credentials may not be used to register for third-party services without Information Security approval.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-010_Acceptable_Use_of_Information_Systems-0003 | list | Company credentials may not be used to register for third-party services without Information Security approval. |
| E2 | PRD-003_Atlas_Identity_and_Single_Sign-On_-_Specification-0002 | list | Email and password with mandatory multi-factor authentication. |
| E3 | TEC-006_Secrets_Management_Standard-0003 | sentence | Signing keys, Owner = Information Security |
| E4 | TEC-006_Secrets_Management_Standard-0005 | sentence | Developers use short-lived credentials issued by the secrets manager. |
| E5 | HR-013_Learning_and_Development_Budget-0004 | sentence | Passing an approved cloud or security certification at professional level attracts a one-off bonus of EGP 6,000, paid in the month following the pass, in addition to the reimbursed exam fee. |
| E6 | HR-006_Expense_and_Reimbursement_Policy-0005 | sentence | Claims up to EGP 5,000 are approved by the line manager. |

Extraction captured 33 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / Q025

Primary: **UNASSIGNED: upstream gold gap**.

Old carry-over gold HR-002...-0005 is absent from retrieval and authority/comparison candidate pool. Packed current/old entitlement rows are available, but model selects old E2 only. Support allows; final comparison constructor rejects incomplete_version_comparison. Full gold is not available, so strict MODEL conditions are not met. No completeness mutation occurs in B.

Original question: How does the current annual leave policy differ from the superseded version?

Translated / executed English query: How does the current annual leave policy differ from the superseded version?

Gold chunks: HR-001_Annual_Leave_Policy-0003, HR-002_Annual_Leave_Policy_superseded-0003, HR-001_Annual_Leave_Policy-0004, HR-002_Annual_Leave_Policy_superseded-0004, HR-001_Annual_Leave_Policy-0005, HR-002_Annual_Leave_Policy_superseded-0005

Missing from retrieved pool: ['HR-001_Annual_Leave_Policy-0004', 'HR-002_Annual_Leave_Policy_superseded-0004', 'HR-002_Annual_Leave_Policy_superseded-0005']

Missing from authority-filtered pool: ['HR-002_Annual_Leave_Policy_superseded-0005']

Retrieved chunks in exact order: HR-002_Annual_Leave_Policy_superseded-0001, HR-001_Annual_Leave_Policy-0002, HR-001_Annual_Leave_Policy-0001, HR-002_Annual_Leave_Policy_superseded-0003, HR-001_Annual_Leave_Policy-0003, HR-002_Annual_Leave_Policy_superseded-0002, HR-011_Parental_Leave_Policy-0006, HR-011_Parental_Leave_Policy-0001, HR-001_Annual_Leave_Policy-0006, HR-012_Sick_Leave_and_Medical_Certificates-0004, HR-001_Annual_Leave_Policy-0005, HR-007_Business_Travel_Policy-0001

Model response: `{"status":"answered","evidence_ids":["E2"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `True`; relevance: `True`.

Final status/reason: `refused / incomplete_version_comparison`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-001_Annual_Leave_Policy-0002 | sentence | This policy defines paid annual leave entitlement for all Qasr Technologies employees on permanent contracts. It replaces version 2.0 dated 14 March 2023, which is superseded in full. |
| E2 | HR-002_Annual_Leave_Policy_superseded-0003 | sentence | Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 18. 1 to 4 years, Carry-over cap = 3 days. 5 to 9 years, Annual leave (working days) = 21. 5 to 9 years, Carry-over cap = 5 days. 10 years or more, Annual leave (working days) = 26. 10 years or more, Carry-over cap = 5 days |
| E3 | HR-002_Annual_Leave_Policy_superseded-0003 | table_row | Table row: Completed service = Less than 1 year; Annual leave (working days) = 18 (pro-rated); Carry-over cap = 0 days |
| E4 | HR-002_Annual_Leave_Policy_superseded-0003 | table_row | Table row: Completed service = 1 to 4 years; Annual leave (working days) = 18; Carry-over cap = 3 days |
| E5 | HR-002_Annual_Leave_Policy_superseded-0003 | table_row | Table row: Completed service = 5 to 9 years; Annual leave (working days) = 21; Carry-over cap = 5 days |
| E6 | HR-002_Annual_Leave_Policy_superseded-0003 | table_row | Table row: Completed service = 10 years or more; Annual leave (working days) = 26; Carry-over cap = 5 days |
| E7 | HR-001_Annual_Leave_Policy-0003 | sentence | Entitlement accrues monthly and is calculated on completed years of continuous service as of 1 January each year. |
| E8 | HR-001_Annual_Leave_Policy-0003 | sentence | Less than 1 year, Carry-over cap = 0 days. 1 to 4 years, Annual leave (working days) = 21. 1 to 4 years, Carry-over cap = 5 days. 5 to 9 years, Annual leave (working days) = 25. 5 to 9 years, Carry-over cap = 8 days. 10 years or more, Annual leave (working days) = 30. 10 years or more, Carry-over cap = 10 days |
| E9 | HR-001_Annual_Leave_Policy-0003 | sentence | Employees aged 50 and above receive an additional 3 days regardless of service band. |
| E10 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days |
| E11 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days |
| E12 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days |
| E13 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days |
| E14 | HR-002_Annual_Leave_Policy_superseded-0002 | sentence | This policy defines paid annual leave entitlement for all Qasr Technologies employees on permanent contracts. |
| E15 | HR-001_Annual_Leave_Policy-0006 | sentence | Official public holidays announced by the Egyptian Cabinet are granted in addition to annual leave and are not deducted from entitlement. |
| E16 | HR-001_Annual_Leave_Policy-0005 | sentence | Unused days above the carry-over cap expire on 31 March of the following year. |
| E17 | HR-001_Annual_Leave_Policy-0005 | sentence | Carried days must be consumed before 30 June. |
| E18 | HR-001_Annual_Leave_Policy-0005 | sentence | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues. |
| E19 | HR-001_Annual_Leave_Policy-0004 | list | Requests are submitted in Workday at least 5 working days before the first day of absence. |
| E20 | HR-001_Annual_Leave_Policy-0004 | list | During a declared release freeze, engineering leave requests require the approval of the VP Engineering. |
| E21 | HR-001_Annual_Leave_Policy-0004 | list | Requests longer than 10 consecutive working days require the approval of the department head. |
| E22 | HR-002_Annual_Leave_Policy_superseded-0004 | list | Requests are submitted by email to the line manager at least 3 working days in advance. |
| E23 | HR-002_Annual_Leave_Policy_superseded-0004 | list | Requests longer than 7 consecutive working days require the approval of the department head. |

Extraction captured 25 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / Q025

Primary: **successful contrast / no failure attribution**.

Benchmark status passes; not a claim of full semantic/reference-answer correctness.

Original question: How does the current annual leave policy differ from the superseded version?

Translated / executed English query: How does the current annual leave policy differ from the superseded version?

Gold chunks: HR-001_Annual_Leave_Policy-0003, HR-002_Annual_Leave_Policy_superseded-0003, HR-001_Annual_Leave_Policy-0004, HR-002_Annual_Leave_Policy_superseded-0004, HR-001_Annual_Leave_Policy-0005, HR-002_Annual_Leave_Policy_superseded-0005

Missing from retrieved pool: ['HR-001_Annual_Leave_Policy-0004', 'HR-002_Annual_Leave_Policy_superseded-0004', 'HR-002_Annual_Leave_Policy_superseded-0005']

Missing from authority-filtered pool: ['HR-002_Annual_Leave_Policy_superseded-0005']

Retrieved chunks in exact order: HR-002_Annual_Leave_Policy_superseded-0001, HR-001_Annual_Leave_Policy-0002, HR-001_Annual_Leave_Policy-0001, HR-002_Annual_Leave_Policy_superseded-0003, HR-001_Annual_Leave_Policy-0003, HR-002_Annual_Leave_Policy_superseded-0002, HR-011_Parental_Leave_Policy-0006, HR-011_Parental_Leave_Policy-0001, HR-001_Annual_Leave_Policy-0006, HR-012_Sick_Leave_and_Medical_Certificates-0004, HR-001_Annual_Leave_Policy-0005, HR-007_Business_Travel_Policy-0001

Model response: `{"status":"answered","evidence_ids":["E1","E2"]}`

Completion before: `['HR-001_Annual_Leave_Policy-0002:s1', 'HR-002_Annual_Leave_Policy_superseded-0002:s1']`

Completion after: `['HR-001_Annual_Leave_Policy-0002:s1', 'HR-002_Annual_Leave_Policy_superseded-0002:s1', 'HR-002_Annual_Leave_Policy_superseded-0003:t1:r1', 'HR-001_Annual_Leave_Policy-0003:t1:r1', 'HR-001_Annual_Leave_Policy-0004:s3', 'HR-002_Annual_Leave_Policy_superseded-0004:s2']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / version_comparison`

Final answer: Current version:
This policy defines paid annual leave entitlement for all Qasr Technologies employees on permanent contracts. It replaces version 2.0 dated 14 March 2023, which is superseded in full.
Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days
Requests longer than 10 consecutive working days require the approval of the department head.

Historical comparison only:
This policy defines paid annual leave entitlement for all Qasr Technologies employees on permanent contracts.
Table row: Completed service = Less than 1 year; Annual leave (working days) = 18 (pro-rated); Carry-over cap = 0 days
Requests longer than 7 consecutive working days require the approval of the department head.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | HR-001_Annual_Leave_Policy-0002 | sentence | This policy defines paid annual leave entitlement for all Qasr Technologies employees on permanent contracts. It replaces version 2.0 dated 14 March 2023, which is superseded in full. |
| E2 | HR-002_Annual_Leave_Policy_superseded-0002 | sentence | This policy defines paid annual leave entitlement for all Qasr Technologies employees on permanent contracts. |
| E3 | HR-002_Annual_Leave_Policy_superseded-0003 | table_row | Table row: Completed service = Less than 1 year; Annual leave (working days) = 18 (pro-rated); Carry-over cap = 0 days |
| E4 | HR-001_Annual_Leave_Policy-0003 | table_row | Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days |
| E5 | HR-001_Annual_Leave_Policy-0004 | list | Requests longer than 10 consecutive working days require the approval of the department head. |
| E6 | HR-002_Annual_Leave_Policy_superseded-0004 | list | Requests longer than 7 consecutive working days require the approval of the department head. |

Extraction captured 25 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### full_context / Q030

Primary: **UNASSIGNED: upstream gold gap**.

Several required deployment and secrets chunks were never retrieved. B model chooses E2 local-development credential prohibition, triggering the relevance veto before answerability. The prompt lacks full gold; assigning MODEL under the all-required-evidence rule would overclaim.

Original question: What production-deployment and secrets-management requirements must be followed?

Translated / executed English query: What production-deployment and secrets-management requirements must be followed?

Gold chunks: TEC-001_Production_Deployment_Runbook-0002, TEC-001_Production_Deployment_Runbook-0003, TEC-001_Production_Deployment_Runbook-0004, TEC-001_Production_Deployment_Runbook-0005, TEC-006_Secrets_Management_Standard-0002, TEC-006_Secrets_Management_Standard-0003, TEC-006_Secrets_Management_Standard-0004

Missing from retrieved pool: ['TEC-001_Production_Deployment_Runbook-0003', 'TEC-001_Production_Deployment_Runbook-0004', 'TEC-001_Production_Deployment_Runbook-0005', 'TEC-006_Secrets_Management_Standard-0003', 'TEC-006_Secrets_Management_Standard-0004']

Missing from authority-filtered pool: ['TEC-001_Production_Deployment_Runbook-0003', 'TEC-001_Production_Deployment_Runbook-0004', 'TEC-001_Production_Deployment_Runbook-0005', 'TEC-006_Secrets_Management_Standard-0003', 'TEC-006_Secrets_Management_Standard-0004']

Retrieved chunks in exact order: TEC-006_Secrets_Management_Standard-0005, TEC-006_Secrets_Management_Standard-0001, TEC-001_Production_Deployment_Runbook-0002, TEC-001_Production_Deployment_Runbook-0001, TEC-006_Secrets_Management_Standard-0002, PRD-001_Atlas_Platform_-_Product_Overview-0005, HR-010_Acceptable_Use_of_Information_Systems-0005, HR-009_Code_of_Conduct-0003, PRD-008_Atlas_Roadmap_FY2026_internal-0004, HR-006_Expense_and_Reimbursement_Policy-0002, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001, PRD-007_Atlas_Data_Retention_Requirements-0001

Model response: `{"status":"answered","evidence_ids":["E2"]}`

Completion before: `NOT RUN: full_context`

Completion after: `NOT RUN: full_context`

Answerability result: `NOT REACHED`; relevance: `not separately observed`.

Final status/reason: `refused / irrelevant_evidence_selection`

Final answer: None

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-006_Secrets_Management_Standard-0005 | sentence | Developers use short-lived credentials issued by the secrets manager. |
| E2 | TEC-006_Secrets_Management_Standard-0005 | sentence | Long-lived production credentials are never present on a developer machine. |
| E3 | TEC-001_Production_Deployment_Runbook-0002 | sentence | Deployments to production run between 10:00 and 16:00 Cairo time on Sunday to Wednesday. |
| E4 | TEC-001_Production_Deployment_Runbook-0002 | sentence | Thursday deployments require the approval of the on-call lead. |
| E5 | TEC-001_Production_Deployment_Runbook-0002 | sentence | No deployment takes place during a declared release freeze. |
| E6 | TEC-006_Secrets_Management_Standard-0002 | sentence | Every secret used by a service is stored in the secrets manager and injected at runtime. |
| E7 | TEC-006_Secrets_Management_Standard-0002 | sentence | Secrets are never committed to a repository, never placed in a container image, and never passed as command-line arguments. |
| E8 | PRD-001_Atlas_Platform_-_Product_Overview-0005 | sentence | Atlas is delivered as a multi-tenant hosted service. |
| E9 | PRD-001_Atlas_Platform_-_Product_Overview-0005 | sentence | A single-tenant option is available for clients with regulatory requirements, priced separately and subject to a minimum 24-month term. |
| E10 | HR-010_Acceptable_Use_of_Information_Systems-0005 | sentence | Full-disk encryption and the company endpoint agent must remain enabled. |
| E11 | HR-010_Acceptable_Use_of_Information_Systems-0005 | sentence | Lost or stolen devices must be reported to Information Security within 4 hours of discovery. |
| E12 | HR-009_Code_of_Conduct-0003 | list | Outside employment in the same market must be declared in writing before it begins. |
| E13 | HR-009_Code_of_Conduct-0003 | list | Employees may not take part in a procurement decision involving a family member. |
| E14 | HR-009_Code_of_Conduct-0003 | list | Any financial interest in a supplier, client or competitor above 1% must be declared annually. |
| E15 | PRD-008_Atlas_Roadmap_FY2026_internal-0004 | list | A native Windows desktop client. |
| E16 | PRD-008_Atlas_Roadmap_FY2026_internal-0004 | list | Warehouse management features. |
| E17 | PRD-008_Atlas_Roadmap_FY2026_internal-0004 | list | Route optimisation beyond the existing heuristic ordering. |
| E18 | PRD-008_Atlas_Roadmap_FY2026_internal-0004 | list | On-premise deployment for clients below the Enterprise plan. |
| E19 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Expenses must be submitted within 30 calendar days of being incurred. |
| E20 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Claims submitted after 60 days are not reimbursed. |
| E21 | HR-006_Expense_and_Reimbursement_Policy-0002 | sentence | Every claim requires an itemised receipt; card slips alone are not accepted. |

Extraction captured 21 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

### selector / Q030

Primary: **successful contrast / no failure attribution**.

Benchmark status passes; not a claim of full semantic/reference-answer correctness.

Original question: What production-deployment and secrets-management requirements must be followed?

Translated / executed English query: What production-deployment and secrets-management requirements must be followed?

Gold chunks: TEC-001_Production_Deployment_Runbook-0002, TEC-001_Production_Deployment_Runbook-0003, TEC-001_Production_Deployment_Runbook-0004, TEC-001_Production_Deployment_Runbook-0005, TEC-006_Secrets_Management_Standard-0002, TEC-006_Secrets_Management_Standard-0003, TEC-006_Secrets_Management_Standard-0004

Missing from retrieved pool: ['TEC-001_Production_Deployment_Runbook-0003', 'TEC-001_Production_Deployment_Runbook-0004', 'TEC-001_Production_Deployment_Runbook-0005', 'TEC-006_Secrets_Management_Standard-0003', 'TEC-006_Secrets_Management_Standard-0004']

Missing from authority-filtered pool: ['TEC-001_Production_Deployment_Runbook-0003', 'TEC-001_Production_Deployment_Runbook-0004', 'TEC-001_Production_Deployment_Runbook-0005', 'TEC-006_Secrets_Management_Standard-0003', 'TEC-006_Secrets_Management_Standard-0004']

Retrieved chunks in exact order: TEC-006_Secrets_Management_Standard-0005, TEC-006_Secrets_Management_Standard-0001, TEC-001_Production_Deployment_Runbook-0002, TEC-001_Production_Deployment_Runbook-0001, TEC-006_Secrets_Management_Standard-0002, PRD-001_Atlas_Platform_-_Product_Overview-0005, HR-010_Acceptable_Use_of_Information_Systems-0005, HR-009_Code_of_Conduct-0003, PRD-008_Atlas_Roadmap_FY2026_internal-0004, HR-006_Expense_and_Reimbursement_Policy-0002, PRD-006_Atlas_Public_API_-_Requirements_and_Limits-0001, PRD-007_Atlas_Data_Retention_Requirements-0001

Model response: `{"status":"answered","evidence_ids":["E2"]}`

Completion before: `['TEC-006_Secrets_Management_Standard-0002:s1']`

Completion after: `['TEC-006_Secrets_Management_Standard-0002:s1']`

Answerability result: `True`; relevance: `True`.

Final status/reason: `answered / supported`

Final answer: Every secret used by a service is stored in the secrets manager and injected at runtime.

Packed evidence actually used to build the prompt (full exact prompt in JSON sidecar):

| ID | Chunk | Kind | Text |
|---|---|---|---|
| E1 | TEC-006_Secrets_Management_Standard-0005 | sentence | Developers use short-lived credentials issued by the secrets manager. |
| E2 | TEC-006_Secrets_Management_Standard-0002 | sentence | Every secret used by a service is stored in the secrets manager and injected at runtime. |
| E3 | TEC-001_Production_Deployment_Runbook-0002 | sentence | Deployments to production run between 10:00 and 16:00 Cairo time on Sunday to Wednesday. |
| E4 | PRD-001_Atlas_Platform_-_Product_Overview-0005 | sentence | A single-tenant option is available for clients with regulatory requirements, priced separately and subject to a minimum 24-month term. |
| E5 | TEC-006_Secrets_Management_Standard-0005 | sentence | Long-lived production credentials are never present on a developer machine. |
| E6 | TEC-006_Secrets_Management_Standard-0002 | sentence | Secrets are never committed to a repository, never placed in a container image, and never passed as command-line arguments. |

Extraction captured 21 units. Full text/table metadata, coverage plans, gate selected units and every scorer pair are in the sidecar for this case.

