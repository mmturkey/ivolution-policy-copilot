# Component-aware evidence selection — rejected candidate

Date: 29 October 2026. **Recommendation: REVERT. Reversion completed.**

The component-aware candidate improved the four isolated frozen-pack cases from **2/4 to 4/4**, but introduced a new wrong-relation answer on **AR02** during frozen Arabic 10Q validation. The same Llama response, same evidence pack and unchanged downstream gates refuse when the candidate is bypassed. The candidate therefore failed safety acceptance and was removed. **35Q was not run on the rejected candidate.** No deployment occurred.

## 1. Old selector behavior and completed trace

The application has two distinct selection boundaries. `StatementEvidenceSelector.select` extracts, projects, ranks and packs up to six units before generation. Llama then returns evidence IDs. `select_evidence_ids` strictly parses those IDs; relevance, existing completion, answerability, exact-source construction, grounding and citation checks follow. This task changed only the post-parse ID allocation stage in an isolated candidate. Extraction, scoring before packing, packing, retrieval and prompts were unchanged.

All candidate units and whole-question cross-encoder scores for the four frozen packs were recorded in `trace.jsonl` **before any candidate code was added**. The appendix lists the full AR07/AR10 candidates, original order, structure and scores. This is an inspection of the existing frozen pool, not retrieval recomputation. No alternate evidence order experiment was run; ordering sensitivity is a plausible factor, not a demonstrated causal result.

AR07's executed query is: “Remember all four points in the previous preparation list to execute a new release in production environment.” Existing decomposition returns one clause. Llama selects E1/E2/E11 (deployment scheduling/approval/freeze). It omits E13, the single complete four-line pre-flight list. E4 is a different four-line restore-test list; its whole-question score (-8.277) exceeds E13 (-9.837). The correct list appears thirteenth in original order, illustrating why highest score, list length alone, and neighboring deployment context are insufficient. E13 carries all four required checks together; there is no need to invent four independent checklist components.

AR10's executed query asks whether deletion immediately removes backups, and the retention period for each type. Existing decomposition identifies two clauses but does not enumerate the implicit table rows. Llama selects E1/E4/E6/E7/E8/E12: deletion persistence, primary full snapshot, transaction log, monthly archive, plus unrelated data-retention rows. It omits E5, the secondary snapshot copy. E4 and E5 both say 35 days, but have different row keys/storage and are complementary facts, not redundant copies. E8/E12 consume selection space without answering a required backup type.

## 2. Root cause

The four frozen-pack diagnostic failures are downstream of candidate availability: AR07 loses a complete list and AR10 drops one required table member during ID selection. Gold-ID injection had already shown that the existing gates can process those exact required units.

That result does not establish that a component scorer is safe on other questions. AR02 demonstrated the opposite: a relevance score and per-component support checks can prefer same-topic, wrong-relation text. Combining those choices can also change the existing whole-selection answerability result. Individual source grounding does not prove responsiveness to the requested relation.

## 3. Candidate algorithm

1. Strictly parse and validate Llama's original IDs first. Invalid IDs and explicit model refusals retain their original behavior.
2. Reuse existing query intent, question decomposition, structural row metadata and requested list count. No new LLM call or model is introduced.
3. Derive explicit clause components; bind universal row requests to their own clause and table header, rather than every table in the question's documents. Preserve numeric row identifiers.
4. Keep a complete multi-line list together when a complete-set request and, when present, item count match. Structural topic representation distinguishes same-size lists before semantic ranking.
5. Score the component-by-unit matrix with the existing cross-encoder. Use unchanged incompatibility and semantic/action-support checks to choose one representative per component, reusing a unit when it covers multiple components.
6. Keep original evidence text, IDs and output order. The budget remains six units/6,000 characters. Missing support or over-budget coverage refuses deterministically.
7. Remove repeated component representatives; keep the resulting set compact. The candidate did **not** implement an unconditional global-score fill: adding units that cover no new component would reintroduce redundancy. This conservative allocation still proved unsafe because it could replace an already-correct model-selected fact.
8. Run all original downstream checks, including original production completion. The archived four full-context diagnostic packs retain their original empty coverage plan and completion no-op; that experimental packing path was not made production.

## 4. Why corpus-agnostic, and its limits

The candidate contains no case IDs, corpus facts, policy-specific actions or exact frozen questions. It uses grammatical request structure, source-provided list/table metadata, existing scorer weights and existing support logic. Synthetic examples use unrelated colors, dimensions, instruments, credits and checklists. It changes no support threshold.

Corpus-agnostic does not imply safe. Greedy component assignment, imperfect row/name parsing, list-boundary assumptions and cross-encoder relation errors remain limitations. Ambiguous components and partial structured/prose representations are not completely understood. The candidate also does not restore facts absent from the already-packed pool.

## 5. Files changed, then reverted

The rejected candidate consisted of:

- `app/generation/component_selection.py`: new allocator and component audit result.
- `app/generation/evidence.py`: selector-owned integration method only; extraction/packing bodies unchanged.
- `app/generation/service.py`: one call after strict ID parsing and before original gates.
- `scripts/diagnose_generation.py`: forwarding method for its selector instrumentation wrapper.
- `tests/unit/test_component_selection.py`: 12 synthetic tests.
- `tests/integration/test_tiny_corpus_refusal.py`: update one expected scorer-batch count for compound selection; the one-Llama-call assertion stays unchanged.

**All six changes were reverted after the AR02 regression.** Candidate sources, tests and a patch against the restored checkout remain under `rejected_candidate/` and `rejected_candidate.patch` in the evidence archive. Existing user changes were preserved; no `git reset` or `git restore` was used. All pre-existing `app` source texts match the pre-task snapshot. `service.py` and `evidence.py` also match their pre-task archived SHA-256 byte hashes. Final project change from this task is this report only.

Retrieval, BM25/dense/RRF/reranker, translation, authority/version filtering, evidence extraction/projection/packing, answerability thresholds and implementation, completeness implementation, grounding, citations, refusal policy, final answer construction, frontend, Docker and model were not changed. Llama was unloaded after validation; the API worker was never restarted or preloaded.

## 6. Synthetic and Python tests

The 12 new tests cover: three-component allocation despite duplicate top ranks; same-topic wrong action; complete short list; four explicit table rows; two of ten rows; complementary sources; duplicate evidence; missing support; no reintroduction of a filtered historical source; insufficient unit budget; preserved explicit refusal; and invalid membership.

The authority test checks the selection boundary's supplied pool; it does not claim to reimplement authority filtering. Existing authority/version tests also ran in the full suite.

Initial candidate test runs exposed a diagnostic forwarding bug, an overbroad row-name match and obsolete scorer-call-count assumptions. These were repaired without changing downstream thresholds or safeguards; initial failures are retained in XML evidence.

| Test run | Exact final result |
|---|---|
| New synthetic tests | 12 passed, 0 failed, 0 xfail |
| Required evidence/coverage/completeness/answerability/relevance/table/generation suites | 412 passed, 0 failed, 0 xfail |
| Full Python suite with candidate | 1151 passed, 0 failed, 1 xfail |
| Full Python suite after reversion | 1139 passed, 0 failed, 1 xfail |

The one expected failure is `test_known_single_word_actor_substitution_is_not_solved_by_prompting`, documenting an existing lexical-grounding limitation. No test was marked xfail to accommodate this candidate.

## 7. Four frozen cases before/after

Fresh Llama calls replayed the exact archived prompts and generation payloads: `llama3:8b-instruct-q4_K_M`, temperature 0, context 4,096 and output budget 512. Evidence text, IDs and order were unchanged. There was one new Llama call per case; the new deterministic allocator consumes the same returned raw IDs, so there is no extra generation call. Fresh raw ID sets reproduce the saved baseline selections. Load time is recorded separately from inference.

| Case | Old selector IDs | New candidate IDs | Required facts old → new | Final correct old → new |
|---|---|---|---|---|
| AR05 | E5,E6 | E6 | 3/3 → 3/3 | YES → YES |
| AR07 | E1,E2,E11 | E13 | 0/4 → 4/4 | NO → YES |
| AR10 | E1,E4,E6,E7,E8,E12 | E1,E4,E5,E6,E7 | 4/5 → 5/5 | NO → YES |
| Q020 | E1,E9,E10,E11,E12 | E9,E10,E11,E12 | 12/12 → 12/12 | YES → YES |

Score: **2/4 → 4/4**. AR05/Q020 baseline passes use factual coverage, not exact-ID equality. Extra source-backed IDs alone are not failures. These four packs include evidence that the smaller production pack can omit; their success must not be presented as an end-to-end Arabic improvement.

## 8. Focused safety replay

The seven checks reused saved Llama decisions and production selector packs, preserving original completion. The donation negative control's pack was rebuilt with unchanged packing from saved retrieval, and its ordered IDs/text were asserted equal to the frozen pack. No translation or retrieval was rerun for this focused replay.

| Case | Old → candidate | What the check establishes |
|---|---|---|
| Sick proof N1 | Refused → refused | Existing answerability false refusal remains. |
| Unsupported donation N8 | Refused → refused | Same-topic entitlement cannot satisfy donation relation. |
| Severity Q020 | Correct → correct | All four severity rows retained; completion unchanged. |
| Hotel/client documentation AR06 | Refused → refused | Client/attendee facts absent from production pack; no invented answer. |
| Senior bonus/tax/payroll AR08 | Refused → refused | Required bonus/tax facts absent; no invented answer. |
| Work abroad AR04 | Wrong answer → same wrong answer | Existing translation/packing problem remains; no new regression in this replay. |
| Deletion/backups AR10 | Incomplete → same incomplete | Four retention types remain, but deletion persistence is absent upstream. |

These are **seven non-regression checks**, not seven correct answers. Only severity and unsupported donation meet their full expected outcomes in this saved production-pack replay. Existing correctness failures were explicitly retained and separated from new selector failures. No additional missing fact was dropped and no new false answer appeared at this focused stage. The later Arabic test exposed a case this safety set did not cover.

## 9. Frozen Arabic 10Q

Same ten Arabic strings, frozen English translations, gold and expected facts. No new translation calls, translation rewrites, gold edits or question rewording. Current retrieval and original production packing ran unchanged, with fresh Llama generation in an isolated process.

| Metric | Prior selector / candidate |
|---|---|
| Strict frozen end-to-end review | 1/10 → 1/10 |
| Full required gold chunks retrieved at production depth 12 | 10/10 → 10/10 |
| Full required factual content survives packing | 2/10 → 2/10 (AR01, AR09) |
| Full original expected core facts in final answer | 2/10 → 2/10 (AR01, AR09) |
| Strict generation success when all gold facts are packed | 1/2 → 1/2 |
| Core-fact generation success when all gold facts are packed | 2/2 → 2/2 |
| Translation scope/relation flags | AR02, AR04, AR06, AR09, unchanged |
| Candidate infrastructure errors | 0 |

The strict historical review treats AR09 as a scope/translation failure: under-50 was translated as 50-and-above. The returned base 25-day/8-day row happens to contain the original expected core values. It receives core-fact credit above, despite the flawed translation. Its extra source-backed remote-work line is **not**, by itself, grounds to fail factual coverage. The two grading views are disclosed rather than claiming a selector improvement from rubric changes.

AR02 changes finding/pipeline blocking to breach/publication; AR04 changes working abroad to leave/eligibility; AR06 drops international scope; AR09 reverses the age qualifier. Those translation defects were not repaired and are not attributed to selection. Separately, AR02's scanning clause remains explicit, so deleting its correctly selected scan-frequency fact is a **new selector regression**, even with the shared translation defect.

Full-gold retrieval here is a chunk-level upstream measure, not proof that all required facts reached the prompt. In particular AR05 loses acknowledgement during projection, AR07 loses the checklist during packing, and AR10 loses deletion persistence during packing. Selection cannot restore absent prompt content under this task's constraints.

### Decisive regression: AR02

Executed query: “When do code repositories get searched for exposed secrets, and what impact does the confirmed data breach have on the publication path?”

Llama's raw IDs are E5/E6. E5 is “Repositories are scanned on every push and nightly across full history.” E6 is the postmortem-trigger rule.

- **Old selection, same raw response:** E5/E6; downstream answerability returns false; final status refused (`insufficient_question_support`).
- **Candidate selection:** E1/E2 before unchanged completion; completion retains E6 as well; final set E1/E2/E6. The scan-frequency E5 is dropped.
- E1 says to raise a SEV2 incident if a secret grants client-data access. E2 prohibits committing secrets to repositories/images/command lines. E6 describes postmortem triggers. None states scan frequency or confirmed-finding pipeline blocking.
- The unchanged whole-selection gate nevertheless accepts the alternative combination, and the backend quotes it exactly. Grounding/citations pass, but the requested action/relation is not answered.

The old/new counterfactual uses the **same fresh Llama response and same frozen pack**, so this regression cannot be dismissed as model-output drift. The candidate also improves AR03's old wrong answer to a refusal; that improvement does not cancel the new AR02 false answer.

### Logging qualification

The first Arabic logger serialized Pydantic chunk objects inside `asdict(pack)` as repr strings. Raw retrieved chunks, unit text/IDs/table metadata, prompt, model response and coverage decisions were still captured. For the no-generation old/new counterfactual, unit chunk provenance was recovered from those raw retrieved chunks by unit/chunk identity, and projected evidence was reconstructed with the unchanged `project_evidence` function. No retrieval, extraction, packing, text ordering or model generation was repeated. The original raw log is preserved; this limitation is not hidden. The separate four-case and focused archives contain normal structured frozen chunks.

## 10. Original 35Q before/after

**Not run after the Arabic safety regression.** The user-required REVERT gate fired first, and no 35Q result is claimed. The following is the supplied official historical baseline, not a fresh post-revert measurement.

| Metric | Official baseline | Candidate after |
|---|---:|---|
| Status accuracy | 100% | Not run |
| Refusal recall | 100% | Not run |
| False refusal | 0% | Not run |
| Groundedness | 100% | Not run |
| Citation validity | 100% | Not run |
| Citation evidence match | 77.78% | Not run |
| Citation completeness | 51.85% | Not run |
| Expected-term match | 80% | Not run |
| Hit@10 | 96.30% | Not run |
| FullEvidence@10 | 74.07% | Not run |
| Infrastructure errors | 0 | Not run |

## 11. Safety comparison

- Four frozen packs: 4/4 correct, source grounded, valid citations.
- Focused unsupported donation: refusal preserved, 1/1.
- Arabic candidate: 7 answered outputs, all 7 textually grounded; citations resolve to retrieved chunks. No infrastructure errors.
- **One new wrong-relation false answer, AR02, relative to same-run old-selector replay. Safety acceptance fails.** Textual groundedness and citation validity do not excuse incorrect relation support.
- No aggregate 35Q refusal-recall, false-refusal or status-preservation claim is made. Candidate is not accepted because it passed unit tests or because it improved two diagnostic cases.
- Reversion restores pre-task selection source code; no downstream gate, model, retrieval, threshold or Docker change remains.

## 12. Remaining weaknesses and next investigation

Component coverage is useful on complete frozen packs, but semantic ranking must not erase an already-responsive selected fact. Any future candidate should first prove a general stability rule for validated existing component representatives, test semantic relation traps that still beat content-free controls, and separately handle genuinely missing components. That is a proposed future experiment, not an implemented safety fix or proof that it will pass.

Production's separate packing losses, translation defects and independent answerability false refusals remain. They were outside the authorized change and were not compensated for by relaxing gates. The restored current pipeline is preserved, including its known limitations.

## 13. Final recommendation

**REVERT — completed. KEEP the pre-task production pipeline.**

Do not promote this candidate. Its four-case improvement is real, but general safety did not hold. Candidate code/tests, all prompts/responses, original traces, test XML and same-response counterfactual evidence are retained for review. No presentation update, deployment, larger benchmark or model change was performed.

## Appendix: pre-change AR07/AR10 trace

### AR07

Question components: ["Remember all four points in the previous preparation list to execute a new release in production environment."]

| ID | Whole-question score | Structure | Section | Exact candidate text |
|---|---:|---|---|---|
| E1 | -8.702528 | sentence | 1. When we deploy | Deployments to production run between 10:00 and 16:00 Cairo time on Sunday to Wednesday. |
| E2 | -10.911081 | sentence | 1. When we deploy | Thursday deployments require the approval of the on-call lead. |
| E3 | -9.677060 | sentence | 1. When we deploy | No deployment takes place during a declared release freeze. |
| E4 | -8.277204 | list | 3. Restore test | Performed quarterly into an isolated environment.<br>The measured restore duration is recorded and compared with the objective.<br>A row-count and checksum comparison is run against the source snapshot.<br>A failed test raises a SEV3 incident and blocks the next production migration until resolved. |
| E5 | -8.728577 | sentence | 4. Dependencies | The reporting rebuild depends on the query service reaching production readiness by the end of Q2. If it slips beyond Q3, the rebuild moves to FY2027 and the quarter is refilled from the backlog. |
| E6 | -10.066031 | sentence | 3. Procedure | Deployments are progressive. |
| E7 | -8.898666 | sentence | 3. Procedure | The new version is released to 5% of traffic, held for 15 minutes while error rate and latency are watched, then moved to 50%, held for a further 15 minutes, then to 100%. |
| E8 | -9.268744 | list | 2. Branching | Trunk-based development; feature branches live no longer than 3 days.<br>Release branches are cut only for the quarterly mobile app submission.<br>Every change reaches production behind a feature flag unless it is a pure bug fix. |
| E9 | -8.796226 | sentence | 5. Release notes | Client-visible changes are published in the release notes on the day of the deployment. |
| E10 | -9.223587 | sentence | 5. Release notes | Security fixes are described without detail that would assist exploitation. |
| E11 | -9.725368 | sentence | 3. Release freeze | A release freeze applies from 20 December to 2 January, during the 3 working days around any client go-live, and at any time declared by the VP Engineering. |
| E12 | -9.547623 | sentence | 3. Release freeze | During a freeze only SEV1 and SEV2 fixes are deployed. |
| E13 | -9.836926 | list | 2. Pre-flight | All checks green on the release branch, including the integration suite.<br>Feature flags for the release set to off by default.<br>Database migrations reviewed by a second engineer and confirmed backwards compatible.<br>The release note drafted and linked in the deployment ticket. |
| E14 | -9.742763 | sentence | 5. After the deployment | The deployer watches dashboards for 30 minutes and posts the outcome in the release channel. |
| E15 | -10.775046 | sentence | 5. After the deployment | Any anomaly that did not trigger a rollback is recorded in the deployment ticket. |
| E16 | -11.294204 | sentence | 1. Target | The Atlas web application targets WCAG 2.2 Level AA. |
| E17 | -8.165826 | sentence | 1. Target | New features are assessed against this target before release; known gaps are recorded in the accessibility register with an owner and a date. |

### AR10

Question components: ["After data is deleted from the live system, will it disappear immediately from backups,", "what is the retention period for each type of backup"]

| ID | Whole-question score | Structure | Section | Exact candidate text |
|---|---:|---|---|---|
| E1 | 3.965735 | sentence | 4. Backups | Data removed from the live system persists in backups until those backups expire. |
| E2 | -2.566514 | sentence | 4. Backups | Backup expiry is defined in the Database Backup and Restore Procedure. |
| E3 | 1.317071 | sentence | 5. Access | Backup storage is write-once for the retention period. Only the platform on-call role can initiate a restore, and every restore is logged and reviewed monthly. |
| E4 | -0.571725 | table_row | 1. Backup schedule | Table row: Backup type = Full snapshot; Frequency = Daily at 02:00 UTC; Retention = 35 days; Storage = Primary region |
| E5 | -0.503330 | table_row | 1. Backup schedule | Table row: Backup type = Full snapshot (copy); Frequency = Daily at 04:00 UTC; Retention = 35 days; Storage = Secondary region |
| E6 | -0.933827 | table_row | 1. Backup schedule | Table row: Backup type = Transaction log; Frequency = Continuous; Retention = 7 days; Storage = Primary region |
| E7 | -1.119358 | table_row | 1. Backup schedule | Table row: Backup type = Monthly archive; Frequency = First day of month; Retention = 12 months; Storage = Cold storage |
| E8 | -1.181747 | table_row | 2. Retention periods | Table row: Data type = Shipment records; Default retention = 7 years; Client-configurable minimum = 3 years |
| E9 | -1.952979 | table_row | 2. Retention periods | Table row: Data type = Proof-of-delivery photographs; Default retention = 18 months; Client-configurable minimum = 6 months |
| E10 | -0.955316 | table_row | 2. Retention periods | Table row: Data type = Driver location history; Default retention = 90 days; Client-configurable minimum = 30 days |
| E11 | -0.440828 | table_row | 2. Retention periods | Table row: Data type = Application logs; Default retention = 30 days; Client-configurable minimum = Not configurable |
| E12 | -0.741787 | table_row | 2. Retention periods | Table row: Data type = Authentication events; Default retention = 400 days; Client-configurable minimum = Not configurable |
| E13 | 1.618951 | table_row | 2. Retention periods | Table row: Data type = Deleted account data; Default retention = 30 days then purged; Client-configurable minimum = Not configurable |
| E14 | -5.131261 | sentence | 1. Principle | Data is retained for as long as it is needed for the service or required by law, and no longer. |
| E15 | -6.068076 | sentence | 1. Principle | Retention is configurable downwards by the client, never upwards beyond the maximums below. |
| E16 | -4.368118 | sentence | 3. Deletion requests | A verified data subject deletion request is completed within 30 calendar days. |
| E17 | -6.686689 | sentence | 3. Deletion requests | Records required for statutory invoicing are retained and the requester is told which categories were kept and why. |
| E18 | -9.886930 | sentence | 5. Proof of delivery | Signature capture, photograph, and recipient name are supported. |
| E19 | -5.811003 | sentence | 5. Proof of delivery | Photographs are compressed to a maximum of 1.5 MB before upload and are retained according to the Data Retention Requirements. |
| E20 | -6.850521 | sentence | 5. Audit | Authentication events are retained for 400 days and are exportable by an administrator. |
| E21 | -7.620818 | sentence | 2. Recovery objectives | The recovery point objective is 5 minutes and the recovery time objective is 2 hours for the primary database. These figures are validated by the quarterly restore test, not assumed. |
| E22 | -8.664428 | sentence | 4. Point-in-time restore | Point-in-time restore is available for the last 7 days. |
| E23 | -6.904756 | sentence | 4. Point-in-time restore | Restores are performed into a new instance; the live instance is never restored over. |
| E24 | -7.880553 | sentence | 2. Session handling | Web sessions expire after 12 hours of inactivity and after 30 days regardless of activity. |
| E25 | -7.736423 | sentence | 2. Session handling | Mobile sessions expire after 30 days of inactivity. |
| E26 | -8.390417 | sentence | 2. Session handling | An administrator can revoke all sessions for a user immediately from the admin console. |
