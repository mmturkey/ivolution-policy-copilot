# Controlled model-capability comparison — stopped at smoke test

Date: 28 October 2026 (Africa/Cairo).

## Result

MODEL IMPROVEMENT INCONCLUSIVE

Qwen is installed, but could not complete the mandatory smoke test. No model comparison cases, Arabic 10Q set, or 35Q benchmark were run. No production code, retrieval, reranking, selection, packing, translation, answerability, prompts, thresholds or Docker configuration changed.

## Installation and smoke test

`ollama list` confirmed `qwen2.5:14b-instruct-q4_K_M` (ID 7cdf5a0187d5, 9.0 GB) and `llama3:8b-instruct-q4_K_M` (ID 9b8f3f3385bf, 4.9 GB).

Exact smoke prompt: `Reply with exactly: MODEL_TEST_OK`

Smoke options: temperature 0, num_ctx 4096, num_predict 32. One request; no retry or parameter adjustment.

- Responded with requested text: NO.
- Inference completed successfully: NO.
- Immediate error: HTTP 500 Internal Server Error.
- Request duration: 2.61 seconds, approximately; exact duration in smoke.jsonl.
- Exact Ollama cause: `model requires more system memory (5.5 GiB) than is available (3.7 GiB)`.
- Ollama system-memory diagnostics: total 7.7 GiB; free 1.7 GiB; free swap 2.0 GiB.
- GPU: NVIDIA GeForce RTX 3050 Laptop GPU, 4096 MiB total.
- Processor split: unavailable; `ollama ps` showed no loaded model after failure.
- Approximate observed VRAM usage after failure: 0 MiB; this is not an inference peak measurement.
- Ollama detected CUDA and approximately 3.4 GiB usable GPU capacity but rejected the request on system-memory capacity. Disk storage and successful downloading do not establish sufficient inference RAM.

## Reserved cases — NOT RUN

The four archived exact prompts/payloads were verified against the diagnostic archive. SHA-256 prompt checks passed, and all four archived correct-selection controls allowed answering. The only intended comparison variable was the model. The mandatory stop rule prevented executing any case.

| Case | Expected evidence IDs | Llama 8B Correct | Qwen 14B Correct | Llama Evidence Selection | Qwen Evidence Selection | Winner |
|---|---|---|---|---|---|---|
| AR05 | E6 | Not run | Not run | N/A | N/A | N/A |
| AR07 | E13 | Not run | Not run | N/A | N/A | N/A |
| AR10 | E1, E4, E5, E6, E7 | Not run | Not run | N/A | N/A | N/A |
| Q020 | E9, E10, E11, E12 | Not run | Not run | N/A | N/A | N/A |

For all eight reserved model/case combinations: raw response, selected IDs, relation understanding, final answer correctness, unsupported claims, latency and processor split are NOT MEASURED. Prior Llama failures are historical evidence, not fresh results for this comparison.

Llama correctness: not measured / 4. Qwen correctness: not measured / 4. Failures corrected by Qwen: unknown. Cases Qwen made worse: unknown. Qwen average comparison latency: unavailable. No capacity-versus-prompt-quality conclusion or safety promotion is justified.

## Evidence and preservation

Workspace work/model_comparison contains run.py, source_hashes.json, smoke.jsonl, smoke_stderr.txt and ollama_smoke_log.txt. The saved smoke JSON includes the exact request and process-status samples. Source/configuration hashes were unchanged after the smoke attempt. The JSON output here is the smoke record, not fabricated comparison results.

## Final recommendation

MODEL IMPROVEMENT INCONCLUSIVE
