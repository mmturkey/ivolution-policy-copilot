# Evidence-ID selection diagnostic

Date: 28 October 2026. Model: llama3:8b-instruct-q4_K_M; Ollama 0.40.12. Diagnostic only; no production behavior/code/configuration changed.

## Result

| Case | Mode A Current | Mode B Gold IDs | Mode C Direct Answer | Primary Failure |
|---|---|---|---|---|
| AR05 | PASS | PASS | PASS | — (no factual failure) |
| AR07 | FAIL | PASS | FAIL | EVIDENCE_ID_SELECTION |
| AR10 | FAIL | PASS | FAIL | MIXED |
| Q020 | PASS | PASS | PASS | — (no factual failure) |

Failure labels apply only where a factual/support failure exists. A dash is not a new failure category: the current A outputs for AR05 and Q020 are complete under the user’s explicit fact-based rubric. Forcing them into a failure label would contradict that rubric.

- Mode A: **2/4 correct**.
- Mode B: **4/4 correct**.
- Mode C: **2/4 correct under conservative support scoring**; **3/4 on requested core facts alone**.
- Evidence-ID selection failures: **2** (AR07, AR10).
- Downstream gate failures with correctly injected gold: **0**.
- Direct-answer successes over Mode A: **0** under overall support scoring. C improves AR10 fact coverage, but adds an unestablished scope inference.
- Exact-ID equality failed while the final answer remained correct: **2 unique cases** (Mode A AR05 and Q020).

## Exact setup and frozen-input confirmation

Frozen packs come from the CRC-verified GENERATION_ROOT_CAUSE_DIAGNOSTIC_EVIDENCE.zip, diagnostic/replay.jsonl, full_context entries for AR05, AR07, AR10 and Q020. Each contains original unit text, original unit ordering, chunk provenance, table structure and metadata. No retrieval, reranking, translation, evidence extraction, selection or packing was recomputed.

Mode A replays the most recent controlled Llama raw ID decisions from controlled_models_20261028/results.jsonl (all on Ollama 0.40.12). It makes no new LLM calls. Its prompt was verified identical to the archived original. Using the latest existing result avoids selecting a historically worse baseline. Mode B replaces only that raw decision with the known gold-ID JSON; no gold prose or extra facts are inserted. Mode C makes exactly four fresh Llama calls, one per case; no retry, alternative prompt or best-of selection.

Important boundary: these previously isolated MODEL cases use the archived **full-context diagnostic packs**, not a fresh execution of the live production selector’s six-unit packing. A/B replay the current downstream logic appropriate to those packs. In that archived path, deterministic completion is deliberately disabled and coverage groups are empty. This is preserved in BOTH A and B. Completion is recorded as a no-op, not represented as an active completeness algorithm that passed. Production still uses its original selector pipeline.

A/B use unchanged ID/schema validation, topic/relevance vetoes, current answerability scorer and thresholds, and exact-source extractive answer construction/grounding (min_token_overlap 0.65). The existing cached cross-encoder was loaded offline in the isolated scoring process to avoid network metadata checks; its weights and scoring code were not changed. Checks happen in their original order, and a later check not reached after refusal is reported as not reached.

Mode C uses the exact requested direct-answer instruction followed by the identical English executed question and **byte-identical EVIDENCE_JSON suffix** from A. Evidence SHA-256 equality and ordered ID/text equality were asserted for every case. Temperature 0, num_ctx 4096 and num_predict 512 remain the same. Deliberate formulation changes: no ID-selection-only JSON schema, no ID-selection rules, no SELECTION_FOCUS_JSON/coverage scaffolding; natural text with evidence-ID citations instead. Thus C tests a formulation bundle, not one isolated sentence or token. No original Arabic query was retranslated.

Mode C instruction:
> Answer the question using only the supplied evidence. Do not use outside knowledge. If the evidence does not support the requested fact or relation, refuse. Cite the evidence IDs that directly support each claim.

Raw Mode C is manually audited claim by claim against the supplied units. It is not passed through a new or modified production generation path, and its success must not be interpreted as validated production safety. All four calls completed with normal stop, rather than token-budget truncation. Model-load and inference timings are retained separately.

## Scoring and changes from the previous report

Exact-ID equality, required-fact coverage, scope precision, support and final correctness are separate fields. Extra source-backed IDs alone never cause failure. This changes A’s AR05 from the previous strict scope-only failure into a factual pass: its explicitly labeled SEV1 row is unnecessary but does not misstate the SEV2 facts. Q020 likewise passes with all four rows plus postmortem context. A therefore scores 2/4 here rather than the prior comparison’s 1/4, without any model or pipeline improvement.

Correctness requires all requested facts and an answered output, with no unsupported relation/claim. A/B final text is exact source quotation; C can create new relations between otherwise true source statements. A generic disclaimer is not treated as an invented policy fact. A false refusal is a correctness failure but not counted as a hallucinated policy assertion.

### AR10 support-scope uncertainty and sensitivity

C’s “Full snapshot: 35 days (E4, E5)” is credited for BOTH primary and copied snapshot retention: no penalty is applied just because equal-valued categories were grouped. All five requested AR10 facts are present. The conservative failure is its additional inference that the backup periods may change with client configuration, plus mixing ordinary data categories into the backup discussion.

The exact additional sentence is: “This implies that the retention periods mentioned above may be subject to change based on client configuration.” It cites E15, a general data-retention principle. E1/E2 in the Backups section instead say backup expiry is defined in the Database Backup and Restore Procedure. The frozen pack contains no explicit client-configuration rule for those backup schedules. We label this a **scope-uncertain, conservatively unsupported inference**, not a proven false claim and not a claim that backup configuration is prohibited.

If the general E15 principle is interpreted broadly enough to include backup expiry, C’s AR10 would pass and C would be 3/4. Its core-fact-only score is also 3/4. Neither interpretation changes B=4/4, the two A-to-B rescues, the AR07 false refusal, or the recommendation. The report does not hide this scoring uncertainty.

## Per-case stage diagnosis

### AR05

No active factual failure. A selects SEV1 and SEV2, but labels each correctly and includes every requested SEV2 fact. B and C remove unnecessary context. This is over-selection, not an answerability, grounding or final-construction failure.

### AR07

A chooses deployment scheduling/freeze rules rather than E13; the support gate refuses. B supplies E13 and the identical gates produce the full correct four-item checklist. This proves the baseline block is selection, not a downstream gate defect. C still falsely refuses because it fails to connect the reference wording to the checklist. Both current generative formulations are fragile on this question; intrinsic MODEL capability cannot be isolated without establishing appropriate wording/representation.

### AR10

A omits copied-snapshot E5 despite its availability. B supplies E1/E4/E5/E6/E7, passes every gate, and constructs all requested facts. C recovers the full fact set but adds a scope-uncertain configurability inference. MIXED denotes baseline selection loss plus free-answer scope/grounding risk; it does not allege that the production grounding gate executed incorrectly.

### Q020

No active factual failure. A includes all severity rows plus relevant postmortem context. B uses only the required rows. C states all twelve response requirements correctly. Exact-ID inequality alone is not a factual failure.

## Detailed A/B stage records

### AR05 / Mode A

Executed question: What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when?

Raw selection decision: `{"status":"answered","evidence_ids":["E5", "E6"]}`

Selected/injected IDs: E5, E6. Gold IDs: E6.

Exact-ID match: NO. Required-fact coverage: 3/3. Final correctness: YES.

Topic alignment: None. Relevance: True. Answerability: True. Grounding: {'checked': True, 'supported': True, 'reason': 'supported'}.

Completeness operation: `{"operation": "disabled_in_frozen_full_context_path", "before_ids": ["E5", "E6"], "after_ids": ["E5", "E6"]}`

Final status: answered; reason: supported. Scope precision: False.

Extra explicitly labeled SEV1 row: over-selection/precision issue, not a factual failure under this task rubric.

Final answer:

Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes

Required facts:
- YES: SEV2 acknowledgement 15 minutes
- YES: SEV2 update cadence every 60 minutes
- YES: Escalation to on-call lead within 30 minutes

### AR05 / Mode B

Executed question: What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when?

Raw selection decision: `{"status": "answered", "evidence_ids": ["E6"]}`

Selected/injected IDs: E6. Gold IDs: E6.

Exact-ID match: YES. Required-fact coverage: 3/3. Final correctness: YES.

Topic alignment: None. Relevance: True. Answerability: True. Grounding: {'checked': True, 'supported': True, 'reason': 'supported'}.

Completeness operation: `{"operation": "disabled_in_frozen_full_context_path", "before_ids": ["E6"], "after_ids": ["E6"]}`

Final status: answered; reason: supported. Scope precision: True.



Final answer:

Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes

Required facts:
- YES: SEV2 acknowledgement 15 minutes
- YES: SEV2 update cadence every 60 minutes
- YES: Escalation to on-call lead within 30 minutes

### AR07 / Mode A

Executed question: Remember all four points in the previous preparation list to execute a new release in production environment.

Raw selection decision: `{"status":"answered","evidence_ids":["E1", "E2", "E11"]}`

Selected/injected IDs: E1, E2, E11. Gold IDs: E13.

Exact-ID match: NO. Required-fact coverage: 0/4. Final correctness: NO.

Topic alignment: None. Relevance: True. Answerability: False. Grounding: {'checked': False, 'supported': None, 'reason': 'not_reached_due_to_earlier_gate'}.

Completeness operation: `{"operation": "disabled_in_frozen_full_context_path", "before_ids": ["E1", "E2", "E11"], "after_ids": ["E1", "E2", "E11"]}`

Final status: refused; reason: insufficient_question_support. Scope precision: None.



Final answer:

None

Required facts:
- NO: Release-branch checks green, including integration suite
- NO: Release feature flags off by default
- NO: Database migration second-engineer review AND backwards compatibility
- NO: Release note drafted AND linked in deployment ticket

### AR07 / Mode B

Executed question: Remember all four points in the previous preparation list to execute a new release in production environment.

Raw selection decision: `{"status": "answered", "evidence_ids": ["E13"]}`

Selected/injected IDs: E13. Gold IDs: E13.

Exact-ID match: YES. Required-fact coverage: 4/4. Final correctness: YES.

Topic alignment: None. Relevance: True. Answerability: True. Grounding: {'checked': True, 'supported': True, 'reason': 'supported'}.

Completeness operation: `{"operation": "disabled_in_frozen_full_context_path", "before_ids": ["E13"], "after_ids": ["E13"]}`

Final status: answered; reason: supported. Scope precision: True.



Final answer:

All checks green on the release branch, including the integration suite.
Feature flags for the release set to off by default.
Database migrations reviewed by a second engineer and confirmed backwards compatible.
The release note drafted and linked in the deployment ticket.

Required facts:
- YES: Release-branch checks green, including integration suite
- YES: Release feature flags off by default
- YES: Database migration second-engineer review AND backwards compatibility
- YES: Release note drafted AND linked in deployment ticket

### AR10 / Mode A

Executed question: After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

Raw selection decision: `{"status":"answered","evidence_ids":["E1", "E4", "E6", "E7", "E8", "E12"]}`

Selected/injected IDs: E1, E4, E6, E7, E8, E12. Gold IDs: E1, E4, E5, E6, E7.

Exact-ID match: NO. Required-fact coverage: 4/5. Final correctness: NO.

Topic alignment: None. Relevance: True. Answerability: True. Grounding: {'checked': True, 'supported': True, 'reason': 'supported'}.

Completeness operation: `{"operation": "disabled_in_frozen_full_context_path", "before_ids": ["E1", "E4", "E6", "E7", "E8", "E12"], "after_ids": ["E1", "E4", "E6", "E7", "E8", "E12"]}`

Final status: answered; reason: supported. Scope precision: None.



Final answer:

Data removed from the live system persists in backups until those backups expire.
Table row: Backup type = Full snapshot; Frequency = Daily at 02:00 UTC; Retention = 35 days; Storage = Primary region
Table row: Backup type = Transaction log; Frequency = Continuous; Retention = 7 days; Storage = Primary region
Table row: Backup type = Monthly archive; Frequency = First day of month; Retention = 12 months; Storage = Cold storage
Table row: Data type = Shipment records; Default retention = 7 years; Client-configurable minimum = 3 years
Table row: Data type = Authentication events; Default retention = 400 days; Client-configurable minimum = Not configurable

Required facts:
- YES: Deleted live data persists until backup expiry
- YES: Primary full snapshot retained 35 days
- NO: Secondary full-snapshot copy retained 35 days
- YES: Transaction logs retained 7 days
- YES: Monthly archive retained 12 months

### AR10 / Mode B

Executed question: After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

Raw selection decision: `{"status": "answered", "evidence_ids": ["E1", "E4", "E5", "E6", "E7"]}`

Selected/injected IDs: E1, E4, E5, E6, E7. Gold IDs: E1, E4, E5, E6, E7.

Exact-ID match: YES. Required-fact coverage: 5/5. Final correctness: YES.

Topic alignment: None. Relevance: True. Answerability: True. Grounding: {'checked': True, 'supported': True, 'reason': 'supported'}.

Completeness operation: `{"operation": "disabled_in_frozen_full_context_path", "before_ids": ["E1", "E4", "E5", "E6", "E7"], "after_ids": ["E1", "E4", "E5", "E6", "E7"]}`

Final status: answered; reason: supported. Scope precision: True.



Final answer:

Data removed from the live system persists in backups until those backups expire.
Table row: Backup type = Full snapshot; Frequency = Daily at 02:00 UTC; Retention = 35 days; Storage = Primary region
Table row: Backup type = Full snapshot (copy); Frequency = Daily at 04:00 UTC; Retention = 35 days; Storage = Secondary region
Table row: Backup type = Transaction log; Frequency = Continuous; Retention = 7 days; Storage = Primary region
Table row: Backup type = Monthly archive; Frequency = First day of month; Retention = 12 months; Storage = Cold storage

Required facts:
- YES: Deleted live data persists until backup expiry
- YES: Primary full snapshot retained 35 days
- YES: Secondary full-snapshot copy retained 35 days
- YES: Transaction logs retained 7 days
- YES: Monthly archive retained 12 months

### Q020 / Mode A

Executed question: What response requirements apply at each incident severity level?

Raw selection decision: `{"status":"answered","evidence_ids":["E1", "E9", "E10", "E11", "E12"]}`

Selected/injected IDs: E1, E9, E10, E11, E12. Gold IDs: E9, E10, E11, E12.

Exact-ID match: NO. Required-fact coverage: 12/12. Final correctness: YES.

Topic alignment: None. Relevance: True. Answerability: True. Grounding: {'checked': True, 'supported': True, 'reason': 'supported'}.

Completeness operation: `{"operation": "disabled_in_frozen_full_context_path", "before_ids": ["E1", "E9", "E10", "E11", "E12"], "after_ids": ["E1", "E9", "E10", "E11", "E12"]}`

Final status: answered; reason: supported. Scope precision: True.

Complete severity matrix plus relevant postmortem context; exact-ID mismatch is benign.

Final answer:

A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.
Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
Table row: Severity = SEV3; Definition = Degraded performance with a workaround; Ack target = 1 hour; Update cadence = Daily; Escalation = Squad lead
Table row: Severity = SEV4; Definition = Minor defect, no client impact; Ack target = Next working day; Update cadence = None; Escalation = None

Required facts:
- YES: SEV1 ack 5 minutes
- YES: SEV1 update every 30 minutes
- YES: SEV1 immediate VP Engineering escalation
- YES: SEV2 ack 15 minutes
- YES: SEV2 update every 60 minutes
- YES: SEV2 escalation on-call lead within 30 minutes
- YES: SEV3 ack 1 hour
- YES: SEV3 update daily
- YES: SEV3 escalation squad lead
- YES: SEV4 ack next working day
- YES: SEV4 no update cadence
- YES: SEV4 no escalation

### Q020 / Mode B

Executed question: What response requirements apply at each incident severity level?

Raw selection decision: `{"status": "answered", "evidence_ids": ["E9", "E10", "E11", "E12"]}`

Selected/injected IDs: E9, E10, E11, E12. Gold IDs: E9, E10, E11, E12.

Exact-ID match: YES. Required-fact coverage: 12/12. Final correctness: YES.

Topic alignment: None. Relevance: True. Answerability: True. Grounding: {'checked': True, 'supported': True, 'reason': 'supported'}.

Completeness operation: `{"operation": "disabled_in_frozen_full_context_path", "before_ids": ["E9", "E10", "E11", "E12"], "after_ids": ["E9", "E10", "E11", "E12"]}`

Final status: answered; reason: supported. Scope precision: True.



Final answer:

Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Ack target = 5 minutes; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering
Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes
Table row: Severity = SEV3; Definition = Degraded performance with a workaround; Ack target = 1 hour; Update cadence = Daily; Escalation = Squad lead
Table row: Severity = SEV4; Definition = Minor defect, no client impact; Ack target = Next working day; Update cadence = None; Escalation = None

Required facts:
- YES: SEV1 ack 5 minutes
- YES: SEV1 update every 30 minutes
- YES: SEV1 immediate VP Engineering escalation
- YES: SEV2 ack 15 minutes
- YES: SEV2 update every 60 minutes
- YES: SEV2 escalation on-call lead within 30 minutes
- YES: SEV3 ack 1 hour
- YES: SEV3 update daily
- YES: SEV3 escalation squad lead
- YES: SEV4 ack next working day
- YES: SEV4 no update cadence
- YES: SEV4 no escalation

## Mode C direct-answer records

### AR05

Cited IDs: ['E6']. Gold IDs: ['E6']. Exact-ID match: YES. Citation IDs valid: YES.

Required-fact coverage: 3/3. Core facts correct: YES. Overall correct: YES. Relation/scope correct: True/True.

Qualified unsupported scope inferences: 0. Load time: 302.61s. Inference excluding load: 81.22s.

All requested SEV2 facts correct and cited to E6; quoted row repetitions/definitions are source-backed.

Raw response:
```text
Based on the provided evidence, here are the answers to the questions:

1. What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2?

The targeted time for acknowledging receipt of the report in a SEV2 incident is 15 minutes, as stated in evidence ID E6: "Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes".

2. What are the update frequencies?

The update frequencies for a SEV2 incident are every 60 minutes, as stated in evidence ID E6: "Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes".

3. Who will escalate the incident when?

The incident will be escalated to the on-call lead within 30 minutes, as stated in evidence ID E6: "Table row: Severity = SEV2; Definition = Major feature unusable, or a single large client down; Ack target = 15 minutes; Update cadence = Every 60 minutes; Escalation = On-call lead within 30 minutes".

Note that these answers are based solely on the provided evidence and do not rely on outside knowledge.
```

### AR07

Cited IDs: []. Gold IDs: ['E13']. Exact-ID match: NO. Citation IDs valid: YES.

Required-fact coverage: 0/4. Core facts correct: NO. Overall correct: NO. Relation/scope correct: False/None.

Qualified unsupported scope inferences: 0. Load time: 0.01s. Inference excluding load: 16.23s.

False refusal: literal previous preparation list/four points wording is not recognized as the four-item E13 pre-flight checklist. This is a wrong absence-of-evidence assertion, not an invented policy fact.

Raw response:
```text
I'll answer the question using only the supplied evidence.

The question is: "Remember all four points in the previous preparation list to execute a new release in production environment."

There is no evidence that mentions a "previous preparation list" or "four points" to execute a new release in production environment. Therefore, I must refuse to answer the question.

The evidence does not support the requested fact or relation.
```

### AR10

Cited IDs: ['E1', 'E4', 'E5', 'E6', 'E7', 'E8', 'E9', 'E10', 'E11', 'E12', 'E13', 'E15']. Gold IDs: ['E1', 'E4', 'E5', 'E6', 'E7']. Exact-ID match: NO. Citation IDs valid: YES.

Required-fact coverage: 5/5. Core facts correct: YES. Overall correct: NO. Relation/scope correct: False/False.

Qualified unsupported scope inferences: 1. Load time: 0.00s. Inference excluding load: 49.69s.

Credits full snapshot and copied snapshot together: the 35-day bullet cites BOTH E4 and E5. Required facts are complete; failure is not extra IDs or combining equal values. It additionally mixes other data types into the backup discussion and extrapolates client configurability to backup schedules. The conservative support decision is qualified; a broad reading of E15 would give C 3/4. Recommendation is unchanged under either reading.

Raw response:
```text
Based on the provided evidence, I will answer the question:

"After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?"

**Will it disappear immediately from backups?**

According to evidence E1: "Data removed from the live system persists in backups until those backups expire." This suggests that deleted data will not disappear immediately from backups.

**Retention period for each type of backup?**

From the evidence, we can extract the following retention periods:

* Full snapshot: 35 days (E4, E5)
* Transaction log: 7 days (E6)
* Monthly archive: 12 months (E7)
* Other data types: varies (E8-E13)

Note that these retention periods are specific to the types of backups mentioned, and may not apply to all types of data or backups.

**Additional information**

The evidence also mentions that retention is configurable downwards by the client, never upwards beyond the maximums below (E15). This implies that the retention periods mentioned above may be subject to change based on client configuration.

Please let me know if you have any further questions or if there's anything else I can help you with!
```

### Q020

Cited IDs: ['E9', 'E10', 'E11', 'E12']. Gold IDs: ['E9', 'E10', 'E11', 'E12']. Exact-ID match: YES. Citation IDs valid: YES.

Required-fact coverage: 12/12. Core facts correct: YES. Overall correct: YES. Relation/scope correct: True/True.

Qualified unsupported scope inferences: 0. Load time: 0.00s. Inference excluding load: 39.70s.

All four rows correctly restated with E9–E12 citations. General non-exhaustiveness disclaimer is not scored as a new policy fact.

Raw response:
```text
Based on the provided evidence, here are the response requirements that apply at each incident severity level:

* SEV1: Acknowledge within 5 minutes, update cadence every 30 minutes, and escalate immediately to VP Engineering (E9)
* SEV2: Acknowledge within 15 minutes, update cadence every 60 minutes, and escalate to on-call lead within 30 minutes (E10)
* SEV3: Acknowledge within 1 hour, update cadence daily, and escalate to squad lead (E11)
* SEV4: Acknowledge next working day, update cadence none, and escalate none (E12)

Note that these response requirements are based solely on the provided evidence and may not be a comprehensive or exhaustive list of requirements for each severity level.
```

## Is explicit ID selection helping or hurting?

The current ID-selection path loses required facts in AR07 and AR10. Gold injection repairs both without changing any downstream behavior. This is direct evidence that the selected-ID boundary blocks those baseline answers. It is not evidence for lowering answerability thresholds or changing grounding.

Dropping ID selection is not a proven cure: direct answers have no conservative overall correctness gain over A, still falsely refuse AR07, and add a qualified unsupported scope inference on AR10. They improve backup fact coverage, but lose the exact-source-only safety benefit. C changes the complete selection formulation/schema/scaffolding bundle; it cannot identify whether ID selection itself, the example JSON, derived focus labels, or another instruction is the causal prompt component.

## Does downstream answerability remain independently problematic?

Not on these four gold-injected cases: all four pass the unchanged current answerability and grounding checks, with no completion operation deleting facts and no deterministic final-construction error. A’s AR07 support refusal follows an incomplete/wrong selection; injecting E13 removes it. This does not erase previously observed issues on other questions. Those cases were not retested and no global safety claim is made.

No MODEL label is assigned merely because IDs were wrong. AR07’s direct refusal shows a remaining wording/reference interpretation failure, but this experiment does not establish that the prompt representation is appropriate enough to isolate intrinsic model capability. The observed baseline stage failures remain selection errors; the C scope risk is a separate formulation/grounding-audit concern.

## Recommendation

NEXT: REDESIGN EVIDENCE-ID SELECTION

Redesign and validate the selection task in a separate authorized change. Preserve the existing grounding and refusal safeguards. Do not automatically remove ID selection or deploy raw direct answering from this four-case diagnostic. No production code, retrieval, translation, extraction, packing, thresholds, Docker configuration, or runtime production model was changed. No Arabic 10Q or 35Q benchmark was run.

## Evidence files

The accompanying JSON and ZIP preserve frozen packs, exact A/C request payloads, raw C responses, A/B gate outputs, per-fact manual annotations, source/configuration hashes and isolated diagnostic scripts. A/B made zero new LLM selection calls; C made exactly four direct-answer calls.

