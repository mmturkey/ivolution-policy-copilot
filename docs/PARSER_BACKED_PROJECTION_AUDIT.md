# Parser-backed projection audit

Decision **VERBAL_ONLY_PROMISING**. spaCy adds useful explicit syntax for simple verbal questions. The conservative frozen rule accepts N8, Q010 and Q013, plus the scanning component of AR02. Nominal requests, unresolved pronouns and complex clauses remain UNKNOWN. This does not establish a general relation parser or warrant production integration.

## Isolated environment and cost

Python 3.13.14 (tags/v3.13.14:fd17997, Jun 10 2026, 13:03:48) [MSC v.1944 64 bit (AMD64)]. spaCy 3.8.18 with en_core_web_sm 3.8.0. Installed in the audit workspace’s work/parser/venv. The English small pipeline was selected for local CPU parsing. NER was excluded from the parsing run; tok2vec, tagger, parser, attribute_ruler and lemmatizer were loaded. Production API parser-package checks still report spaCy/Stanza/NLTK/Benepar absent. All 160 accepted source/configuration/test hashes match.

| Measurement | Observed |
|---|---|
| spaCy wheel download | 15.2 MB reported by pip |
| Model wheel download | 12.8 MB reported by pip |
| Installed spaCy package directory | 92.25 MiB |
| Installed model package | 14.54 MiB |
| Isolated site-packages, including dependencies and audit psutil | 246.59 MiB |
| Entire isolated venv | 248.55 MiB |
| Import time / model cold load | 0.650 s / 0.596 s |
| Warm mean / median / p95 parse | 2.140 / 1.966 / 3.091 ms |
| Process RSS before import / after load / after parse | 31.22 MiB / 139.59 MiB / 148.41 MiB |

Latency uses three repeated passes over the same 36 whole/component inputs, 108 warm parses, on this Windows host. Cold-load timing excludes the preceding import and is not a filesystem-cache-cold benchmark. RSS is whole-process resident memory. Download figures are compressed package figures from pip, while installed sizes are actual files. Model and dependency versions are fully recorded in JSON and the isolated freeze log.

The pipeline and dependency-token fields follow spaCy’s official model and parser documentation. The parser supplies syntactic heads/labels, not a calibrated confidence or logical support decision. [English models](https://spacy.io/models/en), [dependency parser API](https://spacy.io/api/dependencyparser), [model installation](https://spacy.io/usage/models).

## Frozen set and measurement references

Used exactly the 16 frozen questions and 20 prior components. No new questions or rewritten translations were introduced. Prior analyst annotations were retained as measurement-only references and expanded into explicit subject/relation/object/modality/marker expectations before inspecting parser output. The eight additional correct frozen controls were used to check the predeclared validity rule. They were not a statistically independent corpus test, and earlier audits had already exposed their wording.

| Case | Expected subject / requested relation | Taxonomy | Projection |
|---|---|---|---|
| AR02 | code repositories; confirmed data breach / scan/search frequency; breach impact on publication path | PASSIVE, MULTI_PREDICATE | UNKNOWN |
| AR04 | employee working abroad / duration; eligibility and work-abroad permission | TRANSLATION_MALFORMED, MULTI_PREDICATE | UNKNOWN |
| AR06 | hotel accommodation; customer hospitality / maximum amount; required documents | NOMINAL_RELATION, MULTI_PREDICATE, PRONOUN_DEPENDENT | UNKNOWN |
| AR08 | Senior referral bonus / amount; installment timing; tax; disbursement channel | TRANSLATION_MALFORMED, MULTI_PREDICATE, PRONOUN_DEPENDENT | UNKNOWN |
| AR10 | data deleted from live system; backups / disappear/persist after deletion; retention by backup type | MULTI_PREDICATE, PRONOUN_DEPENDENT, NOMINAL_RELATION | UNKNOWN |
| N1 | employee off sick four consecutive days / required proof/documentation | NOMINAL_RELATION, MULTI_PREDICATE, PRONOUN_DEPENDENT | UNKNOWN |
| N8 | employee / donate | QUANTITY, MODAL, VERBAL_SIMPLE | VALID |
| Q014 | employee absent due to illness / medical proof requirement and threshold | NOMINAL_RELATION, TEMPORAL | UNKNOWN |
| Q006 | new employee probation / standard duration | NOMINAL_RELATION | UNKNOWN |
| Q008 | employee learning/development / available budget | NOMINAL_RELATION | UNKNOWN |
| Q010 | Atlas / retain | MODAL, TEMPORAL, VERBAL_SIMPLE | VALID |
| Q011 | database backups / required frequency | PASSIVE, TEMPORAL | UNKNOWN |
| Q013 | employee / work away with circumstances | MODAL, VERBAL_SIMPLE | VALID |
| Q015 | employee; referral bonus / conditions to qualify | MULTI_PREDICATE, MODAL, NOMINAL_RELATION | UNKNOWN |
| Q021 | listed expense categories / reimbursement limits; receipt requirements | NOMINAL_RELATION, MULTI_PREDICATE | UNKNOWN |
| Q024 | Engineering Department employees / remote-work rules and department scope | NOMINAL_RELATION | UNKNOWN |

## Normalized schema and predeclared validity rule

The offline schema contains subject/head, predicate/lemma, direct/indirect objects, prepositional objects with attachment heads, nominal heads, modifiers, modal/auxiliary, negation, wh words, quantity candidates, temporal candidates, scope attachments, conjunctions, subordinate predicates, projection state and reasons. Every token’s dependency, head index, POS, tag, morphology and character span is retained. Full normalized objects and token parses are in JSON.

The rule was fixed before viewing parses. A projection is VALID only with a lexical non-generic VERB root, one direct non-pronominal/non-wh subject, no nominal-complement ambiguity, and no unresolved multi-predicate or coordinated-target structure. Generic be/have/do/get/need/provide/apply/require roots abstain. Otherwise UNKNOWN is explicit. No INVALID is emitted without a clear structural contradiction. No policy noun ontology, entity list or gold answer ID participates in the rule.

Modality and polarity are retained as extracted fields, with subordinate-clause fields preserved separately. Structural coherence does not certify meaning. The initial normalized temporal_request field contains broad advmod/npadvmod candidates, and scope contains raw prepositional attachments. These are unvalidated candidates: How in N8 is not temporal, off in N1 is not a time request, and to a colleague is a recipient attachment. They must not be consumed as semantic relation tags. The root-only object extractor also leaves N1 proof inside provide’s subordinate object rather than propagating it to need. These limitations remain visible rather than being repaired using case labels.

## Extraction metrics and false confidence

Manual raw-field ratings and abstaining-projection ratings are separated. Raw grammatical subject accuracy refers to the main syntactic subject, not resolution of the requested semantic entity. Raw predicate coverage includes subordinate and modifier information, and is stricter than merely finding a verb. Exact/normalized ratings are case-level manual judgments. UNKNOWN means the design makes no committed semantic extraction.

| Metric | Result |
|---|---|
| Raw grammatical subject exact / partial | 14/16 / 2/16 |
| Raw requested-predicate coverage exact / partial / wrong | 5/16 / 10/16 / 1/16 |
| Raw object/component exact / partial | 8/16 / 8/16 |
| Raw scope/attachment markers exact / partial | 6/16 / 10/16 |
| Raw subject+predicate jointly exact | 5/16 |
| Committed normalized subject+predicate correct | 3/16 overall, 3/3 VALID |
| Whole-question abstention | 13/16 (81.25%) |
| Component-level VALID | 4/20 |
| False confident subject/predicate | 0/3 VALID whole questions, 0/4 VALID components |
| Main modal extraction | 16/16 exact |
| Negation extraction | 16/16 empty matches, with no negated control in this set |
| Quantity/timing applicable cases | 5 exact, 6 partial, 5 not applicable |

Zero observed false confidence is conditional on very low coverage and this small, overlapping set. It is not a calibrated guarantee. Exact modal matching does not validate tense/voice or subordinate scope. All negation cases are empty, so robustness to actual negation is untested. The raw predicate WRONG case is AR04 when judged against the intended work-abroad request; the saved translation shifts toward taking time off. All field-level ratings and reference text are in JSON.

## Category performance

Categories overlap, so rows are not independent or additive.

| Category | Cases | VALID | UNKNOWN | Raw predicate exact |
|---|---:|---:|---:|---:|
| PASSIVE | 2 | 0 | 2 | 1 |
| MULTI_PREDICATE | 8 | 0 | 8 | 0 |
| TRANSLATION_MALFORMED | 2 | 0 | 2 | 0 |
| NOMINAL_RELATION | 9 | 0 | 9 | 1 |
| PRONOUN_DEPENDENT | 4 | 0 | 4 | 0 |
| QUANTITY | 1 | 1 | 0 | 1 |
| MODAL | 4 | 3 | 1 | 3 |
| VERBAL_SIMPLE | 3 | 3 | 0 | 3 |
| TEMPORAL | 3 | 1 | 2 | 3 |

## Required deep traces

### AR10

After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

The parse distinguishes deleted as a subordinate passive clause with subject data and disappear as the root with subject it. From the live system attaches to deletion, from backups to disappearance. The retention clause is a separate copular conjunct. This is a substantial improvement over deleting words from a string, but it does not resolve it to data or turn disappearance wording into a persistence relation. The normalized result remains UNKNOWN. No deleted-account purge evidence was parsed or scored here: the task is question structure only.

Normalized projection

```json
{
  "subject": [
    "it"
  ],
  "subject_heads": [
    "it"
  ],
  "predicate": "disappear",
  "predicate_text": "disappear",
  "object": [],
  "indirect_object": [],
  "prepositional_objects": [
    {
      "preposition": "from",
      "object": "the live system",
      "head": "deleted"
    },
    {
      "preposition": "from",
      "object": "backups",
      "head": "disappear"
    },
    {
      "preposition": "for",
      "object": "each type",
      "head": "period"
    },
    {
      "preposition": "of",
      "object": "backup",
      "head": "type"
    }
  ],
  "nominal_heads": [],
  "relation_type": "VERBAL_ACTION",
  "modifiers": [
    {
      "text": "live",
      "dep": "amod",
      "head": "system"
    },
    {
      "text": "immediately",
      "dep": "advmod",
      "head": "disappear"
    }
  ],
  "modal": [
    "will"
  ],
  "auxiliary": [
    "will"
  ],
  "negated": false,
  "negation": [],
  "wh_word": [
    "what"
  ],
  "quantity_request": [],
  "temporal_request": [
    {
      "text": "immediately",
      "dep": "advmod"
    }
  ],
  "scope": [
    {
      "preposition": "from",
      "object": "the live system"
    },
    {
      "preposition": "from",
      "object": "backups"
    },
    {
      "preposition": "for",
      "object": "each type"
    },
    {
      "preposition": "of",
      "object": "backup"
    }
  ],
  "conjunctions": [
    {
      "text": "and",
      "head": "disappear",
      "dep": "cc"
    },
    {
      "text": "is",
      "head": "disappear",
      "dep": "conj"
    }
  ],
  "subordinate_predicates": [
    {
      "predicate": "delete",
      "text": "deleted",
      "dep": "advcl",
      "head": "disappear",
      "subject": [
        "data"
      ],
      "objects": [],
      "auxiliary": [
        "is"
      ],
      "negation": []
    }
  ],
  "projection_state": "UNKNOWN",
  "reasons": [
    "PRONOMINAL_OR_WH_SUBJECT_UNRESOLVED",
    "MULTIPLE_PREDICATES_REQUIRE_ATTACHMENT_VALIDATION"
  ],
  "parser_confidence": null
}
```

| Token | Dependency | Head | POS |
|---|---|---|---|
| After | mark | deleted | SCONJ |
| data | nsubjpass | deleted | NOUN |
| is | auxpass | deleted | AUX |
| deleted | advcl | disappear | VERB |
| from | prep | deleted | ADP |
| the | det | system | DET |
| live | amod | system | ADJ |
| system | pobj | from | NOUN |
| , | punct | disappear | PUNCT |
| will | aux | disappear | AUX |
| it | nsubj | disappear | PRON |
| disappear | ROOT | disappear | VERB |
| immediately | advmod | disappear | ADV |
| from | prep | disappear | ADP |
| backups | pobj | from | NOUN |
| , | punct | disappear | PUNCT |
| and | cc | disappear | CCONJ |
| what | attr | is | PRON |
| is | conj | disappear | AUX |
| the | det | period | DET |
| retention | compound | period | NOUN |
| period | nsubj | is | NOUN |
| for | prep | period | ADP |
| each | det | type | DET |
| type | pobj | for | NOUN |
| of | prep | type | ADP |
| backup | pobj | of | NOUN |
| ? | punct | disappear | PUNCT |
### N8

How many annual leave days can an employee donate to a colleague?

The parser gives employee → nsubj of donate, annual leave days → direct object, colleague → object of to, and can → auxiliary. It agrees structurally with the existing action probe can an employee donate to a colleague, while adding an explicit counted object and recipient. This is VALID under the frozen rule. It establishes the requested action, not whether the corpus supports donation.

Normalized projection

```json
{
  "subject": [
    "an employee"
  ],
  "subject_heads": [
    "employee"
  ],
  "predicate": "donate",
  "predicate_text": "donate",
  "object": [
    "How many annual leave days"
  ],
  "indirect_object": [],
  "prepositional_objects": [
    {
      "preposition": "to",
      "object": "a colleague",
      "head": "donate"
    }
  ],
  "nominal_heads": [],
  "relation_type": "VERBAL_ACTION",
  "modifiers": [
    {
      "text": "How",
      "dep": "advmod",
      "head": "many"
    },
    {
      "text": "many",
      "dep": "amod",
      "head": "days"
    },
    {
      "text": "annual",
      "dep": "amod",
      "head": "days"
    }
  ],
  "modal": [
    "can"
  ],
  "auxiliary": [
    "can"
  ],
  "negated": false,
  "negation": [],
  "wh_word": [
    "How"
  ],
  "quantity_request": [
    "How many"
  ],
  "temporal_request": [
    {
      "text": "How",
      "dep": "advmod"
    }
  ],
  "scope": [
    {
      "preposition": "to",
      "object": "a colleague"
    }
  ],
  "conjunctions": [],
  "subordinate_predicates": [],
  "projection_state": "VALID",
  "reasons": [],
  "parser_confidence": null
}
```

| Token | Dependency | Head | POS |
|---|---|---|---|
| How | advmod | many | SCONJ |
| many | amod | days | ADJ |
| annual | amod | days | ADJ |
| leave | compound | days | NOUN |
| days | dobj | donate | NOUN |
| can | aux | donate | AUX |
| an | det | employee | DET |
| employee | nsubj | donate | NOUN |
| donate | ROOT | donate | VERB |
| to | prep | donate | ADP |
| a | det | colleague | DET |
| colleague | pobj | to | NOUN |
| ? | punct | donate | PUNCT |
### N1

If I am off sick for four days in a row, what proof do I need to provide?

Need is the root with subject I. Provide is an xcomp with proof as its direct object. The illness condition and four days / in a row survive as subordinate and prepositional structure. The parser thus preserves the medical-proof wording, but the normalized relation stays UNKNOWN because need is generic, I is pronominal and need/provide require validated attachment. UNKNOWN is not evidence that the medical-proof paraphrase is invalid.

Normalized projection

```json
{
  "subject": [
    "I"
  ],
  "subject_heads": [
    "I"
  ],
  "predicate": "need",
  "predicate_text": "need",
  "object": [],
  "indirect_object": [],
  "prepositional_objects": [
    {
      "preposition": "for",
      "object": "four days",
      "head": "sick"
    },
    {
      "preposition": "in",
      "object": "a row",
      "head": "am"
    }
  ],
  "nominal_heads": [],
  "relation_type": "UNRESOLVED_PROPERTY",
  "modifiers": [
    {
      "text": "off",
      "dep": "advmod",
      "head": "am"
    }
  ],
  "modal": [],
  "auxiliary": [
    "do"
  ],
  "negated": false,
  "negation": [],
  "wh_word": [
    "what"
  ],
  "quantity_request": [
    "four"
  ],
  "temporal_request": [
    {
      "text": "off",
      "dep": "advmod"
    }
  ],
  "scope": [
    {
      "preposition": "for",
      "object": "four days"
    },
    {
      "preposition": "in",
      "object": "a row"
    }
  ],
  "conjunctions": [],
  "subordinate_predicates": [
    {
      "predicate": "provide",
      "text": "provide",
      "dep": "xcomp",
      "head": "need",
      "subject": [],
      "objects": [
        "what proof"
      ],
      "auxiliary": [
        "to"
      ],
      "negation": []
    }
  ],
  "projection_state": "UNKNOWN",
  "reasons": [
    "NONLEXICAL_OR_GENERIC_ROOT",
    "PRONOMINAL_OR_WH_SUBJECT_UNRESOLVED",
    "MULTIPLE_PREDICATES_REQUIRE_ATTACHMENT_VALIDATION"
  ],
  "parser_confidence": null
}
```

| Token | Dependency | Head | POS |
|---|---|---|---|
| If | mark | am | SCONJ |
| I | nsubj | am | PRON |
| am | advcl | need | AUX |
| off | advmod | am | ADV |
| sick | acomp | am | ADJ |
| for | prep | sick | ADP |
| four | nummod | days | NUM |
| days | pobj | for | NOUN |
| in | prep | am | ADP |
| a | det | row | DET |
| row | pobj | in | NOUN |
| , | punct | need | PUNCT |
| what | det | proof | DET |
| proof | dobj | provide | NOUN |
| do | aux | need | AUX |
| I | nsubj | need | PRON |
| need | ROOT | need | VERB |
| to | aux | provide | PART |
| provide | xcomp | need | VERB |
| ? | punct | need | PUNCT |
### Q014

At what point does an employee need proof from a doctor when absent due to illness?

Need has employee as subject and proof as object; doctor and illness are retained. The nominal proof request is clearer than in N1, but a generic need root does not by itself resolve a documentation/threshold relation. At what point is parsed with point as pcomp, which the basic prepositional-object extractor misses. The rule abstains rather than forcing a relation label.

Normalized projection

```json
{
  "subject": [
    "an employee"
  ],
  "subject_heads": [
    "employee"
  ],
  "predicate": "need",
  "predicate_text": "need",
  "object": [
    "proof"
  ],
  "indirect_object": [],
  "prepositional_objects": [
    {
      "preposition": "from",
      "object": "a doctor",
      "head": "need"
    },
    {
      "preposition": "due",
      "object": "illness",
      "head": "absent"
    }
  ],
  "nominal_heads": [],
  "relation_type": "UNRESOLVED_PROPERTY",
  "modifiers": [
    {
      "text": "when",
      "dep": "advmod",
      "head": "absent"
    }
  ],
  "modal": [],
  "auxiliary": [
    "does"
  ],
  "negated": false,
  "negation": [],
  "wh_word": [
    "what",
    "when"
  ],
  "quantity_request": [],
  "temporal_request": [
    {
      "text": "when",
      "dep": "advmod"
    }
  ],
  "scope": [
    {
      "preposition": "from",
      "object": "a doctor"
    },
    {
      "preposition": "due",
      "object": "illness"
    }
  ],
  "conjunctions": [],
  "subordinate_predicates": [],
  "projection_state": "UNKNOWN",
  "reasons": [
    "NONLEXICAL_OR_GENERIC_ROOT"
  ],
  "parser_confidence": null
}
```

| Token | Dependency | Head | POS |
|---|---|---|---|
| At | prep | need | ADP |
| what | det | point | DET |
| point | pcomp | At | NOUN |
| does | aux | need | AUX |
| an | det | employee | DET |
| employee | nsubj | need | NOUN |
| need | ROOT | need | VERB |
| proof | dobj | need | NOUN |
| from | prep | need | ADP |
| a | det | doctor | DET |
| doctor | pobj | from | NOUN |
| when | advmod | absent | SCONJ |
| absent | advcl | need | ADJ |
| due | prep | absent | ADP |
| to | pcomp | due | ADP |
| illness | pobj | due | NOUN |
| ? | punct | need | PUNCT |
### AR04

What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year?

The exact saved English makes take the root, with I as subject and off as a particle. Complete my work is subordinate, and be eligible is a coordinated clause. This follows the misleading take-off wording rather than recovering the original work-abroad question. The pronoun and multiple predicates trigger UNKNOWN. The limitation is primarily the saved translation semantics, compounded by complex attachments; no translation correction was attempted.

Normalized projection

```json
{
  "subject": [
    "I"
  ],
  "subject_heads": [
    "I"
  ],
  "predicate": "take",
  "predicate_text": "take",
  "object": [],
  "indirect_object": [],
  "prepositional_objects": [
    {
      "preposition": "for",
      "object": "it",
      "head": "eligible"
    },
    {
      "preposition": "within",
      "object": "a year",
      "head": "be"
    }
  ],
  "nominal_heads": [],
  "relation_type": "VERBAL_ACTION",
  "modifiers": [
    {
      "text": "maximum",
      "dep": "amod",
      "head": "duration"
    },
    {
      "text": "allowed",
      "dep": "amod",
      "head": "duration"
    },
    {
      "text": "still",
      "dep": "advmod",
      "head": "be"
    }
  ],
  "modal": [
    "can"
  ],
  "auxiliary": [
    "can"
  ],
  "negated": false,
  "negation": [],
  "wh_word": [
    "What"
  ],
  "quantity_request": [],
  "temporal_request": [
    {
      "text": "still",
      "dep": "advmod"
    }
  ],
  "scope": [
    {
      "preposition": "for",
      "object": "it"
    },
    {
      "preposition": "within",
      "object": "a year"
    }
  ],
  "conjunctions": [
    {
      "text": "and",
      "head": "take",
      "dep": "cc"
    },
    {
      "text": "be",
      "head": "take",
      "dep": "conj"
    }
  ],
  "subordinate_predicates": [
    {
      "predicate": "complete",
      "text": "complete",
      "dep": "advcl",
      "head": "take",
      "subject": [],
      "objects": [
        "my work"
      ],
      "auxiliary": [
        "to"
      ],
      "negation": []
    }
  ],
  "projection_state": "UNKNOWN",
  "reasons": [
    "PRONOMINAL_OR_WH_SUBJECT_UNRESOLVED",
    "MULTIPLE_PREDICATES_REQUIRE_ATTACHMENT_VALIDATION"
  ],
  "parser_confidence": null
}
```

| Token | Dependency | Head | POS |
|---|---|---|---|
| What | attr | is | PRON |
| is | advcl | take | AUX |
| the | det | duration | DET |
| maximum | amod | duration | ADJ |
| allowed | amod | duration | VERB |
| duration | nsubj | is | NOUN |
| I | nsubj | take | PRON |
| can | aux | take | AUX |
| take | ROOT | take | VERB |
| off | prt | take | ADP |
| to | aux | complete | PART |
| complete | advcl | take | VERB |
| my | poss | work | PRON |
| work | dobj | complete | NOUN |
| from | prep | complete | ADP |
| abroad | pcomp | from | ADV |
| and | cc | take | CCONJ |
| still | advmod | be | ADV |
| be | conj | take | AUX |
| eligible | acomp | be | ADJ |
| for | prep | eligible | ADP |
| it | pobj | for | PRON |
| within | prep | be | ADP |
| a | det | year | DET |
| year | pobj | within | NOUN |
| ? | punct | take | PUNCT |
### Q011

How frequently are database backups required?

Backups is the subject of required. How frequently is retained through modifier/quantity fields, although frequently attaches to the auxiliary are. The syntax exposes the frequency request, but the current generic require root rule conservatively emits UNKNOWN. This is a projection-design coverage limitation rather than evidence that the parser lost frequency.

Normalized projection

```json
{
  "subject": [
    "database backups"
  ],
  "subject_heads": [
    "backup"
  ],
  "predicate": "require",
  "predicate_text": "required",
  "object": [],
  "indirect_object": [],
  "prepositional_objects": [],
  "nominal_heads": [],
  "relation_type": "UNRESOLVED_PROPERTY",
  "modifiers": [
    {
      "text": "How",
      "dep": "advmod",
      "head": "frequently"
    },
    {
      "text": "frequently",
      "dep": "advmod",
      "head": "are"
    }
  ],
  "modal": [],
  "auxiliary": [
    "are"
  ],
  "negated": false,
  "negation": [],
  "wh_word": [
    "How"
  ],
  "quantity_request": [
    "How frequently"
  ],
  "temporal_request": [
    {
      "text": "How",
      "dep": "advmod"
    },
    {
      "text": "frequently",
      "dep": "advmod"
    }
  ],
  "scope": [],
  "conjunctions": [],
  "subordinate_predicates": [],
  "projection_state": "UNKNOWN",
  "reasons": [
    "NONLEXICAL_OR_GENERIC_ROOT"
  ],
  "parser_confidence": null
}
```

| Token | Dependency | Head | POS |
|---|---|---|---|
| How | advmod | frequently | SCONJ |
| frequently | advmod | are | ADV |
| are | aux | required | AUX |
| database | compound | backups | NOUN |
| backups | nsubj | required | NOUN |
| required | ROOT | required | VERB |
| ? | punct | required | PUNCT |
### Q015

What conditions must an employee meet to qualify for an employee referral bonus?

Meet is the root with subject employee and object conditions. Qualify is subordinate, with for an employee referral bonus attached to qualify. The parser provides an eligibility structure, but resolving the shared subject and turning meet/qualify into a single target requires validated clause-composition logic. UNKNOWN prevents a generic meet relation from being promoted.

Normalized projection

```json
{
  "subject": [
    "an employee"
  ],
  "subject_heads": [
    "employee"
  ],
  "predicate": "meet",
  "predicate_text": "meet",
  "object": [
    "What conditions"
  ],
  "indirect_object": [],
  "prepositional_objects": [
    {
      "preposition": "for",
      "object": "an employee referral bonus",
      "head": "qualify"
    }
  ],
  "nominal_heads": [],
  "relation_type": "VERBAL_ACTION",
  "modifiers": [],
  "modal": [
    "must"
  ],
  "auxiliary": [
    "must"
  ],
  "negated": false,
  "negation": [],
  "wh_word": [
    "What"
  ],
  "quantity_request": [],
  "temporal_request": [],
  "scope": [
    {
      "preposition": "for",
      "object": "an employee referral bonus"
    }
  ],
  "conjunctions": [],
  "subordinate_predicates": [
    {
      "predicate": "qualify",
      "text": "qualify",
      "dep": "advcl",
      "head": "meet",
      "subject": [],
      "objects": [],
      "auxiliary": [
        "to"
      ],
      "negation": []
    }
  ],
  "projection_state": "UNKNOWN",
  "reasons": [
    "MULTIPLE_PREDICATES_REQUIRE_ATTACHMENT_VALIDATION"
  ],
  "parser_confidence": null
}
```

| Token | Dependency | Head | POS |
|---|---|---|---|
| What | det | conditions | DET |
| conditions | dobj | meet | NOUN |
| must | aux | meet | AUX |
| an | det | employee | DET |
| employee | nsubj | meet | NOUN |
| meet | ROOT | meet | VERB |
| to | aux | qualify | PART |
| qualify | advcl | meet | VERB |
| for | prep | qualify | ADP |
| an | det | bonus | DET |
| employee | compound | bonus | NOUN |
| referral | compound | bonus | NOUN |
| bonus | pobj | for | NOUN |
| ? | punct | meet | PUNCT |

## Nominal relation and multi-predicate findings

The parser frequently succeeds structurally while the relation remains unresolved. Retention period is identified as a noun phrase with period as head; probation period, learning/development budget, reimbursement limits and receipt requirements also retain their heads and attachments. A head noun does not establish a complete predicate ontology, value slot, scope or policy relation. No hand-written noun ontology was created.

Dependency edges expose AR10 deletion/disappearance and its copular retention conjunct, Q015 meet/qualify, N1 need/provide, and Q021 coordinated limits/requirements. These are candidate clause boundaries. The offline design does not claim that they form safely independent question components: shared subjects, pronouns, conditions and nominal conjuncts still need propagation rules. In AR08 malformed English attaches are as prep to punctuation and paid as a modifier of installments. Its tax verb subject and pronouns are unsafe, so both whole and prior-component projections abstain.

## Translation robustness and held-out checks

AR04 changes intended meaning in the frozen translation; a parser cannot reconstruct missing work-abroad intent from syntax alone. AR08 contains nonstandard does it subject and awkward coordination, producing unstable attachments. Both abstain. N1 is idiomatic but clause-rich, so its UNKNOWN is a conservative projection limitation rather than a malformed translation claim. Q014’s point attachment and nominal target show that ordinary correct wording also needs careful extraction. The additional correct controls reveal good verbal parses in Q010/Q013 and low nominal coverage elsewhere.

## Parser comparison and dependency tradeoff

Stanza was not tested. spaCy’s bounded verbal success and nominal/coreference coverage gap are clear, so a second parser would not resolve this audit’s main design limitation. Warm parsing is inexpensive on this machine, but the isolated environment adds about 249 MiB including dependencies. Model size alone understates installation cost. A general deployment decision cannot be justified from three whole-question VALID examples.

## Production feasibility and stopping decision

The isolated parser supplies useful verb/subject/object structure. It is promising only for the narrow verbal subset, with UNKNOWN mandatory elsewhere. N1/Q014 wording is retained without an unsupported or invalid label, but neither has a trusted normalized relation yet. AR10 is structurally informative and semantically unresolved. These results do not satisfy the broader gate for general relation scoring. No production source, requirements, Docker, API runtime, selector, answerability or model was modified. No cross-encoder scoring, Llama, Arabic10, full suite or 35Q was run. The six-unit budget and accepted timing/payment binding remain accepted.

## Exact next recommendation

Keep production unchanged. Use the narrow parser-VALID verbal projections only as grammatical anchors in a future offline experiment, with independent frozen grammatical controls before any support scoring. First extend and evaluate nominal/complement attachment and clause-local modality/temporal extraction with UNKNOWN abstention. Keep AR10, N1/Q014, AR04 and AR08 outside automatic relation decisions until their attachments are validated. Do not equate a dependency head with predicate entailment.
