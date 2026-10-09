# Docker Deployment

This stack runs the FastAPI RAG service and Ollama on one private Compose network. Document processing, retrieval, reranking, and generation remain local.

## Prerequisites

- Docker Desktop or Docker Engine with current Docker Compose v2 (including health and successful-completion dependency conditions)
- Enough disk space for the Python image, Docling/retrieval models, and the selected Ollama model
- Internet access for the initial image and model downloads
- Optional: an NVIDIA GPU and NVIDIA Container Toolkit; CPU-only operation is the supported baseline

No host Python installation or host Ollama process is required.

## First-Time Setup

Create the local environment file:

```powershell
Copy-Item .env.example .env
$bytes = New-Object byte[] 32
[Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$key = [Convert]::ToBase64String($bytes)
(Get-Content .env).Replace('replace-with-generated-key', $key) | Set-Content .env
Remove-Variable key, bytes
```

The key is read at container startup and is never copied into the image. Configure a real random, non-placeholder `RAG_API_KEY` before making authenticated requests. Compose requires the referenced `.env` file but does not validate the key's value. If the key is absent, empty, or a recognized placeholder, the application returns HTTP 503 for authenticated endpoints; with authentication configured, missing or incorrect client keys return HTTP 401.

CPU reviewers should start with `OLLAMA_TIMEOUT_SECONDS=600` in `.env`, which is the example default. GPU acceleration is optional. This timeout applies to each generation request, not to model downloads. Startup inference warmup is the primary cold-start safeguard; the longer request timeout provides a defensive margin for slower CPUs and later model reloads. After changing `.env`, recreate the API with `docker compose up -d rag-api`; a host shell variable alone does not override the literal timeout in the container's environment file.

Start the stack:

```powershell
docker compose up -d
docker compose ps
```

Plain `docker compose up` uses the same provisioning flow and keeps logs attached. The one-shot `ollama-model-init` service waits for Ollama's server health, checks the configured `OLLAMA_MODEL` with `ollama show`, and pulls it only when missing. Its CLI connects to the Ollama service, which stores the download in its dedicated volume. After the model is available, init performs one real inference asking the configured model to reply with exactly `OK`. It requires a successful CLI exit and a nonempty generated response, with a 600-second limit and no warmup retries. Logs record download and warmup durations separately. Any pull or warmup failure prevents API startup; success leaves the init container exited with code 0. Inspect provisioning with:

```powershell
docker compose logs ollama-model-init
```

`OLLAMA_MODEL` defaults to `llama3:8b-instruct-q4_K_M` and is shared by provisioning and the API. Set it in the root `.env`; if the same variable is exported in your shell, Compose uses that shell value for both services. Later starts use `docker compose up -d` and reuse the installed model. Whenever init runs, it checks for the installed model, skips an unnecessary download, and performs warmup before successful completion. The supported Ollama `--keepalive` flag and server `OLLAMA_KEEP_ALIVE` setting both use a bounded `30m` default, configurable through the root `.env`. This covers startup and initial ingestion without indefinite model residency. Long idle periods or memory pressure can still unload the model; a tiny successful warmup does not guarantee every later query will meet its timeout. See the [Ollama keep-alive documentation](https://docs.ollama.com/faq#how-do-i-keep-a-model-loaded-in-memory-or-make-it-unload-immediately).

Ollama weights persist in the dedicated `ivolution_ollama_models` volume. Docling, embedding, tokenizer, and reranker downloads persist in `ivolution_rag_model_cache`, mounted at `/home/rag/.cache`. The image creates that cache directory and assigns ownership to `rag` before switching users, so a fresh volume inherits writable ownership. Neither volume is external or requires an existing installation. The first ingestion on a clean machine can take longer while API models download. Installed RapidOCR dependencies also bundle default ONNX weights in the image. These downloads fetch model files only. Document content is not sent to a model registry or external inference API.

## Local Documents

Place local PDFs in `local_documents/`. Only its `.gitkeep` is tracked; PDFs and other document formats are ignored by Git and excluded from the Docker build context. `POLICY-001.pdf` below is a placeholder for a document you supply locally, not a shipped corpus file.

Compose mounts the directory at `/app/data/source` read-only. API ingestion requests use relative names, never host or container absolute paths:

```powershell
$headers = @{ 'X-API-Key' = '<your locally generated key>' }
$body = @{ files = @('POLICY-001.pdf') } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/ingest -Method Post -Headers $headers -ContentType 'application/json' -Body $body
```

The read-only mount prevents the API from changing source documents. Do not place `.env`, model weights, indexes, or generated output in this directory.

## Health And Startup States

The coarse health route is intentionally public and does not expose secrets, paths, or document names:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

Expected states include:

- Ollama unavailable: `status=degraded`, `ollama=unavailable`, `model=unavailable`
- Ollama ready, model absent: `status=degraded`, `ollama=ok`, `model=missing`
- Model ready, no ingestion yet: `status=ok`, `retrieval_ready=false`
- Model and in-memory retrieval ready: `status=ok`, `retrieval_ready=true`

HTTP 200 from `/health` means the API process can answer a health request; read the JSON to distinguish Ollama server availability and configured model-tag availability. Ollama's own `ollama list` healthcheck checks its server, not model presence. Compose starts the API only after Ollama is healthy and the model-init service completes both provisioning and real inference warmup successfully. Normal health requests and healthchecks never run generation; model-init owns the expensive warmup.

Docker's API healthcheck parses the JSON and requires `api=ok`, `ollama=ok`, `model=available`, and `status=ok`. Degraded responses fail that check even though their HTTP status is 200. `retrieval_ready` is deliberately not required: ingestion must remain possible before an index exists. Authentication is separate and is not checked by health; a healthy container with an unset or placeholder key still rejects authenticated endpoints. Successful querying needs a real API key, an ingested index, and working inference. Checking a model tag does not run inference or warm the model.

The API still handles later Ollama outages without crashing. Docker marks its health degraded as unhealthy, then healthy after dependency checks recover; the restart policy does not restart a running container solely because it is unhealthy.

## Query

`POST /query` returns Server-Sent Events after generation and grounding validation:

```powershell
$headers = @{ 'X-API-Key' = '<your locally generated key>' }
$body = @{ question = '<enter a question for your local documents>' } | ConvertTo-Json
Invoke-WebRequest http://localhost:8000/query -Method Post -Headers $headers -ContentType 'application/json' -Body $body
```

Only structured citation fields are returned. Local source paths are not part of the API response.

## Synthetic Stack Test

After the model is available and both long-running services (`ollama` and `rag-api`) are healthy, run:

```powershell
python scripts/test_compose_stack.py
```

This host-side script requires the Python environment and both dependency files described in the [README](../README.md#setup), even though the containers do not require host Python. It creates four synthetic PDFs under `local_documents/`, tests health, authentication, ingestion, supported and table answers, refusal, conflict handling, citation shape, and path leakage, then deletes those PDFs. It never uses company documents.

## Logs And Shutdown

```powershell
docker compose logs --no-color
docker compose down
```

`docker compose down` keeps both named model volumes. Do not use `docker compose down -v` unless you intentionally want to remove this project's downloaded models. The Ollama service is internal to the Compose network and does not publish port 11434 to the host.

## Rebuild With Model Caches Preserved

```powershell
docker compose down
docker compose build --no-cache
docker compose up -d
docker compose ps
```

This rebuild preserves existing model volumes and does not demonstrate a fresh-volume deployment. On a clean machine, use the first-time setup above; model-init provisions the configured model automatically. The recorded runtime checks below are separate from this rebuild command; reviewers still need sufficient local memory and model-download access.

Inspect the API image layers without printing environment secrets:

```powershell
docker history ivolution-rag-rag-api
```

## Persistence

Retrieval indexes currently live only in API memory. Restarting or replacing `rag-api` requires calling `/ingest` again. This milestone intentionally does not add index persistence. Source PDFs and both model caches survive container replacement independently.

`RAG_INDEX_DIR` does not enable index persistence, and there is no automatic document ingestion. An existing cache volume keeps its existing ownership; the image ownership fix applies to newly initialized volumes and does not repair older root-owned caches.

## Optional NVIDIA GPU

CPU mode requires no GPU runtime and is the default. On a machine with NVIDIA Container Toolkit, create a local untracked override that adds `gpus: all` to the `ollama` service, then start Compose with both files. Do not add that requirement to the baseline stack; machines without the toolkit must continue to start normally.

## Security Notes

- The API runs as an unprivileged user with all Linux capabilities dropped and a read-only root filesystem.
- The API image pins official CPU-only PyTorch and Torchvision wheels; GPU support is optional for Ollama and does not inflate the baseline API image with CUDA libraries.
- The Python 3.13 slim base explicitly uses Debian Trixie. Its desktop OpenCV/RapidOCR dependency chain needs `libgl1` (OpenGL loading) and `libglib2.0-0t64` (GLib runtime); these are installed without recommended packages. No headless OpenCV variant is added alongside desktop OpenCV.
- BuildKit caches downloaded Python wheels between build attempts, but that cache is not stored in the final image.
- No Docker socket, host root, company corpus, `.env`, generated chunks, indexes, or repository-supplied model weights enter the image. Installed OCR dependencies include bundled ONNX weights.
- Ollama receives no document mount. Only its model directory is persisted.
- API port 8000 is published only on host loopback (`127.0.0.1:8000:8000`). Ollama port 11434 is available only to Compose services.
- Telemetry is disabled for Hugging Face clients in the API environment. Ragas is not installed in the production image.

Compose does not build or serve the frontend. Local frontend setup and the existing production connectivity requirements are documented in [frontend/README.md](../frontend/README.md).

## Recorded Deployment Validation

Fresh dedicated project model/cache volumes proved the image build, automatic configured-model pull, non-root writable cache ownership, cv2/RapidOCR/Docling imports, and tokenizer/embedding/reranker initialization. No external model volume was used. API publication was loopback-only and Ollama had no host-published port.

The first fresh-volume warmup failed because Ollama required approximately 4.8 GiB but saw only 4.7 GiB available. Init exited 1 and correctly blocked API startup. After host memory became available, a targeted continuation reused the same intact dedicated model without another download: Windows available memory was 6.239 GiB and WSL available memory was 6.890 GiB immediately before the attempt. Warmup returned `OK` in 25 seconds, init exited 0, and the API started afterward with the model resident and 30m keep-alive configured.

Synthetic authenticated ingestion was followed immediately by the first supported query: it answered with structured citations in 67.082 seconds, with complete SSE and no retry, timeout, or HTTP 503. Unsupported-query refusal and wrong/missing-key HTTP 401 passed. Recreating only the API preserved the model and did not rerun provisioning; the in-memory index was absent until re-ingestion restored `retrieval_ready=true`, after which another supported query passed.

The fresh-volume provisioning and successful memory-qualified cold-load remainder were separate validation runs. This is a recorded local CPU result, not a guarantee on every machine. The 600-second request timeout and successful warmup do not remove the need for adequate RAM or protect against later memory pressure and idle unloading. Normal health probes remain inexpensive dependency checks, and retrieval readiness remains false before ingestion.
