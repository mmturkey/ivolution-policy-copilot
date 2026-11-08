# Evidence-budget and reservation diagnostic

Date: 29 October 2026. **Overall diagnosis: MIXED — capacity and reservation errors both matter.**

The unchanged-rule budget replay improves required-fact survival from **13/32 at six units** to **17/32 at eight**, **22/32 at ten**, and **28/32 at twelve**. Complete questions improve **2/10 → 3/10 → 5/10 → 7/10**. Larger capacity helps substantially, but additional structural reservations can consume the new slots incorrectly.

The strongest single-category six-slot ablation is timing/payment reservations OFF: **18/32 facts, 3/10 complete questions, five gained facts and none lost**. This is a diagnostic result, not a production change or evidence of safe final QA.

## 1. Exact setup and unchanged boundaries

The same frozen Arabic 10Q, frozen translations, source chunks, original required facts, already-filtered candidate units and frozen cross-encoder scores from the packing experiment were reused. Its 32 fact-level annotations are measurement only. No retrieval, translation, extraction, scoring model, Llama generation, answerability, grounding or final-answer evaluation ran. Only the existing planning/packing functions were replayed against saved inputs.

Before the experiments, all 60 baseline prompt slots and all 22 explicit coverage-group reservations were reviewed and saved in `slot_review.csv` / `reservation_review.json`. Their classification was completed before budget or ablation results were computed. A separate line-level trace of AR01's implicit dominant-source quota is reported below. Production code was inspected but never edited. All pre-existing application, script, test, Compose and environment hashes match the pre-task snapshot.

For the primary budget-only experiment, `max_statements` is the only changed input: 6, 8, 10 or 12. The existing planner recomputes assignments using exactly the same reservation logic and the new limit; the unchanged packer receives the same limit. Scores, ranked input ordering, 6,000-character budget, intent recognition, source rules and tie-breaks remain identical. This naturally allows more groups to become reserved; suppressing that effect would not represent the current algorithm at a larger budget.

A **separate fixed-six-plan control** preserves the original six-slot reservation assignments while increasing only final packing capacity. It is explicitly reported separately, not mixed into the primary budget-only result. It isolates whether new reservations consume added capacity.

Ablations ran **only after** the budget experiment. Each disables exactly one implemented reservation class before bounded allocation, at six units, with the same scores and input order. Changes are compiled into private in-memory function namespaces inside an isolated `/tmp` copy; no production function/file is patched. No two ablations are combined.

## 2. Current six-slot allocation

The planner creates candidate groups, marks required groups, and allocates representative unit IDs up to the count/character limits. The packer preselects those exact IDs before any global fill. Any remaining slots are filled by the existing scored/near-tie/source/intent allocation rules. Final prompt IDs E1–E6 are assigned after rank ordering.

The slot table below uses **final prompt-slot numbers**, not chronological allocation timestamps. Reserved units are physically admitted first; `GLOBAL_NON_RESERVED` units are admitted afterward even if their final rank places them before a reserved unit. Full canonical unit IDs, text and reasons are in the CSV/JSON; prompt IDs are request-local.

| QID | Packing candidates | Budget | Required | Supporting | Redundant | Irrelevant | Global fill slots | Facts lost at packing | Pre-packing facts lost |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| AR01 | 52 | 6 | 0 | 0 | 0 | 0 | 6 | None | None |
| AR02 | 36 | 6 | 0 | 0 | 0 | 1 | 5 | AR02-F3 | None |
| AR03 | 24 | 6 | 0 | 0 | 0 | 6 | 0 | AR03-F1, AR03-F2 | None |
| AR04 | 31 | 6 | 0 | 0 | 0 | 1 | 5 | AR04-F1, AR04-F2 | None |
| AR05 | 46 | 6 | 0 | 0 | 0 | 1 | 5 | None | AR05-F1 |
| AR06 | 71 | 6 | 0 | 0 | 0 | 0 | 6 | AR06-F3, AR06-F4, AR06-F5 | None |
| AR07 | 17 | 6 | 0 | 0 | 0 | 0 | 6 | AR07-F1, AR07-F2, AR07-F3, AR07-F4 | None |
| AR08 | 31 | 6 | 0 | 2 | 0 | 4 | 0 | AR08-F1, AR08-F2, AR08-F3 | AR08-F4, AR08-F5 |
| AR09 | 22 | 6 | 0 | 0 | 0 | 1 | 5 | None | None |
| AR10 | 46 | 6 | 4 | 0 | 2 | 0 | 0 | AR10-F1 | None |

Across 22 reserved slots: **4 REQUIRED, 2 SUPPORTING, 2 REDUNDANT, 14 IRRELEVANT**. Useful reserved slots are four under strict direct-fact counting, or six when the two supporting bonus conditions are included. The supporting classification is intentionally generous context credit; neither supporting slot counts as a requested gold fact. Labeling those two irrelevant instead would not change any measured budget/ablation result.

AR03 and AR08 have **zero global-fill slots** at baseline. AR10 also has zero, but four reserved units preserve requested facts while two repeat facts already represented by other reserved units. The six earlier STRUCTURAL_RESERVATION fact losses are therefore: two expense facts (AR03), three Senior payout facts (AR08), one deletion-persistence fact (AR10).

### All 60 baseline slots

Reservation types: `TIMING` = requested timing/payment group; `PREREQ` = cross-section qualification/prerequisite group; `FOCUSED` = generic heading-facet focused-rule group; `GLOBAL` = non-reserved fill.

| QID | Slot | Reservation type | Evidence ID | Supports required fact? | Redundant? | Reservation review |
|---|---:|---|---|---|---|---|
| AR01 | 1 | GLOBAL | E1 | AR01-F1 | NO | Global fill; not a reservation |
| AR01 | 2 | GLOBAL | E2 | No | NO | Global fill; not a reservation |
| AR01 | 3 | GLOBAL | E3 | No | NO | Global fill; not a reservation |
| AR01 | 4 | GLOBAL | E4 | No | NO | Global fill; not a reservation |
| AR01 | 5 | GLOBAL | E5 | No | NO | Global fill; not a reservation |
| AR01 | 6 | GLOBAL | E6 | No | NO | Global fill; not a reservation |
| AR02 | 1 | GLOBAL | E1 | No | NO | Global fill; not a reservation |
| AR02 | 2 | GLOBAL | E2 | No | NO | Global fill; not a reservation |
| AR02 | 3 | GLOBAL | E3 | No | NO | Global fill; not a reservation |
| AR02 | 4 | GLOBAL | E4 | No | NO | Global fill; not a reservation |
| AR02 | 5 | GLOBAL | E5 | AR02-F1, AR02-F2 | NO | Global fill; not a reservation |
| AR02 | 6 | FOCUSED | E6 | No | NO | IRRELEVANT |
| AR03 | 1 | TIMING | E1 | No | NO | IRRELEVANT |
| AR03 | 2 | TIMING | E2 | No | NO | IRRELEVANT |
| AR03 | 3 | TIMING | E3 | No | NO | IRRELEVANT |
| AR03 | 4 | TIMING | E4 | No | NO | IRRELEVANT |
| AR03 | 5 | TIMING | E5 | No | NO | IRRELEVANT |
| AR03 | 6 | TIMING | E6 | No | NO | IRRELEVANT |
| AR04 | 1 | GLOBAL | E1 | No | NO | Global fill; not a reservation |
| AR04 | 2 | GLOBAL | E2 | No | NO | Global fill; not a reservation |
| AR04 | 3 | GLOBAL | E3 | No | NO | Global fill; not a reservation |
| AR04 | 4 | GLOBAL | E4 | No | NO | Global fill; not a reservation |
| AR04 | 5 | GLOBAL | E5 | No | NO | Global fill; not a reservation |
| AR04 | 6 | PREREQ | E6 | No | NO | IRRELEVANT |
| AR05 | 1 | GLOBAL | E1 | No | NO | Global fill; not a reservation |
| AR05 | 2 | GLOBAL | E2 | AR05-F2 | NO | Global fill; not a reservation |
| AR05 | 3 | GLOBAL | E3 | AR05-F3 | NO | Global fill; not a reservation |
| AR05 | 4 | GLOBAL | E4 | AR05-F2, AR05-F3 | YES | Global fill; not a reservation |
| AR05 | 5 | GLOBAL | E5 | No | NO | Global fill; not a reservation |
| AR05 | 6 | FOCUSED | E6 | No | NO | IRRELEVANT |
| AR06 | 1 | GLOBAL | E1 | No | NO | Global fill; not a reservation |
| AR06 | 2 | GLOBAL | E2 | AR06-F1 | NO | Global fill; not a reservation |
| AR06 | 3 | GLOBAL | E3 | AR06-F1, AR06-F2 | NO | Global fill; not a reservation |
| AR06 | 4 | GLOBAL | E4 | AR06-F2 | YES | Global fill; not a reservation |
| AR06 | 5 | GLOBAL | E5 | No | NO | Global fill; not a reservation |
| AR06 | 6 | GLOBAL | E6 | No | NO | Global fill; not a reservation |
| AR07 | 1 | GLOBAL | E1 | No | NO | Global fill; not a reservation |
| AR07 | 2 | GLOBAL | E2 | No | NO | Global fill; not a reservation |
| AR07 | 3 | GLOBAL | E3 | No | NO | Global fill; not a reservation |
| AR07 | 4 | GLOBAL | E4 | No | NO | Global fill; not a reservation |
| AR07 | 5 | GLOBAL | E5 | No | NO | Global fill; not a reservation |
| AR07 | 6 | GLOBAL | E6 | No | NO | Global fill; not a reservation |
| AR08 | 1 | PREREQ | E1 | No | NO | SUPPORTING |
| AR08 | 2 | PREREQ | E2 | No | NO | IRRELEVANT |
| AR08 | 3 | PREREQ | E3 | No | NO | IRRELEVANT |
| AR08 | 4 | PREREQ | E4 | No | NO | SUPPORTING |
| AR08 | 5 | TIMING | E5 | No | NO | IRRELEVANT |
| AR08 | 6 | TIMING | E6 | No | NO | IRRELEVANT |
| AR09 | 1 | GLOBAL | E1 | AR09-F1, AR09-F2 | NO | Global fill; not a reservation |
| AR09 | 2 | GLOBAL | E2 | No | NO | Global fill; not a reservation |
| AR09 | 3 | GLOBAL | E3 | No | NO | Global fill; not a reservation |
| AR09 | 4 | GLOBAL | E4 | No | NO | Global fill; not a reservation |
| AR09 | 5 | GLOBAL | E5 | AR09-F1, AR09-F2 | YES | Global fill; not a reservation |
| AR09 | 6 | PREREQ | E6 | No | NO | IRRELEVANT |
| AR10 | 1 | FOCUSED | E1 | AR10-F3 | NO | REQUIRED |
| AR10 | 2 | FOCUSED | E2 | AR10-F2 | NO | REQUIRED |
| AR10 | 3 | FOCUSED | E3 | AR10-F3 | YES | REDUNDANT |
| AR10 | 4 | FOCUSED | E4 | AR10-F2 | YES | REDUNDANT |
| AR10 | 5 | FOCUSED | E5 | AR10-F5 | NO | REQUIRED |
| AR10 | 6 | FOCUSED | E6 | AR10-F4 | NO | REQUIRED |

“Redundant” in this table is scoped to requested gold facts: a row may add an unrequested storage field while duplicating its already represented retention fact. Global-fill rows are shown for completeness but do not contribute to the 22 explicit coverage-group reservation totals. “Global” means no explicit group membership; AR01's first five fills are additionally constrained by the implicit dominant-source quota below. Gold-fact descriptions are in the appendix.

### Additional implicit source reservation: AR01

AR01 has no explicit required coverage groups, but the packer's hard dominant-source branch restricts the first five admissions to the probation document. A line-level trace confirms the following actual allocation order. This is distinct from preselected group membership; it must not be silently counted as unconstrained global ranking.

| Source-constrained allocation slot | Final ID | Classification | Why |
|---:|---|---|---|
| 1 | E1 | REQUIRED | Six-month Level 5+ probation directly preserves AR01-F1. |
| 2 | E2 | SUPPORTING | Default three-month probation provides same-policy contrast/context, but is not the requested Level 5+ duration. |
| 3 | E3 | SUPPORTING | Written probation extension conditions qualify the same process, but are not the requested gold duration. |
| 4 | E4 | SUPPORTING | Confirmation-decision timing is process context, not the requested gold duration. |
| 5 | E5 | IRRELEVANT | Medical-insurance start timing does not answer probation duration. |

The sixth admission E6 is outside the five-slot quota and concerns post-confirmation notice. No requested fact is displaced in AR01. The dominant-source OFF ablation changes contextual selection but keeps 1/1 gold fact. These five implicit source-constrained slots are reported separately from the 22 explicit group slots; combining them would obscure their different mechanisms. Context classifications are human review, not extra factual-coverage credit.

## 3. Every reservation: creation reason and usefulness

The implementation creates these active classes:

- **Generic focused-rule:** a shared eligibility/conditions/timing/payment facet between the question and a section heading creates a unit-level group. The planner retains `candidate_coverage` as its reason. This does not establish relation-specific support.
- **Requested timing/payment:** within the eligibility/conditions branch, any candidate heading sharing the question's timing/payment facet can create a required group across the candidate pool. No requested subject/component binding is established at this creation step.
- **Cross-section prerequisite:** permissive qualification-rule grammar selects rules from the primary source and an eligible cross-source rule using anchor overlap and rank. Generic eligibility/conditions recognition can therefore reserve the wrong benefit's prerequisites.

| QID / ID | Group and creation reason | Classification | Exact text and review |
|---|---|---|---|
| AR02 / E6 | rule-1; candidate_coverage | IRRELEVANT | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.<br>**Review:** Postmortem trigger does not state scan frequency or finding/pipeline blocking. |
| AR03 / E1 | timing-1; requested_timing_or_payment_rule | IRRELEVANT | An engineer paged between 00:00 and 05:00 for more than 60 minutes starts the following working day no earlier than 13:00, with no loss of pay.<br>**Review:** On-call overnight recovery start time is not expense submission timing. |
| AR03 / E2 | timing-2; requested_timing_or_payment_rule | IRRELEVANT | Employees receive up to 30 calendar days of sick leave per year at full pay, and a further 60 days at 75% of basic pay.<br>**Review:** Sick-pay duration is not expense submission timing. |
| AR03 / E3 | timing-3; requested_timing_or_payment_rule | IRRELEVANT | Carried days must be consumed before 30 June.<br>**Review:** Annual-leave carry-over deadline is not an expense deadline. |
| AR03 / E4 | timing-4; requested_timing_or_payment_rule | IRRELEVANT | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues.<br>**Review:** Termination leave payout is not expense reimbursement. |
| AR03 / E5 | timing-5; requested_timing_or_payment_rule | IRRELEVANT | Unused days above the carry-over cap expire on 31 March of the following year.<br>**Review:** Unused leave expiry is not an expense deadline. |
| AR03 / E6 | timing-6; requested_timing_or_payment_rule | IRRELEVANT | The year runs from 1 January.<br>**Review:** Sick-leave year boundary is not an expense deadline. |
| AR04 / E6 | prerequisite-1; cross_section_qualification_rule | IRRELEVANT | Re-referral of a candidate rejected within the previous 6 months is not eligible.<br>**Review:** Candidate re-referral eligibility does not support working abroad. |
| AR05 / E6 | rule-1; candidate_coverage | IRRELEVANT | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact.<br>**Review:** Postmortem triggers do not supply SEV2 acknowledgement, update cadence or escalation. |
| AR08 / E2 | prerequisite-1; cross_section_qualification_rule | IRRELEVANT | Re-referral of a candidate rejected within the previous 6 months is not eligible.<br>**Review:** Rejected-candidate re-referral interval does not supply Senior amount, payout milestones, tax or channel. |
| AR08 / E3 | prerequisite-2; cross_section_qualification_rule | IRRELEVANT | Hiring managers and members of Talent Acquisition are not eligible for referrals into their own hiring area.<br>**Review:** Hiring-manager/Talent Acquisition exclusion is not a requested Senior payout fact. |
| AR08 / E4 | prerequisite-3; cross_section_qualification_rule | SUPPORTING | The referrer must still be employed on the payment date.<br>**Review:** Continued employment on payment date qualifies receipt of the same bonus, but is not a requested amount/milestone/tax/channel fact. |
| AR08 / E1 | prerequisite-4; cross_section_qualification_rule | SUPPORTING | The learning and development budget and the referral bonus become available only after confirmation.<br>**Review:** Confirmation prerequisite provides availability context for the same bonus, but supplies none of the requested gold facts. |
| AR08 / E5 | timing-5; requested_timing_or_payment_rule | IRRELEVANT | Accrued but unused leave is paid out on termination at the employee's basic daily rate; it is not paid out while employment continues.<br>**Review:** Annual-leave termination payout concerns a different benefit. |
| AR08 / E6 | timing-6; requested_timing_or_payment_rule | IRRELEVANT | Carried days must be consumed before 30 June.<br>**Review:** Annual-leave carry-over deadline concerns a different benefit. |
| AR09 / E6 | prerequisite-1; cross_section_qualification_rule | IRRELEVANT | Employees must be reachable during the core hours defined in the Flexible Working Hours Policy.<br>**Review:** Remote-work core-hours reachability does not supply annual-leave entitlement/carry-over. |
| AR10 / E1 | rule-1; candidate_coverage | REQUIRED | Full snapshot (copy), Retention = 35 days.<br>**Review:** Copied snapshot retention is a distinct requested backup type. |
| AR10 / E2 | rule-2; candidate_coverage | REQUIRED | Full snapshot, Retention = 35 days.<br>**Review:** Primary snapshot retention is a distinct requested backup type. |
| AR10 / E3 | rule-3; candidate_coverage | REDUNDANT | Table row: Backup type = Full snapshot (copy); Retention = 35 days; Storage = Secondary region<br>**Review:** Projected copied-snapshot row repeats the already reserved copy retention fact; secondary storage is unrequested context. |
| AR10 / E4 | rule-4; candidate_coverage | REDUNDANT | Table row: Backup type = Full snapshot; Retention = 35 days; Storage = Primary region<br>**Review:** Projected primary-snapshot row repeats the already reserved primary retention fact; storage is unrequested context. |
| AR10 / E5 | rule-5; candidate_coverage | REQUIRED | Monthly archive, Retention = 12 months.<br>**Review:** Monthly archive retention is a distinct requested backup type. |
| AR10 / E6 | rule-6; candidate_coverage | REQUIRED | Transaction log, Retention = 7 days.<br>**Review:** Transaction-log retention is a distinct requested backup type. |

### Exact failure patterns

**AR03 — timing/payment over-reservation and wrong component mapping.** “When”, payment language and the conditional expense query activate timing/payment/conditions intent. Headings such as “Rest after a night call-out”, “Paid sick leave” and “Carry-over and payout” share generic facets. Six unrelated units become required, including a sick-leave year boundary. Both expense deadlines are available but no slot remains. This is not exact duplicate reservation: the six statements are distinct, but their subject/relation is wrong.

**AR08 — prerequisite plus timing/payment over-reservation.** Four qualification/availability slots and two annual-leave timing slots fill the baseline pack. Two same-bonus conditions receive supporting-context credit; rejected-candidate eligibility, hiring-role exclusion and annual-leave payout/carry-over do not supply the requested Senior amount/milestones/tax/channel. Either prerequisite-only OFF or timing/payment-only OFF releases enough capacity for three payout facts. Two separate tax/payroll facts were removed upstream before packing.

**AR10 — duplicate representation plus generic focused-rule over-reservation.** The “Backup schedule” heading shares timing intent with the deletion/retention query. Each unit can become a focused rule, so primary/copy flattened retention facts and their projected table rows reserve four slots for two requested facts. Log and archive occupy the remaining two. Deletion persistence is outside that schedule section. At larger limits the same rule reserves extra row duplicates and storage-context fragments, continuing to exclude persistence.

This is **not the `classification_row` reservation class**: AR10's table units are reserved as generic `focused_rule` groups. A dedicated classification-row ablation therefore has no effect. Similarly, AR07 has an intact list unit but no active list/set reservation to disable; its loss is a ranking/capacity cutoff. No fictitious “list reservation OFF” was tested.

AR04 and AR09 also show wrong-benefit prerequisite mapping, but their removal does not recover extra facts in this set. AR02/AR05 reserve postmortem triggers through a shared “when”/timing heading rather than their requested scan/response properties. Source balancing is not the primary cause of the six structural-loss facts.

## 4. Budget-only comparison: unchanged rules

| Budget | Facts surviving /32 | Complete Q /10 | Avg units | Avg evidence tokens | Mean packing latency | Mean planning latency |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 13/32 | 2/10 | 6.0 | 286.8 | 0.915 ms | 3.661 ms |
| 8 | 17/32 | 3/10 | 8.0 | 375.7 | 1.159 ms | 3.148 ms |
| 10 | 22/32 | 5/10 | 10.0 | 461.2 | 1.268 ms | 2.665 ms |
| 12 | 28/32 | 7/10 | 11.8 | 541.8 | 1.471 ms | 3.170 ms |

Twelve is an upper-bound diagnostic, not a suggested production setting. AR01 packs only ten units at that limit because the unchanged dominant-document branch exhausts its permitted pool; its required fact is already present. All other cases reach the tested count. Latencies are local planning/packing timings only, excluding token measurement and all unavailable generation/retrieval latency.

| QID | Six | Eight | Ten | Twelve | Required facts |
|---|---:|---:|---:|---:|---:|
| AR01 | 1 | 1 | 1 | 1 | 1 |
| AR02 | 2 | 2 | 3 | 3 | 3 |
| AR03 | 0 | 2 | 2 | 2 | 2 |
| AR04 | 0 | 0 | 2 | 2 | 2 |
| AR05 | 2 | 2 | 2 | 2 | 3 |
| AR06 | 2 | 3 | 3 | 5 | 5 |
| AR07 | 0 | 0 | 0 | 4 | 4 |
| AR08 | 0 | 1 | 3 | 3 | 5 |
| AR09 | 2 | 2 | 2 | 2 | 2 |
| AR10 | 4 | 4 | 4 | 4 | 5 |

### Separate fixed-six-reservation-plan control

This control answers a narrower question: how much would extra capacity recover if the planner did not allocate *additional* reservations? It does not remove any original reservation and is not used as the primary unchanged-rule budget result.

| Budget | Normal replanning facts / complete Q | Fixed original plan facts / complete Q |
|---:|---|---|
| 6 | 13/32; 2/10 | 13/32; 2/10 |
| 8 | 17/32; 3/10 | 20/32; 4/10 |
| 10 | 22/32; 5/10 | 23/32; 6/10 |
| 12 | 28/32; 7/10 | 29/32; 8/10 |

At eight, additional reservations cost three recovered facts relative to the fixed-plan control: two Senior payment facts and deletion persistence. At ten/twelve, the remaining one-fact control gap is deletion persistence. At twelve, the fixed plan reaches **29/32**, the maximum available at this frozen packing boundary; the three pre-packing facts remain unavailable regardless of count.

## 5. Isolated reservation ablations at six units

Only one implemented class is disabled per run; no budget increase accompanies these ablations. Filtering happens after group creation/topic checks and before bounded allocation, so other groups keep their IDs and semantics and can use freed slots. The source/dominant ablation separately disables only the hard dominant-document reservation at planning/packing; ordinary source tie-breaks remain intact.

| Disabled reservation | Fact survival | Complete Q | Facts gained vs baseline | Facts lost vs baseline |
|---|---:|---:|---|---|
| Requested timing/payment | 18/32 | 3/10 | AR03-F1, AR03-F2, AR08-F1, AR08-F2, AR08-F3 | None |
| Cross-section prerequisites | 16/32 | 2/10 | AR08-F1, AR08-F2, AR08-F3 | None |
| Generic heading-facet focused rules | 12/32 | 2/10 | AR10-F1 | AR10-F4, AR10-F5 |
| Classification/table-row groups | 13/32 | 2/10 | None | None |
| Broad sibling-section groups | 13/32 | 2/10 | None | None |
| Hard dominant-document reservation | 13/32 | 2/10 | None | None |

Timing/payment OFF recovers AR03's two deadlines and AR08's three Senior payout facts, with no measured gold-fact loss. Prerequisite OFF also recovers the same three Senior facts; these gains overlap and **must not be added together**. Generic focused-rule OFF recovers AR10 deletion persistence but loses transaction-log and archive retention: broad removal is not a safe inferred remedy.

Classification-row and broad-sibling classes exist in code but have zero required slot allocations in these ten baseline packs, so their no-op results are expected and do not prove they are safe to remove elsewhere. Dominant-document reservation is active only for AR01 here and does not affect requested-fact survival. Explicit eligibility recognition is a trigger for prerequisite/timing generation, not an independent slot class; no combined “eligibility OFF” intent rewrite was performed. Version-comparison pair logic exists but is inactive for this frozen set and was not ablated.

## 6. Per-question primary diagnosis

Primary labels identify the dominant observed mechanism, not an exhaustive list of every flaw. `OTHER` means no observed packing loss for AR01/AR09. AR08 uses RESERVATION_LIMITED for the three displaced payout facts while explicitly retaining its two independent upstream losses.

| QID | Primary cause | Evidence |
|---|---|---|
| AR01 | OTHER | No packing loss: 1/1 fact is already retained. Dominant-document ablation changes non-gold allocation only. |
| AR02 | BUDGET_LIMITED | 2/3 at 6 and 8; 3/3 at 10. Removing the irrelevant generic reservation alone does not recover the pipeline-blocking fact. |
| AR03 | RESERVATION_LIMITED | All six slots reserved for unrelated timing/payment units. Timing/payment OFF recovers both expense facts at the same six slots; budget 8 also recovers them by adding capacity around the waste. |
| AR04 | BUDGET_LIMITED | 0/2 at 6 and 8, 2/2 at 10. The irrelevant re-referral prerequisite wastes a slot, but its isolated ablation does not recover the work-abroad facts. |
| AR05 | PRE_PACKING_LOSS | 2/3 at every budget. Acknowledgement was projected out and its flattened copy suppressed before packing; no reservation ablation restores it. |
| AR06 | BUDGET_LIMITED | No required structural slots. 2/5 at six, 3/5 at 8/10 and 5/5 at 12 with unchanged scores/order/rules. |
| AR07 | BUDGET_LIMITED | No required list reservation. The intact checklist is below the six/eight/ten cutoff and survives at 12: 0/4 → 4/4. |
| AR08 | RESERVATION_LIMITED | Primary post-packing loss is three Senior payout facts: either timing/payment OFF or prerequisite OFF recovers all three at six slots. Independently, two tax/payroll facts never enter packing and cannot be fixed by any tested budget. |
| AR09 | OTHER | No gold packing loss: both original expected facts are retained at all budgets. Remote-work prerequisite is irrelevant but does not displace gold here; translation remains outside this experiment. |
| AR10 | BOTH | Six-slot plan has two redundant representations. Replanning at 8/10/12 reserves every added slot for more schedule/context units and still misses deletion persistence. Increasing capacity to eight while freezing the original six-slot plan retains 5/5. Generic-rule OFF at six gains persistence but loses log/archive facts. |

Overall: **MIXED**. Capacity is materially restrictive: ten units recover nine additional facts and twelve recover fifteen. But eight/ten reach only 17/22 facts, rather than the illustrative 25+ capacity-only result, and the extra-reservation/control gap plus same-budget ablations demonstrate independent reservation mistakes. Three upstream facts cannot be fixed here. No single-cause attribution explains all ten questions.

## 7. Token cost and compatibility

Token estimates use the actual installed Llama GGUF vocabulary/merges via read-only `/api/show`; no generation or model loading is requested. Metadata reports an **8,192-token native context limit**. The prior frozen diagnostic used a **4,096-token context envelope**, 512 output allowance and 256 transport reserve. Both comparisons are shown conceptually; no runtime configuration was changed.

| Unit budget | Avg evidence tokens | Max evidence tokens | Avg full-prompt tokens | Max full-prompt tokens | Max prompt + 768 allowance | Headroom under 4,096 |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 286.8 | 378 | 1041.9 | 1236 | 2004 | 2092 |
| 8 | 375.7 | 479 | 1160.9 | 1510 | 2278 | 1818 |
| 10 | 461.2 | 583 | 1266.0 | 1672 | 2440 | 1656 |
| 12 | 541.8 | 702 | 1361.6 | 1832 | 2600 | 1496 |

Eight and ten units are comfortably within the frozen 4,096-token envelope in this dataset. Even the twelve-unit upper bound has a maximum estimated total of 2,600 including output/reserve. These local token counts are estimates of the unchanged prompt template, not measured server inference usage or a guarantee for longer future inputs.

**Compatibility is separate from token fit.** Production `StatementEvidenceSelector` construction accepts at most eight units; `EvidenceSelectionGeneration` accepts only E1–E8 and at most eight IDs; the ordinary extractive service also caps pack size at eight. The diagnostic calls pure planning/packing functions directly for ten/twelve, without changing those constraints. Ten/twelve cannot be promoted merely by changing one production budget value. No schema, prompt or selector change was made.

## 8. Validation, files and limits

- 40 primary budget replays, 40 separately labeled fixed-plan capacity controls, 60 one-category ablation replays, and one additional AR01 line-level allocation trace: **141 packing calls**, with no model or answerability calls.
- All ten six-slot packs reproduce the original ordered IDs/text; baseline coverage-group decisions reproduce exactly.
- Candidate units, scores and order remain identical across runs; only the stated budget/category control varies. All compared budgets keep the 6,000-character limit.
- Reservation review accounts for all 60 prompt slots and all 22 explicit reservations. Four directly useful reserved facts, two supporting-context slots and two redundant slots are kept distinct from 14 irrelevant ones.
- Only this Markdown report is added to the project. Harnesses, manual annotations, scores, raw outputs, CSV/JSON and hashes are in the workspace evidence archive. No production or test code was changed.
- No Python full suite or generation benchmark was run: this is a no-code-change diagnostic. No final answer, refusal rate, grounding or citation quality was scored. No 35Q, deployment, new model, retrieval or translation change occurred.

The gold rubric measures requested factual coverage, not exact-ID equality. Duplicate labels for AR10 reflect duplicate *requested retention facts*, not identical source text: row storage fields may remain useful in other questions. The two supporting bonus conditions are human context judgments, not additional gold-fact credit. Results are limited to the frozen ten cases and do not establish global safety of an ablation.

## 9. Smallest next experiment

**NEXT: FIX SPECIFIC RESERVATION CLASS**

Target only `requested_timing_or_payment_rule` creation: investigate a corpus-agnostic subject/component binding that prevents an expense timing request from reserving sick-leave/annual-leave timing, and prevents unrelated payout headings from occupying bonus slots. Keep the six-slot baseline and every downstream safeguard fixed while validating that narrow class. The OFF ablation is a causal probe, **not a recommendation to delete the class wholesale**.

This is the smallest supported next experiment because it gains five required facts at the same budget with no observed gold-fact loss, exceeding the four-fact gain of the primary eight-unit replay. The system still has genuine capacity limits and the separate generic-focused-rule duplication problem; this recommendation does not claim one timing fix will solve them. It does not authorize implementation or promotion now.

## Appendix A — fact IDs

| Fact ID | Required fact |
|---|---|
| AR01-F1 | Level 5+ probation is six months |
| AR02-F1 | Scan on every push |
| AR02-F2 | Scan nightly across full history |
| AR02-F3 | Confirmed finding blocks pipeline |
| AR03-F1 | Submit within 30 calendar days of incurring expense |
| AR03-F2 | After 60 days claims are not reimbursed |
| AR04-F1 | Working abroad requires written People Operations approval |
| AR04-F2 | Working abroad limit is 20 calendar days per year |
| AR05-F1 | SEV2 acknowledgement is 15 minutes |
| AR05-F2 | SEV2 updates every 60 minutes |
| AR05-F3 | SEV2 escalation on-call lead within 30 minutes |
| AR06-F1 | International hotel limit USD 180 per night |
| AR06-F2 | Hotel receipt required |
| AR06-F3 | International client entertainment limit USD 75 per head |
| AR06-F4 | Client entertainment receipt required |
| AR06-F5 | Client entertainment attendee list required |
| AR07-F1 | Release branch checks green including integration suite |
| AR07-F2 | Release feature flags off by default |
| AR07-F3 | Migrations second-engineer reviewed and backwards compatible |
| AR07-F4 | Release note drafted and linked in deployment ticket |
| AR08-F1 | Senior bonus EGP 20000 |
| AR08-F2 | Senior first half paid at start |
| AR08-F3 | Senior second half paid at six months |
| AR08-F4 | Bonus is taxable income |
| AR08-F5 | Bonus paid through payroll |
| AR09-F1 | Current service 5–9 years annual leave 25 working days |
| AR09-F2 | Current service 5–9 years carry-over cap eight days |
| AR10-F1 | Live deletion persists in backups until expiry |
| AR10-F2 | Primary full snapshot retained 35 days |
| AR10-F3 | Copied full snapshot retained 35 days |
| AR10-F4 | Transaction log retained seven days |
| AR10-F5 | Monthly archive retained twelve months |

## Appendix B — canonical ID mapping for baseline slots

| QID / prompt ID | Canonical unit ID |
|---|---|
| AR01 / E1 | HR-005_Probation_and_Confirmation_Policy-0002:s2 |
| AR01 / E2 | HR-005_Probation_and_Confirmation_Policy-0002:s1 |
| AR01 / E3 | HR-005_Probation_and_Confirmation_Policy-0004:s1 |
| AR01 / E4 | HR-005_Probation_and_Confirmation_Policy-0003:s2 |
| AR01 / E5 | HR-005_Probation_and_Confirmation_Policy-0006:s1 |
| AR01 / E6 | HR-005_Probation_and_Confirmation_Policy-0005:s2 |
| AR02 / E1 | TEC-006_Secrets_Management_Standard-0004:s2 |
| AR02 / E2 | TEC-006_Secrets_Management_Standard-0002:s2 |
| AR02 / E3 | TEC-006_Secrets_Management_Standard-0004:s4 |
| AR02 / E4 | TEC-006_Secrets_Management_Standard-0005:s1 |
| AR02 / E5 | TEC-006_Secrets_Management_Standard-0006:s1 |
| AR02 / E6 | TEC-009_Postmortem_Policy_and_Template-0002:s1 |
| AR03 / E1 | TEC-008_On-call_Rotation_Handbook-0005:s1 |
| AR03 / E2 | HR-012_Sick_Leave_and_Medical_Certificates-0004:s1 |
| AR03 / E3 | HR-001_Annual_Leave_Policy-0005:s2 |
| AR03 / E4 | HR-001_Annual_Leave_Policy-0005:s3 |
| AR03 / E5 | HR-001_Annual_Leave_Policy-0005:s1 |
| AR03 / E6 | HR-012_Sick_Leave_and_Medical_Certificates-0004:s2 |
| AR04 / E1 | HR-001_Annual_Leave_Policy-0003:t1:r3 |
| AR04 / E2 | HR-001_Annual_Leave_Policy-0003:t1:r2 |
| AR04 / E3 | HR-001_Annual_Leave_Policy-0003:t1:r4 |
| AR04 / E4 | HR-001_Annual_Leave_Policy-0003:t1:r1 |
| AR04 / E5 | HR-001_Annual_Leave_Policy-0003:s2 |
| AR04 / E6 | HR-014_Employee_Referral_Bonus_Programme-0004:s3 |
| AR05 / E1 | TEC-002_Incident_Response_and_Severity_Matrix-0004:s1 |
| AR05 / E2 | TEC-002_Incident_Response_and_Severity_Matrix-0002:s7 |
| AR05 / E3 | TEC-002_Incident_Response_and_Severity_Matrix-0002:s8 |
| AR05 / E4 | TEC-002_Incident_Response_and_Severity_Matrix-0002:t1:r2 |
| AR05 / E5 | TEC-002_Incident_Response_and_Severity_Matrix-0005:s2 |
| AR05 / E6 | TEC-009_Postmortem_Policy_and_Template-0002:s1 |
| AR06 / E1 | HR-006_Expense_and_Reimbursement_Policy-0003:s13 |
| AR06 / E2 | HR-006_Expense_and_Reimbursement_Policy-0003:s14 |
| AR06 / E3 | HR-006_Expense_and_Reimbursement_Policy-0003:t1:r5 |
| AR06 / E4 | HR-006_Expense_and_Reimbursement_Policy-0003:s15 |
| AR06 / E5 | HR-006_Expense_and_Reimbursement_Policy-0003:s4 |
| AR06 / E6 | HR-006_Expense_and_Reimbursement_Policy-0003:s7 |
| AR07 / E1 | PRD-009_Atlas_Accessibility_Requirements-0002:s2 |
| AR07 / E2 | TEC-004_Database_Backup_and_Restore_Procedure-0004:s1 |
| AR07 / E3 | TEC-001_Production_Deployment_Runbook-0002:s1 |
| AR07 / E4 | PRD-008_Atlas_Roadmap_FY2026_internal-0005:s1 |
| AR07 / E5 | TEC-007_Release_and_Versioning_Policy-0006:s1 |
| AR07 / E6 | TEC-001_Production_Deployment_Runbook-0004:s2 |
| AR08 / E1 | HR-005_Probation_and_Confirmation_Policy-0006:s2 |
| AR08 / E2 | HR-014_Employee_Referral_Bonus_Programme-0004:s3 |
| AR08 / E3 | HR-014_Employee_Referral_Bonus_Programme-0004:s2 |
| AR08 / E4 | HR-014_Employee_Referral_Bonus_Programme-0004:s1 |
| AR08 / E5 | HR-001_Annual_Leave_Policy-0005:s3 |
| AR08 / E6 | HR-001_Annual_Leave_Policy-0005:s2 |
| AR09 / E1 | HR-001_Annual_Leave_Policy-0003:t1:r3 |
| AR09 / E2 | HR-001_Annual_Leave_Policy-0003:t1:r2 |
| AR09 / E3 | HR-001_Annual_Leave_Policy-0003:t1:r4 |
| AR09 / E4 | HR-001_Annual_Leave_Policy-0003:s4 |
| AR09 / E5 | HR-001_Annual_Leave_Policy-0003:s3 |
| AR09 / E6 | HR-003_Remote_Work_Policy-0004:s2 |
| AR10 / E1 | TEC-004_Database_Backup_and_Restore_Procedure-0002:s5 |
| AR10 / E2 | TEC-004_Database_Backup_and_Restore_Procedure-0002:s2 |
| AR10 / E3 | TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r2 |
| AR10 / E4 | TEC-004_Database_Backup_and_Restore_Procedure-0002:t1:r1 |
| AR10 / E5 | TEC-004_Database_Backup_and_Restore_Procedure-0002:s11 |
| AR10 / E6 | TEC-004_Database_Backup_and_Restore_Procedure-0002:s8 |
