# Parser-VALID verbal anchor audit

Decision **EVIDENCE_PROJECTION_TOO_UNCERTAIN**. Trusted question syntax does not yield enough trustworthy question–evidence alignments. The unchanged parser rule produces only five VALID evidence projections in 42 units, including one materially wrong parse. No pair earns a complete direct verbal match, and the secondary preference changes no evidence rank.

## Exact scope and frozen validity

Reused the exact conservative extraction functions and generic-root set from the previous parser audit through an AST load, without editing them. Primary scopes are N8, Q010, Q013 and the separately VALID AR02 scanning component. AR02’s whole question remains UNKNOWN. No parser-UNKNOWN question is reinterpreted.

The isolated spaCy 3.8.18 / en_core_web_sm 3.8.0 environment is reused. No production package installation, source/requirements/Docker change, retrieval, translation, packing, selector prompt, answerability, model or budget change occurred. No Llama or cross-encoder calls were made. All 160 accepted source/configuration/test hashes match.

## Held-out archived controls

The 35 archived questions were screened syntactically, without running the benchmark or changing its cases. Three additional whole questions meet the frozen rule: Q001 (receive annual leave), Q025 (policy differ from superseded version), and Q034 (company pay gym memberships). Q001 and Q025 are archived supported controls; Q034 is an archived unsupported refusal control. Q025 is a comparative verbal question, so its syntax validity does not establish that a comparison is answerable. These were not used to relax the rule.

## Grammatical anchor and alignment

The offline anchor retains normalized subject heads, predicate lemma, direct object/root-attached prepositional targets, complements, modal, polarity, wh words and request/modifier candidates. It uses syntax only. Literal equality can establish a narrow structural agreement, but literal inequality cannot prove semantic incompatibility. Search/scan and away-from-office/remotely require paraphrase semantics that dependency heads alone do not provide.

For VALID question/evidence pairs, subject equality, predicate equality and explicit target equality are measured separately. Complete agreement can be DIRECT_VERBAL_MATCH. Shared subject without complete action/target agreement is SUBJECT_ONLY_MATCH. Predicate-only agreement is PREDICATE_ONLY_MATCH. Missing projections or uncertain attachments yield UNKNOWN. Target absence is not a mismatch. No UNKNOWN evidence is discarded and no unequal verb is used as a hard rejection. Modal or polarity differences are retained, without assuming that a question modal and a statement modal must be identical.

A stable secondary ranking preference puts complete direct matches first and otherwise keeps the archived production packed order. That order reflects accepted ranking and reservation behavior; it is not a newly computed pure semantic ranking. Cached full/contextual/text/null component scores are recorded as secondary diagnostics only. No new cutoff or verb synonym list was introduced.

## Evidence-side results

| Case | Evidence | Projection | Subject → predicate | Parser match | Human measurement | Rank before → after |
|---|---|---|---|---|---|---|
| N8 | E1 | UNKNOWN |  → leave | UNKNOWN | WRONG_RELATION | 1 → 1 |
| N8 | E2 | UNKNOWN |  → leave | UNKNOWN | WRONG_RELATION | 2 → 2 |
| N8 | E3 | UNKNOWN |  → row | UNKNOWN | WRONG_RELATION | 3 → 3 |
| N8 | E4 | UNKNOWN |  → row | UNKNOWN | WRONG_RELATION | 4 → 4 |
| N8 | E5 | UNKNOWN | Employees → aged | UNKNOWN | WRONG_RELATION | 5 → 5 |
| N8 | E6 | UNKNOWN |  → row | UNKNOWN | WRONG_RELATION | 6 → 6 |
| Q010 | E1 | UNKNOWN | Data type = Shipment → record | UNKNOWN | DIRECT_COMPONENT | 1 → 1 |
| Q010 | E2 | UNKNOWN |  → row | UNKNOWN | DIRECT_COMPONENT | 2 → 2 |
| Q010 | E3 | UNKNOWN |  → row | UNKNOWN | DIRECT_COMPONENT | 3 → 3 |
| Q010 | E4 | UNKNOWN | Data type = Application → log | UNKNOWN | DIRECT_COMPONENT | 4 → 4 |
| Q010 | E5 | UNKNOWN | = → configurable | UNKNOWN | DIRECT_COMPONENT | 5 → 5 |
| Q010 | E6 | UNKNOWN | Data → retain | UNKNOWN | DIRECT_COMPONENT | 6 → 6 |
| Q013 | E1 | UNKNOWN |  → employee | UNKNOWN | RELATED_SCOPE | 1 → 1 |
| Q013 | E2 | UNKNOWN |  → employee | UNKNOWN | WRONG_RELATION | 2 → 2 |
| Q013 | E3 | VALID | Employees → work | SUBJECT_ONLY_MATCH | DIRECT_COMPONENT | 3 → 3 |
| Q013 | E4 | UNKNOWN | Employees → be | UNKNOWN | RELATED_OBLIGATION | 4 → 4 |
| Q013 | E5 | UNKNOWN |  → write | UNKNOWN | DIRECT_COMPONENT | 5 → 5 |
| Q013 | E6 | UNKNOWN |  → be | UNKNOWN | RELATED_SCOPE | 6 → 6 |
| AR02_SCAN | E1 | UNKNOWN |  → raise | UNKNOWN | WRONG_RELATION | 1 → 1 |
| AR02_SCAN | E2 | UNKNOWN | Secrets → be | UNKNOWN | WRONG_RELATION | 2 → 2 |
| AR02_SCAN | E3 | UNKNOWN |  → record | UNKNOWN | WRONG_RELATION | 3 → 3 |
| AR02_SCAN | E4 | UNKNOWN | Developers → use | UNKNOWN | WRONG_RELATION | 4 → 4 |
| AR02_SCAN | E5 | VALID | Repositories → scan | SUBJECT_ONLY_MATCH | DIRECT_COMPONENT | 5 → 5 |
| AR02_SCAN | E6 | UNKNOWN | A postmortem → be | UNKNOWN | WRONG_RELATION | 6 → 6 |
| Q001 | E1 | UNKNOWN | Employees → receive | UNKNOWN | WRONG_RELATION | 1 → 1 |
| Q001 | E2 | UNKNOWN |  → leave | UNKNOWN | SCOPE_AMBIGUOUS | 2 → 2 |
| Q001 | E3 | UNKNOWN |  → row | UNKNOWN | SCOPE_AMBIGUOUS | 3 → 3 |
| Q001 | E4 | UNKNOWN |  → row | UNKNOWN | DIRECT_COMPONENT | 4 → 4 |
| Q001 | E5 | UNKNOWN |  → year | UNKNOWN | PARTIAL_COMPONENT | 5 → 5 |
| Q001 | E6 | UNKNOWN |  → leave | UNKNOWN | WRONG_SCOPE | 6 → 6 |
| Q025 | E1 | UNKNOWN | This policy defines → pay | UNKNOWN | SUPPORTING_CONTEXT | 1 → 1 |
| Q025 | E2 | VALID | This policy defines → pay | UNKNOWN | SUPPORTING_CONTEXT | 2 → 2 |
| Q025 | E3 | UNKNOWN |  → row | UNKNOWN | DIRECT_COMPONENT | 3 → 3 |
| Q025 | E4 | UNKNOWN |  → row | UNKNOWN | DIRECT_COMPONENT | 4 → 4 |
| Q025 | E5 | UNKNOWN | Requests → require | UNKNOWN | DIRECT_COMPONENT | 5 → 5 |
| Q025 | E6 | UNKNOWN | Requests → require | UNKNOWN | DIRECT_COMPONENT | 6 → 6 |
| Q034 | E1 | VALID | Employees → receive | UNKNOWN | WRONG_RELATION | 1 → 1 |
| Q034 | E2 | UNKNOWN | the earlier submission → pay | UNKNOWN | WRONG_RELATION | 2 → 2 |
| Q034 | E3 | UNKNOWN | Overtime compensation → apply | UNKNOWN | WRONG_RELATION | 3 → 3 |
| Q034 | E4 | UNKNOWN | Employees → receive | UNKNOWN | WRONG_RELATION | 4 → 4 |
| Q034 | E5 | VALID | The company → operate | SUBJECT_ONLY_MATCH | WRONG_RELATION | 5 → 5 |
| Q034 | E6 | UNKNOWN | The company → tolerate | UNKNOWN | WRONG_RELATION | 6 → 6 |

The frozen table text is not grammatical prose. Parsing it often produces row/leave/equality roots without an explicit subject, so the unchanged rule abstains. Human DIRECT_COMPONENT labels measure a valid contributor, not necessarily a complete single-unit answer. In Q001, less-than-one-year rows are explicitly marked scope-ambiguous for an employee of exactly one year, despite archived acceptance; no unsupported precision claim is made from that archive.

## N8 deep trace

Question — How many annual leave days can an employee donate to a colleague?

Anchor — employee → donate → days, to colleague, modal can. All six packed entitlement units are UNKNOWN on the evidence side. There is no donation-support statement in the frozen pack, so no true-positive donation example is available. One prose entitlement statement is parsed with aged as root and a receive predicate elsewhere; the conservative rule rejects its structural confidence, not its factual entitlement support. The existing grammatical donation-action probe already rejects entitlement. The parser adds question structure but no new safe evidence separation here.

## AR02 scanning component

The exact VALID component is When do code repositories get searched for exposed secrets,. Its anchor has subject repository, predicate search and target secret. E5 Repositories are scanned on every push and nightly across full history. yields a VALID evidence projection with subject repository and predicate scan. Search versus scan is a correct paraphrase that literal matching misses. E5’s frequency expressions are present in raw syntax, but an explicit frequency semantic check is still outside this anchor. SUBJECT_ONLY_MATCH therefore remains NO_DECISION, not NON_DIRECT.

Other security evidence is UNKNOWN because of imperatives, generic roots, coordination or subordinate predicates. The missing deployment-consequence component is not evaluated as if the scanning signal answered it. Component cached scores distinguish scanning support from whole-question support in JSON. E5 remains rank 5.

## Q010 retention/duration

The question has Atlas → retain → data with must and How long. The first five evidence units are structured retention rows and remain UNKNOWN. E6 Data is retained for as long as it is needed for the service or required by law, and no longer. has the correct retain root and passive subject Data, but subordinate needed/required structure makes its evidence projection UNKNOWN. Even if that structure were validated, Atlas-to-data passive alignment and duration sufficiency would require an additional design. No correct retention contributor is rejected; all remain in the original order.

## Q013 work permission

The question gives employee → work, away/from office, modal can. E3 Employees may work remotely up to 2 days per calendar week. is VALID with the same subject and predicate. Its remotely modifier expresses the target through a paraphrase rather than an explicit from-office complement. Target alignment remains UNKNOWN, so the pair is SUBJECT_ONLY_MATCH and not a complete direct match. The permission and two-days limit are not inferred from subject/verb equality alone. E3 remains rank 3.

## Existing probes and cached semantic support

| Case | Existing grammatical action probe | Parser contribution | Existing support comparison |
|---|---|---|---|
| N8 | can an employee donate to a colleague | Explicit counted object/recipient, but all evidence UNKNOWN | Existing action probe already rejects entitlement. |
| AR02_SCAN | No separate existing bounded action probe | Explicit repository/search anchor, scan paraphrase unresolved | Cached scanning-component support is distinct from the unsupported full question. |
| Q010 | No separate existing bounded action probe | Clean question anchor, evidence tables/passive clauses UNKNOWN | Existing semantic support retains correct frozen retention evidence; parser contributes no new direct match. |
| Q013 | No separate existing bounded action probe | Subject and work predicate agree, target paraphrase unresolved | Existing support accepts the remote-work contributor; no parser rejection is introduced. |
| Q001 | Quantified-action projection exists | Receive question parses; table evidence UNKNOWN | Archived accepted selection retained, with exact-one-year scope ambiguity disclosed. |
| Q025 | No separate bounded action probe | Differ question parses; one evidence projection is false-confident | Archived comparison behavior is not altered. |
| Q034 | No separate bounded action probe | Two unrelated evidence statements parse | Archived unsupported refusal is preserved. |

Cached semantic scores are not used to rescue uncertain syntax or convert SUBJECT_ONLY_MATCH into direct support. This preserves evidence-side paraphrases but provides no measurable ranking gain. The dependency is not justified for production by this experiment.

## Held-out evidence false confidence

Q025 E2 begins This policy defines paid annual leave entitlement…. The small model parses This policy defines as a noun-phrase subject and paid as root pay. It passes the frozen structural rule despite being materially wrong: defines should be the governing action and paid modifies leave. This is one false-confident evidence projection among five VALID evidence units. It does not become a false direct-relation match against the differ question, but demonstrates that the prior zero-error question-only observation does not transfer to evidence.

Q034 E1 employee → receive and E5 company → operate are structurally VALID but answer different compensation/working-model questions. No gym-payment evidence is present. The parser does not promote them. Q001 supplies no VALID evidence despite a clean receive question, exposing the table/flattened-text coverage problem on a supported held-out case.

## Coverage and precision

| Measurement | Result |
|---|---|
| primary_question_scopes | 4 |
| held_out_question_scopes | 3 |
| screened_archived_questions | 35 |
| question_valid_scopes | 7 |
| evidence_units | 42 |
| evidence_valid | 5 |
| evidence_unknown | 37 |
| direct_matches | 0 |
| subject_only_matches | 3 |
| unknown_classifications | 39 |
| evidence_false_confident_projections | 1 |
| false_confident_direct_relation_matches | 0 |
| correct_direct_contributors | 14 |
| correct_direct_contributors_not_direct | 14 |
| wrong_relation_units | 19 |
| wrong_relations_negatively_decided | 0 |
| ranking_changes | 0 |
| unknown_noninterference_cases | 13 |

Five of 42 evidence units are VALID (11.90%); 37/42 are UNKNOWN (88.10%). Zero complete direct matches makes direct-match precision undefined rather than 100%. The false-confident relation-match count is zero because no direct classifications were emitted, not because safety was demonstrated at useful coverage. One of five VALID evidence projections is wrong (20% on this tiny measured subset). Correct direct contributors missed as direct remain available and are not rejected.

## UNKNOWN non-interference

All 13 prior whole-question UNKNOWN cases were tested through an explicit early return. Original payload/pack/choice objects were returned by identity, and serialized before/after SHA-256 hashes match. That includes AR10, N1, Q014, AR04 and AR08. The sidecar returns UNKNOWN / NO_DECISION, with zero new score calls, rank changes or support decisions. The frozen whole-question AR02 also abstains; only its separately VALID scanning component is examined.

This is an offline layer non-interference check, not an end-to-end production regression. No parser adapter was installed. No production behavior change is claimed. All seven candidate scopes keep identical archived evidence order, and no existing supported answer loses support in the shadow simulation.

## Dependency cost and stopping decision

The isolated parser costs about 249 MiB installed including dependencies, with approximately 2.14 ms mean question parse latency in the previous measurement. Evidence parsing adds work per unit, and no safe new direct relation decision or rank improvement was demonstrated. Evidence-side structural uncertainty, one false-confident parse, and unresolved passive/nominal/paraphrase alignment block the offline candidate gate. The optional stronger production-state simulation is not promotion-eligible. No integration, package requirement change, Docker change, Llama, live regression, Arabic10, full suite or 35Q was warranted.

## Exact next recommendation

Do not integrate spaCy or change support/ranking. Conduct offline nominal/complement evidence projection design only if further work is desired, using the frozen table rows, passive retain/scan paraphrases, and the Q025 evidence false-confidence example as fixed controls. Require validated evidence attachment and paraphrase alignment before another verbal-anchor ranking experiment. Keep parser-UNKNOWN a no-decision fallback.
