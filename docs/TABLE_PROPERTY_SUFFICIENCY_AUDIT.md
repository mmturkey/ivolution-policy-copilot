# Table property sufficiency audit

Decision **ROW_SCOPE_ONLY_PROMISING**. Value-independent row-label and interval checks block several wrong-row choices, including Q001. Candidate-independent property presence remains low coverage: only the literal AR10 Retention component passes. Missing controls abstain, but the method does not positively prove property absence. No production candidate is warranted.

## Frozen control set and evaluation order

Reused all 16 components, 39 selected logical rows and 125 column identities from TABLE_COLUMN_ALIGNMENT_AUDIT. All clean, partial, missing, opaque and held-out controls are unchanged. Existing 42/84-unit frames provide provenance. No new question, retrieval, translation, extraction or evidence is introduced.

The simulation checks (1) row scope from row keys/provenance, (2) property inventory from exact selected column headers, and (3) cached column alignment only if both pass. It never inspects attractive numeric cell values to establish scope or property presence. No new scoring calls occur. Header-only cached scores are diagnostic and cannot change a state. Previously cached value scores are not used.

## Row sufficiency model

Exact normalized named row labels are checked against the original frozen question, retaining its scope for shortened components. An explicitly named row can exclude sibling labels under the same key. A uniquely specified number/unit is compared only with structural row-key intervals, when every selected sibling row follows the same supported interval grammar. Supported forms are less than N, N to M, and N units or more. Matching the interval does not establish entitlement or a property.

A question that explicitly contains all tokens of a multiword row-key category may establish that category’s represented row scope. Partial key-token overlap yields PARTIAL. Otherwise UNKNOWN remains. The row decision uses no gold row IDs or cell values. Its semantic binding and coverage limits remain explicit: numeric matching alone does not establish what an interval means, and a selected-row inventory cannot prove that all possible source rows are present. No semantic scorer is used to rescue an uncertain identity.

## Candidate-independent property model

Each source/chunk/table retains its row-key column and exact selected property headers. Ppaidiat is never corrected. Complete normalized header text appearing in a question component supplies a narrow literal-presence certificate. If the component visibly contains multiple requests or unresolved conjunctions, presence is PARTIAL rather than complete. Existing column_semantics hints are read only as hints, not proof of meaning.

If no literal certificate exists and any column lacks an existing semantic hint, state is OPAQUE: at least one header meaning is unresolved. This conservative label can include ordinary headers such as Carry-over cap or Definition, because the existing hint vocabulary is incomplete. It does not claim those English words are inherently opaque. Other unmatched requests remain UNKNOWN. No rule emits MISSING from lexical absence. No semantic score can turn UNKNOWN/OPAQUE into PRESENT.

This distinguishes row absence, which can follow a bounded explicit interval contradiction, from semantic property absence, which cannot be proven by failing to match a phrase. The absence of a dictionary match is not proof that no header or qualifier expresses the relation.

## Property inventories

Only selected property headers are support-eligible. AR10 Frequency remains provenance-only as in the preceding audit.

| Case | Source / table | Row-key column | Selected properties |
|---|---|---|---|
| N8 | HR-001_Annual_Leave_Policy.pdf / #/tables/0 | Completed service | Annual leave (working days), Carry-over cap |
| Q010 | PRD-007_Atlas_Data_Retention_Requirements.pdf / #/tables/0 | Data type | Default retention, Client-configurable minimum |
| Q001 | HR-001_Annual_Leave_Policy.pdf / #/tables/0 | Completed service | Annual leave (working days), Carry-over cap |
| Q025 | HR-002_Annual_Leave_Policy_superseded.pdf / #/tables/0 | Completed service | Annual leave (working days), Carry-over cap |
| Q025 | HR-001_Annual_Leave_Policy.pdf / #/tables/0 | Completed service | Annual leave (working days), Carry-over cap |
| AR10 | PRD-007_Atlas_Data_Retention_Requirements.pdf / #/tables/0 | Data type | Default retention, Client-configurable minimum |
| AR10 | TEC-004_Database_Backup_and_Restore_Procedure.pdf / #/tables/0 | Backup type | Retention, Storage |
| AR06 | HR-006_Expense_and_Reimbursement_Policy.pdf / #/tables/0 | Category | Domestic (EGP), International (USD), Receipt required |
| AR08 | HR-014_Employee_Referral_Bonus_Programme.pdf / #/tables/0 | Role band | Bonus (EGP), Ppaidiat |
| Q021 | HR-006_Expense_and_Reimbursement_Policy.pdf / #/tables/0 | Category | Domestic (EGP), International (USD), Receipt required |
| AR05 | TEC-002_Incident_Response_and_Severity_Matrix.pdf / #/tables/0 | Severity | Update cadence, Escalation, Definition |
| Q012 | TEC-002_Incident_Response_and_Severity_Matrix.pdf / #/tables/0 | Severity | Definition |
| Q020 | TEC-002_Incident_Response_and_Severity_Matrix.pdf / #/tables/0 | Severity | Definition, Ack target, Update cadence, Escalation |
| Q022 | HR-015_Overtime_and_On-call_Compensation.pdf / #/tables/1 | Rotation | Allowance per week (EGP), Call-out payment |

## Sufficiency results

Property and row states are recorded independently for every row. DIRECT here permits a property alignment experiment only; it is not a production answerability result or proof of all compound requirements.

| Case / component | Human reference | Aggregate property | Row outcomes | Alignment allowed | Atomic requested properties, measurement only |
|---|---|---|---|---|
| N8 / 0 | COLUMN_MISSING | OPAQUE | {'UNKNOWN': 4} | False | donation quantity |
| Q010 / 0 | COLUMN_AMBIGUOUS | OPAQUE | {'PARTIAL': 5} | False | default retention OR configurable minimum (unresolved) |
| Q001 / 0 | COLUMN_DIRECT | OPAQUE | {'ABSENT': 2, 'PRESENT': 1} | False | service-band annual leave days |
| Q025 / 0 | COLUMN_AMBIGUOUS | OPAQUE | {'UNKNOWN': 2} | False | version-specific entitlement; version-specific carry-over; other policy differences not table-certified |
| AR10 / 0 | COLUMN_MISSING | OPAQUE | {'PARTIAL': 5} | False | live-deletion persistence in backups |
| AR10 / 1 | COLUMN_DIRECT | PRESENT | {'PARTIAL': 1, 'PRESENT': 4} | True | backup retention by type |
| AR06 / 0 | COLUMN_PARTIAL | OPAQUE | {'UNKNOWN': 3} | False | hotel amount; hospitality amount (row absent) |
| AR06 / 1 | COLUMN_PARTIAL | OPAQUE | {'UNKNOWN': 3} | False | hotel receipt requirement; hospitality documentation (row absent) |
| AR08 / 0 | COLUMN_OPAQUE | OPAQUE | {'PRESENT': 1} | False | Senior bonus amount; installment timing (opaque header) |
| AR08 / 1 | COLUMN_MISSING | OPAQUE | {'PRESENT': 1} | False | tax treatment (absent); payroll channel (absent) |
| Q021 / 0 | COLUMN_PARTIAL | OPAQUE | {'PARTIAL': 6} | False | domestic/international amount limits; receipt requirement |
| AR05 / 0 | COLUMN_PARTIAL | UNKNOWN | {'PRESENT': 1} | False | SEV2 acknowledgement deadline; SEV2 update cadence |
| AR05 / 1 | COLUMN_DIRECT | UNKNOWN | {'PRESENT': 1} | False | SEV2 escalation actor; SEV2 escalation timing |
| Q012 / 0 | COLUMN_DIRECT | UNKNOWN | {'PARTIAL': 4} | False | severity determining definition |
| Q020 / 0 | COLUMN_PARTIAL | UNKNOWN | {'PARTIAL': 4} | False | ack target; update cadence; escalation |
| Q022 / 0 | COLUMN_PARTIAL | OPAQUE | {'UNKNOWN': 1} | False | overtime compensation (not in selected table); on-call allowance; call-out payment |

## AR10 deletion persistence trace

The backup table exposes selected Retention and Storage, with Backup type as key. Another selected table exposes Default retention and Client-configurable minimum for Deleted account data. No requested live-deletion-persistence header is structurally identified. However, the simulator cannot prove the meaning of every unmatched header, so the component remains OPAQUE/UNKNOWN rather than MISSING. It never interprets the cached retention/purge winner as support. No table alignment is invoked for this component.

The separate component what is the retention period for each type of backup literally contains Retention and the Backup type category tokens. Those row/property checks pass for represented backup rows only. The deleted-account row does not gain the same row certificate. Cached row+header ranking may then compare the admitted property, while the full selected row remains intact. This is one narrow literal mapping, not a solution to deletion persistence or arbitrary header paraphrases.

## N8 donation trace

The annual-leave inventory contains Annual leave (working days) and Carry-over cap, with Completed service as key. The question’s donate action is not supplied by an exact header-presence certificate. Existing semantic hints do not prove the meaning of every property or the absence of a transfer rule. Property state remains OPAQUE/UNKNOWN, row scope is unresolved, and no alignment is allowed.

The previous header-only entitlement winner and its large margin are recorded only as an example of why top-one cannot establish presence. The design safely refuses to promote that column but cannot independently emit a semantically proven MISSING classification. Donation-specific terms are not hardcoded into the runtime simulation.

## AR08 tax/payroll and opacity trace

The exact property inventory is Bonus (EGP) and Ppaidiat with Role band as key. Senior is explicitly present in the full question and identifies its represented row. Neither tax nor payroll-channel presence is certified by an exact header match. Ppaidiat has no existing semantic hint and remains unresolved. Both the compound amount/timing request and the tax/payroll request stay OPAQUE/UNKNOWN. No spelling correction, nearby-value interpretation or high-score promotion occurs.

This protects the negative control, but the same conservative rule cannot fully recognize the legitimate Bonus (EGP) amount request either, because the component does not explicitly use the currency-marked full header and also asks timing. Opaque is not equated with missing.

## Q001 strict wrong-row trace

The question explicitly says employees of 1 year. The row-key labels use year intervals. The generic interval check assigns 1 to 4 years PRESENT, Less than 1 year ABSENT, and 5 to 9 years ABSENT. It does not inspect the shared 21-day values. The wrong less-than-one-year row chosen by value scoring is blocked before property alignment.

The Annual leave (working days) header still lacks a complete literal property match to annual leave days, so property state is unresolved. Row-scope success does not promote the answer. This frozen example validates interval mechanics only; broader row/semantic binding needs additional range/category controls.

## Clean and compound controls

AR06’s original combined question includes hotel and hospitality. Exact named-row matching does not fully anchor Hotel per night because the translated wording is hotel accommodation per night, and the second row target is absent from selected evidence. Receipt required differs lexically from documents required, so the property check abstains. The method avoids promoting a meal amount or hotel-only receipt winner but loses clean contributing-property recognition.

Q010 retain differs from Default retention/Client-configurable minimum and does not identify a data type; row and property remain unresolved. Q012 determining criteria differs from Definition; the table’s Severity key cannot substitute for the property. Q020 response requirements encompasses multiple columns but no candidate-independent slot inventory is extracted. AR05 acknowledgement and update remain combined, while who escalates when is a multi-part request. Q021 amount plus receipts and Q022 overtime plus on-call compensation remain incomplete.

Measurement-only atomic requests are listed separately for every compound component. They show exactly which requested properties would need coverage, but do not feed the runtime decisions. The existing runtime machinery does not yet recover that semantic slot list safely. No whole compound request is declared supported because one header overlaps.

## Metrics and held-out results

| Measurement | Result |
|---|---:|
| components | 16 |
| clean_present | 4 |
| clean_present_recognized | 1 |
| missing | 3 |
| missing_abstained_before_ranking | 3 |
| missing_positively_classified | 0 |
| false_PRESENT | 0 |
| false_MISSING | 0 |
| opaque_control_preserved | True |
| partial_components_incomplete | 6 |
| partial_components | 6 |
| unaccepted_components | 15 |
| literal_property_certificates | 4 |
| row_scope_absent | 2 |
| held_out_components | 6 |
| held_out_clean_present | 2 |
| held_out_present_recognized | 0 |
| value_score_calls | 0 |

All three wholly missing controls abstain before ranking, but none is positively classified MISSING. False PRESENT is 0/3 missing controls. Overall one of 16 components is admitted, with 15/16 unaccepted (93.75%); some retain partial row information. False MISSING is zero because no semantic-absence assertion is emitted. All six partial components remain incomplete. Held-out clean controls Q001/Q012 recognize zero complete property mappings, even though Q001’s row mechanics improve.

Zero false property-present observations at this very low coverage do not establish a useful general property classifier. The property inventories are trustworthy physical metadata, but semantic property sufficiency is not resolved by that inventory alone.

## Same-table negatives and cached semantics

Sibling Storage, key columns, configurability/minimum and receipt/amount properties remain distinct. Only the admitted literal Retention scope can invoke cached row+header alignment. High-scoring Definition/Severity, Annual leave/donation or Default retention/persistence alternatives cannot bypass the prior property check. There is no new scorer invocation or value scoring. The audit therefore follows row → property → alignment order without tuning a score/margin threshold.

## Runtime feasibility and stopping decision

Row labels, intervals, provenance and inventories use existing metadata plus deterministic formatting/normalization. Exact literal header presence is also cheap. The missing step is a candidate-independent semantic representation of requested property slots and a trustworthy interpretation of unmatched/opaque headers. Existing semantic hints and relative cross-encoder scores cannot certify that step. No ontology, parser or new model was added, and none is silently assumed by the simulation.

All 160 accepted source/configuration/test hashes match. No production extraction, retrieval, translation, packing, selector, answerability, model, budget, Docker or support/ranking behavior changed. No Llama, Arabic10, full suite, 35Q or deployment occurred. No table-only production candidate is warranted from this result.

## Exact next recommendation

Keep property sufficiency offline. Validate the generic row-label and numeric-interval scope check on additional existing frozen range/category controls. Separately establish a candidate-independent representation of requested property slots and a semantic meaning/opacity certificate for headers before claiming PRESENT or MISSING. Do not infer absence from lexical mismatch, do not install an ontology/parser, and do not promote a table-support candidate from the current one-property coverage.
