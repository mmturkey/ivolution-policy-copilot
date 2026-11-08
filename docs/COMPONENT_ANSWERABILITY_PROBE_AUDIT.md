# Component answerability probe audit

Decision **PARTIAL_SIGNAL_FOUND_NO_SAFE_PATCH**. Separability is **PARTIALLY_SEPARABLE**. Existing action probes reject donation entitlement, but AR10 has no predicate-isolating action probe and correct N1 proof already fails current semantic support. No tested combination preserves both paraphrase controls while rejecting the required wrong relations.

## Architecture and exact checks

The audit calls the existing functions without edits. All frozen inputs come from the prior eight-case relation audit. The archived experimental AR10 pack is a diagnostic input only. The replay ran 48 singleton windows and 19 union/raw-set configurations, using the existing cached cross-encoder offline. No Llama calls were made.

| Stage / function | Inputs and representation | Acceptance or checks |
|---|---|---|
| Before selection | Authority-filtered retrieved chunks, existing ranked pack and coverage plan | Existing authority/version handling and packing. Component answerability does not run before the ID selector. |
| question_components | Frozen translated question | Split explicit interrogatives at question marks/semicolons or and + interrogative. At most 8 components, otherwise retain whole query. |
| support_requirements | Each component | Keep full component. Add auxiliary action for how many/much clauses, or a bounded who + verb actor probe. No general predicate parser. |
| _context | Selected unit text plus source filename, section and selected title metadata | Headings give context only. Unselected chunk text is excluded. |
| topic_alignment_diagnostic | Question and selected units | Short explicit topic grammar with normalized singular forms, exact/structural anchors. Ambiguous compound syntax abstains. True means compatibility only. |
| explicit_mismatch / selection_is_relevant | Question components, units, available IDs | Membership equality, bounded actor/entity, approval, travel-scope and polarity vetoes. Topic False rejects. No positive support proof. |
| selection_answers_question | Selected singleton and same-document/version union windows | Tokenizer length limit. Compare contextual or text-only cross-encoder score against strongest of 3 content-free responses. No absolute cutoff. |
| absent-subject control | Component, selected window and context | Remove runs of at least 2 novel content words when topic guard does not positively match. Veto if masked-minus-context score exceeds context-minus-weakest-null score. Unknown extraction is not an explicit subject pass. |
| component aggregation | Accepted windows for full component and any action/actor probes | Intersect windows within a component, require nonempty support for every component. Different components may use different documents. No arbitrary cross-document joint window. |
| complete_selection | Raw selected IDs and frozen plan | After topic/relevance guards, add required curated representatives and all-members groups. Model refusal remains refusal. Then run component answerability on completed evidence. |
| extractive grounding | Selected verbatim statements, cited source evidence | Validate IDs/citations and source support. Grounding helpers compare lexical overlap (default 0.65), numbers, dates/units and negation, with optional configured semantic support. These check claim-to-source support, not question-predicate entailment. |

Component answerability contains no dedicated numeric/date/unit consistency test and no general polarity or predicate entailment score. Those safeguards reside in bounded relevance vetoes and claim grounding. The existing timing/payment helper has narrow relation patterns used for reservations, not a complete direct-answer relation ontology. Authority/version checks are upstream, while answerability windows keep comparison scopes separate. No metadata title is treated as an additional factual statement.

## Frozen set and probe table

Human classes label contribution to the requested component, not whether one unit answers the entire question. AR06 E1 is marked WRONG_SUBJECT for domestic versus requested international scope. PARTIAL_SUPPORT can be valid for one requested relation while the complete question remains unsupported. Subject abstention is shown as unknown. An absent predicate probe is unknown. Completion/value is not an independently exposed existing signal.

| Case | Unit | Human class | Subject probe | Predicate probe | Component support | Final existing support |
|---|---|---|---|---|---|---|
| AR02 | E1 | SUPPORTING_CONTEXT | None | None | [[0], [0]] | True |
| AR02 | E2 | WRONG_RELATION | None | None | [[0], []] | False |
| AR02 | E3 | WRONG_RELATION | None | None | [[0], []] | False |
| AR02 | E4 | WRONG_RELATION | None | None | [[], []] | False |
| AR02 | E5 | PARTIAL_SUPPORT | None | None | [[0], []] | False |
| AR02 | E6 | WRONG_RELATION | None | None | [[], []] | False |
| AR04 | E1 | WRONG_SUBJECT | None | None | [[0]] | True |
| AR04 | E2 | WRONG_SUBJECT | None | None | [[0]] | True |
| AR04 | E3 | WRONG_SUBJECT | None | None | [[0]] | True |
| AR04 | E4 | WRONG_SUBJECT | None | None | [[0]] | True |
| AR04 | E5 | WRONG_SUBJECT | None | None | [[0]] | True |
| AR04 | E6 | WRONG_SUBJECT | None | None | [[0]] | True |
| AR06 | E1 | WRONG_SUBJECT | None | None | [[0], []] | False |
| AR06 | E2 | PARTIAL_SUPPORT | None | None | [[0], []] | False |
| AR06 | E3 | PARTIAL_SUPPORT | None | None | [[0], []] | False |
| AR06 | E4 | PARTIAL_SUPPORT | None | None | [[0], []] | False |
| AR06 | E5 | WRONG_RELATION | None | None | [[0], []] | False |
| AR06 | E6 | WRONG_RELATION | None | None | [[0], []] | False |
| AR08 | E1 | PARTIAL_SUPPORT | None | None | [[0], []] | False |
| AR08 | E2 | PARTIAL_SUPPORT | None | None | [[0], []] | False |
| AR08 | E3 | SUPPORTING_CONTEXT | None | None | [[0], []] | False |
| AR08 | E4 | WRONG_RELATION | None | None | [[0], []] | False |
| AR08 | E5 | WRONG_RELATION | None | None | [[0], []] | False |
| AR08 | E6 | SUPPORTING_CONTEXT | None | None | [[0], []] | False |
| AR10 | E1 | DIRECT_SUPPORT | None | None | [[0], [0]] | True |
| AR10 | E2 | WRONG_RELATION | None | None | [[0], [0]] | True |
| AR10 | E3 | PARTIAL_SUPPORT | None | None | [[0], [0]] | True |
| AR10 | E4 | PARTIAL_SUPPORT | None | None | [[], [0]] | False |
| AR10 | E5 | PARTIAL_SUPPORT | None | None | [[], [0]] | False |
| AR10 | E6 | PARTIAL_SUPPORT | None | None | [[], [0]] | False |
| N1 | E1 | WRONG_RELATION | None | None | [[]] | False |
| N1 | E2 | WRONG_SUBJECT | None | None | [[]] | False |
| N1 | E3 | VALID_PARAPHRASE | None | None | [[]] | False |
| N1 | E4 | SUPPORTING_CONTEXT | None | None | [[]] | False |
| N1 | E5 | WRONG_RELATION | None | None | [[]] | False |
| N1 | E6 | WRONG_RELATION | None | None | [[]] | False |
| N8 | E1 | WRONG_RELATION | None | False | [[]] | False |
| N8 | E2 | WRONG_RELATION | None | False | [[]] | False |
| N8 | E3 | WRONG_RELATION | None | False | [[]] | False |
| N8 | E4 | WRONG_RELATION | None | False | [[]] | False |
| N8 | E5 | WRONG_RELATION | None | False | [[]] | False |
| N8 | E6 | WRONG_RELATION | None | False | [[]] | False |
| Q014 | E1 | WRONG_RELATION | None | None | [[0]] | True |
| Q014 | E2 | WRONG_RELATION | None | None | [[0]] | True |
| Q014 | E3 | SUPPORTING_CONTEXT | None | None | [[0]] | True |
| Q014 | E4 | VALID_PARAPHRASE | None | None | [[0]] | True |
| Q014 | E5 | PARTIAL_SUPPORT | None | None | [[0]] | True |
| Q014 | E6 | WRONG_RELATION | None | None | [[]] | False |

The final column is selection_answers_question for that singleton. It is distinct from end-to-end final answer status. Every per-window contextual, text-only, masked and null score, token-fit-generated probe and query/context string is in the JSON. Subject-control results and lexical Jaccard are also recorded.

## AR10 E1/E2 deep trace

Question — After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

E1 — Data removed from the live system persists in backups until those backups expire.

E2 — Table row: Data type = Deleted account data; Default retention = 30 days then purged; Client-configurable minimum = Not configurable

| Unit / component | Context score | Text-only score | Strongest null | Semantic margin | Subject control |
|---|---:|---:|---:|---:|---|
| E1 / 0 | 4.8249 | 6.6576 | -6.1369 | 12.7946 | True |
| E1 / 1 | -0.4318 | -4.3357 | -10.4950 | 10.0632 | True |
| E2 / 0 | -7.1769 | -5.1921 | -6.1369 | 0.9449 | True |
| E2 / 1 | 2.5851 | -0.2644 | -10.4950 | 13.0801 | True |

Both units pass all existing components. Component 0 is live-deletion persistence, component 1 is backup-type retention. E1 strongly supports component 0, whereas E2 beats its null by only 0.9449. Nevertheless, that suffices for the current relative test. For E2 the absent-subject control does not veto because removing missing terms improves the contextual score by less than its margin over the weakest null. E2 scores strongly on the retention component. No separate action is extracted from either AR10 component. This is missing predicate isolation combined with relevance-over-null acceptance and a permissive subject counterfactual, rather than a failure of source grounding. The score gap distinguishes examples numerically but does not establish a calibrated entailment threshold.

## Medical-proof controls

| Case / proof | Lexical Jaccard | Context score | Text-only score | Strongest null | Margin | Current support |
|---|---:|---:|---:|---:|---:|---|
| N1 / E3 | 0.0741 | -8.9364 | -8.9604 | -8.6276 | -0.3088 | False |

N1 query — If I am off sick for four days in a row, what proof do I need to provide?

N1 evidence — Absence of 3 or more consecutive days: a medical certificate from a licensed practitioner.

| Q014 / E4 | 0.0769 | -6.2639 | -5.2139 | -8.8280 | 3.6141 | True |

Q014 query — At what point does an employee need proof from a doctor when absent due to illness?

Q014 evidence — Absence of 3 or more consecutive days: a medical certificate from a licensed practitioner.

N1 and Q014 express the same medical-proof requirement through different wording. The topic extractor abstains for both. N1 has no masked-subject control and fails semantic support by 0.3088. Q014 beats its null by 3.6141 and its masked control passes. The current signals therefore do not reliably preserve the N1 paraphrase even before any tightening. Numeric words such as four versus 3 are interpreted only by the semantic scorer here, without a dedicated threshold-entailment calculation.

## Three axes and simulated rules

Explicit topic compatibility, absent-subject control, extracted action support, and whole-component semantic margins were evaluated separately. Predicate is available only when the existing grammatical action extraction produces an extra probe. Completion is unavailable as a separate signal. Whole-component support cannot honestly be relabelled as an independent completion score. Strict B/C treat unknown axes as unavailable and fail closed. A uses the existing counterfactual guard as subject compatibility. D/E are score-only sensitivity experiments, not calibrated runtime proposals.

| Rule | Wrong relations rejected | Direct retained | Paraphrases retained | Valid direct/paraphrase rejected | Partial contributors retained |
|---|---:|---:|---:|---:|---:|
| A_subject_control_AND_current | 18/21 | 1/1 | 1/2 | 1 | 2 |
| B_explicit_subject_AND_action | 21/21 | 0/1 | 0/2 | 3 | 0 |
| C_subject_action_completion | 21/21 | 0/1 | 0/2 | 3 | 0 |
| D_action_OR_positive_semantic_margin | 18/21 | 1/1 | 1/2 | 1 | 2 |
| E_action_OR_margin_above_1 | 19/21 | 1/1 | 1/2 | 1 | 1 |
| E_action_OR_margin_above_3 | 19/21 | 1/1 | 1/2 | 1 | 0 |
| E_action_OR_margin_above_5 | 19/21 | 1/1 | 0/2 | 2 | 0 |

No positive margin cutoff can preserve N1 at -0.3088 while rejecting AR10 E2 at +0.9449 under the same component-margin rule. N8 benefits from its additional donation-action probe, but importing that pass/fail into other cases without an extracted predicate yields unknown. Strict subject AND predicate rejects every correct control because the topic grammar abstains. The tested rules cannot safely label AR10 E1 and both medical paraphrases DIRECT while making E2 non-direct.

## Multi-unit support

| Case / selected set | Current support | Component accepted windows |
|---|---|---|
| AR02 / ALL | True | [[0, 1, 2, 4, 6], [0]] |
| AR02 / RAW | False | [[0], []] |
| AR04 / ALL | True | [[0, 1, 2, 3, 4, 5, 6]] |
| AR04 / RAW | True | [[0]] |
| AR06 / ALL | False | [[0, 1, 2, 3, 4, 5, 6], []] |
| AR06 / RAW | False | [[0, 1, 2, 3], []] |
| AR08 / ALL | False | [[0, 1, 2, 3, 4, 5, 6], []] |
| AR08 / RAW | False | [[0, 1, 2, 3], []] |
| AR10 / ALL | True | [[0, 1, 2, 6], [0, 1, 2, 3, 4, 5, 6, 7]] |
| AR10 / RAW | True | [[0], [0]] |
| AR10 / WITHOUT_E1 | True | [[0, 1], [0, 1, 2, 3, 4, 5]] |
| AR10 / DIRECT_UNION | True | [[0, 1], [0, 1, 2, 3, 4, 5]] |
| AR10 / E1_E2 | True | [[0, 1, 2], [0, 1, 2]] |
| N1 / ALL | True | [[6]] |
| N1 / RAW | False | [[]] |
| N8 / ALL | False | [[]] |
| N8 / RAW | False | [[]] |
| Q014 / ALL | True | [[0, 1, 2, 3, 4, 6]] |
| Q014 / RAW | True | [[0]] |

Windows are zero-based singleton windows followed by each same-document/version union, in selected order. N1 passes only in a same-document union with other sick-leave context, at margin +0.1758, while the direct proof alone fails. Thus complementary windows already exist and matter. This is evidence of context-sensitive scoring, not a reason to promote unrelated context as direct proof. AR06 and AR08 remain unsupported even with all units because required hospitality and tax/payroll information is absent. AR10 passes both with the valid direct union and without E1. A union alone therefore does not solve predicate confusion. AR02 all-units passes despite an absent deployment consequence, exposing another false positive. AR04 all units and its unrelated raw selection also pass.

## Runtime-safe recommendation and stopping gates

The existing probes show partial separation, especially donation-action support, but no narrow existing-signal rule passes the required paraphrase and wrong-relation controls. No production patch or synthetic implementation tests were warranted. No Llama, live regression, Arabic10 generation, full suite or 35Q was run. All 160 accepted source/configuration/test hashes match. Retrieval, translation, six-unit packing, model, selector prompts, accepted timing/payment binding and Q030 retain their accepted state.

## Exact next recommendation

Audit the existing cross-encoder control calibration and grammatical component/action projection offline. Use frozen N1/Q014 wording and AR10 E1/E2 windows to test whether predicate-sensitive counterfactuals can preserve medical-proof paraphrases. Keep action-probe absence explicit. Do not tune a universal score cutoff to these examples. Require additional frozen correct controls before a production candidate.
