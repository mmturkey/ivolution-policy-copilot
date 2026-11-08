# Predicate control grammar validation audit

Decision **RUNTIME_SIGNALS_INSUFFICIENT**. Existing runtime signals can identify some broken templates but cannot certify grammatical validity and predicate neutralization. Zero predicate-neutral controls are approved for score interpretation. All unusable controls yield UNKNOWN relation evidence, with no change to evidence support.

## Frozen set and scope

Used all 16 frozen cases from the preceding audit, with their exact saved components and masks. There are 20 distinct components and 40 predicate/subject controls, reused across 182 cached component/window score records. No new question, retrieval, translation, packing, cross-encoder or Llama call was needed. No control was rewritten to improve its score.

## Projection taxonomy and validity criteria

EXPLICIT_VERBAL, NOMINAL_RELATION, AUXILIARY_OR_MODAL, COPULAR_PROPERTY, HOW_MANY_HOW_MUCH, WHO_VERB, PASSIVE, MULTI_PREDICATE, AMBIGUOUS and ABSENT form the audit taxonomy. The existing implementation derives only bounded quantified-action and who-verb probes. N8 has an existing action probe; the other components have no independent extracted action. Source-span annotations from the previous audit are explicitly analyst annotations rather than detected runtime subjects or predicates.

A valid predicate-neutral comparison must remain a meaningful query, retain subject, polarity, modality and requested quantity/type, isolate the intended relation, and avoid residual or replacement relations. A valid subject mask intentionally neutralizes its subject, but must preserve the predicate and query structure. A retained wh-word or modal alone does not establish either condition. A control may be grammatical yet semantically invalid as a neutral comparison.

Human validity labels are measurement-only. INVALID control validity never means INVALID evidence. Surface-check INVALID and UNKNOWN both produce UNKNOWN relation evidence. Scores are neither zero-filled nor converted into negative support.

## Full projected-control inventory

| Case / component | Action taxonomy | Human predicate validity | Human subject validity | Existing action state |
|---|---|---|---|---|
| AR02 / 0 | PASSIVE | INVALID_GRAMMAR | INVALID_SUBJECT_LOSS | ACTION_PROBE_ABSENT |
| AR02 / 1 | NOMINAL_RELATION | INVALID_RELATION_SHIFT | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| AR04 / 0 | MULTI_PREDICATE | INVALID_GRAMMAR | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| AR06 / 0 | NOMINAL_RELATION | INVALID_GRAMMAR | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| AR06 / 1 | PASSIVE | INVALID_RESIDUAL_PREDICATE | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| AR08 / 0 | MULTI_PREDICATE | INVALID_GRAMMAR | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| AR08 / 1 | MULTI_PREDICATE | NO_PROJECTION | NO_PROJECTION | ACTION_PROBE_ABSENT |
| AR10 / 0 | MULTI_PREDICATE | INVALID_GRAMMAR | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| AR10 / 1 | COPULAR_PROPERTY | INVALID_GRAMMAR | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| N1 / 0 | NOMINAL_RELATION | AMBIGUOUS | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| N8 / 0 | HOW_MANY_HOW_MUCH | INVALID_GRAMMAR | AMBIGUOUS | ACTION_PROBE_AVAILABLE |
| Q014 / 0 | NOMINAL_RELATION | INVALID_GRAMMAR | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| Q006 / 0 | COPULAR_PROPERTY | PARTIALLY_VALID | PARTIALLY_VALID | ACTION_PROBE_ABSENT |
| Q008 / 0 | NOMINAL_RELATION | INVALID_RELATION_SHIFT | VALID | ACTION_PROBE_ABSENT |
| Q010 / 0 | AUXILIARY_OR_MODAL | INVALID_GRAMMAR | INVALID_SUBJECT_LOSS | ACTION_PROBE_ABSENT |
| Q011 / 0 | PASSIVE | INVALID_RELATION_SHIFT | INVALID_SUBJECT_LOSS | ACTION_PROBE_ABSENT |
| Q013 / 0 | AUXILIARY_OR_MODAL | INVALID_GRAMMAR | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| Q015 / 0 | NOMINAL_RELATION | INVALID_RESIDUAL_PREDICATE | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| Q021 / 0 | MULTI_PREDICATE | AMBIGUOUS | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |
| Q024 / 0 | NOMINAL_RELATION | INVALID_GRAMMAR | INVALID_GRAMMAR | ACTION_PROBE_ABSENT |

### AR02 component 0

Original — When do code repositories get searched for exposed secrets,

Annotated subject — code repositories

Annotated predicate — get searched

Predicate control / residual text — When do code repositories for exposed secrets,

Subject control / residual text — When do get searched for exposed secrets,

Auxiliary do has lost the lexical/passive predicate. Subject mask removes the grammatical subject.

### AR02 component 1

Original — what impact does the confirmed data breach have on the publication path

Annotated subject — confirmed data breach

Annotated predicate — impact

Predicate control / residual text — what does the confirmed data breach have on the publication path

Subject control / residual text — what impact does the have on the publication path

Removing impact leaves a vague have-on construction. Subject mask leaves the determiner without its noun.

### AR04 component 0

Original — What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year

Annotated subject — work from abroad

Annotated predicate — maximum allowed duration

Predicate control / residual text — What is the I can take off to complete my work from abroad and still be eligible for it within a year

Subject control / residual text — What is the maximum allowed duration I can take off to complete my and still be eligible for it within a year

Copular determiner lacks a complement; work, eligibility and timing remain. Subject mask leaves my without a noun.

### AR06 component 0

Original — What is the maximum limit of hotel accommodation per night and customer hospitality per person,

Annotated subject — hotel accommodation

Annotated predicate — maximum limit

Predicate control / residual text — What is the of hotel accommodation per night and customer hospitality per person,

Subject control / residual text — What is the maximum limit of per night and customer hospitality per person,

Removing maximum limit leaves the of. Removing hotel accommodation leaves of per night.

### AR06 component 1

Original — what documents are required for each

Annotated subject — each

Annotated predicate — documents

Predicate control / residual text — what are required for each

Subject control / residual text — what documents are required for

Required remains after documents is removed. Each is an unresolved anaphor; removing it leaves for without its object.

### AR08 component 0

Original — What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out,

Annotated subject — referral bonus

Annotated predicate — value

Predicate control / residual text — What is the of a referral bonus for a candidate selected for a Senior position, when are its installments paid out,

Subject control / residual text — What is the value of a for a candidate selected for a Senior position, when are its installments paid out,

Amount and installment timing remain in one component. Removing value breaks the of. Removing referral bonus leaves of a for.

### AR08 component 1

Original — does it subject to taxation and through which channel is it disbursed

Annotated subject — None

Annotated predicate — None

Predicate control / residual text — None

Subject control / residual text — None

No annotated span matched this component. Taxation and disbursement remain unprojected; the original translation is already nonstandard.

### AR10 component 0

Original — After data is deleted from the live system, will it disappear immediately from backups,

Annotated subject — backups

Annotated predicate — disappear immediately

Predicate control / residual text — After data is deleted from the live system, will it from backups,

Subject control / residual text — After data is deleted from the live system, will it disappear immediately from ,

Will it lacks a lexical verb; deleted from the live system still carries a deletion relation. Subject mask leaves from without an object.

### AR10 component 1

Original — what is the retention period for each type of backup

Annotated subject — backup

Annotated predicate — retention period

Predicate control / residual text — what is the for each type of backup

Subject control / residual text — what is the retention period for each type of

The retained article needs a nominal complement; subject mask leaves type of without a complement.

### N1 component 0

Original — If I am off sick for four days in a row, what proof do I need to provide

Annotated subject — off sick

Annotated predicate — proof

Predicate control / residual text — If I am off sick for four days in a row, what do I need to provide

Subject control / residual text — If I am for four days in a row, what proof do I need to provide

The predicate mask is grammatical but broadens proof to something to provide. Need to provide remains. It does not establish a relation-neutral control. Subject mask breaks the sick-for condition.

### N8 component 0

Original — How many annual leave days can an employee donate to a colleague

Annotated subject — annual leave days

Annotated predicate — donate

Predicate control / residual text — How many annual leave days can an employee to a colleague

Subject control / residual text — How many can an employee donate to a colleague

Removing donate strands a modal without a verb. Subject mask removes the counted noun, while donate remains.

### Q014 component 0

Original — At what point does an employee need proof from a doctor when absent due to illness

Annotated subject — illness

Annotated predicate — proof

Predicate control / residual text — At what point does an employee need from a doctor when absent due to illness

Subject control / residual text — At what point does an employee need proof from a doctor when absent due to

Need loses its direct object in a when/at-what-point question. Doctor and absent due to illness still carry medical context. Subject mask strands due to.

### Q006 component 0

Original — What is the standard probation period for a new employee

Annotated subject — probation

Annotated predicate — period

Predicate control / residual text — What is the standard probation for a new employee

Subject control / residual text — What is the standard period for a new employee

Standard probation can be read elliptically, but probation retains the duration topic. Standard period is grammatical but underspecified after losing probation.

### Q008 component 0

Original — What learning and development budget is available to an employee

Annotated subject — learning and development

Annotated predicate — budget

Predicate control / residual text — What learning and development is available to an employee

Subject control / residual text — What budget is available to an employee

Removing budget changes an amount/resource request into availability of learning and development. The subject control What budget is available to an employee is grammatical and retains the budget/availability predicate.

### Q010 component 0

Original — How long must Atlas retain the relevant data

Annotated subject — Atlas

Annotated predicate — retain

Predicate control / residual text — How long must Atlas the relevant data

Subject control / residual text — How long must retain the relevant data

Must loses its lexical verb in the predicate mask. Subject mask removes Atlas, leaving no subject.

### Q011 component 0

Original — How frequently are database backups required

Annotated subject — database backups

Annotated predicate — frequently

Predicate control / residual text — How are database backups required

Subject control / residual text — How frequently are required

How rather than how frequently asks manner rather than frequency. Subject mask leaves are required without a subject.

### Q013 component 0

Original — Under what circumstances can an employee work away from the office

Annotated subject — work away from the office

Annotated predicate — circumstances

Predicate control / residual text — Under what can an employee work away from the office

Subject control / residual text — Under what circumstances can an employee

Under what lacks its requested nominal complement; work away remains. Subject mask removes the work predicate along with location, leaving can an employee.

### Q015 component 0

Original — What conditions must an employee meet to qualify for an employee referral bonus

Annotated subject — employee referral bonus

Annotated predicate — conditions

Predicate control / residual text — What must an employee meet to qualify for an employee referral bonus

Subject control / residual text — What conditions must an employee meet to qualify for an

Qualify for bonus remains after conditions is removed. The subject mask leaves for an without a nominal object.

### Q021 component 0

Original — What reimbursement limits and receipt requirements apply to the listed expense categories

Annotated subject — expense categories

Annotated predicate — reimbursement limits and receipt requirements

Predicate control / residual text — What apply to the listed expense categories

Subject control / residual text — What reimbursement limits and receipt requirements apply to the listed

Removing limits and receipt requirements leaves an underspecified what apply construction; both predicate targets were removed together. Subject mask leaves listed without a noun.

### Q024 component 0

Original — What remote-work rules apply specifically to employees in the Engineering Department

Annotated subject — Engineering Department

Annotated predicate — rules

Predicate control / residual text — What remote-work apply specifically to employees in the Engineering Department

Subject control / residual text — What remote-work rules apply specifically to employees in the

Remote-work becomes a stranded modifier after rules is removed. Subject mask leaves employees in the without its noun.

## AR10 deep trace

Deletion component — After data is deleted from the live system, will it disappear immediately from backups,

Subject annotation is backups, while the predicate annotation is disappear immediately. The predicate control becomes After data is deleted from the live system, will it from backups,. Will it lacks its verb, and the initial deletion clause still carries relation information. Backup context remains. The subject mask strands from without an object. Neither is a trustworthy neutral comparison. The retention component loses its nominal complement in what is the for each type of backup.

The previous E1 negative gain and E2 positive gain compare relevance scores against an ungrammatical, incompletely neutralized string. They cannot be interpreted as predicate support or evidence against E1. The validity filter removes that interpretation rather than repairing the original answer-selection error. No AR10-specific runtime test was added.

## N1 / Q014 paraphrase safety

N1 removes the nominal proof from what proof do I need to provide. The result is grammatical, but broadens the request to an unspecified item to provide while retaining the need/provide relation and illness condition. Its neutrality is AMBIGUOUS. Q014 removes the object of need from an at-what-point question, leaving need from a doctor, an incomplete construction. Doctor and medical context remain. Both predicate controls are unusable for relation scoring.

These findings concern the control strings, not the validity of medical-proof evidence. N1/Q014 evidence remains valid as a human paraphrase control. A same-document union changes the evidence window, not query grammar, so it cannot repair an invalid or ambiguous projected question. All N1 singleton and union gains are withheld from acceptance interpretation. Existing N1 false-refusal behavior was not changed or claimed fixed.

## Nominal and multi-predicate cases

No nominal predicate control is safely approved. Q006 standard probation is partially grammatical by ellipsis but retains its duration topic. Q008 without budget shifts to availability of learning/development. Q011 without frequently shifts frequency to manner. Q015 retains qualify after conditions is removed. The code has no validated nominal head or complement isolation and no broad relation-noun ontology was added.

The existing split leaves amount plus installment timing inside AR08 component 0. Masking value breaks grammar and leaves timing untouched. Component 1 combines tax and payment channel but has no prior matching mask. AR10 component 0 also contains deletion and disappearance relations, while AR06 shares two amount subjects and an anaphoric documentation component. Every component is recorded separately, and incomplete projection remains UNKNOWN.

## Runtime-feasible validator simulation

The offline simulation uses existing string spans and lightweight checks only. It compares modal, negation, wh-word and quantity-template sequences; checks annotated subject retention; identifies bounded determiner/modal template failures; checks punctuation integrity; and records any entire existing action probe that remains. Positive subject-span detection, general grammaticality and residual predicate absence are not available. Even the input spans originate in analyst annotations, so the simulation is an optimistic test, not a working runtime extractor.

The final states are INVALID for a demonstrated surface integrity failure and UNKNOWN otherwise. Passing these checks cannot certify VALID. This protects N1 from being falsely marked valid by token preservation alone. It also leaves many controls unknown rather than asserting they are ungrammatical. The JSON records projection_exists, grammar_valid, subject_preserved, subject_span_verified, modality_preserved, polarity_preserved, wh_structure_preserved, quantity_preserved, punctuation_integrity, residual_predicate_detected, final state and reasons for every control.

| Human measurement | Runtime control state | Count |
|---|---|---:|
| INVALID | INVALID | 8 |
| INVALID | UNKNOWN | 24 |
| PARTIAL | UNKNOWN | 2 |
| UNKNOWN | UNKNOWN | 5 |
| VALID | UNKNOWN | 1 |

The only human-VALID control is the Q008 subject mask, What budget is available to an employee. It is not a predicate-neutral control, and existing runtime checks still cannot certify it. This is zero usable predicate-neutral cases, not a small subset from which to infer a general score rule.

## Valid-only score analysis

All 182 cached component/window records are marked COUNTERFACTUAL_SCORE_NOT_INTERPRETABLE for relation acceptance. Their prior raw scores remain preserved in the previous audit, but predicate, subject and content gains are not reinterpreted through an invalid comparison. There are no runtime-VALID predicate controls to rescore. No additional scorer calls were made.

AR10 E1/E2 becomes better explained as a malformed-control comparison, but cannot be separated by a valid-only gain. N1/Q014 are no longer penalized by these unusable controls. The additional correct controls remain evidence-valid; their projected controls are mostly UNKNOWN or INVALID and cannot support a general counterfactual rule. This filters the interpretation, without providing a new direct-support classifier.

## Existing action anchor and UNKNOWN behavior

N8 retains its explicit existing action probe, can an employee donate to a colleague. Its predicate-deletion mask is ungrammatical, so no secondary gain is interpreted. The preceding component audit already showed the action probe rejects entitlement as donation support. This is one existing useful example, not proof that every extracted action is semantically trustworthy. No who-verb control exists in this frozen set.

The optional combined classifier is not promotion-eligible because there is no valid counterfactual subset. A conservative routing demonstration leaves 15 whole cases UNKNOWN for the absent independent action signal and keeps only the existing N8 action result. N1/Q014 are retained as evidence-valid human controls with UNKNOWN new relation signal. It rejects no additional wrong-relation cases and supplies no zero-regression improvement. UNKNOWN neither establishes direct support nor causes a new refusal.

## Tooling and implementation feasibility

Read-only inspection found no application use or direct requirements for POS/dependency parsing. spacy, stanza, nltk and benepar are absent from the running API environment. No parser or language model was installed. A POS/dependency parser or equivalent validated syntactic representation would be needed to attempt broader grammatical certification, and would still require semantic residual-relation validation. A parser alone cannot prove a relation-neutral query is semantically equivalent in every other respect.

The implementation gate fails: no multi-case runtime-certifiable controls, no additional wrong-relation improvement and no validated nominal projection. No production patch, implementation tests, live regression, Arabic10 generation, full suite or 35Q was warranted. All 160 accepted source/configuration/test hashes match. The six-unit budget and accepted timing/payment binding remain accepted.

## Exact next recommendation

Treat all previous predicate-gain results as exploratory and unusable for acceptance. Before another scoring experiment, evaluate a narrowly scoped grammatical projection design with explicit subject/predicate spans and validity abstention on frozen questions. A parser-backed design or equivalent validated syntax representation would be a separate proposed dependency change. Require held-out grammaticality and residual-predicate validation before any relevance-score interpretation. Keep N1/Q014 support separate from control validity.
