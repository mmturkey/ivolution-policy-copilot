# Final Evaluation Results

The final official retest contains **35 cases: 27 answerable and 8 expected refusals**. It passed after the generic answerability and table-regression corrections. The metrics below are the final submission results. Query decomposition and neighbor expansion were both **OFF**. Private inputs, corpus identifiers, and per-case output remain ignored; only aggregates are published here.

## Baseline, Temporary Regression, and Final Retest

| Metric | Original good baseline | Temporary regressed run | Final retest |
| --- | ---: | ---: | ---: |
| Status accuracy | 100% | 97.14% | 100% |
| Refusal recall | 100% | 100% | 100% |
| False refusal rate | 0% | 3.70% | 0% |
| Deterministic groundedness | 100% | 100% | 100% |
| Citation validity | 100% | 100% | 100% |
| Citation evidence match | 77.78% | 80.77% | 77.78% |
| Citation completeness | 51.85% | 53.85% | 51.85% |
| Expected-term match | 80% | 80% | 80% |
| Infrastructure errors | 0 | 0 | 0 |

The final retest answered **27/27 answerable cases** and correctly refused **8/8 expected refusals**. Compared with the temporary regression, one status changed from refused to answered: the affected table case recovered. There were no new refusals and no status changes relative to the original good baseline.

The regression treated a generic request facet as an absent subject, causing the answerability gate to reject one supported selection. Reusing the existing generic facet recognizer corrected that control without adding thresholds, private vocabulary, case IDs, or table exemptions. See the [sanitized table diagnosis](TABLE_ANSWERABILITY_REGRESSION.md).

Retrieval quality remained unchanged across the three runs. Citation evidence match and completeness returned to the original baseline; neither is a quality improvement. The tiny-corpus unsupported-query fix was tested independently with synthetic regressions. This official benchmark does not exercise that behavior and cannot alone establish that it remains fixed.

## Retrieval

| Metric | Final retest |
| --- | ---: |
| Hit@1 | 40.74% |
| Hit@3 | 81.48% |
| Hit@5 | 92.59% |
| Hit@10 | 96.30% |
| FullEvidence@1 | 14.81% |
| FullEvidence@3 | 44.44% |
| FullEvidence@5 | 51.85% |
| FullEvidence@10 | 74.07% |
| MRR (legacy first-five field) | 0.618519 |
| MRR@10 | 0.622634 |
| Mean retrieval latency | 0.615285 s |
| P95 retrieval latency | 1.077126 s |

Hit@K measures whether any required or acceptable gold evidence appears within K, on answerable cases. FullEvidence@K requires every required gold chunk within K. MRR measures the first relevant result's reciprocal rank; the legacy `mrr` field uses the first five results, while `mrr@10` uses ten. **Hit@10 is retrieval recall, not overall system accuracy.**

## Pipeline and Citation Evaluation

| Metric | Final retest |
| --- | ---: |
| Status accuracy | 100% |
| Refusal recall | 100% |
| False refusal rate | 0% |
| Deterministic groundedness | 100% |
| Citation validity | 100% |
| Citation evidence match | 77.78% |
| Citation completeness | 51.85% |
| Expected-term match | 80% |
| Infrastructure errors | 0 |
| Generation errors | 0 |
| Retrieval errors | 0 |
| Pipeline mean retrieval latency | 0.717541 s |
| Pipeline P95 retrieval latency | 1.196441 s |

Total benchmark elapsed time was **30m 39.847s**, including startup and warmup. Standalone retrieval latency and retrieval latency measured within the pipeline are reported separately.

Status accuracy measures the expected `answered`, `refused`, or `conflict` decision across the cohort; it does not certify complete answers. Refusal recall uses the eight expected refusals, while false refusal rate uses the 27 answerable cases. Groundedness checks generated answers using the deterministic verifier; it is not a semantic-entailment guarantee. Citation validity checks citation IDs against the final selected evidence and reconstructs exact metadata. Citation evidence match additionally checks manually assigned gold relevance. Citation completeness requires coverage of all required gold evidence on eligible cited answers. These metrics have different denominators and must not be combined into one accuracy score.

Perfect status, grounding, and citation validity coexist with incomplete gold-evidence coverage. The 51.85% citation completeness and 74.07% FullEvidence@10 remain material limitations. Expected-term match is a separate lexical reference check.

## Configuration and Input Stability

The final retest used extractive generation, `rrf_rerank`, top-k 12, retrieval depth 20, six evidence statements, and post-retrieval boilerplate filtering with `llama3:8b-instruct-q4_K_M`. The Ollama timeout was 600 seconds. Query decomposition and neighbor expansion remained off.

| Input | Pre-run SHA-256 | Post-run SHA-256 | Changed during run |
| --- | --- | --- | --- |
| Benchmark | `beccf4bcab5fdad81608f393b45ee87bbc2579770a29cd1e1faf0aa2743b27c7` | `beccf4bcab5fdad81608f393b45ee87bbc2579770a29cd1e1faf0aa2743b27c7` | No |
| Chunks | `b52dd0e1fb19e03b5841fc986c6f4866b0c1e6b8b030e82df502c6562d2a8fb2` | `b52dd0e1fb19e03b5841fc986c6f4866b0c1e6b8b030e82df502c6562d2a8fb2` | No |

These hashes establish stable inputs during the current run only. No prior hash record is available, so they do not establish input-hash equivalence with historical runs.

## Evaluator Provenance

An evaluator-only grounding correction preceded the final retest: ordinary answers are checked against the traced final selected evidence, including resolved post-retrieval evidence, rather than only the initial retrieval list. Catalog membership alone does not authorize a citation. Authority-aware comparison checking retains its separate path. The original baseline did not exercise the affected ordinary post-retrieval-expansion path; the final retest records the current evaluator's results.

Retrieval exceptions are classified as infrastructure/operational errors (`retrieval_error`); generation and semantic scoring are skipped, and failed cases receive no refusal credit. Affected runs increment `infrastructure_errors`, are marked `incomplete`, and exit non-zero through the benchmark CLI. Successful retrieval behavior is unchanged. The final retest had zero infrastructure, retrieval, or generation errors.

## Measured Experiments and Decisions

These are separate experiments, not additional cases in the official 35-case benchmark.

| Experiment | Observation and decision |
| --- | --- |
| Full-page OCR | In synthetic ingestion checks, forced OCR produced no chunks for the measured native selectable fixture; ordinary OCR preserved its text. Both modes handled scanned fixtures, with ordinary OCR preserving one measured table value's spacing better. Keep ordinary OCR as default; see [ingestion notes](RAG_INGESTION.md). |
| Semantic grounding | MiniLM similarity did not meet the predefined safety/recall criterion on adversarial synthetic data. Similarity is not entailment; keep disabled. |
| Cross-encoder grounding | Claim/evidence relevance also failed the synthetic safety/recall criterion. Keep disabled; see [support experiment](CROSS_ENCODER_SUPPORT_EXPERIMENT.md). |
| Free-form generation | Scripted synthetic paraphrases exposed conservative lexical-verifier refusals. Extractive selection improved that controlled comparison without weakening grounding. It is not a live-model or official-benchmark A/B result; see [extractive comparison](EXTRACTIVE_GENERATION.md). |
| Positive relevance guard | The historical lead/rank gate rejected legitimate answerable cases and remains disabled. The current completed-evidence answerability gate uses relative question-support comparisons and generic facet-aware subject controls alongside the retained vetoes. Independent tiny-corpus tests and the final official retest validate different behaviors; see [current relevance rule](RELEVANCE_GUARD.md) and the [historical experiment](RELEVANCE_SYNTHETIC.md). |
| Neighbor expansion | A controlled ten-case evidence-pack study improved complete required-unit coverage from 10% to 100%, with 3.94 ms extra mean preparation time. Raw retrieval metrics were unchanged, and pack coverage is not generated-answer or citation completeness. It did not establish an official-benchmark improvement; no behavior was promoted by this cleanup. See [neighbor experiment](CONTEXTUAL_NEIGHBOR_EXPANSION.md). |
| BGE multilingual | Measured multilingual benefits came with English early-rank regression and substantial CPU latency/memory cost. Retain MiniLM defaults; see [multilingual experiment](MULTILINGUAL_RETRIEVAL_EXPERIMENT.md). |
| Ragas | Local 8B evaluator calls can take minutes per question on CPU. Ragas scoring was not rerun; the final official retest's deterministic metrics above are not Ragas scores. See [local Ragas](RAG_EVALUATION.md). |
| Query decomposition | Final retest used **17 synthetic cases**, separate from the official cohort. No completeness, status, or refusal improvement; only a minor citation-match change, with extra candidate/embedding work. The live planner failed **4/4** attempts due to Ollama grammar/runner failures. **KEEP QUERY DECOMPOSITION OFF.** See [decomposition experiment](QUERY_DECOMPOSITION_EXPERIMENT.md). |

## Docker Deployment Validation

Fresh dedicated `ivolution_ollama_models` and `ivolution_rag_model_cache` volumes proved automatic model provisioning, writable cache ownership for user `rag`, and cv2/RapidOCR/Docling imports and asset initialization. Ollama is internal to Compose; the API is published only at `127.0.0.1:8000`.

The real inference warmup gate requires successful model loading before API startup, with a bounded **30m keep-alive** and a documented/default local CPU request timeout of **600s**. Normal health checks do not generate. The initial fresh-volume warmup was correctly blocked by insufficient available memory. After memory became available, the targeted validation reused that same downloaded dedicated model: **25s warmup, init exit 0, no redownload**, followed by a **67.082s first supported API query**, without retry, timeout, or HTTP 503.

Authenticated synthetic ingestion, structured citations, SSE completion, unsupported-query refusal, and wrong/missing-key HTTP 401 all passed. API-only recreation preserved the Ollama model but lost the in-memory retrieval index as documented; re-ingestion restored readiness and a supported query succeeded. Fresh-volume provisioning and the successful memory-qualified cold-load remainder were separate runs; an image rebuild alone is not a fresh-volume test. See [deployment instructions](DOCKER_DEPLOYMENT.md).

## Submission Scope

Detailed measurements and validation artifacts remain local and ignored. No private question, answer, filename, chunk ID, workstation path, credential, model weight, or retrieval index is published here. The final retest measures the answerability correction, including the recovered table case. The documentation and commit preparation did not rerun the benchmark; the final clean-clone retest remains a separate submission step.
