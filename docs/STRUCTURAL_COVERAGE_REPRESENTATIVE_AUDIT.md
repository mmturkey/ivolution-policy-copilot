# Structural coverage representative audit

**REVERT**. Strict offline containment passed. The live AR10 answer introduced a wrong relation, so the candidate was reverted.

## Frozen replay

All ten original six-unit ID sequences reproduced using the saved scores and finalized plans. Rebinding recovered AR10-F1. All 18 baseline facts survived, all required groups mapped completely, and both structured row views stayed in the pack. The 29 facts available at packing and the three upstream losses define the original measurement boundary.

| Question | Baseline facts | Replay facts | Backfill rank |
|---|---:|---:|---|
| AR01 | 1 | 1 | — |
| AR02 | 2 | 2 | — |
| AR03 | 2 | 2 | — |
| AR04 | 0 | 0 | — |
| AR05 | 2 | 2 | — |
| AR06 | 2 | 2 | — |
| AR07 | 0 | 0 | — |
| AR08 | 3 | 3 | — |
| AR09 | 2 | 2 | — |
| AR10 | 4 | 5 | 1, 2 |

## Structural model and plan preservation

The graph follows source document, page, chunk, table reference, original row index, and named column. A flattened sentence must equal one entire rendering of a keyed cell in a unique source coordinate. The row must share the complete chunk, including authority and version metadata, and display the same subject, column and value. Matching never strips qualifiers or uses a gold label. A shared value, a sibling row or an unqualified fragment cannot prove containment. Gold annotations score the finished packs only.

A complete structured row takes precedence over any narrower representation. The two retained AR10 units are projected structured rows. They display Backup type, Retention and Storage. Frequency survives in original-row metadata and was outside the displayed baseline. Both projections remain byte-for-byte intact. No complete flattened-row or prose equivalence was needed.

Only a singleton, required focused-rule reservation created for candidate coverage may change representatives. Each logical group retains its identity, membership target and required decision. The new reserved representative drives existing prompt and coverage mapping. Another required dependency prevents release. The packer retains its order and budgets. The runtime guard checks that every nonreleased baseline unit survives and the replacement pack fills the same number of slots.

## AR10 trace

| Original slot / group | Unit suffix | Evidence | Representative after replay |
|---|---|---|---|
| E1 / rule-1 | s5 | Full snapshot (copy), Retention = 35 days. | t1:r2 |
| E2 / rule-2 | s2 | Full snapshot, Retention = 35 days. | t1:r1 |
| E3 / rule-3 | t1:r2 | Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region | t1:r2 |
| E4 / rule-4 | t1:r1 | Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region | t1:r1 |
| E5 / rule-5 | s11 | Monthly archive, Retention = 12 months. | s11 |
| E6 / rule-6 | s8 | Transaction log, Retention = 7 days. | s8 |

Rule-3 continues to require the secondary-region snapshot-copy row. Rule-4 continues to require the primary-region full-snapshot row. Rule-1 and rule-2 independently resolve to those rows for retention. Rule-5 and rule-6 retain their archive and transaction-log targets. Their structured alternatives are outside the accepted pack. Reversing either accepted edge would discard Storage.

The released slots take rank 1 (deletion persistence) and rank 2 (deleted-account default retention). Only rank 1 adds a measured fact. Final evidence order follows.

1. `PRD-007_Atlas_Data_Retention_Requirements-0005:s1`
2. `PRD-007_Atlas_Data_Retention_Requirements-0003:t1:r6`
3. `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2`
4. `TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1`
5. `TEC-004_Database_Backup_and_Restore_Procedure-0002:s11`
6. `TEC-004_Database_Backup_and_Restore_Procedure-0002:s8`

## Candidate substitutions

Each allocated focused reservation was checked against every other packed slot. Source and row coordinates, original IDs, normalized fields, optional groups and pair-level outcomes are in the companion JSON. In this table E-numbers refer to the original pack.

| Question | Old slot / group | Container slot | Decision | Slot freed / backfill rank |
|---|---|---|---|---|
| AR02 | E6 / rule-1 | E1 | AUTHORITY_MISMATCH | No |
| AR02 | E6 / rule-1 | E2 | AUTHORITY_MISMATCH | No |
| AR02 | E6 / rule-1 | E3 | AUTHORITY_MISMATCH | No |
| AR02 | E6 / rule-1 | E4 | AUTHORITY_MISMATCH | No |
| AR02 | E6 / rule-1 | E5 | AUTHORITY_MISMATCH | No |
| AR05 | E6 / rule-1 | E1 | AUTHORITY_MISMATCH | No |
| AR05 | E6 / rule-1 | E2 | AUTHORITY_MISMATCH | No |
| AR05 | E6 / rule-1 | E3 | AUTHORITY_MISMATCH | No |
| AR05 | E6 / rule-1 | E4 | AUTHORITY_MISMATCH | No |
| AR05 | E6 / rule-1 | E5 | AUTHORITY_MISMATCH | No |
| AR10 | E1 / rule-1 | E2 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E1 / rule-1 | E3 | SAME_ROW_FULL_CONTAINS_CELL | Yes / 1 |
| AR10 | E1 / rule-1 | E4 | DISTINCT_RELATION | No |
| AR10 | E1 / rule-1 | E5 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E1 / rule-1 | E6 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E2 / rule-2 | E1 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E2 / rule-2 | E3 | DISTINCT_RELATION | No |
| AR10 | E2 / rule-2 | E4 | SAME_ROW_FULL_CONTAINS_CELL | Yes / 2 |
| AR10 | E2 / rule-2 | E5 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E2 / rule-2 | E6 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E3 / rule-3 | E1 | FULL_ROW_WOULD_BE_LOST | No |
| AR10 | E3 / rule-3 | E2 | FULL_ROW_WOULD_BE_LOST | No |
| AR10 | E3 / rule-3 | E4 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E3 / rule-3 | E5 | FULL_ROW_WOULD_BE_LOST | No |
| AR10 | E3 / rule-3 | E6 | FULL_ROW_WOULD_BE_LOST | No |
| AR10 | E4 / rule-4 | E1 | FULL_ROW_WOULD_BE_LOST | No |
| AR10 | E4 / rule-4 | E2 | FULL_ROW_WOULD_BE_LOST | No |
| AR10 | E4 / rule-4 | E3 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E4 / rule-4 | E5 | FULL_ROW_WOULD_BE_LOST | No |
| AR10 | E4 / rule-4 | E6 | FULL_ROW_WOULD_BE_LOST | No |
| AR10 | E5 / rule-5 | E1 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E5 / rule-5 | E2 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E5 / rule-5 | E3 | DISTINCT_RELATION | No |
| AR10 | E5 / rule-5 | E4 | DISTINCT_RELATION | No |
| AR10 | E5 / rule-5 | E6 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E6 / rule-6 | E1 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E6 / rule-6 | E2 | NO_STRUCTURAL_IDENTITY | No |
| AR10 | E6 / rule-6 | E3 | DISTINCT_RELATION | No |
| AR10 | E6 / rule-6 | E4 | DISTINCT_RELATION | No |
| AR10 | E6 / rule-6 | E5 | NO_STRUCTURAL_IDENTITY | No |

## Runtime and validation

The isolated candidate rebinds after baseline packing and reruns the existing packer only when a narrow reservation has a proven container. The ten synthetic scenarios passed. Deterministic replay matched every predicted packed ID.

The ten-case matched-model live regression completed. Nine final answers reproduced exactly, including the safe AR02 and donation refusals and the baseline Q030 refusal. All ten statuses matched. On AR10 the model omitted E1, the direct backup-expiry statement, and selected E2, the 30-day deleted-account purge rule. It retained the four backup schedules. The response passed grounding and citation checks, but the 30-day rule answers another question and introduces a new wrong relation. This fails the fast gate. Frozen Arabic10 generation, the broader focused tests, full Python suite and 35Q were therefore skipped. The experimental module and tests were removed and the selector was restored byte-for-byte. All 160 accepted source/configuration/test hashes match. No deployment occurred.

## Next step

Audit the answer-selection step offline on the frozen AR10 prompt. Trace why E2 was selected and E1 omitted, and check the same relation distinction across the frozen cases before proposing any change.

## Evidence inputs

The original packing trace and prerequisite-audit BASELINE plans were read from the October 21 frozen workspace. The fact map came from the project’s focused-rule duplicate-backfill evidence archive. The compact JSON records both pack sequences and the before/after fact IDs for every question.
