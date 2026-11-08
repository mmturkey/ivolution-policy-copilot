# Focused-rule duplicate-backfill audit

Date: 2026-11-01

Decision: **AUDIT_POSITIVE_RUNTIME_SIGNAL_UNSAFE**. No production patch, model inference, retrieval, translation, ingestion, configuration change, or deployment was performed. The accepted timing/payment binding and six-unit budget remain intact.

## Setup and measurement

Reused frozen Arabic10 candidate evidence, scored order, translations, gold-fact annotations, accepted six-unit packs, and finalized reservation plans from `work/packing_experiment/trace.jsonl` and `work/prerequisite_audit/replay.jsonl` (BASELINE). The unchanged current packer reproduced all ten baseline packed-ID sequences exactly. Measurement uses the existing fact-support predicates and supporting gold chunk constraints; it is gold-assisted annotation measurement, not an independent semantic proof. Gold data is confined to audit scripts.

All 32 required facts are measured: 29 enter packing, 18 survive, 11 available facts are unretained, and three pre-packing losses are out of scope. No prerequisite experiment was repeated.

## Result and validity

| Replay | Facts /32 | Complete /10 | Gold facts lost | Required group validity |
|---|---:|---:|---:|---|
| Accepted baseline / unchanged plan | 18 | 3 | 0 | Preserved |
| Gold-assisted representative substitution | 19 | 4 | 0 | AR10 rule-3 and rule-4 fail against original plan |
| Strict unchanged-membership result | 18 | 3 | 0 | Preserved |

The 19/32 result is a potential fact-level gain, **not a valid monotonic runtime candidate**. Its audit-only substitution changes reserved representatives using equal gold-fact sets. Same-chunk equality preserves source/version provenance but does not establish full proposition equivalence or satisfy unchanged singleton ID groups. No valid >18/32 replay satisfying every original required group has been demonstrated.

| QID | Baseline facts | Gold-assisted replay facts | Duplicate removed | Backfill added | Facts gained | Facts lost |
|---|---:|---:|---|---|---|---|
| AR01 | 1 | 1 | None | None | None | None |
| AR02 | 2 | 2 | None | None | None | None |
| AR03 | 2 | 2 | None | None | None | None |
| AR04 | 0 | 0 | None | None | None | None |
| AR05 | 2 | 2 | None | None | None | None |
| AR06 | 2 | 2 | None | None | None | None |
| AR07 | 0 | 0 | None | None | None | None |
| AR08 | 3 | 3 | None | None | None | None |
| AR09 | 2 | 2 | None | None | None | None |
| AR10 | 4 | 5 | TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2, TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1 | PRD-007_Atlas_Data_Retention_Requirements-0005:s1, PRD-007_Atlas_Data_Retention_Requirements-0003:t1:r6 | AR10-F1 | None |

## Every allocated candidate_coverage / FOCUSED_RULE reservation

Eight allocated slots: four PRIMARY_REQUIRED, two ALTERNATIVE_REPRESENTATION, two IRRELEVANT. Alternative representation here means equivalent for measured required facts only. It does not assert that all text fields are equivalent. No TRUE_COMPLEMENT or additional REDUNDANT classification is needed in this eight-slot view. This agrees with the prior quality review of four required, two redundant, two irrelevant focused slots.

All eight groups are singleton unit-ID groups. Consequently there are **no additional candidates belonging to the same literal group**. Cross-group fact alternatives are listed separately below; conflating these with existing group members would conceal the coverage failure.

### AR02 rule-1 / E6

Classification: IRRELEVANT; required facts: none. Component kind: focused_rule; creation reason: candidate_coverage.

Unit: `TEC-009_Postmortem_Policy_and_Template-0002:s1`

A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

Same-group candidates: TEC-009_Postmortem_Policy_and_Template-0002:s1.
Other packed fact alternatives: none.
Unallocated fact alternatives: none.
Source: F:\Projects\rag assignment ivolution\local_documents\TEC-009_Postmortem_Policy_and_Template.pdf; chunk: TEC-009_Postmortem_Policy_and_Template-0002; section: ['1. When a postmortem is required'].

Structure: null

### AR05 rule-1 / E6

Classification: IRRELEVANT; required facts: none. Component kind: focused_rule; creation reason: candidate_coverage.

Unit: `TEC-009_Postmortem_Policy_and_Template-0002:s1`

A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

Same-group candidates: TEC-009_Postmortem_Policy_and_Template-0002:s1.
Other packed fact alternatives: none.
Unallocated fact alternatives: none.
Source: F:\Projects\rag assignment ivolution\local_documents\TEC-009_Postmortem_Policy_and_Template.pdf; chunk: TEC-009_Postmortem_Policy_and_Template-0002; section: ['1. When a postmortem is required'].

Structure: null

### AR10 rule-1 / E1

Classification: PRIMARY_REQUIRED; required facts: AR10-F3. Component kind: focused_rule; creation reason: candidate_coverage.

Unit: `TEC-004_Database_Backup_and_Restore_Procedure-0002:s5`

Full snapshot (copy), Retention = 35 days.

Same-group candidates: TEC-004_Database_Backup_and_Restore_Procedure-0002:s5.
Other packed fact alternatives: TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2.
Unallocated fact alternatives: none.
Source: F:\Projects\rag assignment ivolution\local_documents\TEC-004_Database_Backup_and_Restore_Procedure.pdf; chunk: TEC-004_Database_Backup_and_Restore_Procedure-0002; section: ['1. Backup schedule'].

Structure: null

### AR10 rule-2 / E2

Classification: PRIMARY_REQUIRED; required facts: AR10-F2. Component kind: focused_rule; creation reason: candidate_coverage.

Unit: `TEC-004_Database_Backup_and_Restore_Procedure-0002:s2`

Full snapshot, Retention = 35 days.

Same-group candidates: TEC-004_Database_Backup_and_Restore_Procedure-0002:s2.
Other packed fact alternatives: TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1.
Unallocated fact alternatives: none.
Source: F:\Projects\rag assignment ivolution\local_documents\TEC-004_Database_Backup_and_Restore_Procedure.pdf; chunk: TEC-004_Database_Backup_and_Restore_Procedure-0002; section: ['1. Backup schedule'].

Structure: null

### AR10 rule-3 / E3

Classification: ALTERNATIVE_REPRESENTATION; required facts: AR10-F3. Component kind: focused_rule; creation reason: candidate_coverage.

Unit: `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2`

Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region

Same-group candidates: TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2.
Other packed fact alternatives: TEC-004_Database_Backup_and_Restore_Procedure-0002:s5.
Unallocated fact alternatives: none.
Source: F:\Projects\rag assignment ivolution\local_documents\TEC-004_Database_Backup_and_Restore_Procedure.pdf; chunk: TEC-004_Database_Backup_and_Restore_Procedure-0002; section: ['1. Backup schedule'].

Structure: {"headers": ["Backup type", "Retention", "Storage"], "rows": [["Full snapshot (copy)", "35 days", "Secondary region"]], "row_records": [{"Backup type": "Full snapshot (copy)", "Retention": "35 days", "Storage": "Secondary region"}], "self_ref": "#/tables/0", "original_row_index": 2, "num_rows": 2, "num_cols": 3, "row_key": {"Backup type": "Full snapshot (copy)"}, "projected_fields": ["Retention", "Storage"], "original_row_record": {"Backup type": "Full snapshot (copy)", "Frequency": "Daily at 04:00 UTC", "Retention": "35 days", "Storage": "Secondary region"}}

### AR10 rule-4 / E4

Classification: ALTERNATIVE_REPRESENTATION; required facts: AR10-F2. Component kind: focused_rule; creation reason: candidate_coverage.

Unit: `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1`

Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region

Same-group candidates: TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1.
Other packed fact alternatives: TEC-004_Database_Backup_and_Restore_Procedure-0002:s2.
Unallocated fact alternatives: none.
Source: F:\Projects\rag assignment ivolution\local_documents\TEC-004_Database_Backup_and_Restore_Procedure.pdf; chunk: TEC-004_Database_Backup_and_Restore_Procedure-0002; section: ['1. Backup schedule'].

Structure: {"headers": ["Backup type", "Retention", "Storage"], "rows": [["Full snapshot", "35 days", "Primary region"]], "row_records": [{"Backup type": "Full snapshot", "Retention": "35 days", "Storage": "Primary region"}], "self_ref": "#/tables/0", "original_row_index": 1, "num_rows": 2, "num_cols": 3, "row_key": {"Backup type": "Full snapshot"}, "projected_fields": ["Retention", "Storage"], "original_row_record": {"Backup type": "Full snapshot", "Frequency": "Daily at 02:00 UTC", "Retention": "35 days", "Storage": "Primary region"}}

### AR10 rule-5 / E5

Classification: PRIMARY_REQUIRED; required facts: AR10-F5. Component kind: focused_rule; creation reason: candidate_coverage.

Unit: `TEC-004_Database_Backup_and_Restore_Procedure-0002:s11`

Monthly archive, Retention = 12 months.

Same-group candidates: TEC-004_Database_Backup_and_Restore_Procedure-0002:s11.
Other packed fact alternatives: none.
Unallocated fact alternatives: TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r4.
Source: F:\Projects\rag assignment ivolution\local_documents\TEC-004_Database_Backup_and_Restore_Procedure.pdf; chunk: TEC-004_Database_Backup_and_Restore_Procedure-0002; section: ['1. Backup schedule'].

Structure: null

### AR10 rule-6 / E6

Classification: PRIMARY_REQUIRED; required facts: AR10-F4. Component kind: focused_rule; creation reason: candidate_coverage.

Unit: `TEC-004_Database_Backup_and_Restore_Procedure-0002:s8`

Transaction log, Retention = 7 days.

Same-group candidates: TEC-004_Database_Backup_and_Restore_Procedure-0002:s8.
Other packed fact alternatives: none.
Unallocated fact alternatives: TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r3.
Source: F:\Projects\rag assignment ivolution\local_documents\TEC-004_Database_Backup_and_Restore_Procedure.pdf; chunk: TEC-004_Database_Backup_and_Restore_Procedure-0002; section: ['1. Backup schedule'].

Structure: null

## AR10 detailed trace

All six baseline slots are required candidate_coverage focused-rule reservations; no unreserved slot remains.

| Slot | Group | Ranked position | Text | Measured fact |
|---|---|---:|---|---|
| E1 | rule-1 | 4 | Full snapshot (copy), Retention = 35 days. | AR10-F3 |
| E2 | rule-2 | 6 | Full snapshot, Retention = 35 days. | AR10-F2 |
| E3 | rule-3 | 7 | Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region | AR10-F3 |
| E4 | rule-4 | 8 | Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region | AR10-F2 |
| E5 | rule-5 | 9 | Monthly archive, Retention = 12 months. | AR10-F5 |
| E6 | rule-6 | 10 | Transaction log, Retention = 7 days. | AR10-F4 |

E3 is a structured copy-snapshot row overlapping E1 retention; E4 is a structured full-snapshot row overlapping E2 retention. The structured rows additionally preserve Storage, so dropping them for their flattened retention cells is not full-text equivalence. Keeping the rows instead is a possible containment direction, but requires a separately proven representative-substitution contract; this audit does not claim that contract is implemented or validated.

Deletion persistence is candidate rank 1: `PRD-007_Atlas_Data_Retention_Requirements-0005:s1`: “Data removed from the live system persists in backups until those backups expire.” It is absent because all six slots are reserved.

In the gold oracle, E3 is aliased to E1 and E4 to E2. The unchanged normal packer fills the freed slots with the following existing candidates (no rescoring):

- Rank 1, `PRD-007_Atlas_Data_Retention_Requirements-0005:s1`: Data removed from the live system persists in backups until those backups expire.
- Rank 2, `PRD-007_Atlas_Data_Retention_Requirements-0003:t1:r6`: Table row: Data type = Deleted account data; Default retention = 30 days then purged; Client-configurable minimum = Not configurable

AR10 improves 4/5 → 5/5 measured facts, but original rule-3 and rule-4 lack their required IDs. The second added candidate does not contribute another missing required fact. Total stays six units. Authority metadata is identical within each oracle alias pair; no authority filter was changed.

## All 11 available unretained facts

Labels describe this focused-duplicate intervention only. BLOCKED_BY_OTHER_RESERVATION means other reservations occupy slots; it is not proof that removing them alone would recover a fact. The prior prerequisite-removal experiment had no gain. BELOW_BUDGET_WITH_NO_DUPLICATE means outside the six admitted positions without a removable focused duplicate; source-balancing and other allocation rules remain unchanged.

| QID | Fact | Candidate ranks | Focused duplicate displacement | Oracle recovers | Classification |
|---|---|---|---|---|---|
| AR02 | AR02-F3: Confirmed finding blocks pipeline | [9] | False | False | BELOW_BUDGET_WITH_NO_DUPLICATE |
| AR04 | AR04-F1: Working abroad requires written People Operations approval | [9] | False | False | BLOCKED_BY_OTHER_RESERVATION |
| AR04 | AR04-F2: Working abroad limit is 20 calendar days per year | [9] | False | False | BLOCKED_BY_OTHER_RESERVATION |
| AR06 | AR06-F3: International client entertainment limit USD 75 per head | [7, 11] | False | False | BELOW_BUDGET_WITH_NO_DUPLICATE |
| AR06 | AR06-F4: Client entertainment receipt required | [11, 23] | False | False | BELOW_BUDGET_WITH_NO_DUPLICATE |
| AR06 | AR06-F5: Client entertainment attendee list required | [11, 23] | False | False | BELOW_BUDGET_WITH_NO_DUPLICATE |
| AR07 | AR07-F1: Release branch checks green including integration suite | [13] | False | False | BELOW_BUDGET_WITH_NO_DUPLICATE |
| AR07 | AR07-F2: Release feature flags off by default | [13] | False | False | BELOW_BUDGET_WITH_NO_DUPLICATE |
| AR07 | AR07-F3: Migrations second-engineer reviewed and backwards compatible | [13] | False | False | BELOW_BUDGET_WITH_NO_DUPLICATE |
| AR07 | AR07-F4: Release note drafted and linked in deployment ticket | [13] | False | False | BELOW_BUDGET_WITH_NO_DUPLICATE |
| AR10 | AR10-F1: Live deletion persists in backups until expiry | [1] | True | True | RECOVERABLE_BY_DUPLICATE_BACKFILL |

For each fact, the exact occupying six unit IDs, supporting unit IDs, and ranks are stored in `unretained_facts.json`; the complete unit text, structure, metadata, and measurement map are in `fact_map.json`. Baseline occupying slot IDs for every affected question:

### AR02

1. `TEC-006_Secrets_Management_Standard-0004:s2` — Raise a SEV2 incident if the secret grants access to client data.
2. `TEC-006_Secrets_Management_Standard-0002:s2` — Secrets are never committed to a repository, never placed in a container image, and never passed as command-line arguments.
3. `TEC-006_Secrets_Management_Standard-0004:s4` — Record the exposure in the security register within 24 hours.
4. `TEC-006_Secrets_Management_Standard-0005:s1` — Developers use short-lived credentials issued by the secrets manager.
5. `TEC-006_Secrets_Management_Standard-0006:s1` — Repositories are scanned on every push and nightly across full history.
6. `TEC-009_Postmortem_Policy_and_Template-0002:s1` — A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.

### AR04

1. `HR-001_Annual_Leave_Policy-0003:t1:r3` — Table row: Completed service = 5 to 9 years; Annual leave (working days) = 25; Carry-over cap = 8 days
2. `HR-001_Annual_Leave_Policy-0003:t1:r2` — Table row: Completed service = 1 to 4 years; Annual leave (working days) = 21; Carry-over cap = 5 days
3. `HR-001_Annual_Leave_Policy-0003:t1:r4` — Table row: Completed service = 10 years or more; Annual leave (working days) = 30; Carry-over cap = 10 days
4. `HR-001_Annual_Leave_Policy-0003:t1:r1` — Table row: Completed service = Less than 1 year; Annual leave (working days) = 21 (pro-rated); Carry-over cap = 0 days
5. `HR-001_Annual_Leave_Policy-0003:s2` — Less than 1 year, Annual leave (working days) = 21 (pro-rated).
6. `HR-014_Employee_Referral_Bonus_Programme-0004:s3` — Re-referral of a candidate rejected within the previous 6 months is not eligible.

### AR06

1. `HR-006_Expense_and_Reimbursement_Policy-0003:s13` — Hotel per night, Domestic (EGP) = 3,500.
2. `HR-006_Expense_and_Reimbursement_Policy-0003:s14` — Hotel per night, International (USD) = 180.
3. `HR-006_Expense_and_Reimbursement_Policy-0003:t1:r5` — Table row: Category = Hotel per night; Domestic (EGP) = 3,500; International (USD) = 180; Receipt required = Yes
4. `HR-006_Expense_and_Reimbursement_Policy-0003:s15` — Hotel per night, Receipt required = Yes.
5. `HR-006_Expense_and_Reimbursement_Policy-0003:s4` — Lunch, Domestic (EGP) = 300.
6. `HR-006_Expense_and_Reimbursement_Policy-0003:s7` — Dinner, Domestic (EGP) = 400.

### AR07

1. `PRD-009_Atlas_Accessibility_Requirements-0002:s2` — New features are assessed against this target before release; known gaps are recorded in the accessibility register with an owner and a date.
2. `TEC-004_Database_Backup_and_Restore_Procedure-0004:s1` — Performed quarterly into an isolated environment.
The measured restore duration is recorded and compared with the objective.
A row-count and checksum comparison is run against the source snapshot.
A failed test raises a SEV3 incident and blocks the next production migration until resolved.
3. `TEC-001_Production_Deployment_Runbook-0002:s1` — Deployments to production run between 10:00 and 16:00 Cairo time on Sunday to Wednesday.
4. `PRD-008_Atlas_Roadmap_FY2026_internal-0005:s1` — The reporting rebuild depends on the query service reaching production readiness by the end of Q2. If it slips beyond Q3, the rebuild moves to FY2027 and the quarter is refilled from the backlog.
5. `TEC-007_Release_and_Versioning_Policy-0006:s1` — Client-visible changes are published in the release notes on the day of the deployment.
6. `TEC-001_Production_Deployment_Runbook-0004:s2` — The new version is released to 5% of traffic, held for 15 minutes while error rate and latency are watched, then moved to 50%, held for a further 15 minutes, then to 100%.

### AR10

1. `TEC-004_Database_Backup_and_Restore_Procedure-0002:s5` — Full snapshot (copy), Retention = 35 days.
2. `TEC-004_Database_Backup_and_Restore_Procedure-0002:s2` — Full snapshot, Retention = 35 days.
3. `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2` — Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region
4. `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1` — Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region
5. `TEC-004_Database_Backup_and_Restore_Procedure-0002:s11` — Monthly archive, Retention = 12 months.
6. `TEC-004_Database_Backup_and_Restore_Procedure-0002:s8` — Transaction log, Retention = 7 days.

## Runtime identity assessment and maximum benefit

Exactly one of the 11 available missing facts is recovered by the tested gold-assisted focused-duplicate intervention: AR10 deletion persistence. Ten remain missing. This is the observed benefit of this replay, not a mathematical upper bound over every possible packing redesign. Proven runtime-safe recovery is zero so far.

Existing CoveragePlan maps finalized reserved IDs directly; it does not map equivalent fact targets. The two alternatives have different singleton group IDs. Same chunk, table proximity, shared row key, or equal retention value alone is insufficient: distinct relations and additional columns must remain supported. Gold-fact equality cannot enter runtime. The current artifacts do not establish a safe full-equivalence alias for the tested first-ranked representative choice.

A structural containment approach retaining the complete row could be investigated next: prove exact source/version, row identity and column/value provenance, keep every distinct relation target, reject conflicts/ambiguity, and then demonstrate that representative sharing preserves each required group. This may be feasible; it has **not** been ruled out. It has also not been validated here, and should not be represented as a proven minimal production fix.

## Patch, validation, and scope

No production patch was implemented. SHA-256 comparison verified all 160 app/scripts/tests/config files in the preceding accepted audit manifest remain unchanged. Audit scripts and outputs are outside runtime; only this Markdown report and its JSON/evidence archive are added under project docs. The accepted timing/payment binding, prerequisite logic, ranking, six-unit budget, and all downstream gates remain unchanged.

Deterministic checks: ten exact baseline ID replays pass; oracle gold fact-loss assertions pass for all ten; six-unit cap passes; same-chunk/full-chunk metadata equality for oracle aliases passes; original required membership check correctly flags AR10 rule-3 and rule-4. These checks establish the limitation rather than overriding it.

No patch synthetic tests, ten-case live regression, Arabic10 generation, focused/full Python suite, or 35Q were run: the runtime-safe deterministic acceptance prerequisite was not met. Llama calls: 0. Historical accepted QA/safety scores were not remeasured and no new QA improvement is claimed.

## Recommendation

**AUDIT_POSITIVE_RUNTIME_SIGNAL_UNSAFE. Keep the current production pipeline.** The gold-level overlap is real, but the tested substitution fails the strict required-group contract and drops unmeasured fields. Do not promote or globally delete focused reservations.

**NEXT: audit structural cell-to-row containment and coverage-group representative substitution offline.** Preserve full rows, distinct relation targets, source/version identity, and every original required fact; require a valid zero-loss six-unit replay before a runtime patch or model calls. Do not revisit prerequisite logic or Q030.

## Reproducibility artifacts

`FOCUSED_RULE_DUPLICATE_BACKFILL_AUDIT_EVIDENCE.zip` contains audit.py, report.py, summary.json, replay.json, reservations.json, fact_map.json, unretained_facts.json, and source_verification.json. Running audit.py requires the existing frozen workspace inputs and project environment; the ZIP is an inspectable evidence archive, not a standalone corpus distribution.
