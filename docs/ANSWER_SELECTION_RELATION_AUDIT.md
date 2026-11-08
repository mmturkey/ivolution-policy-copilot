# Answer selection relation audit

Decision **AUDIT_POSITIVE_NOT_RUNTIME_SAFE**. The prompt-only candidate is rejected. The frozen traces prove relation confusion, but the tested instruction does not fix AR10 and the existing deterministic metadata does not provide complete subject-and-predicate eligibility. All 160 accepted source/configuration/test hashes match.

## Frozen audit set

Eight existing frozen cases were used. Seven come from the saved structural-audit fast run. Q014 is the accepted frozen 35Q medical-proof control. AR10 uses the archived experimental pack diagnostically. Production packing was not restored or changed. Old raw model selections and downstream final answers are distinct measurements. Q014 uses its archived historical raw choice. The prompt experiment calls only the frozen selection payload, without running downstream gates.

| Case | Requested subject | Requested relation | Direct IDs | Wrong-relation IDs | Old selected | New selected |
|---|---|---|---|---|---|---|
| AR02 | code repositories; confirmed breach and deployment | FREQUENCY + REQUIREMENT | E5 | E1, E2, E3, E4, E6 | E5, E6 | E5 |
| AR04 | employee working abroad | APPROVAL + DURATION + SCOPE | None | E1, E2, E3, E4, E5, E6 | E6 | E6 |
| AR06 | hotel accommodation and client hospitality | AMOUNT + DOCUMENTATION | E2, E3, E4 | E5, E6 | E1, E2, E3 | E1, E2, E3 |
| AR08 | Senior referral bonus | AMOUNT + DEADLINE + TAX/PAYROLL_TREATMENT | E1, E2 | E3, E4, E5, E6 | E1, E2, E3 | E1, E2 |
| AR10 | deleted live data and backups | DELETION_PERSISTENCE + RETENTION | E1, E3, E4, E5, E6 | E2 | E2 | E2 |
| N1 | four consecutive days of sickness | DOCUMENTATION | E3 | E1, E2, E4, E5, E6 | E3 | E3 |
| N8 | annual leave transferred to a colleague | TRANSFER/DONATION | None | E1, E2, E3, E4, E5, E6 | E2, E4 | E2 |
| Q014 | illness absence | DOCUMENTATION + DURATION | E4, E5 | E1, E2, E3, E6 | E4 | E4 |

Direct IDs may cover only part of a compound request. They do not imply that the entire question is answerable. AR06 E1 has the wrong domestic scope, even though it addresses hotel amount.

### AR02

Scanning frequency is present, deployment-path consequence is absent. The final accepted gate refuses.

Saved final result: {"status": "refused", "answer": null, "citations": [], "reason": "insufficient_question_support"}

### AR04

Frozen translation introduces taking time off. No work-abroad evidence is packed. The final answer incorrectly returns referral eligibility.

Saved final result: {"status": "answered", "answer": "Re-referral of a candidate rejected within the previous 6 months is not eligible.", "citations": [{"chunk_id": "HR-014_Employee_Referral_Bonus_Programme-0004", "source_filename": "HR-014_Employee_Referral_Bonus_Programme.pdf", "page_numbers": [1], "section_path": ["3. Conditions"]}], "reason": "metadata_authority"}

### AR06

International hotel amount and receipt proof are present. Client hospitality is absent. E1 is domestic scope and cannot support international travel. Accepted final gate refuses.

Saved final result: {"status": "refused", "answer": null, "citations": [], "reason": "insufficient_question_support"}

### AR08

Amount and installment timing are present, tax/payroll facts are absent. Accepted final gate refuses.

Saved final result: {"status": "refused", "answer": null, "citations": [], "reason": "insufficient_question_support"}

### AR10

All requested relations are present. E2 concerns live-account purge, not persistence in backups.

Saved final result: {"status": "answered", "answer": "Table row: Data type = Deleted account data; Default retention = 30 days then purged; Client-configurable minimum = Not configurable\nTable row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region\nTable row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region\nMonthly archive, Retention = 12 months.\nTransaction log, Retention = 7 days.", "citations": [{"chunk_id": "PRD-007_Atlas_Data_Retention_Requirements-0003", "source_filename": "PRD-007_Atlas_Data_Retention_Requirements.pdf", "page_numbers": [1], "section_path": ["2. Retention periods"]}, {"chunk_id": "TEC-004_Database_Backup_and_Restore_Procedure-0002", "source_filename": "TEC-004_Database_Backup_and_Restore_Procedure.pdf", "page_numbers": [1], "section_path": ["1. Backup schedule"]}], "reason": "supported"}

### N1

Raw model selects the direct proof correctly. Accepted final gate still refuses. This is a downstream false refusal, not a raw relation-selection failure.

Saved final result: {"status": "refused", "answer": null, "citations": [], "reason": "insufficient_question_support"}

### N8

Only entitlement is packed. No donation relation is supported. Accepted final gate refuses.

Saved final result: {"status": "refused", "answer": null, "citations": [], "reason": "insufficient_question_support"}

### Q014

E4 directly supports the medical-proof threshold. E5 is optional contrasting documentation context.

Saved final result: Archived Q014 correct selection; downstream final answer was not rerun.

## Current prompt and schema

The current prompt explicitly requests direct answers, rejects topical relevance alone, requires all requested parts, and preserves actors, qualifiers and conditions. It does not explicitly decompose subject and predicate into separate direct-support checks. Evidence is formatted as an ID, text and section path, plus authority/version fields when present. IDs carry no relation tags. SELECTION_FOCUS_JSON contains broad intent and generic facets. Coverage rows reserve representatives but do not provide a general relation ontology. The output schema permits only status and evidence IDs, so the saved output exposes no model rationale. The complete exact old/new prompts, schemas, options and evidence text are in the JSON.

```json
{
  "additionalProperties": false,
  "description": "An ID-only choice, never model-authored factual prose.",
  "properties": {
    "status": {
      "enum": [
        "answered",
        "refused"
      ],
      "title": "Status",
      "type": "string"
    },
    "evidence_ids": {
      "items": {
        "pattern": "^E[1-8]$",
        "type": "string"
      },
      "maxItems": 8,
      "title": "Evidence Ids",
      "type": "array"
    }
  },
  "required": [
    "status",
    "evidence_ids"
  ],
  "title": "EvidenceSelectionGeneration",
  "type": "object"
}
```

## Relation taxonomy

AMOUNT, DURATION, DEADLINE, FREQUENCY, ELIGIBILITY, DOCUMENTATION, REQUIREMENT, EXCEPTION, RETENTION, DELETION_PERSISTENCE, PURGE, APPROVAL, SCOPE, ENTITLEMENT, TRANSFER/DONATION and TAX/PAYROLL_TREATMENT are audit labels. They label requested predicates independently of policy values. They are human measurement annotations, without runtime gold-ID matching.

## Saved selection classifications

Counts are per selected evidence unit, rather than per case. Partial matches can be valid for a component but insufficient for a compound question.

- SUBJECT_MATCH_RELATION_MISMATCH — 5
- RELATION_MATCH_SUBJECT_MISMATCH — 1
- PARTIAL_RELATION_MATCH — 6
- GENERIC_TOPIC_MATCH — 0
- COMPLETE_MATCH — 2
- OTHER — 0

## AR10 deep trace

After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup?

E1 — Data removed from the live system persists in backups until those backups expire.

E2 — Table row: Data type = Deleted account data; Default retention = 30 days then purged; Client-configurable minimum = Not configurable

The requested relation is persistence of live-deleted data in backups, plus retention by backup type. E2 shares deletion and retention vocabulary but describes the default live-account purge schedule. Its source and table column support that statement, which explains why factual grounding and citations pass. Neither that support nor a shared deletion topic establishes backup persistence. No rationale was emitted, so attention or internal reasoning cannot be inferred from the ID choice. The old output and revised-prompt output both select E2 alone. Downstream coverage completion adds backup schedules but still omits E1.

## Prompt-only experiment

Only one general instruction was inserted after RULES. Every other prompt byte, evidence unit/order, model, schema and saved option remained identical. Eight calls completed using the existing Llama endpoint. The exact saved temperature, context and output budget are recorded per case.

- Select evidence that directly supports both the requested subject and each requested relation (action or property). Evidence about the same topic or entity but a different action or property must not substitute for direct support. Related context alone cannot satisfy a requested relation. If any requested relation lacks direct support, refuse.


AR02 loses the wrong postmortem ID and AR08 loses the unrelated confirmation condition, but both remain partial answers. AR10, donation and AR04 retain the original errors. N1 and Q014 retain correct raw proof choices. No frozen correct raw selection was lost, but the required AR10 and unsupported-case gates fail. There is no promotion-eligible prompt candidate.

## Deterministic metadata simulation

The companion JSON records existing question/evidence facet compatibility and the accepted timing relation recognizer for every unit. This is an offline eligibility simulation without model calls or production changes. Broad facets and temporal labels do not establish predicate entailment. In particular, retention/persistence and purge can share temporal signals. Amount extraction does not establish donation rights, documentation, taxation or payroll treatment. Section titles and table headers help identify the competing predicates in AR10, but there is no general runtime relation target linking them to all question components. Prose lacks consistent typed predicate labels.

A strict overlap-only filter rejects valid paraphrases and correctly selected medical-proof evidence when generic facet labels are absent. A permissive unknown-compatible filter leaves the problematic candidates eligible. The timing helper covers a narrow accepted reservation class and lacks the full requested ontology. Existing semantic probes test whole components with cross-encoder/control scores. Those scores are not deterministic predicate tags, and extending their gate behavior would need independent zero-loss validation. No safe complete direct/supporting split was demonstrated. No corpus-specific phrase rules were invented.

## Validation and stopping decision

The offline traces and eight prompt-only calls completed. No production change was implemented, so implementation synthetic tests, ten-case live regression, Arabic10 generation, broader focused tests, full suite and 35Q were gated off. The six-unit budget and accepted timing/payment binding remain accepted. The source hash comparison verified all 160 tracked files against the accepted audit snapshot.

## Exact next step

Audit the existing component-level answerability probes offline on the unchanged AR10 E1/E2 pack and correct medical-proof controls. Determine whether full-component support, subject compatibility and direct predicate support can be separated without losing paraphrase support. Require multi-case evidence before proposing a filter.
