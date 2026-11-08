# Row-scope and requested-property foundation audit

Overall conclusion **ROW_SCOPE_PROMISING_PROPERTY_SLOTS_WEAK**. Branch decision **STOP_TABLE_SUPPORT_OPTIMIZATION_BRANCH**. The two audits are kept separate. Narrow exact row labels and one numeric interval control work, but only 3/20 question slots are clean EXPLICIT surfaces and there are zero certified direct question-property/header matches. The task’s stop rule applies.

## Part A — frozen row-scope validation

Part A decision **ROW_SCOPE_GENERALIZES**, limited to the narrow exact-label mechanism demonstrated here. This does not establish general numeric/composite-row coverage. The prior row algorithm, including number-preserving normalization, was frozen before evaluating held-out data. It uses no property semantics or cell values. Source code is copied verbatim into an isolated function wrapper; no design change was made to obtain held-out successes.

Development controls are Q001, AR05 and AR08. Held-out row controls are existing Q004, Q008, Q023, AR09, N1 and Q014. The held-out rating question was not used to select or revise the row rule. These questions were visible in earlier unrelated audits, so this is held-out algorithm evaluation rather than an independent benchmark population. All rows/questions come from frozen selected table records, exact rendered-cell provenance, or explicit list condition labels.

### Row taxonomy and availability

| Type | Row contexts |
|---|---:|
| EXACT_LABEL | 0 |
| NUMERIC_INTERVAL | 6 |
| OPEN_INTERVAL | 4 |
| ORDINAL_CATEGORY | 4 |
| NAMED_CATEGORY | 5 |
| COMPOSITE_LABEL | 4 |
| UNKNOWN | 0 |

EXACT_LABEL describes the matching operation, while observed Senior/Exceptional labels are typed NAMED_CATEGORY and SEV2/Level bands ORDINAL_CATEGORY. The sample includes 23 row contexts, with duplicated schemas across different frozen questions counted as separate contexts. Monetary amounts are cells, not row-key monetary bands. The age-50 adjustment is prose, not an age-band row. No monetary-band or age-band test was fabricated, and neither is claimed validated.

The generic interval parser supports less-than bounds, inclusive N-to-M bounds and open-ended N-units-or-more bounds with explicit digit/unit preservation. Query extraction requires one unambiguous explicit number/unit in a supported grammatical form. Number words, multiple numeric roles, prefixed composite conditions and unsupported intervals abstain. It does not use similar-looking answer values.

### Numeric and category results

| Split | Case | Frozen query | Query-value trace | Expected row | Predicted row | Result |
|---|---|---|---|---|---|---|
| DEVELOPMENT | Q001 | How many annual leave days do employees of 1 year receive? | [{"query_number":1,"unit":"year","interval":{"lower":0,"upper":1,"upper_inclusive":false,"unit":"year"},"semantic_binding":"numeric row-scope diagnostic, not an entitlement inference"},{"query_number":1,"unit":"year","interval":{"lower":1,"upper":4,"upper_inclusive":true,"unit":"year"},"semantic_binding":"numeric row-scope diagnostic, not an entitlement inference"},{"query_number":1,"unit":"year","interval":{"lower":5,"upper":9,"upper_inclusive":true,"unit":"year"},"semantic_binding":"numeric row-scope diagnostic, not an entitlement inference"}] | 1 to 4 years | 1 to 4 years | CORRECT |
| DEVELOPMENT | AR05 | What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, and who will escalate the incident when? | No usable scalar scope; exact labels or abstention only | SEV2 | SEV2 | CORRECT |
| DEVELOPMENT | AR08 | What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, and does it subject to taxation and through which channel is it disbursed? | No usable scalar scope; exact labels or abstention only | Senior | Senior | CORRECT |
| HELD_OUT | Q004 | what is the exceptional rating expected distribution? | No usable scalar scope; exact labels or abstention only | Exceptional | Exceptional | CORRECT |
| HELD_OUT | Q008 | What learning and development budget is available to an employee? | No usable scalar scope; exact labels or abstention only | No single certified target | UNKNOWN | UNKNOWN |
| HELD_OUT | Q023 | What is the currently applicable annual leave entitlement? | No usable scalar scope; exact labels or abstention only | No single certified target | UNKNOWN | UNKNOWN |
| HELD_OUT | AR09 | According to the current annual leave policy, how many working days is an employee aged 50 or above entitled to complete from five to nine years of service, and what is the maximum carryover balance? | [{"surface":"from five to nine years of service","numeric_normalization":"UNKNOWN; number words not converted","age_surface":"aged 50 or above","binding":"age not used as service duration"}] | 5 to 9 years | UNKNOWN | UNKNOWN |
| HELD_OUT | N1 | If I am off sick for four days in a row, what proof do I need to provide? | No usable scalar scope; exact labels or abstention only | No single certified target | UNKNOWN | UNKNOWN |
| HELD_OUT | Q014 | At what point does an employee need proof from a doctor when absent due to illness? | No usable scalar scope; exact labels or abstention only | No single certified target | UNKNOWN | UNKNOWN |

Q001 maps one year to 1–4 years and excludes less-than-one-year / 5–9-year rows. Exact SEV2 and Senior labels reproduce the development results. Held-out Q004 selects Exceptional and excludes Strong/Solid/Developing. No semantic aliases or new category dictionary is used.

AR09 has the requested service range spelled five to nine and a separate age-50 phrase in the frozen translation. The rule does not convert number words and does not misbind the age number to years of service. It abstains. The translated age condition itself was not corrected. Q008 asks about budget without choosing a Level band; Q023 asks broad current entitlement; neither receives a falsely specific row. Medical-proof conditions are composite list labels and remain UNKNOWN. These abstentions limit coverage rather than proving broad generalization.

### Held-out metrics

| Split | Cases | Correct | Wrong | UNKNOWN | Explicit-target cases | False confident row matches | Excluded row contexts |
|---|---:|---:|---:|---:|---:|---:|---:|
| DEVELOPMENT | 3 | 3 | 0 | 0 | 3 | 0 | 2 |
| HELD_OUT | 6 | 1 | 0 | 5 | 2 | 0 | 3 |

Four scoped row predictions are correct with zero observed wrong or false-confident rows. Only one of six held-out cases obtains a single-row prediction; one of two held-out explicitly targeted cases succeeds. Numeric mechanics have only one positive development control. These observations support preserving the row-only diagnostic, not a production support feature.

## Part B — independent requested-property representation

Question slots are extracted before header data is passed to the representation stage. The extractor receives only the frozen component and full question text. It preserves entity/row context, requested surface, requested action surface when available, value-type candidates, quantity/timing markers, raw scope, compound parts, state and unresolved reasons. It does not read a ranked column, gold header, cell value or row prediction.

The normalized schema supports EXPLICIT, PARTIAL and UNKNOWN. EXPLICIT means a clear literal request surface, not complete semantic entailment. PARTIAL preserves a nominal/action clause when actor, predicate, scope or anaphora cannot be isolated. UNKNOWN retains the original component. Q001/N8 quantified forms retain both the annual-leave-days nominal and the auxiliary action clause, so the donate action is not replaced by entitlement vocabulary.

Compound splitting uses explicit comma/wh and conjunction/interrogative boundaries, preserving exact substrings. A bounded nominal coordination before apply can expose two property phrases. Ambiguous entity conjunctions or broad response requirements are not turned into complete semantic decompositions. No parser, LLM, ontology or synonym list is introduced.

### Requested-property inventory

| Case / component | Independent surface | Action surface | State | Unresolved context |
|---|---|---|---|---|
| N8 / 0 | annual leave days | can an employee donate to a colleague | PARTIAL | Nominal quantity and action retained; requested predicate is not safely isolated. |
| Q010 / 0 | How long must Atlas retain the relevant data | UNKNOWN | PARTIAL | Verb/subject/property roles not isolated by existing lightweight structure. |
| Q001 / 0 | annual leave days | do employees of 1 year receive | PARTIAL | Nominal quantity and action retained; requested predicate is not safely isolated. |
| Q025 / 0 | How does the current annual leave policy differ from the superseded version | UNKNOWN | PARTIAL | Predicate/nominal target unresolved; no candidate-dependent extraction. |
| AR10 / 0 | After data is deleted from the live system, will it disappear immediately from backups | UNKNOWN | PARTIAL | Predicate/nominal target unresolved; no candidate-dependent extraction.; Anaphoric subject or scope requires context resolution. |
| AR10 / 1 | retention period | UNKNOWN | EXPLICIT | Literal surface only |
| AR06 / 0 | maximum limit | UNKNOWN | PARTIAL | Modifier-only nominal does not resolve the requested action or all row targets. |
| AR06 / 1 | documents required | UNKNOWN | PARTIAL | Anaphoric subject or scope requires context resolution. |
| AR08 / 0 | value | UNKNOWN | EXPLICIT | Literal surface only |
| AR08 / 0 | when are its installments paid out | UNKNOWN | PARTIAL | Predicate/nominal target unresolved; no candidate-dependent extraction.; Anaphoric subject or scope requires context resolution. |
| AR08 / 1 | does it subject to taxation | UNKNOWN | PARTIAL | Predicate/nominal target unresolved; no candidate-dependent extraction.; Anaphoric subject or scope requires context resolution. |
| AR08 / 1 | through which channel is it disbursed | UNKNOWN | PARTIAL | Predicate/nominal target unresolved; no candidate-dependent extraction.; Anaphoric subject or scope requires context resolution. |
| Q021 / 0 | reimbursement limits | UNKNOWN | PARTIAL | Broad property phrase may cover multiple required properties. |
| Q021 / 0 | receipt requirements | UNKNOWN | PARTIAL | Broad property phrase may cover multiple required properties. |
| AR05 / 0 | targeted time | UNKNOWN | PARTIAL | Modifier-only nominal does not resolve the requested action or all row targets. |
| AR05 / 0 | update frequencies | UNKNOWN | EXPLICIT | Literal surface only |
| AR05 / 1 | who will escalate the incident when | UNKNOWN | PARTIAL | Predicate/nominal target unresolved; no candidate-dependent extraction. |
| Q012 / 0 | What determines the severity level of an incident | UNKNOWN | UNKNOWN | Literal surface only |
| Q020 / 0 | response requirements | UNKNOWN | PARTIAL | Broad property phrase may cover multiple required properties. |
| Q022 / 0 | compensation | UNKNOWN | PARTIAL | Broad property phrase may cover multiple required properties. |

The three EXPLICIT slots are retention period, value, and update frequencies. Value is itself generic and does not certify an amount relation or its target. Sixteen slots remain PARTIAL and one UNKNOWN. Saving the question verbatim is not counted as a clean requested-property extraction. Requested value types are intentionally incomplete where existing lightweight structure does not establish them.

### Compound decomposition

Measurement references assess whether requested surfaces were kept distinct. They never create runtime slots or supply header matches.

| Case / component | Surface decomposition measurement | Limitation |
|---|---|---|
| AR10 / 0 | UNRESOLVED | Persistence remains a full clause with unresolved it; slot is retained, not mapped to retention. |
| AR06 / 0 | UNRESOLVED | Two entity targets hotel/hospitality share maximum limit; row targets are not safely enumerated. |
| AR06 / 1 | PARTIAL | documents required retains proof surface, while each is unresolved. |
| AR08 / 0 | CORRECTLY_DECOMPOSED_SURFACES | Value and when-paid parts remain separate; its antecedent and payment predicate stay unresolved. |
| AR08 / 1 | PARTIAL | Tax and channel spans split, but pronoun and malformed translation prevent clean semantic slots. |
| Q021 / 0 | CORRECTLY_DECOMPOSED_SURFACES | Reimbursement limits and receipt requirements are separate nominal surfaces; meaning not matched to columns. |
| AR05 / 0 | CORRECTLY_DECOMPOSED_SURFACES | Acknowledgement-time and update-frequency questions split at explicit comma/wh boundary. |
| AR05 / 1 | PARTIAL | Who/when remain a joint actor/time clause without a resolved escalation property label. |
| Q020 / 0 | UNRESOLVED | Response requirements is one broad surface; ack/update/escalation targets are not derived. |
| Q022 / 0 | UNRESOLVED | Compensation covers overtime and on-call; no safe property breakdown. |

Three compound components expose correct separate surfaces (AR08 value/timing, AR05 acknowledgement/update, Q021 limits/receipts). That is not equivalent to resolving their semantic targets. Three remain partially decomposed, and four unresolved. No compound question is declared complete. Coreference, generic response requirements and multiple row targets still prevent a trustworthy required-property list.

## Independent header certificates

The header stage receives literal headers, their row-key/property role, explicit parenthetical markers and existing column_semantics hints. It does not inspect questions, ranked candidates or cell values. The original 24 headers are expanded with seven existing header-only labels from the held-out rating/learning-budget tables, for 31 total. These additional headers are not matched using a new question or new corpus fact.

EXPLICIT_KNOWN records a literal known grammatical relation or an existing semantic hint. A literal nominal plus required is retained directly. STRUCTURALLY_KNOWN certifies only role/unit structure, not full semantic meaning. Unhinted ordinary words are UNKNOWN, rather than automatically OPAQUE. In particular, existing metadata alone does not supply a richer machine-readable definition of Retention or Default retention. Human readability is not replaced by an invented dictionary.

Ppaidiat remains OPAQUE under the task’s explicitly supplied opaque-control constraint. No source metadata defines it, no spelling correction is attempted, and no neighboring payment values are read to supply meaning. This is an audit constraint, not a general runtime opacity detector, and that limitation is explicit.

| Header | Certificate | Justification |
|---|---|---|
| Ack target | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Allowance per week (EGP) | STRUCTURALLY_KNOWN | Literal property label plus explicit parenthetical unit/scope marker; no currency or policy interpretation. |
| Annual budget (EGP) | STRUCTURALLY_KNOWN | Literal property label plus explicit parenthetical unit/scope marker; no currency or policy interpretation. |
| Annual leave (working days) | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Approval | UNKNOWN | Literal property string exists, but no independent existing meaning definition or hint was found. |
| Backup type | STRUCTURALLY_KNOWN | Existing metadata identifies a row-key role only; semantic category meaning remains literal. |
| Bonus (EGP) | STRUCTURALLY_KNOWN | Literal property label plus explicit parenthetical unit/scope marker; no currency or policy interpretation. |
| Call-out payment | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Carry-over cap | UNKNOWN | Literal property string exists, but no independent existing meaning definition or hint was found. |
| Category | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Client-configurable minimum | UNKNOWN | Literal property string exists, but no independent existing meaning definition or hint was found. |
| Completed service | STRUCTURALLY_KNOWN | Existing metadata identifies a row-key role only; semantic category meaning remains literal. |
| Conference travel included | UNKNOWN | Literal property string exists, but no independent existing meaning definition or hint was found. |
| Data type | STRUCTURALLY_KNOWN | Existing metadata identifies a row-key role only; semantic category meaning remains literal. |
| Default retention | UNKNOWN | Literal property string exists, but no independent existing meaning definition or hint was found. |
| Definition | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Domestic (EGP) | STRUCTURALLY_KNOWN | Literal property label plus explicit parenthetical unit/scope marker; no currency or policy interpretation. |
| Escalation | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Expected distribution | UNKNOWN | Literal property string exists, but no independent existing meaning definition or hint was found. |
| International (USD) | STRUCTURALLY_KNOWN | Literal property label plus explicit parenthetical unit/scope marker; no currency or policy interpretation. |
| Level | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Meaning | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Ppaidiat | OPAQUE | User-specified opaque control; existing source metadata supplies no definition. No spelling correction or inferred payment meaning. |
| Rating | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Receipt required | EXPLICIT_KNOWN | Literal nominal plus required predicate, retained verbatim without mapping to another relation. |
| Retention | UNKNOWN | Literal property string exists, but no independent existing meaning definition or hint was found. |
| Role band | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Rotation | STRUCTURALLY_KNOWN | Existing metadata identifies a row-key role only; semantic category meaning remains literal. |
| Severity | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |
| Storage | UNKNOWN | Literal property string exists, but no independent existing meaning definition or hint was found. |
| Update cadence | EXPLICIT_KNOWN | Existing column_semantics hint plus literal header text; no stronger entailment is certified. |

Existing column_semantics hints are selection-purpose heuristics, not complete definitions or logical support proofs. This audit does not strengthen them into an entailment certificate. Structural parenthetical labels such as EGP/USD remain literal labels; no currency conversion or amount interpretation is performed.

## Question-to-header structural comparison

Only after both sides exist does the audit compare literal property surfaces with certified header strings. Exact strings are distinguished from token overlap and unresolved semantics. No semantic mismatch is inferred merely because words differ. Every comparison remains non-supporting unless a complete explicit request and independent header certificate agree.

| Alignment state | Count |
|---|---:|
| EXACT_PROPERTY_MATCH | 0 |
| PARTIAL_PROPERTY_MATCH | 0 |
| SEMANTIC_ALIGNMENT_REQUIRED | 47 |
| HEADER_OPAQUE | 4 |
| REQUEST_UNKNOWN | 1 |
| PROPERTY_MISMATCH | 0 |

There are zero certified direct matches. The 47 SEMANTIC_ALIGNMENT_REQUIRED labels mean only that no exact certified structural match was established; they do not assert that every pair is semantically compatible. Four comparisons touch the opaque header and one has an unresolved request. No model/scorer ranking was used to create meaning.

## Required cross-audit traces

### Q001

The independent row check selects 1–4 years using one year and excludes wrong service bands before considering any leave-day value. The question representation separately retains annual leave days and do employees of 1 year receive. The exact header Annual leave (working days) differs, so no property support is certified. Repeated 21-day values play no role.

### AR10

Row scope exposes the backup-type category. The retention component independently yields retention period, while Retention remains a distinct literal property header. Their partial lexical overlap requires semantic alignment, not an exact match. The first deletion component remains its own clause, including disappearance wording and unresolved it. It is not replaced by retention or purge timing.

The certified header inventory does not establish a deletion-persistence property. This produces UNKNOWN / NO_CERTIFIED_PROPERTY rather than a claimed semantic MISSING or a column winner. Different live-account and backup tables remain distinct in the source artifacts.

### AR06

The amount request retains maximum limit and the full hotel/hospitality context; it does not safely isolate two entity targets. Documentation retains documents required, with each unresolved. Receipt required has a literal explicit certificate, and domestic/international currency columns retain structural unit/scope labels. Documents versus Receipt still needs semantic alignment. Hotel, meals and missing hospitality are not collapsed.

### AR08

Value and when-paid are separate surfaces; tax and channel are also retained as distinct partial spans. Its/it and the malformed English remain unresolved. Senior row scope is independently named, but Ppaidiat stays opaque. Neither Bonus (EGP) nor the opaque field proves tax or payroll-channel representation. All negative components remain unpromoted.

### Q010

The request How long must Atlas retain the relevant data stays PARTIAL because the predicate/target is not cleanly isolated. Default retention and Client-configurable minimum remain different labels, with distinct default/minimum qualifiers. No top-ranked header is selected as the question’s meaning and no semantic MISSING is claimed.

## Coverage and false confidence

| Measurement | Result |
|---|---|
| Question components / slots | 16 / 20 |
| Slot EXPLICIT / PARTIAL / UNKNOWN | 3 / 16 / 1 |
| Headers EXPLICIT_KNOWN / STRUCTURALLY_KNOWN / OPAQUE / UNKNOWN | 13 / 9 / 1 / 8 |
| Certified direct property matches | 0 |
| False confident property matches | 0 emitted, at zero direct-match coverage |
| False confident row matches | 0 among 4 positive row predictions |
| Missing controls unpromoted | 3/3 |
| Semantic MISSING assertions | 0 |
| Compound surface decompositions correct / partial / unresolved | 3 / 3 / 4 |

Low false confidence at zero property emissions is not evidence of a useful property-support classifier. The weak positive coverage, incomplete compounds and lack of general header meaning certification fail the foundation success criteria. Part A’s narrow gains do not repair Part B.

## Branch stop and exact next recommendation

The required stopping condition is met: clean requested-property representation and certified compatibility remain too low coverage. Stop the table-support optimization branch. No additional threshold, parser, synonym or column-ranking experiment is recommended. The two audit outputs are retained as diagnostics rather than production logic.

All 160 accepted source/configuration/test hashes match. No production source, requirements, Docker, table extraction, prose, retrieval, translation, packing, selector, answerability, model, budget or support/ranking behavior changed. No scorer, parser model, Llama, Arabic10, full suite, 35Q or deployment was run.

Stop the table-support optimization branch and retain the accepted production baseline. Archive the bounded row-scope diagnostic and the independent surface/header inventories. Do not schedule another threshold, parser, synonym or column-ranking experiment from these findings. No production implementation is recommended.
