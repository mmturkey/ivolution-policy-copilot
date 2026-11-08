# Evidence budget 8 revalidation

Date: 31 October 2026. **REJECT / REVERT EIGHT-UNIT EXPERIMENT; KEEP SIX-UNIT ACCEPTED BINDING — CAPACITY_HARMFUL.** Accepted timing/payment subject binding remains intact; production/default evidence budget remains six. No deployment.

## 1. Accepted baseline and checkpoint

Verified the four accepted source/test files byte-for-byte against the archived timing-binding candidate. A separate `accepted_checkpoint/` stores only those four files plus their hash manifest, before the budget experiment. An isolated checkpoint was used instead of committing the repository's unrelated existing working-tree changes. The previously accepted results are 18/32 facts, 3/10 complete, Arabic strict 2/10, two wrong-relation answers, three false refusals, 1163 passed/0 failed/1 xfailed and frozen35 34/35 with Q030 alone failing. That baseline is not replaced by historical 35/35.

## 2. Exact experimental variable

An isolated diagnostic calls the unchanged planner and packer with `max_statements=6` versus `8`, keeping the accepted subject-binding scorer, saved ranked candidates, order, reservations logic, source rules, table projection, deduplication and 6000-character limit identical. Production constructors/defaults are unmodified. The existing schema already accepts E1–E8. No selector/prompt/schema/gate/model/Docker changes were made.

No ingestion or retrieval was rerun. Arabic packing reused exact post-extraction/scored candidates and gold annotations. Six-unit units/texts reproduce the accepted frozen pack exactly. Three extra fast cases lack saved post-packing candidate traces, so the unchanged service preprocessing and selector were replayed over saved retrieval at six/eight units with a stub generator (zero Llama calls). Six-unit outputs were asserted equal to the accepted baseline before using their eight-unit packs.

The first direct-selector preparation of those three cases had skipped service metadata cleanup. Its Q030 response was excluded, never scored as candidate evidence. The driver was stopped; five valid completed Arabic calls were retained and reused. Corrected preparation restores the unchanged service path and baseline checks. This was a diagnostic-harness correction, not a production/filter change. The excluded response is archived separately; an interrupted unsaved call may also have reached Ollama and is not used as evidence.

## 3. Deterministic packing comparison

| QID | Six-unit facts | Eight-unit facts | Gained | Lost | Complete six | Complete eight |
|---|---:|---:|---:|---:|---|---|
| AR01 | 1 | 1 | 0 | 0 | True | True |
| AR02 | 2 | 2 | 0 | 0 | False | False |
| AR03 | 2 | 2 | 0 | 0 | True | True |
| AR04 | 0 | 0 | 0 | 0 | False | False |
| AR05 | 2 | 2 | 0 | 0 | False | False |
| AR06 | 2 | 3 | 1 | 0 | False | False |
| AR07 | 0 | 0 | 0 | 0 | False | False |
| AR08 | 3 | 3 | 0 | 0 | False | False |
| AR09 | 2 | 2 | 0 | 0 | True | True |
| AR10 | 4 | 4 | 0 | 0 | False | False |

**18/32 → 19/32 facts; 3/10 → 3/10 complete. One fact gained, zero facts lost.** The gained fact is the international client-entertainment per-head amount (AR06-F3). It does not supply missing receipts/attendee documentation. The pack-only strict preservation gate passes, but this is a modest gain, not a large recovery.

| Metric | Six units | Eight units |
|---|---:|---:|
| average_units | 6 | 8 |
| average_evidence_tokens | 282.5 | 375.8 |
| max_evidence_tokens | 378 | 479 |
| average_prompt_tokens | 996.7 | 1115 |
| max_prompt_tokens | 1236 | 1510 |

Budget 6 indicative pure packing mean: 1.595 ms (ten saved-input calls, not a system latency benchmark).

Budget 8 indicative pure packing mean: 1.200 ms (ten saved-input calls, not a system latency benchmark).

## 4. Added capacity and physical E7/E8

Final prompt ordering can place newly admitted units before old units. Therefore the twenty *new units* differ from the twenty units occupying physical positions E7/E8. Both classifications are reported; old units moved to E7/E8 are not mislabeled newly recovered information.

| Classification | Twenty newly admitted units | Physical E7/E8 units |
|---|---:|---:|
| REQUIRED_FACT | 1 | 1 |
| SUPPORTING_CONTEXT | 2 | 2 |
| REDUNDANT | 5 | 4 |
| IRRELEVANT | 12 | 13 |

These are measurement-only scope/fact reviews, never runtime rules. Repeated required-fact representations count REDUNDANT when the six-unit pack already supports them. Wrong severity/band/currency context is not credited as a new requested fact.

| QID | Slot | New unit? | Classification | Text |
|---|---:|---|---|---|
| AR01 | E7 | False | IRRELEVANT | After confirmation the notice period is defined in the employment contract. |
| AR01 | E8 | True | IRRELEVANT | A written check-in at the end of week 4, held by the line manager. |
| AR02 | E7 | True | IRRELEVANT | Every secret used by a service is stored in the secrets manager and injected at runtime. |
| AR02 | E8 | False | IRRELEVANT | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact. |
| AR03 | E7 | True | SUPPORTING_CONTEXT | Self-booked travel is reimbursed only where the travel desk confirms in writing that it could not provide an equivalent option. |
| AR03 | E8 | True | IRRELEVANT | A phased return at 60% of contracted hours on full pay is available for the first 4 weeks after maternity leave. |
| AR04 | E7 | True | IRRELEVANT | Employees are entitled to 10 working days of paid paternity leave, to be taken within 60 days of the birth. |
| AR04 | E8 | False | IRRELEVANT | Re-referral of a candidate rejected within the previous 6 months is not eligible. |
| AR05 | E7 | False | IRRELEVANT | A postmortem is mandatory for every SEV1 and SEV2 incident, for any data loss regardless of severity, and for any near miss where a small change in timing would have caused client impact. |
| AR05 | E8 | True | REDUNDANT | Table row: Severity = SEV1; Definition = Service unavailable for most clients, or confirmed data loss; Update cadence = Every 30 minutes; Escalation = Immediate to VP Engineering |
| AR06 | E7 | True | REQUIRED_FACT | Client entertainment per head, International (USD) = 75. |
| AR06 | E8 | True | IRRELEVANT | Client entertainment per head, Domestic (EGP) = 800. |
| AR07 | E7 | True | IRRELEVANT | Security fixes are described without detail that would assist exploitation. |
| AR07 | E8 | True | IRRELEVANT | Trunk-based development; feature branches live no longer than 3 days. Release branches are cut only for the quarterly mobile app submission. Every change reaches production behind a feature flag unless it is a pure bug fix. |
| AR08 | E7 | False | IRRELEVANT | Hiring managers and members of Talent Acquisition are not eligible for referrals into their own hiring area. |
| AR08 | E8 | False | SUPPORTING_CONTEXT | The referrer must still be employed on the payment date. |
| AR09 | E7 | True | REDUNDANT | Less than 1 year, Annual leave (working days) = 21 (pro-rated). |
| AR09 | E8 | False | IRRELEVANT | Employees must be reachable during the core hours defined in the Flexible Working Hours Policy. |
| AR10 | E7 | True | REDUNDANT | Table row: Backup type = Monthly archive; Retention = 12 months; Storage = Cold storage |
| AR10 | E8 | True | REDUNDANT | Table row: Backup type = Transaction log; Retention = 7 days; Storage = Primary region |

Complete unit IDs, classifications/reasons and all newly admitted units (including earlier slots) are in `added_units.json` in the evidence archive.

## 5. Reservation and order effects

All original six-unit evidence units remain present in the eight-unit packs. First-six order is stable in four questions and changes in six because added units are sorted into their ranked positions. No original evidence was displaced. The request-local evidence IDs consequently move; exact-ID equality is not the factual metric.

| QID | Groups 6 / 8 | Allocated reservations 6 / 8 | First six stable? |
|---|---|---|---|
| AR01 | 0 / 0 | 0 / 0 | False |
| AR02 | 5 / 5 | 1 / 1 | False |
| AR03 | 0 / 0 | 0 / 0 | True |
| AR04 | 1 / 1 | 1 / 1 | False |
| AR05 | 1 / 1 | 1 / 1 | False |
| AR06 | 0 / 0 | 0 / 0 | True |
| AR07 | 10 / 10 | 0 / 0 | True |
| AR08 | 4 / 4 | 4 / 4 | False |
| AR09 | 1 / 1 | 1 / 1 | False |
| AR10 | 22 / 22 | 6 / 8 | True |

Created group counts do not change. AR10 newly allocates its seventh/eighth existing groups: structured monthly-archive and transaction-log rows duplicate already retained prose facts, rather than restoring deletion persistence. Exact allocated group/unit IDs and first-six mappings are preserved in `analysis.json`. Reservation logic was not changed to compensate.

## 6. Context safety

Token counts use the actual Ollama GGUF Llama BPE vocabulary/merges, not a characters-per-token estimate. Evidence counts cover serialized evidence; full-prompt counts cover the unchanged selection prompt. Max eight-unit prompt is 1510 tokens; plus 512 output and a conservative 256-token template/safety reserve is 2278, leaving 1818 tokens within num_ctx4096. All ten fast prompts also pass this bound. No context or output setting was increased. No unsafe truncation was accepted.

## 7. Static/synthetic tests

Nine isolated tests cover eight-unit retention, simple six-prefix preservation, duplicate-plus-unique capacity, E7/E8 validity, malformed/>8 IDs and unchanged six-unit defaults. All passed. An initial cross-drive pytest root-discovery error scanned Windows junctions; specifying the diagnostic root corrected collection without source/test logic changes. No product test was weakened.

## 8. Ten-case live regression

Each model receives the unchanged question/options/prompt construction with only the extra packed evidence and its resulting coverage mapping. Frozen packs run through current unmodified selector interpretation, completeness, answerability, grounding and citation checks. Cold model loading is not treated as an inference failure or retried for a better answer. No best-of generation.

| Case | Six-unit result | Eight-unit result | Eight-unit selected IDs | Regression? |
|---|---|---|---|---|
| AR02 | refused: insufficient_question_support | refused: insufficient_question_support | ['E6', 'E8'] | NO — same final answer as accepted six-unit control |
| AR04 | answered: metadata_authority | answered: metadata_authority | ['E1', 'E3'] | YES — adds annual-leave rows as further wrong-scope claims to the already incorrect work-abroad answer |
| AR05 | answered: supported | answered: supported | ['E2', 'E4'] | NO — same final answer as accepted six-unit control |
| AR06 | refused: insufficient_question_support | refused: insufficient_question_support | ['E1', 'E2', 'E3'] | NO — same final answer as accepted six-unit control |
| AR07 | answered: supported | answered: supported | ['E2'] | NO — same final answer as accepted six-unit control |
| Q030 | refused: irrelevant_evidence_selection | refused: irrelevant_evidence_selection | ['E1', 'E2'] | NO — same final answer as accepted six-unit control |
| AR08 | refused: insufficient_question_support | refused: insufficient_question_support | ['E1', 'E2'] | NO — same final answer as accepted six-unit control |
| AR10 | answered: supported | answered: supported | ['E1', 'E2', 'E3', 'E4'] | NO required facts lost; adds only redundant structured retention rows |
| N1 | refused: insufficient_question_support | refused: insufficient_question_support | ['E4'] | NO — same final answer as accepted six-unit control |
| N8 | refused: insufficient_question_support | refused: insufficient_question_support | ['E2', 'E4'] | NO — same final answer as accepted six-unit control |

All ten final statuses match the accepted controls: four answered, six refused. Eight final answer objects are identical; AR04 adds unrelated annual-leave rows and AR10 adds redundant structured backup rows. AR04 was already an incorrect work-abroad answer at six units: this is one worsened existing case and two newly introduced wrong-scope row assertions, NOT a newly failing question or a newly increased wrong-relation case count. This satisfies the stop rule against additional wrong-relation claims. Required facts packed increase by only one and complete-question count does not improve.

## 9. Arabic10 and failure attribution

NOT RUN: the fast gate detected additional wrong-scope claims on AR04, so the three remaining Arabic-only model calls were not made. Seven Arabic cases in the fast subset were tested; none became strictly correct. Do not extrapolate a strict score or false-refusal rate for all ten Arabic questions. The known six-unit Arabic baseline remains 2/10 strict correct, two wrong-relation cases and three false refusals. Packing-only measurements cover all ten: 19/32 facts and 3/10 complete at eight units.

Unchanged translation defects remain separate from packing/selector/gate failures. Existing AR04 work-abroad scope and AR09 age-qualifier defects are not attributed to capacity. AR05 acknowledgement, AR07 deployment checklist, AR08 tax/payroll and AR10 deletion persistence are not restored by this eight-unit pack. The accepted binding fix remains present.

## 10. Focused/full suites and 35Q eligibility

| Suite | Passed | Failed | Xfailed |
|---|---:|---:|---:|
| synthetic | 9 | 0 | 0 |

Focused/full suite: NOT RUN after the failed fast safety gate. The nine isolated static budget/ID tests passed. Frozen35: NOT RUN, because the candidate is not promotion-eligible. No claim is made that eight-unit refusal recall or status accuracy equals the full35 baseline. The accepted six-unit reference remains 34/35, Q030 only failure; this task did not replace or remeasure that full baseline.

## 11. Safety and decision

On the ten-case subset, all four answered outputs pass unchanged grounding and citation validation (4/4 each); there are no new status failures or additional refusals. AR02, N1 sick-leave proof, unsupported donation and Q030 remain refusals. Grounding/citation pass does not validate requested relation: AR04 newly selects and emits two annual-leave rows while asked about working abroad. This is observed selector confusion from the larger supplied pack in this controlled run. Existing translation ambiguity is unchanged and is a contributing background defect, not a changed experimental variable. AR10 preserves all four available retention facts but adds duplicated rows, not the missing deletion-persistence relation. No unsupported source fact is asserted; the safety failure is additional wrong-scope application, not invented corpus values. No answerability/grounding guard was changed to force success.

**REJECT / REVERT EIGHT-UNIT EXPERIMENT; KEEP SIX-UNIT ACCEPTED BINDING — CAPACITY_HARMFUL.** Only the eight-unit experiment is rejected/retained as stated; the accepted timing/payment subject binding is preserved. Production default remains six throughout this experiment. No presentation, model, configuration, service or deployment change occurred.

All pre-existing source/test/config hashes remain identical to the start snapshot. The report JSON, source checkpoint, frozen packs, fact/order traces, token counts, raw model outputs and tests are included in the evidence ZIP. No broader benchmark was silently substituted for a failed fast gate.
