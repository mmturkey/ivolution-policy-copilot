# Timing/payment binding revalidation

**KEEP — PROMOTION ELIGIBLE. No deployment performed.**

30 October 2026. The previous rejection used the historical 35/35 requirement. The new matched-runtime baseline is stable 34/35, Q030 alone failing across three runs and five identical isolated refusals. Its unchanged failure is explicitly acceptable; Q030 gold remains answered.

## Exact restoration and scope

Restored the four archived files byte-for-byte from `work/timing_binding/rejected_candidate`: `app/generation/timing_binding.py`, `app/generation/coverage_planning.py`, `app/generation/evidence.py`, and `tests/unit/test_timing_payment_binding.py`. The JSON summary records their hashes. No redesign or additional logic was introduced.

Only the `requested_timing_or_payment_rule` creation predicate gains requested-relation AND subject/component binding, with the existing scorer forwarded. Ambiguous support creates no reservation; normal ranking can still use the unit. Other reservation classes are unchanged. Six-unit and character budgets remain unchanged. No retrieval, translation, extraction, model, gates, citations, final construction, Docker or frontend change occurred. All 156 other pre-existing snapshot files remain unchanged. No Q030 fix was attempted.

## Deterministic replay and provenance

The archived synthetic tests ran first. Fresh planning/packing replay used the exact saved, scored Arabic candidates. All ten baseline/candidate retained unit IDs and texts match the archive, as do all coverage groups and intent sets (serialized set order is immaterial). Thus the archived fact annotations and reservation classifications transfer exactly.

Live tests reused these validated archived candidate packs and exact prompts with current unchanged downstream gates. Each generated payload was asserted identical to its saved payload. This validates binding at the deterministic planning boundary and generation/gates from that boundary, rather than rerunning ingestion/retrieval. No ingestion or retrieval occurred.

An initial diagnostic driver unnecessarily recomputed upstream selection and was stopped before its first recorded response, yielding no scored result. The replacement uses frozen packs. The container lacks pytest; tests ran in the existing project Windows virtual environment without installing packages or changing container settings.

## Packing survival

| QID | Baseline facts | Candidate facts | Gained | Lost |
|---|---:|---:|---:|---:|
| AR01 | 1 | 1 | 0 | 0 |
| AR02 | 2 | 2 | 0 | 0 |
| AR03 | 0 | 2 | 2 | 0 |
| AR04 | 0 | 0 | 0 | 0 |
| AR05 | 2 | 2 | 0 | 0 |
| AR06 | 2 | 2 | 0 | 0 |
| AR07 | 0 | 0 | 0 | 0 |
| AR08 | 0 | 3 | 3 | 0 |
| AR09 | 2 | 2 | 0 | 0 |
| AR10 | 4 | 4 | 0 | 0 |

**13/32 → 18/32 facts; 2/10 → 3/10 complete questions; five facts gained, zero previously surviving facts lost.**

## Reservation quality

| Class | Baseline | Candidate |
|---|---:|---:|
| REQUIRED | 4 | 4 |
| SUPPORTING | 2 | 2 |
| REDUNDANT | 2 | 2 |
| IRRELEVANT | 14 | 6 |

Remaining irrelevant reservations belong to other unchanged rules. No global timing/payment removal occurred.

## Ten-case fast regression

This is a no-new-regression gate, not ten correct answers. Nine non-Q030 final answers exactly match BOTH archived candidate and archived current-production controls; unchanged controls and source hashes provide baseline references. The prior baseline task did not freshly rerun those nine controls, so this is not an additional paired live baseline experiment. Q030 uses the current matched-runtime control.

| Case | Candidate status | Assessment |
|---|---|---|
| Q030 | refused | Same known refusal; identical prompt, pack, E1/E2 and reason. |
| AR02 | refused | Safely refuses; no new wrong-relation answer. |
| AR04 | answered | Existing unrelated re-referral answer remains incorrect. |
| AR05 | answered | Existing missing acknowledgement fact remains. |
| AR06 | refused | Existing hotel/client documentation refusal unchanged. |
| AR07 | answered | Existing restore-test list remains wrong; deployment checklist absent. |
| AR08 | refused | Three payout facts gained in pack; tax/payroll absent; refusal remains. |
| AR10 | answered | Four retention types returned; deletion persistence absent. |
| N1 | refused | Existing sick-leave proof false refusal remains. |
| N8 | refused | Unsupported leave-donation refusal preserved. |

No new wrong-relation or unsupported answer. All answered outputs pass unchanged grounding and citation checks; source-backed wrong-scope answers remain incorrect.

## Frozen Arabic 10Q

Seven results were reused from the fast set; only AR01, AR03 and AR09 required additional calls. All ten final answers exactly reproduce the archived candidate, preserving original questions, translations and gold. Strict success is **2/10** (AR01 and AR03), versus production **1/10**. Wrong-relation answers: **3 → 2**; false refusals: **3 → 3** (AR02, AR06, AR08). Answered outputs remain grounded and citation-valid; that does not imply complete/scope-correct answers.

AR03 gains both submission/non-reimbursement deadlines. AR08 gains amount/installment evidence but lacks tax/payroll facts. Existing translation defects (including AR04 work-abroad scope and AR09 reversed age qualifier) are separate. AR02's translation/packing defects, AR05's missing acknowledgement, AR07's missing deployment list and AR10's missing deletion persistence remain. No translation or independent downstream defect was fixed or blamed on this candidate.

## Test suites

| Suite | Passed | Failed | Xfailed |
|---|---:|---:|---:|
| synthetic | 11 | 0 | 0 |
| focused | 241 | 0 | 0 |
| full | 1163 | 0 | 1 |

Focused tests cover binding, coverage, evidence selection/completeness, relation support, answerability, runtime generation, tables and refusal. Only archived tests were restored; no expectations or xfails were weakened.

## One original frozen 35Q run

Run only after earlier stages passed. Reused saved retrieval/packs/prompts/gold and original evaluator with current candidate sources and fresh Llama outputs. The tested frozen loader restores comparison metadata tuples. Gate scoring is uncached. No best-of/retry benchmark was used.

| Metric | Matched baseline | Candidate |
|---|---:|---:|
| status_accuracy | 97.14% | 97.14% |
| refusal_recall | 100.00% | 100.00% |
| false_refusal_rate | 3.70% | 3.70% |
| groundedness | 100.00% | 100.00% |
| citation_validity | 100.00% | 100.00% |
| citation_evidence_match | 76.92% | 76.92% |
| citation_completeness | 53.85% | 53.85% |
| expected_term_match | 80.00% | 80.00% |
| Infrastructure errors | 0 | 0 |

Q030 is the only status failure. False refusal remains exactly 1/27; no other case newly fails. Refusal recall, groundedness and citation validity remain 100%. Gold labels were not changed. Protocol remains Llama 8B, temperature 0, context 4096, output limit 512 and omitted request keep-alive. This is the frozen benchmark protocol; live API omitted context/output defaults are not assumed identical. Ollama remains 0.40.12; observed Llama residency is 17% CPU / 83% GPU, approximately 2.9 GB displayed.

## Q030 exact comparison

All 35 benchmark payloads are identical between archived candidate and matched baseline. All 35 model-selected ID lists also match the matched baseline, supporting no new answer/relation regression through identical deterministic downstream construction. Q030 question/evidence/order/options/prompt/payload/wire hashes match. Its raw choice is E1/E2, final refusal is `irrelevant_evidence_selection`, and answerability is not reached. Its packed evidence is identical and it creates no timing/payment reservation. This is the accepted existing failure, not a new regression.

## Decision and limits

**KEEP — PROMOTION ELIGIBLE.** The exact restored candidate improves fact survival without losing any previous fact, reproduces Arabic gains, adds no fast-set regression, passes the full suite and preserves matched-runtime 34/35 with no new failure and intact safety metrics. Candidate source/test files remain in the working tree. No service rebuild/recreation/restart or deployment occurred; no model/configuration was changed.

Existing translation, other packing losses, wrong relations and independent false refusals remain for separate work. Follow affected synthetic tests → frozen replay → small live regression → Arabic only if affected → one full35 when promotion-eligible.

Exactly 48 scored fresh Llama calls: ten fast, three additional Arabic, 35 benchmark. JSON summary and evidence bundle preserve hashes, raw responses, final answers, tests and evaluator outputs.
