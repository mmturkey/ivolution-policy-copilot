# Remaining reservation audit and prerequisite experiment decision

Date: 31 October 2026. **STOP AFTER AUDIT. KEEP the accepted six-unit timing/payment binding. Do not implement a prerequisite patch on the present evidence.**

Prerequisites remain the largest *irrelevant-slot* class, but they do not show meaningful isolated required-fact displacement on the current accepted baseline. Removing their four irrelevant reservations, or the whole prerequisite class in a measurement-only control, leaves **18/32 facts and 3/10 complete**. No production edit, retrieval, Llama call, budget increase, model/Docker/gate change or Q030 fix occurred.

## 1. Current baseline and fresh measurement

Verified accepted timing-binding files against their checkpoint; production default remains six. The eight-unit experiment remains rejected. Recorded hashes for all 160 current application/script/test/configuration files; all remain unchanged at completion.

Freshly replayed the current planner and packer over all ten frozen post-filter/scored candidate inputs. Retained IDs/text and canonical coverage-group decisions match the accepted six-unit artifacts exactly. Recomputed gold-fact support and re-enumerated actual reserved slots from the fresh plan; no pre-timing-fix counts or old prompt IDs were assumed. In particular, AR08 prompt IDs are mapped from the current retained order rather than reused from the older review.

Gold facts are measurement annotations only. No gold IDs, question strings or policy terms were inserted into production logic. The complete audit machine data is `slots.json` in the evidence bundle.

## 2. All explicit reservation slots

There are **14 allocated explicit slots**, not the 22 pre-timing-fix slots. Unallocated/optional groups are not counted as consuming slots. Both families have implementation kind `focused_rule`; the creation reason distinguishes `cross_section_qualification_rule` (PREREQUISITE) from `candidate_coverage` (FOCUSED_RULE). Timing/payment has zero allocated slots on this frozen set after the accepted binding fix; that does not mean it was globally disabled.

| QID / evidence | Reservation class | Requested component/relation | Evidence subject/relation | Required facts | Another selected unit covers same fact? | Class |
|---|---|---|---|---|---|---|
| AR02 / E6 | FOCUSED_RULE (rule-1) | Repository scanning frequency/history and confirmed finding blocking the publication pipeline. | SEV1/SEV2/data-loss postmortem obligation; Postmortem mandatory after incidents, data loss or qualifying near misses. | None | False | IRRELEVANT |
| AR04 / E6 | PREREQUISITE (prerequisite-1) | Approval/annual limit for working from abroad; frozen translation confuses work and time off. | Previously rejected applicant re-referral eligibility; Exclusion for re-referral within six months of rejection. | None | False | IRRELEVANT |
| AR05 / E6 | FOCUSED_RULE (rule-1) | SEV2 acknowledgement, update cadence and escalation. | SEV1/SEV2/data-loss postmortem obligation; Postmortem mandatory after incidents, data loss or qualifying near misses. | None | False | IRRELEVANT |
| AR08 / E4 | PREREQUISITE (prerequisite-1) | Senior referral-bonus amount, installment milestones, taxable status and payroll channel. | Previously rejected applicant re-referral eligibility; Exclusion for re-referral within six months of rejection. | None | False | IRRELEVANT |
| AR08 / E5 | PREREQUISITE (prerequisite-2) | Senior referral-bonus amount, installment milestones, taxable status and payroll channel. | Hiring-manager/Talent Acquisition referral eligibility; Exclusion in the referrer hiring area. | None | False | IRRELEVANT |
| AR08 / E6 | PREREQUISITE (prerequisite-3) | Senior referral-bonus amount, installment milestones, taxable status and payroll channel. | Referrer receiving the same referral bonus; Continued employment on payment date is a receipt condition. | None | False | SUPPORTING |
| AR08 / E3 | PREREQUISITE (prerequisite-4) | Senior referral-bonus amount, installment milestones, taxable status and payroll channel. | Referral bonus availability after employee confirmation; Confirmation is a precondition for benefit availability. | None | False | SUPPORTING |
| AR09 / E6 | PREREQUISITE (prerequisite-1) | Annual-leave entitlement/carry-over for requested service/age scope; frozen age qualifier is defective. | Remote-working employee availability; Ongoing core-hours reachability duty, not a prior approval prerequisite. | None | False | IRRELEVANT |
| AR10 / E1 | FOCUSED_RULE (rule-1) | Deletion persistence plus full/copy snapshot, log and monthly archive retention. | Backup-type row: Full snapshot (copy), Retention = 35 days.; Retention value (and unrequested storage context for structured duplicate). | AR10-F3 | True | REQUIRED |
| AR10 / E2 | FOCUSED_RULE (rule-2) | Deletion persistence plus full/copy snapshot, log and monthly archive retention. | Backup-type row: Full snapshot, Retention = 35 days.; Retention value (and unrequested storage context for structured duplicate). | AR10-F2 | True | REQUIRED |
| AR10 / E3 | FOCUSED_RULE (rule-3) | Deletion persistence plus full/copy snapshot, log and monthly archive retention. | Backup-type row: Full snapshot (copy); Retention value (and unrequested storage context for structured duplicate). | AR10-F3 | True | REDUNDANT |
| AR10 / E4 | FOCUSED_RULE (rule-4) | Deletion persistence plus full/copy snapshot, log and monthly archive retention. | Backup-type row: Full snapshot; Retention value (and unrequested storage context for structured duplicate). | AR10-F2 | True | REDUNDANT |
| AR10 / E5 | FOCUSED_RULE (rule-5) | Deletion persistence plus full/copy snapshot, log and monthly archive retention. | Backup-type row: Monthly archive, Retention = 12 months.; Retention value (and unrequested storage context for structured duplicate). | AR10-F5 | False | REQUIRED |
| AR10 / E6 | FOCUSED_RULE (rule-6) | Deletion persistence plus full/copy snapshot, log and monthly archive retention. | Backup-type row: Transaction log, Retention = 7 days.; Retention value (and unrequested storage context for structured duplicate). | AR10-F4 | False | REQUIRED |

The prose copy/full-snapshot representatives are counted REQUIRED; their later structured repetitions are REDUNDANT. Thus an earlier canonical representative can have another selected duplicate without both being labeled redundant. Optional storage fields are not credited as requested facts. Two AR08 benefit conditions provide supporting context, not requested amount/tax/channel facts.

| Reservation class | Required | Supporting | Redundant | Irrelevant | Questions affected | Isolated required facts recovered by removing bad reservations |
|---|---:|---:|---:|---:|---:|---:|
| PREREQUISITE | 0 | 2 | 0 | 4 | 3 | 0 |
| FOCUSED_RULE | 4 | 0 | 2 | 2 | 3 | 0 |
| Total | 4 | 2 | 2 | 6 | 6 distinct questions | 0 in tested isolated controls |

## 3. Ranking and whether prerequisite work is warranted

Applying the requested order—irrelevant slots, measured displaced facts, redundancy, affected questions—PREREQUISITE ranks first: **4 irrelevant, 0 measured displaced facts, 0 redundant, 3 affected questions**. FOCUSED_RULE follows: **2 irrelevant, 0 measured displaced facts, 2 redundant, 3 affected questions**.

This separates slot-quality defects from causal fact recovery. Prerequisites are the worst slot-waste class, but no meaningful prerequisite-caused gold-fact loss was demonstrated after the timing fix. The Senior amount and both installment milestones are already retained now; its remaining tax/payroll facts never enter packing. Working-abroad facts remain below the normal-fill cutoff even after its unrelated prerequisite is removed. Annual-leave gold facts already survive despite its irrelevant remote-work reservation.

Therefore **a prerequisite binding implementation is not warranted in this task**. The strict deterministic improvement gate would fail. No alternative reservation patch is smuggled into this audit.

## 4. Exact prerequisite trace and semantics

The current code does not extract a positive prerequisite component object. It activates from global eligibility/conditions intent, calls `qualification_rule`, and accepts evidence that is not explicitly incompatible with at least one question component. Primary-source qualification rules need no positive subject match; other-source rules can pass on a single shared anchor. The fields below distinguish those actual code signals from human annotations of intended subject/relation.

| QID / ID | Intended subject/component | Actual subject/relation | Admission route / shared anchors | Truly prerequisite for requested subject? | Primary binding class |
|---|---|---|---|---|---|
| AR04 / E6 | Approval/annual limit for working from abroad; frozen translation confuses work and time off. | Previously rejected applicant re-referral eligibility; Exclusion for re-referral within six months of rejection. | OTHER_SOURCE_SHARED_ANCHOR / ['within'] | Eligibility restriction, not the requested prerequisite | WRONG_SUBJECT |
| AR08 / E4 | Senior referral-bonus amount, installment milestones, taxable status and payroll channel. | Previously rejected applicant re-referral eligibility; Exclusion for re-referral within six months of rejection. | PRIMARY_SOURCE_QUALIFICATION_RULE / ['candidate', 'referral'] | Eligibility restriction, not the requested prerequisite | WRONG_RELATION |
| AR08 / E5 | Senior referral-bonus amount, installment milestones, taxable status and payroll channel. | Hiring-manager/Talent Acquisition referral eligibility; Exclusion in the referrer hiring area. | PRIMARY_SOURCE_QUALIFICATION_RULE / [] | Eligibility restriction, not the requested prerequisite | WRONG_RELATION |
| AR08 / E6 | Senior referral-bonus amount, installment milestones, taxable status and payroll channel. | Referrer receiving the same referral bonus; Continued employment on payment date is a receipt condition. | PRIMARY_SOURCE_QUALIFICATION_RULE / [] | YES: condition for the requested benefit | CORRECT_BINDING |
| AR08 / E3 | Senior referral-bonus amount, installment milestones, taxable status and payroll channel. | Referral bonus availability after employee confirmation; Confirmation is a precondition for benefit availability. | OTHER_SOURCE_SHARED_ANCHOR / ['bonus', 'referral'] | YES: condition for the requested benefit | CORRECT_BINDING |
| AR09 / E6 | Annual-leave entitlement/carry-over for requested service/age scope; frozen age qualifier is defective. | Remote-working employee availability; Ongoing core-hours reachability duty, not a prior approval prerequisite. | OTHER_SOURCE_SHARED_ANCHOR / ['working'] | NO: ongoing work duty, not a prerequisite | WRONG_SUBJECT |

All six pass existing qualification detection and the no-explicit-mismatch test. The failure counts are **2 WRONG_SUBJECT, 2 WRONG_RELATION, 2 CORRECT_BINDING**. Other primary failure categories have zero cases. The match mechanism can be generic condition language, but that mechanism is not double-counted as another primary failure.

AR04's cross-source overlap is only **“within”**, not a work-abroad subject. AR09's is only **“working”**, not annual-leave entitlement. AR08's manager exclusion enters through the primary-source branch despite no shared subject anchors; its generic eligibility relation does not answer the requested amount/payment/tax/channel components. The same branch also admits a valid continued-employment condition with no literal shared anchors, illustrating why blindly requiring any keyword overlap would not be a safe fix. Its cross-source confirmation rule has actual `bonus`/`referral` overlap and valid benefit-availability context.

A future prerequisite guard would need positive requested prerequisite/condition relation AND subject/component support, abstaining from reservation on uncertainty while retaining ordinary ranking. This task does not implement such a guard because the expected fact-recovery benefit was not reproduced.

## 5. Cheap displacement controls—no production candidate

Only in private copied function namespaces, before bounded reservation allocation, filtered selected reservation groups and reran the unchanged six-unit packer on identical ranked evidence. No production function/file was patched. These are diagnostic controls, not proposed release modes:

- PREREQUISITE_OFF: remove every prerequisite group, including supporting conditions. This is a sensitivity test, not a recommended global removal.
- PREREQUISITE_IRRELEVANT_OFF: remove only the four freshly reviewed irrelevant prerequisite targets.
- FOCUSED_IRRELEVANT_OFF: remove only the two reviewed irrelevant focused rules.
- FOCUSED_REDUNDANT_OFF: remove the two allocated duplicate focused rules.

The latter targeted controls use reviewed frozen unit identities solely for causal measurement; they cannot be promoted as corpus-agnostic logic. The prior review supplied target identities, but their current text, slots and classifications were independently rechecked against the fresh replay. No gold facts are used to generate answers. All other classes, rules, source handling, input scores/order and six-unit/6000-character budgets remain intact.

| Control | Facts /32 | Complete /10 | Gained | Lost | Packs changed |
|---|---:|---:|---:|---:|---|
| BASELINE | 18 | 3 | 0 | 0 | None |
| PREREQUISITE_OFF | 18 | 3 | 0 | 0 | AR04, AR08, AR09 |
| PREREQUISITE_IRRELEVANT_OFF | 18 | 3 | 0 | 0 | AR04, AR08, AR09 |
| FOCUSED_IRRELEVANT_OFF | 18 | 3 | 0 | 0 | AR02 |
| FOCUSED_REDUNDANT_OFF | 18 | 3 | 0 | 0 | AR10 |

These isolated controls do not prove that every conceivable binding change or multi-class interaction is incapable of helping. They establish that the present prerequisite-only hypothesis has not met the requested evidence-improvement gate. No broader or combined ablation was performed.

| QID | Accepted baseline facts | Prerequisite irrelevant-only control facts | Gained | Lost |
|---|---:|---:|---:|---:|
| AR01 | 1 | 1 | 0 | 0 |
| AR02 | 2 | 2 | 0 | 0 |
| AR03 | 2 | 2 | 0 | 0 |
| AR04 | 0 | 0 | 0 | 0 |
| AR05 | 2 | 2 | 0 | 0 |
| AR06 | 2 | 2 | 0 | 0 |
| AR07 | 0 | 0 | 0 | 0 |
| AR08 | 3 | 3 | 0 | 0 |
| AR09 | 2 | 2 | 0 | 0 |
| AR10 | 4 | 4 | 0 | 0 |

No prerequisite-binding *candidate* was implemented. This table is a displacement control, not a misleading before/after claim for an invented fix.

## 6. Why freeing reservations did not recover facts

- AR04: removing re-referral eligibility substitutes paid-paternity-leave evidence. Its working-abroad unit, supporting both missing facts, remains at candidate rank 9.
- AR08: removing re-referral/manager exclusions substitutes a Junior amount and a structured duplicate of the already retained Senior payout facts. Taxable/payroll facts are absent before packing.
- AR09: removing the remote-work duty substitutes an unrequested less-than-one-year annual-leave row. Its two original gold facts already survive.
- AR10: removing allocated structured copy/full-snapshot duplicates causes the planner to reserve structured monthly/log duplicates instead. All six slots remain reserved. The deletion-persistence statement is candidate rank **1**, but cannot enter the reserved pack. This is duplicate backfilling, not a low retrieval rank or an unavailable fact.

## 7. Remaining fact availability

| QID | Required facts | Enter packing | Retained | Missing candidate ranks / pre-packing gap |
|---|---:|---:|---:|---|
| AR01 | 1 | 1 | 1 | None |
| AR02 | 3 | 3 | 2 | AR02-F3: 9 |
| AR03 | 2 | 2 | 2 | None |
| AR04 | 2 | 2 | 0 | AR04-F1: 9; AR04-F2: 9 |
| AR05 | 3 | 2 | 2 | AR05-F1: not in packing candidates |
| AR06 | 5 | 5 | 2 | AR06-F3: 7,11; AR06-F4: 11,23; AR06-F5: 11,23 |
| AR07 | 4 | 4 | 0 | AR07-F1: 13; AR07-F2: 13; AR07-F3: 13; AR07-F4: 13 |
| AR08 | 5 | 3 | 3 | AR08-F4: not in packing candidates; AR08-F5: not in packing candidates |
| AR09 | 2 | 2 | 2 | None |
| AR10 | 5 | 5 | 4 | AR10-F1: 1 |

Of 32 required facts, **29 reach packing; 18 survive**. Three missing facts are pre-packing losses (SEV2 acknowledgement and bonus tax/payroll); eleven are available but not retained. AR07 has zero allocated explicit reservations and an intact four-fact checklist at candidate rank 13, so a prerequisite patch cannot address that loss. AR06 likewise has no allocated explicit reservations and three unretained client-documentation/amount facts. Existing translation defects remain separate; this task does not rerun or fix them.

## 8. Reservation quality before/after and stage stops

Accepted baseline freshly measures REQUIRED4 / SUPPORTING2 / REDUNDANT2 / IRRELEVANT6. Prerequisite specifically measures REQUIRED0 / SUPPORTING2 / REDUNDANT0 / IRRELEVANT4. There is **no production candidate after-state** because no meaningful deterministic improvement was shown; do not present diagnostic group deletion as validated reservation-quality improvement. Newly filled global evidence can still be irrelevant, as the examples show.

No new synthetic tests were needed because no binding change was made. Replay assertions verify 50 records, ten exact baseline packs/plans, all 14 allocated slots, correct gold/provenance support, and invariant counts/results. An initial isolated driver quoting error occurred before any replay record; corrected only that diagnostic wrapper and reran once. No product test failed or was changed.

Ten-case Llama regression: **NOT RUN**. Arabic10 generation: **NOT RUN**. Focused/full Python suites: **NOT RUN**. Frozen35: **NOT RUN**. Those later stages were explicitly conditional on a beneficial deterministic candidate. Current-task Llama calls: **0**; retrieval calls: **0**. Historical accepted Arabic strict2/10 and 35Q34/35 are references, not remeasured current-task results. No new claim of full-suite or QA safety validation is made.

## 9. Decision and exact next experiment

**KEEP the accepted six-unit timing/payment binding. REJECT further prerequisite implementation at this stage; nothing needs reverting because no production change was made.** Prerequisite reservation precision is imperfect, but its removal has not recovered required facts on the accepted baseline.

**NEXT: FROZEN AUDIT OF `candidate_coverage` FOCUSED_RULE DUPLICATE BACKFILLING AT SIX UNITS—NO PATCH YET.**

The actual next reservation class to inspect is generic FOCUSED_RULE, especially AR10's duplicate refill chain, not another global capacity increase. Trace every allocated and unallocated prose/table group before bounded allocation, identify why alternative representations of already covered facts take freed slots, and measure whether a corpus-agnostic distinction can preserve the four unique retention facts while allowing the rank-1 persistence fact through. Use existing structural identities/field provenance; no policy-specific rules or gold-ID logic at runtime. Do not implement or claim benefit until that separate cheap replay shows zero losses and a real gain. The present two-duplicate removal already proves that merely deleting the current duplicates is insufficient.

This is a recommended next **audit**, not proof that a focused-rule fix is promotion-eligible. No reservation class has yet demonstrated positive isolated required-fact recovery in this task. Broader table/admin suppression or selector problems remain separate tasks. Retrieval, translation, extraction, packing/selector design, answerability, grounding/citations, model, Docker, presentation and Q030 remain untouched.
