# Current-runtime production baseline reproducibility

Date: 30 October 2026. **Established baseline: STABLE 34/35 (97.14%)** on the original frozen benchmark inputs and current runtime.

Q030 is a **deterministic refusal in this test**: five identical-payload isolated calls returned the exact same raw E1/E2 decision and refused. It also refused in all three full runs. No question changed final status or selected IDs across those three runs. This evidence does not support calling Q030 nondeterministic on the tested current configuration.

No production code, thresholds, retrieval, translation, extraction, packing, selector, answerability, grounding, model or Docker configuration was changed. No fix or deployment was attempted. The study used cached inputs, made exactly **110 fresh Llama generations** (5 + 3×35), and did not re-ingest, re-index, retrieve, extract or pack evidence for generation.

## 1. Current runtime and configuration

| Setting | Recorded value |
|---|---|
| Ollama version | 0.40.12 |
| Model | llama3:8b-instruct-q4_K_M |
| Model format/size | GGUF, 8.0B, Q4_K_M |
| Temperature | 0 |
| num_ctx | 4096, explicitly pinned in every saved benchmark request |
| num_predict | 512, explicitly pinned in every saved benchmark request |
| stream | false |
| Output format | Unchanged production ID-selection JSON schema |
| keep_alive request | Omitted, identically across runs |
| Container keep-alive | OLLAMA_KEEP_ALIVE=30m |
| CPU/GPU split after loading | 17% CPU / 83% GPU; context 4096, llamacpp runner |
| Initial model residency | None before this task's model requests |
| Seed | Omitted; no new seed/decoding option was introduced |

No artificial warm-up generation was added. The first Q030 call includes cold-load time, recorded separately below. The remaining requests use normal server residency. Hardware/runtime observations are not code changes.

### Scope: pinned benchmark versus live API defaults

The production `OllamaGenerator.generate` code explicitly sends temperature 0 but does **not** pin num_ctx or num_predict. The historical/most-recent benchmark harness did pin 4096/512. This task preserves those exact saved payloads as instructed; it does not silently switch to unpinned server defaults. The established baseline therefore applies to the **frozen production-generation benchmark protocol**, not an assertion that every live API request resolves the same default context/output limits. No extra live API probe or configuration change was made to alter those defaults.

### Hashes and comparison with earlier artifacts

- Production app source aggregate SHA-256: `3b3fb57a6a9dad8458a995a7c339394ae70774065ae7c24442e6c05eefc9dc12`
- Original benchmark JSONL SHA-256: `beccf4bcab5fdad81608f393b45ee87bbc2579770a29cd1e1faf0aa2743b27c7`
- Frozen corpus/chunks JSONL SHA-256: `b52dd0e1fb19e03b5841fc986c6f4866b0c1e6b8b030e82df502c6562d2a8fb2`
- Installed model digest: `9b8f3f3385bff4774daf0f2689af7563cc9cd7f9571ffa8aafbc2cc53ff3cb86`
- Model template SHA-256: `8ab4849b038cf0abc5b1c9b8ee1443dca6b93a045c2272180d985126eb40bf6f`
- Model system text SHA-256: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- Ollama image ID: `sha256:20d1bbfbabe1c97ba4b16301f08a20d8484bcf77047742a3cb71c613d8e12d0b`

The app aggregate hashes the sorted map of relative app filenames to file-byte SHA-256 values; the map is preserved in the evidence archive. The source benchmark/corpus hash refers to the original frozen JSONL files, not a newly serialized JSON copy.

- All **74 common source files** match the historical benchmark manifest. Current sources also match the restored pre-timing-binding snapshot.
- All **35 historical prompts** match the most recent saved benchmark prompts byte-for-byte; all ordered packed unit IDs/text match too. The structured saved packs were reused directly.
- The current model digest matches the most recent recorded model manifest. Temperature/context/output options match the most recent benchmark payloads.
- Current Ollama 0.40.12 is verified. The historical 35/35 artifact did not capture enough server/hardware detail to prove full runtime equivalence; historical hardware or server changes must not be relabeled source-code changes.
- No prompt/configuration drift was observed **between this task's runs**. Historical output differences are established, but their ultimate server/kernel/hardware cause was not isolated; this task does not downgrade or reconfigure the runtime to test that.

The current input/source hashes distinguish a reproducible current baseline from the historical 35/35 outcome. The historical result remains a historical result, not the current acceptance target by itself.

## 2. Offline checks before model calls

Five initial workspace-only tests passed before live calls: exact reconstruction of all 35 prompts, case/options/pack bounds, stable identical-wire hashes, option-drift detection and evidence-order drift detection. No upstream stages were needed.

Two additional targeted checks were added after a replay-loader issue surfaced: restore original tuple types for comparison metadata and verify recorded comparison construction. Final offline result: **7 passed, 0 failed, 0 xfailed**. An initial harness assertion that every pack contained exactly six units was corrected to the actual one-to-six invariant; no frozen pack was altered.

The restored pack loader rebuilds immutable evidence/coverage objects from saved data and asserts the unchanged production prompt builder reproduces the saved prompt exactly. It does not choose, re-extract, project or repack units. Existing authority/verification functions operate on saved source chunks; no ingestion or search runs.

## 3. Q030: exactly five isolated live decisions

Question: “What production-deployment and secrets-management requirements must be followed?”

Each run uses the same stored prompt, JSON schema, evidence IDs/order/text, model and options. All five are actual fresh model calls; no Llama response cache is used.

| Run | Raw selected IDs | Raw status | Final status | Answerability | Final correct (benchmark status) | Inference seconds | Load seconds |
|---:|---|---|---|---|---|---:|---:|
| 1 | E1,E2 | answered | refused | NOT REACHED | NO | 8.624 | 164.203 |
| 2 | E1,E2 | answered | refused | NOT REACHED | NO | 3.023 | 0.017 |
| 3 | E1,E2 | answered | refused | NOT REACHED | NO | 3.414 | 0.006 |
| 4 | E1,E2 | answered | refused | NOT REACHED | NO | 3.429 | 0.009 |
| 5 | E1,E2 | answered | refused | NOT REACHED | NO | 4.682 | 0.004 |

Raw response in every run:

```json
{"status":"answered","evidence_ids":["E1","E2"]}
```

Final reason is `irrelevant_evidence_selection` in all five. Answerability is **not reached**, rather than being recorded falsely as an answerability rejection. The earlier diagnostic already traced the existing entity-compatibility veto on the added “short-lived” unit; no guard was changed here.

Inference duration is Ollama `total_duration - load_duration`, including prompt processing and decoding but excluding cold model load. Client wall time and full server timing fields remain in the raw log. “Final correct” here means the original benchmark's expected answered status, not a claim that historical status accuracy alone proves complete factual coverage.

**Classification: B — deterministic refusal in the five-run isolation.** There is one raw-output variant, one selected-ID variant and one final-status variant. Including the three full runs, Q030 has eight identical-payload observations, all refusing. Do not describe the current sampled Q030 behavior as alternating or nondeterministic.

## 4. Identical-payload verification

The actual UTF-8 request bytes were produced with the same JSON serialization for every request. No runtime-generated field is sent in the request. Server timestamps/durations occur only in responses and are not confused with model-input drift.

| Q030 input component | SHA-256 | Variants across five isolated plus three full calls |
|---|---|---:|
| Question | `8a0f17deabc2e2aa1ac68d33ba43cebd8748363442692065ce72662d594e943e` | 1 |
| Ordered evidence text | `81aa8c7842233328f6512f06f86feabdad52d3d198931987334f3165ab87cbf2` | 1 |
| Evidence IDs/order | `b3210b54d142b8a70a79a61d75c2b9970c40aec8603090eb05451380563759d4` | 1 |
| Generation options | `e4a7f71b050bc193dd3191208b808742880e64be549f877fd15959b2742f6470` | 1 |
| Complete prompt bytes | `28df6473ab8091eb87cd1f80c6743371689300b5bfb0fbd257aa1d9b3e63b720` | 1 |
| Canonical payload JSON | `767d2421bcf7c9dd17834788487853ca2b7bf491884b0a57235aef1308c111d0` | 1 |
| Actual serialized wire bytes | `8eb831cddaf04a308094d467a6f2727e4b7bb008a334bd79edcd97f3c00e42d1` | 1 |

For every other question, all three full-run payload hashes also match. Format/schema, model and stream settings are included in the full-payload hash. Model template/system hashes and digest were captured separately. No hidden per-run prompt rewrite, output-budget change, retrieval variation or translation variation is present in the tested input bytes.

## 5. Three full current-production baseline runs

The exact original 35 BenchmarkCase annotations, saved retrieval order/chunks and production packs were reused. Each run generated all 35 model decisions afresh, sequentially and in the same original question order. The unmodified official evaluator and current downstream service were used. Gold labels, expected terms and expected answers remain unchanged.

| Run | Status accuracy | Refusal recall | False refusal | Groundedness | Citation validity | Evidence match | Citation completeness | Expected-term match | Infrastructure errors |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 97.14% | 100.00% | 3.70% | 100.00% | 100.00% | 76.92% | 53.85% | 80.00% | 0 |
| 2 | 97.14% | 100.00% | 3.70% | 100.00% | 100.00% | 76.92% | 53.85% | 80.00% | 0 |
| 3 | 97.14% | 100.00% | 3.70% | 100.00% | 100.00% | 76.92% | 53.85% | 80.00% | 0 |

Each run has **34 correct statuses / 35**, **8/8 expected refusals correctly refused**, **one false refusal / 27 answerable cases**, **26 answered cases**, and **40 valid citation checks**. Q030 is the only status failure in all three runs. Citation evidence match is 20/26; citation completeness is 14/26. Ratios in the evaluator are rounded: 1/27 is approximately 3.7037%, displayed as 3.70%.

### Only questions with variable status or selected IDs

**None.** No question changes status or ordered raw selected IDs between the three full model runs. Full raw outputs remain in the archive; no redundant 35-row “variation” table is fabricated. This establishes observed stability for this runtime/input protocol, not a guarantee for arbitrary future runtime/hardware changes.

### Transparent harness correction and independent gate verification

The first-pass replay loader initially left JSON-serialized comparison metadata as lists. Q025's original `comparison_family` and `comparison_section_key` are tuples in production. That replay-only type mismatch caused a TypeError after the model response, in each provisional run. These were **three harness errors**, not three production failures, and the provisional metrics in `full.jsonl` are not the acceptance baseline.

Only the workspace loader was corrected to restore the original tuple types. No evidence value, ordering, prompt byte, raw model response, production function or threshold changed. The same 105 freshly captured Llama decisions were then replayed through correctly reconstructed objects and the unchanged official evaluator with **uncached** cross-encoder gate scoring. This required **no additional Llama calls** and no upstream recomputation.

The final gate replay corrected Q025 to its real answered result in all three runs and produced **zero other differences** from the first-pass results. It also independently validates that the initial exact-input scorer memoization did not mask a gate difference. Authoritative metrics are in `gate_verification.jsonl`; all provisional logs are retained for audit. No model-service/retrieval failure occurred, and final production-baseline infrastructure errors are zero.

## 6. Established baseline and classification

**STABLE 34/35.**

- Q030: deterministic refusal in 5/5 isolated calls and 3/3 full runs.
- Other questions: no status or selected-ID variability across three full runs.
- Three metric vectors: identical.
- Current source: unchanged; all historical common source hashes match.
- Current input protocol: exact frozen bytes, unchanged across all repeats.

The historical 35/35 outcome is not reproduced under this current protocol/runtime. A different historical Q030 ID choice does **not** by itself demonstrate current-run nondeterminism. The strongest supported statement is stable current behavior, with the reason for the historical/current output change still unisolated. There is also a known benchmark-versus-live-API pinning distinction, which is documented rather than silently changing parameters.

## 7. Acceptance baseline for subsequent experiments

Machine-readable baseline: `docs/CURRENT_RUNTIME_ACCEPTANCE_BASELINE.json`.

Use the current **34/35 status profile**, not a historical single 35/35 run, for matched-runtime frozen comparisons. In particular:

1. **Do not count a later 34/35 candidate as a regression if it has exactly the same unchanged Q030 failure and no new failures.** The earlier archived timing-binding candidate's aggregate 34/35 alone is not evidence that its binding predicate caused a regression.
2. Preserve the original gold: Q030 remains labeled answerable/expected answered. Do not rewrite its expected status to refused or relabel 34/35 as 100%.
3. Compare question-level failure identity and reason, not aggregate accuracy alone. A candidate that fixes Q030 but fails a previously passing question has introduced a new regression even if its total stays 34/35.
4. Preserve refusal recall, groundedness and citation validity at 100%. The existing false-refusal allowance is **case-specific Q030**, not permission for any arbitrary 1/27 failure or a relaxed runtime threshold.
5. Judge factual coverage, requested relation, scope and citations separately. Exact ID equality alone is not correctness. A new answered status must not be accepted merely because it clears the benchmark status label.
6. Match the frozen question/corpus/payload protocol; record intended source changes and hardware/runtime changes separately. A new model/server/options configuration is a different baseline scope until verified.

No archived candidate was reapplied, no runtime guard was weakened, and no production fix was authorized or attempted by establishing this baseline.

## 8. Fast frozen regression subset

Saved references: `docs/FAST_GENERATION_REGRESSION_SET.json`.
Self-contained source inputs: `CURRENT_RUNTIME_BASELINE_FROZEN_INPUTS.json` in the output bundle. Each reference identifies an existing question, original/frozen translation, desired gold behavior, gold chunk IDs, saved prompt and evidence-pack pointer. No new question or expected policy fact was invented.

| Existing ID | Coverage |
|---|---|
| Q030 | Current stable baseline failure and runtime reproducibility |
| AR02 | Scanning/finding relation; prevent wrong-relation false answers |
| AR04 | Work-abroad relation/scope |
| AR05 | SEV2 acknowledgement/update/escalation facts |
| AR07 | Complete deployment checklist |
| AR10 | Deletion persistence and all backup-retention types |
| N1 | Sick-leave proof / existing false refusal |
| N8 | Unsupported leave-donation refusal |
| AR06 | Hotel/client amount and documentation completeness |
| AR08 | Senior bonus amount, milestones, tax/payroll |

Desired gold behavior is stored separately from previously observed failures. The nine non-Q030 cases were **not rerun live in this baseline task**; their exact existing snapshots/references were saved, as requested. Their known prior failures are not silently turned into desired gold outputs.

The provided loader restores comparison metadata types correctly. Future deterministic tests should read frozen artifacts directly and assert input hashes rather than rebuild the corpus.

## 9. Future test workflow

**Stage 1 — Static/synthetic.** Run only affected unit/synthetic tests before live model work.

**Stage 2 — Frozen replay.** Test the deterministic change against saved affected evidence/decisions. No retrieval or Llama call if deterministic logic alone answers the question. Keep exact provenance and prompt hashes.

**Stage 3 — Small live regression.** Run the roughly ten known cases above when model interaction is relevant. Repeat only a failing or apparently unstable case to isolate behavior; do not develop against repeated whole-suite runs.

**Stage 4 — Frozen Arabic 10Q.** Use only when Arabic/generation/packing/selection is affected. Preserve wording, translations, gold and expected facts.

**Stage 5 — Full 35Q once.** Run once only when a candidate is genuinely eligible for promotion after earlier gates. Compare with this current matched-runtime baseline. This task's three full runs were a specific baseline-establishment requirement, not the default development loop.

If a later runtime produces status instability, record the affected case(s), use targeted repeated matched controls, and do not use one lucky/unlucky single-run result as their acceptance gate. This study found no such unstable question in the tested current configuration.

## 10. Deliverables and validation boundary

- `CURRENT_RUNTIME_BASELINE_REPRODUCIBILITY.md`: this report.
- `CURRENT_RUNTIME_ACCEPTANCE_BASELINE.json`: source/runtime identities, metrics, status vector and known-failure comparison rules.
- `FAST_GENERATION_REGRESSION_SET.json`: ten existing edge-case references and workflow.
- Frozen 35Q/extra-case inputs, raw 110 Llama outputs, payload hashes, model metadata, hardware observations, corrected gate results, loader tests and source-hash audit are preserved in the evidence bundle.
- All pre-existing source/test/configuration file hashes match the pre-task snapshot. Only documentation/data artifacts were added. No production model, runtime settings, Docker, thresholds or application files were changed; no deployment or fix occurred.

**Stop condition met: a reproducible current frozen-input production benchmark baseline has been established.**
