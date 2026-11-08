# Evidence projection structure-first audit

Decision **TABLE_ONLY_GAIN**. Existing metadata reliably binds table keys, distinct column properties and values. It also recovers flattened cells without dependency parsing. Modal and colon-list structures preserve some useful prose/list fields, but passive and complex-prose semantics remain unvalidated. No support or ranking logic was changed.

## Frozen evidence set

Audited 84 packed evidence units across 14 case scopes. The original 42 units from N8, Q010, Q013, AR02_SCAN, Q001, Q025 and Q034 are retained unchanged for comparison. Added frozen AR10, AR06, AR08, N1, Q014, Q021 and AR05 packs cover backup/deletion, hotel receipts, bonus/tax/payroll, medical proof and further table/list forms. AR10 uses the archived experimental pack only as diagnostic input. No new question, evidence, translation or retrieval was created.

## Representation inventory

| Form | Units |
|---|---:|
| STRUCTURED_TABLE_ROW | 26 |
| TABLE_CELL | 13 |
| FLATTENED_TABLE_ROW | 0 |
| PROSE_SENTENCE | 8 |
| MULTI_CLAUSE_PROSE | 23 |
| LIST_ITEM | 14 |
| OTHER | 0 |

SECTION_HEADING_PLUS_TEXT and DUPLICATE_ALTERNATIVE_REPRESENTATION are secondary tags. A flattened row with structured row metadata is classified STRUCTURED_TABLE_ROW. Cells are recognized only by exact full-string rendering against a unique parent table coordinate. No fuzzy matching is used. Original document, pages, section, chunk, row/column IDs, text, metadata and current E-ID are recorded per unit in JSON.

## Normalized evidence frame

Each offline frame contains subject, relation, value, object_or_target, scope, conditions, exceptions, time_or_frequency, authority, source_structure, confidence_state and verbatim qualifiers. Unknown fields stay null or explicitly untyped. EXPLICIT means a metadata field was copied. DERIVED means a deterministic boundary/rendering relationship was used. These states do not establish answerability or a semantic relation label.

All raw selected text is retained as qualifiers_verbatim. Parent chunk text is not mined for additional facts. Original full-row metadata is stored for provenance, but fields absent from the selected projection remain unselected metadata and cannot support an answer. Table-neighbor context is preserved without reclassifying columns as conditions or scope unless explicitly understood. Opaque column names remain opaque.

## Table extraction and validation

For a selected structured row, the first explicit header/value pair is its key and each remaining header becomes a separate property frame. Every frame retains all selected neighboring columns. This avoids collapsing amount, retention, storage, receipt requirements and other distinct targets. Each emitted value was checked against its exact source record. All 26 selected rows have complete physical field binding.

Thirteen flattened cells exactly match one keyed cell rendering in the same chunk metadata. Their full text must match row key, header and value, including qualified text. They recover a parent coordinate without creating new evidence. All 39 metadata-table units retain safe bindings. Duplicate alternatives are tagged only by shared proven table/row coordinates; no pack deduplication or representative substitution occurs.

AR10 keeps the two projected backup rows with their Storage fields. Frequency exists in original_row_record metadata but was not in the selected projection, so it is not emitted as a new supported assertion. Deletion-persistence E1 remains unparsed prose. The default-retention row for deleted-account data remains distinct from the backup Retention column. No relation is merged because two values share a time unit.

## Passive and simple prose normalization

Six narrow surface matches identify a subject candidate, auxiliary, possible participle and untouched complement. They preserve is retained / are scanned rather than inventing an active agent or a normalized retention ontology. A suffix such as -ed/-en cannot certify passive voice versus an adjective, so all six are AMBIGUOUS for semantic projection. Nested needed/required, conditions, exceptions and coordination stay bundled as verbatim qualifiers. Zero passive candidates are promoted to semantically validated frames.

One modal clause, Q013 E3, safely isolates Employees / may / work and the full remotely up to 2 days per calendar week complement. The complement occupies an untyped postverbal-context slot. The experiment does not equate remotely with away from the office or claim the whole complement is a location. Existing temporal-marker patterns are reused only to preserve surface spans. They are not evidence that a requested timing relation is answered.

Unrecognized active or complex prose retains text plus parent heading and UNKNOWN relation fields. No new model, parser, broad synonym list or noun ontology was introduced. No morphological stemmer was added: retain, retained and Retention remain distinct surface strings.

## List and complement handling

All 14 list items retain item text and parent heading. Four colon-labelled items expose an exact condition/value boundary. N1 E3 and Q014 E4 retain Absence of 3 or more consecutive days as the label and a medical certificate from a licensed practitioner as the value. Q014 also retains its greater-than-15-day referral and 1–2-day self-certification clauses. Source complements after from are retained verbatim where present, without assuming every from phrase is a provider relation.

These frames are EXPLICIT_PARTIAL: the human reader can identify documentation, provider and condition, but the runtime design does not create a semantic documentation predicate from those words. List context alone is not a subject/action proposition. Complex clauses are not split when subject sharing, pronouns or condition scope would need inference.

## Q025 false-confidence guard

The previous parser misread This policy defines paid annual leave entitlement… as a pay action. The new surface design has neither an auxiliary-led passive match nor a modal match for this active sentence, so it abstains. Both policy-definition prose units remain UNKNOWN with original text intact. No pay relation is emitted. This eliminates that false-confidence example through abstention, not through a newly proven active-verb extractor. Version-specific table frames remain physically structured with their authority metadata preserved.

## AR02 scanning/search trace

E5 Repositories are scanned on every push and nightly across full history. preserves repository, are scanned and the complete event/frequency complement. Existing frequency-pattern matching recognizes every; nightly remains in the full raw complement even though the reused pattern does not label it. Exposed secrets is not added as an evidence target from the document title.

The question’s search and evidence’s scanned are different surface labels. Human measurement marks the action paraphrase and compatible repository structure, while missing target detail and passive validation remain unresolved. The trace is STRUCTURALLY_ALIGNED_SEMANTIC_PARAPHRASE_REQUIRED as a measurement description, not a runtime direct-support decision.

## Q010 retention trace

Each of five selected retention rows now yields a Data type key, a Default retention value, and its Client-configurable minimum as a distinct property/context field. These are copied from metadata rather than treating Table row prose as a grammatical sentence. Q010 E6 retains the Data / is retained surface candidate and the entire as long as needed / required by law / no longer complement. It remains AMBIGUOUS. Retain↔Retention is a morphological/semantic alignment question left for a later clean-frame experiment. Duration and exception support are not inferred from a matched stem.

## Q013 remote-work trace

The modal surface pattern isolates employee, work, may and the unmodified complement. The question’s away/from office and the evidence’s remotely are retained as postverbal context. They can occupy the same structural comparison slot, but no lexical synonym or target equivalence rule is created. Other remote-work obligations stay UNKNOWN or raw context.

## AR06 / AR08 trace

AR06 reconstructs hotel/meal row keys with Domestic (EGP), International (USD) and Receipt required values. Headers preserve the currency/location scope directly. Missing client-hospitality evidence is not supplied by adjacent meals. AR08 reconstructs Senior → Bonus (EGP) → 20,000 and the exact Ppaidiat column containing installment text. The misspelled header is not silently corrected or interpreted as a trusted payment predicate. Tax/payroll support remains absent from the selected pack.

## Coverage and false-confidence measurements

Quality labels are unit-level, and physical completeness is relative to the selected source structure rather than question completeness. A row may yield multiple property frames. Human frame review found no emitted false-confident structural binding; this is a small frozen-set measurement, not a general reliability guarantee. Passive candidates are explicitly ambiguous and opaque header meaning is unresolved.

| Measurement | Result |
|---|---|
| total_units | 84 |
| case_scopes | 14 |
| complete_selected_structures | 26 |
| structurally_derived | 14 |
| partial | 14 |
| ambiguous | 6 |
| unknown | 24 |
| false_confident | 0 |
| safe_field_anchors | 44 |
| structured_rows | 26 |
| flattened_cells_recovered | 13 |
| metadata_table_units | 39 |
| metadata_table_coverage | 1.0 |
| list_units | 14 |
| list_condition_value_bindings | 4 |
| passive_candidates | 6 |
| passive_semantically_validated | 0 |
| modal_surface_bindings | 1 |
| baseline_total | 42 |
| baseline_parser_valid | 5 |
| baseline_safe_field_bindings | 17 |
| previously_unknown_recovered | 16 |
| q025_previous_false_confidence_now_unknown | True |

On the identical 42-unit baseline, safe field binding rises from the parser’s 5/42 VALID syntactic projections (11.90%) to 17/42 physical/slot bindings (40.48%). Sixteen of the previous 37 UNKNOWN units gain safe field bindings; one previous parser-VALID unit overlaps the new safe-binding set. These are different metrics: physical table bindings do not prove verbal entailment, and the new design does not preserve the parser’s unsafe Q025 claim. The expanded set has 44/84 safe anchors (52.38%), comprising 39 metadata-table units, four condition/value list items and one modal clause.

Of 31 prose units, one has a safe modal binding (3.23%); six are ambiguous passive candidates and 24 remain UNKNOWN. Four of 14 lists have safe condition/value boundaries (28.57%); all lists retain their parent heading and text. Table coverage is 39/39 (100%) among metadata-backed table units. These figures favor a table-focused design rather than a general prose subsystem.

## Question-to-frame alignment — measurement only

| Case | Question relation | Evidence relation/surface | Exact match? | Human equivalence / remaining gap |
|---|---|---|---|---|
| AR02_SCAN | search for exposed secrets | are scanned, repository/frequency complement | No | Human action paraphrase; evidence target and passive validation remain partial. |
| Q010 | retain data for duration | Default retention; is retained | No | Retain/retention morphology and duration mapping remain unresolved. |
| Q013 | work away/from office | may work remotely | Work matches; location does not | Human location paraphrase; no synonym rule. |
| AR10 | deletion persistence plus backup retention | backup Retention rows; default account retention | Retention header partly matches | Backup retention is a component; account purge does not establish persistence. |
| AR06 | amount and documentation | currency columns; Receipt required | Partial surface overlap | Physical fields clear; hospitality component absent. |
| AR08 | amount, payment, tax/payroll | Bonus (EGP); opaque Ppaidiat | Partial | Tax/payroll absent, opaque header meaning unresolved. |
| N1 / Q014 | proof from doctor / illness threshold | certificate from licensed practitioner; absence label | No exact relation | Valid human paraphrase; provider and condition retained, semantic label unassigned. |
| Q025 | policy difference | versioned table fields; policy prose UNKNOWN | No | Comparison requires scope/version alignment beyond field binding. |

The JSON assigns every unit one structural alignment measurement label. Structural mismatch is a human-target annotation, never an automated negative support decision. No support/ranking consumes these labels. No complete STRUCTURAL_DIRECT_MATCH is claimed for a whole compound question. The table gains expose reliable properties for comparison; lexical/semantic alignment and missing-component failures remain separate.

## Structural versus semantic failure split

Metadata-backed rows and exact flattened cells solve a structural extraction problem cheaply. Active prose, passive validation, condition inheritance and pronouns still have structural gaps. Search/scan, remotely/away, retain/Retention and certificate/proof are semantic or morphological alignment gaps after surface fields are retained. Missing hospitality, tax/payroll and live-deletion persistence are evidence/completeness gaps that normalization cannot repair.

## Production feasibility and stopping decision

Existing metadata and simple lossless transformations supply the useful gains. Table row binding and exact cell-coordinate recovery need no NLP dependency. List colon boundaries and one modal pattern are simple deterministic transforms. General passive validation and complex-clause splitting still need validated syntax/semantics. No ontology was added. The proof that a value came from a cell is stronger than a prose parse, but question-to-column support is a separate gate.

No production source/schema, requirements, Docker, evidence budget, selector, answerability, ranking or support logic was modified. No parser, embedding, cross-encoder, Llama or other model was called. All 160 accepted source/configuration/test hashes match. No live regression, Arabic10, full suite or 35Q was warranted.

## Exact next recommendation

Design a small table-specific production candidate using only existing row-key/header/cell provenance and lossless selected-row context, with no NLP dependency or prose-path change. Before proposing support/ranking effects, test question-to-column alignment offline on clean frozen table frames with the existing semantic scorer, preserving UNKNOWN for scope, opaque headers and missing components. Do not generalize passive or complex prose from this audit; do not perform that next experiment in this task.
