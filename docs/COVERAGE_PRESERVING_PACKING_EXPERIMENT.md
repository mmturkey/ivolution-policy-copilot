# Coverage-preserving packing experiment

Date: 29 October 2026. **Recommendation: REJECT. Production remains current.**

The experimental packer increased complete frozen Arabic cases from **2/10 to 4/10**, but total required-fact survival remained **13/32 (40.625%)**. It gained eight facts while losing eight previously preserved facts, including secrets-scanning, severity-response, hotel and backup-retention evidence. This is redistribution, not an overall information-preservation gain, and it regresses the focused fact checks. No selector/model generation, final-QA scoring, full suite or 35Q benchmark followed this rejection.

An additional frozen-stage constraint prevents integration: five candidate packs omit IDs required by the unchanged coverage plan. Rewriting those requirements would change selector/completeness behavior, which the task forbids. No such change was made.

## 1. Frozen setup and current packing algorithm

Inputs are the exact ten Arabic strings, frozen English translations, gold chunks and gold facts saved in `work/component_selection/arabic.jsonl`, from the latest frozen Arabic diagnostic. Original ordered retrieval results at depth 12 were reused; retrieval was not recomputed or modified. The saved corpus/catalog was used by the unchanged authority/version and repair-evidence filtering. Replaying the current packer reproduced **all ten ordered unit-ID/text packs exactly**. No new translation calls were made.

The production `StatementEvidenceSelector.select` is a combined preparation/packing owner. Its stages are:

1. Existing evidence extraction, including its existing question-dependent list grouping.
2. Table projection and excluded-fragment/admin suppression.
3. Existing size/tokenizer fitting, cross-encoder ranking, normalized duplicate/prerequisite filtering.
4. Existing candidate coverage planning and structural reservations.
5. `pack_ranked_units`: admit reserved units, apply dominant-document/source and intent allocation, fill to six units within 6,000 text characters, and return semantic-rank order.

Only step 5 was replaced in the isolated experiment. Steps 1–4, the later Llama ID selector, completeness plan/implementation, answerability, grounding, citations and final construction were frozen. The experiment consumes the **same post-projection/post-filter packing candidates**, not raw chunks or restored full rows.

The before-change trace saved retrieved and authoritative chunks, raw extracted units, projected units, suppressed units, scored packing input, coverage reservations, retained/dropped units and character/count counterfactuals. `fact_trace.csv` and `fact_trace.json` were completed before adding candidate code. Nothing in the app imports those gold annotations.

### Budget boundary

Production packing has no explicit evidence-token budget. Its actual limits are **six units, 6,000 text characters, 1,600 characters per pre-filtered unit**, plus the unchanged per-unit cross-encoder token-fit check. The frozen diagnostic generation envelope was 4,096 context tokens, 512 output tokens and a 256-token transport reserve.

The candidate retains the same six-unit/6,000-character limits and enforces that same diagnostic context envelope with the actual Llama GGUF tokenizer. It does not increase context, unit count or retrieval depth. Reading Ollama `/api/show` to obtain tokenizer vocabulary/merges is not model inference; no model was loaded or run by this experiment.

## 2. Exact loss causes, before changing code

The frozen gold was atomized into **32 independently scored facts**. Combined gold entries were split where necessary, such as primary versus copied snapshots, separate payment milestones, and hotel/client amount versus documentation. These are measurement-only annotations with source-span/unit checks, not runtime rules.

- Full gold chunks retrieved: **10/10**.
- All required facts extracted: **32/32**, across **10/10** cases.
- Required facts reaching the packing function: **29/32**; all facts reach it for **8/10** cases.
- Required facts retained by current packing: **13/32**, covering **2/10** complete cases.
- Lost facts: **19**, including **three pre-packing losses** that cannot be fixed at the authorized boundary.

Each lost fact gets exactly one primary cause. Displacement by neighboring evidence is a secondary mechanism when the binding count/reservation cause is proven; it is not double-counted.

| Primary loss cause | Facts | Evidence |
|---|---:|---|
| TOKEN_BUDGET | 0 | No observed required-fact loss is restored only by relaxing the character budget. |
| UNIT_COUNT_BUDGET | 10 | AR02 pipeline-blocking; both AR04 facts; three client-entertainment facts in AR06; all four AR07 checklist facts. Raising only count in an attribution-only replay restores them with the same character budget. |
| DOMINANT_DOCUMENT_CAP | 0 | No primary required-fact loss attributed to this branch in these ten cases. |
| DUPLICATE_REMOVAL | 0 | No lost fact is mislabeled an exact duplicate. |
| TABLE_PROJECTION | 1 | AR05 SEV2 15-minute acknowledgement: projected out of its row, then its flattened copy is suppressed as an excluded field. It never enters packing. |
| ORDERING | 0 | Ordering contributes to displacement, but the observed binding loss is classified once as count/reservation. |
| STRUCTURAL_RESERVATION | 6 | Two AR03 expense facts, three AR08 Senior payout facts, and AR10 deletion persistence are excluded when all six slots are already reserved for other unit IDs. |
| NEIGHBORING_EVIDENCE_DISPLACEMENT | 0 | A secondary mechanism, not an additional primary count. |
| SOURCE_BALANCING | 0 | No current-pack loss assigned primarily to this category. |
| OTHER | 2 | AR08 taxable/payroll facts are removed by pre-packing qualification/admin suppression, not deduplication or packing. |

AR08's two OTHER losses have an explicit code-path explanation: “subject to” activates conditions intent; the administrative-request regex recognizes forms such as “tax”/“taxable” but not the frozen “taxation” wording. It therefore suppresses the taxable/payroll sentence as unrequested administrative context. This was observed and documented, not repaired.

The three pre-packing losses remain outside scope. Restoring AR05's field would change table projection; restoring AR08's sentence would change the frozen filtering/selector preparation. The packer did not recover those facts from original-row metadata or bypass the filters.

Attribution-only count/character relaxations were used to identify loss causes. Their outputs were never sent to a selector or model and were not used as the experimental budget.

## 3. Fact-level current-packing table

“Extracted” refers to unchanged raw extraction; “Entered packing” refers to the actual input of `pack_ranked_units`, after the frozen filters. A dash means the fact survives. Full supporting unit IDs and stage snapshots are in the CSV/JSON evidence.

| QID | Required fact | Extracted | Entered packing | Packed | Primary loss cause |
|---|---|---|---|---|---|
| AR01 | Level 5+ probation is six months | YES | YES | YES | — |
| AR02 | Scan on every push | YES | YES | YES | — |
| AR02 | Scan nightly across full history | YES | YES | YES | — |
| AR02 | Confirmed finding blocks pipeline | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR03 | Submit within 30 calendar days of incurring expense | YES | YES | NO | STRUCTURAL_RESERVATION |
| AR03 | After 60 days claims are not reimbursed | YES | YES | NO | STRUCTURAL_RESERVATION |
| AR04 | Working abroad requires written People Operations approval | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR04 | Working abroad limit is 20 calendar days per year | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR05 | SEV2 acknowledgement is 15 minutes | YES | NO | NO | TABLE_PROJECTION |
| AR05 | SEV2 updates every 60 minutes | YES | YES | YES | — |
| AR05 | SEV2 escalation on-call lead within 30 minutes | YES | YES | YES | — |
| AR06 | International hotel limit USD 180 per night | YES | YES | YES | — |
| AR06 | Hotel receipt required | YES | YES | YES | — |
| AR06 | International client entertainment limit USD 75 per head | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR06 | Client entertainment receipt required | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR06 | Client entertainment attendee list required | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR07 | Release branch checks green including integration suite | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR07 | Release feature flags off by default | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR07 | Migrations second-engineer reviewed and backwards compatible | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR07 | Release note drafted and linked in deployment ticket | YES | YES | NO | UNIT_COUNT_BUDGET |
| AR08 | Senior bonus EGP 20000 | YES | YES | NO | STRUCTURAL_RESERVATION |
| AR08 | Senior first half paid at start | YES | YES | NO | STRUCTURAL_RESERVATION |
| AR08 | Senior second half paid at six months | YES | YES | NO | STRUCTURAL_RESERVATION |
| AR08 | Bonus is taxable income | YES | NO | NO | OTHER |
| AR08 | Bonus paid through payroll | YES | NO | NO | OTHER |
| AR09 | Current service 5–9 years annual leave 25 working days | YES | YES | YES | — |
| AR09 | Current service 5–9 years carry-over cap eight days | YES | YES | YES | — |
| AR10 | Live deletion persists in backups until expiry | YES | YES | NO | STRUCTURAL_RESERVATION |
| AR10 | Primary full snapshot retained 35 days | YES | YES | YES | — |
| AR10 | Copied full snapshot retained 35 days | YES | YES | YES | — |
| AR10 | Transaction log retained seven days | YES | YES | YES | — |
| AR10 | Monthly archive retained twelve months | YES | YES | YES | — |

## 4. Experimental algorithm

The standalone helper supports `mode='current'` (default) and `mode='coverage_preserving'`. The default delegates directly to the original packer. This is an explicit experiment switch, **not a new production environment/configuration setting**. Production does not import it.

The deterministic experimental branch:

1. Orders supplied candidates by original chunk retrieval/reranker rank and original sentence/table ordinal, rather than per-unit semantic score.
2. Keeps original text, IDs, chunk provenance and table/list metadata unchanged.
3. Removes exact duplicate text within the same comparison scope. It performs no semantic-similarity deduplication.
4. Substitutes an intact supplied table row at the position of its exact flattened-cell rendering. A flattened cell is discarded only if that equivalent row was actually retained; when the row cannot fit, the original cell remains eligible.
5. Uses a first-pass source cap of half the six slots (three) when multiple documents are available. It then fills unused slots from deferred units in the same deterministic order. With one source, the cap is six.
6. Admits only whole units that fit six units, 6,000 characters and the frozen diagnostic token envelope. It never cuts a row/list or rewrites metadata.
7. Ignores question-specific structural reservations during allocation but leaves the existing plan itself unchanged for measurement. That separation exposes the integration conflict described below; no plan was silently remapped.

The helper does not inspect question text to infer facts or answer relations. Its token-fit callback measures the unchanged prompt's size only. It does not use gold IDs, policy vocabulary, semantic scores, requested actions, or “all/list/table/timing” request cues. Existing upstream extraction/projection still have their original behavior; they were not presented as new question-independent logic.

### Row/list integrity limitation

“Whole row” means the complete unit received at packing input. If upstream projection already removed a field, the experiment preserves that projected row intact; it cannot call it a full original source row. Similarly, it preserves an already-grouped short list but does not regroup separate bullets, because changing extraction was forbidden.

## 5. Files changed

- `scripts/experiments/coverage_preserving_packing.py`: new standalone experimental helper, defaulting to the original packer; no production integration.
- `tests/unit/test_coverage_preserving_packing.py`: new synthetic packing tests.
- `docs/COVERAGE_PRESERVING_PACKING_EXPERIMENT.md`: this report.

Every pre-existing application, script and test file in the pre-task snapshot is byte-identical after the experiment. Docker Compose and environment-file hashes also match. No retrieval, translation, filtering, extraction, selector, completeness, answerability, grounding, citation, model, frontend or Docker code/configuration was modified. The helper remains isolated research code with a **REJECT** recommendation; it is not an accepted production mode.

## 6. Synthetic tests

**13 passed, 0 failed, 0 xfailed.**

Tests cover all ten requested contracts: two unique same-chunk facts, exact duplicate plus unique fact, four intact rows, deterministic truncation of a large table, an atomic short list, complementary documents, long/short-source fairness, three repeats plus a unique fact, exact-full budget stability, and overflow without metadata mutation. Three additional contracts check conditional flattened-cell removal, preservation of qualified/version-distinct text, and exact delegation of default `current` mode.

Command:

```text
.venv\Scripts\python.exe -m pytest tests/unit/test_coverage_preserving_packing.py -q
```

Passing structural tests establishes well-formed packing behavior, not improved corpus coverage or safe final answers.

## 7. Packing-only before/after

Both branches use identical post-filter candidates and the same count/character limits. The current branch reproduces every frozen pack; the experimental branch is measured independently without Llama selection or downstream execution.

| ID | Full gold retrieved | All facts extracted | Current packed full facts | Experimental packed full facts | Current → experimental facts |
|---|---|---|---|---|---|
| AR01 | YES | YES | YES | YES | 1/1 → 1/1 |
| AR02 | YES | YES | NO | NO | 2/3 → 0/3 |
| AR03 | YES | YES | NO | YES | 0/2 → 2/2 |
| AR04 | YES | YES | NO | YES | 0/2 → 2/2 |
| AR05 | YES | YES | NO | NO | 2/3 → 0/3 |
| AR06 | YES | YES | NO | NO | 2/5 → 0/5 |
| AR07 | YES | YES | NO | NO | 0/4 → 0/4 |
| AR08 | YES | YES | NO | NO | 0/5 → 3/5 |
| AR09 | YES | YES | YES | YES | 2/2 → 2/2 |
| AR10 | YES | YES | NO | NO | 4/5 → 3/5 |

| Metric | Current | Experimental |
|---|---:|---:|
| Complete cases | 2/10 | 4/10 |
| Required-fact survival | 13/32 (40.625%) | 13/32 (40.625%) |
| Average evidence units | 6.0 | 6.0 |
| Average evidence tokens | 286.8 | 291.3 |
| Average full-prompt tokens | 1041.9 | 1037.1 |
| Mean packing latency | 1.010 ms | 6.492 ms |

Evidence-token mean rises by 1.57%; prompts are not substantially enlarged. The maximum experimental prompt is 1,303 tokens; adding the 512-output and 256-reserve allowances stays within 4,096. Prompt-token averages include the existing mapped coverage-plan scaffolding; missing reserved IDs can shorten that scaffolding, so this is not evidence of successful completeness.

Latency is the local allocation call only, excluding extraction, scoring and model loading. The experimental time includes token-fit callbacks; the current packer has no such explicit token-fit work. It is not end-to-end generation latency.

**Eight facts gained:** AR03's two expense rules, AR04's two work-abroad rules, AR08's Senior amount/two payment milestones, and AR10 deletion persistence. **Eight facts lost:** AR02 scanning frequency (two atomic facts), AR05 update/escalation (two), AR06 hotel amount/receipt (two), and AR10 transaction-log/monthly-archive retention (two). AR10 therefore has a net one-fact decline.

Thus 4/10 is a real improvement in the primary complete-case count, not denied or rounded away. It is insufficient for acceptance: aggregate fact survival does not improve, several mandatory focused cases lose previously available facts, and the unchanged coverage plan is violated. This candidate is rejected at the packing-only stage rather than promoted on a single favorable metric. No final-QA result is inferred from these counts.

## 8. Frozen-plan integration boundary — STOP

The existing coverage plan is finalized before packing and refers to exact reserved unit IDs. The experiment must not redefine required groups or their representative IDs. Its output omits reserved IDs in the following cases:

| Case | Required IDs missing from experimental pack |
|---|---:|
| AR03 | 6 |
| AR04 | 1 |
| AR08 | 5 |
| AR09 | 1 |
| AR10 | 4 |

AR03's current plan reserves all six slots for unrelated neighboring units. Admitting the correct expense units without those six IDs leaves that existing plan incomplete. AR10 similarly reserves exact flattened-cell IDs; substituting an information-equivalent row does not satisfy that exact-ID contract. `complete_selection` must remain unchanged and can fail closed on missing required members.

We did not erase groups, remap IDs, relax completeness, increase budget, or infer replacement requirements from gold. Integrating this output while pretending the plan is complete would require touching a frozen stage. Work stopped at that boundary, as instructed. No downstream refusal/answer was executed or scored to establish these static membership findings.

## 9. Edge-case results and stages not run

| Focused case | Packing-only finding | Selector/gates/model run? |
|---|---|---|
| AR07 deployment checklist | 0/4 → 0/4; correct intact checklist remains outside six retained units. Gold chunk is rank 9. | NO |
| AR10 deletion/backups | 4/5 → 3/5; gains persistence, loses log/archive retention; reserved-ID conflict. | NO |
| AR02 secrets scanning | 2/3 → 0/3; source cap admits earlier exposure context and excludes the later scanning chunk. | NO |
| Hotel/client documentation | 2/5 → 0/5; first three expense rows displace later hotel/client rows. | NO |
| Senior bonus/tax/payment | 0/5 → 3/5; Senior row retained, taxable/payroll facts were already suppressed upstream. | NO |
| Targeted SEV2 response AR05 | 2/3 → 0/3; earlier communication/closure context displaces severity row; ack already projected out. | NO |
| Sick-leave proof | Not run after packing rejection. | NO |
| Unsupported annual-leave donation | Not run after packing rejection; refusal safety is not newly claimed. | NO |
| Whole severity matrix Q020 | Not run after packing rejection; AR05 is not substituted for Q020. | NO |

Wrong-relation answers, false refusals, groundedness and citation validity for the experimental mode are **NOT MEASURED**. No model inference was authorized past the failed packing-only gate. Well-formed citations/provenance in a packing object are not a final citation-validity score.

## 10. Arabic final comparison

The task's official current figures are historical: full gold retrieved 10/10, full required facts packed 2/10, strict correct 1/10. This run reconfirms retrieval availability from the exact frozen records and reproduces 2/10 packing; it does not rescore current final QA.

| Metric | Current | Experimental |
|---|---|---|
| Full gold chunks in frozen retrieval | 10/10 | 10/10, same inputs |
| Full required facts packed | 2/10 | 4/10 |
| Required-fact survival | 13/32 | 13/32 |
| Strict final QA correct | 1/10 historical, not rerun | NOT RUN |

Frozen translation defects remain separate: AR02 finding/pipeline becomes breach/publication; AR04 work-abroad becomes leave/eligibility; AR06 loses international scope; AR09 reverses under-50 to age-50-and-above. No translation was changed, and no missing packed fact was labeled a translation fix. AR09 receives packing credit for its required original gold values independently of its known translation failure.

## 11. Full suite and 35Q

Full suite: **NOT RUN**, because the candidate did not pass packing/focused information-preservation checks. Only the 13 synthetic packing tests were run. Older full-suite results are not presented as this experiment's validation.

35Q: **NOT RUN**. The candidate is rejected and is not being considered for promotion. The user supplied the following official baseline; there is no candidate “after” benchmark:

| Metric | Official baseline | Candidate |
|---|---:|---|
| Status accuracy | 100% | NOT RUN |
| Refusal recall | 100% | NOT RUN |
| False refusal | 0% | NOT RUN |
| Groundedness | 100% | NOT RUN |
| Citation validity | 100% | NOT RUN |
| Citation evidence match | 77.78% | NOT RUN |
| Citation completeness | 51.85% | NOT RUN |
| Expected-term match | 80% | NOT RUN |
| Hit@10 | 96.30% | NOT RUN |
| FullEvidence@10 | 74.07% | NOT RUN |
| Infrastructure errors | 0 | NOT RUN |

## 12. Remaining bottlenecks and budget interpretation

The binding constraint in this sample is **unit count/allocation**, not token exhaustion. There are 17–71 candidates per case, but only six slots. Seven cases retrieve candidates from six or more documents. A question-independent source cap can preserve document diversity while throwing away later rows or later chunks carrying required facts; retrieval order alone does not preserve every relevant fact under that capacity.

This is **not proof that six slots are mathematically incapable of holding each case's gold evidence**. For example, the AR10 gold-only set fits in five intact units. Rather, this generic allocator cannot consistently choose that set from the much larger pool without answering the question, and all-candidate preservation is impossible when more than six unique units must fit six slots. No budget increase, bundling of newly rewritten evidence units, new semantic reservation or restored projection field was used to evade that limitation.

The existing semantic coverage plan also couples packing to completeness via exact IDs. An alternate question-independent allocator cannot independently replace reserved representations while that contract is frozen. Addressing this coupling or the three upstream losses requires a separately authorized task; it was not implemented here.

## 13. Recommendation

**REJECT the experimental mode. KEEP the current production packer.**

The experiment is available only as an isolated helper for inspection and synthetic tests. Production default and behavior remain exactly current. No selector redesign, model execution, deployment, presentation update, frontend/Docker change, wider benchmark or safety-gate relaxation occurred.

Artifacts include full stage traces, the 32-fact table with exact support IDs, current/experimental retained and dropped units, metrics, test XML, source hashes and the experimental helper/tests. No gold annotations are used by the runtime helper.
