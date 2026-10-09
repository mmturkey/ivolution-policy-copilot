# Model service failures

Grounded generation raises `GenerationError` for model execution failures and unusable model responses. `RagService` maps this existing typed error to `ModelServiceError` (HTTP 503). Semantic refusals retain their existing behavior. No transport retries are added.

Generation and pipeline evaluation record these cases as errors, never as correct refusals. Reports carry `status: incomplete` and an infrastructure error count; evaluation commands exit with code 1 after reporting an incomplete run. Failed cases do not enter Ragas records. Warmup failures stop the benchmark with a failed status.

The existing `OLLAMA_TIMEOUT_SECONDS` setting applies to API and local evaluation requests. The documented local CPU environment and Compose deployment use 600 seconds:

```powershell
$env:OLLAMA_TIMEOUT_SECONDS = "600"
```

```sh
export OLLAMA_TIMEOUT_SECONDS=600
```

The Python adapter's unset-variable fallback remains 60 seconds. Docker startup first requires successful real inference warmup, with 30m keep-alive; the 600-second timeout is a defensive margin. Timeout configuration does not change model sampling or benchmark inputs.
