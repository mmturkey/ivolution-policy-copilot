# Docker Deployment

This stack runs the FastAPI RAG service and Ollama on one private Compose network. Document processing, retrieval, reranking, and generation remain local.

## Prerequisites

- Docker Desktop or Docker Engine with Docker Compose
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

The key is read at container startup and is never copied into the image. Compose refuses to start the API with an absent `RAG_API_KEY`; the application also fails authentication closed when the value is empty.

Start Ollama and pull the configured model explicitly:

```powershell
docker compose up -d ollama
docker compose exec ollama ollama pull llama3:8b-instruct-q4_K_M
docker compose up -d rag-api
docker compose ps
```

The explicit pull keeps a large model download visible and diagnosable. Later starts can use:

```powershell
docker compose up -d
```

Ollama weights persist in `ivolution_ollama_models`. Docling, embedding, tokenizer, and reranker downloads persist in `ivolution_rag_model_cache`; the first ingestion on a clean machine can therefore take longer. These downloads fetch model files only. Document content is not sent to a model registry or external inference API.

## Local Documents

Place local PDFs in `local_documents/`. Only its `.gitkeep` is tracked; PDFs and other document formats are ignored by Git and excluded from the Docker build context.

Compose mounts the directory at `/app/data/source` read-only. API ingestion requests use relative names, never host or container absolute paths:

```powershell
$headers = @{ 'X-API-Key' = '<your locally generated key>' }
$body = @{ files = @('synthetic-policy.pdf') } | ConvertTo-Json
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

Compose waits for Ollama's healthcheck before starting the API. The API still handles later Ollama outages without crashing and recovers when Ollama returns.

## Query

`POST /query` returns Server-Sent Events after generation and grounding validation:

```powershell
$headers = @{ 'X-API-Key' = '<your locally generated key>' }
$body = @{ question = 'What does the synthetic leave policy state?' } | ConvertTo-Json
Invoke-WebRequest http://localhost:8000/query -Method Post -Headers $headers -ContentType 'application/json' -Body $body
```

Only structured citation fields are returned. Local source paths are not part of the API response.

## Synthetic Stack Test

After the model is available and both services are healthy, run:

```powershell
python scripts/test_compose_stack.py
```

The optional script creates four synthetic PDFs under `local_documents/`, tests health, authentication, ingestion, supported and table answers, refusal, conflict handling, citation shape, and path leakage, then deletes those PDFs. It never uses company documents.

## Logs And Shutdown

```powershell
docker compose logs --no-color
docker compose down
```

`docker compose down` keeps both named model volumes. Do not use `docker compose down -v` unless you intentionally want to remove this project's downloaded models. The Ollama service is internal to the Compose network and does not publish port 11434 to the host.

## Clean Rebuild

```powershell
docker compose down
docker compose build --no-cache
docker compose up -d ollama
docker compose exec ollama ollama list
docker compose up -d rag-api
docker compose ps
```

Inspect the API image layers without printing environment secrets:

```powershell
docker history ivolution-rag-rag-api
```

## Persistence

Retrieval indexes currently live only in API memory. Restarting or replacing `rag-api` requires calling `/ingest` again. This milestone intentionally does not add index persistence. Source PDFs and both model caches survive container replacement independently.

## Optional NVIDIA GPU

CPU mode requires no GPU runtime and is the default. On a machine with NVIDIA Container Toolkit, create a local untracked override that adds `gpus: all` to the `ollama` service, then start Compose with both files. Do not add that requirement to the baseline stack; machines without the toolkit must continue to start normally.

## Security Notes

- The API runs as an unprivileged user with all Linux capabilities dropped and a read-only root filesystem.
- The API image pins official CPU-only PyTorch and Torchvision wheels; GPU support is optional for Ollama and does not inflate the baseline API image with CUDA libraries.
- BuildKit caches downloaded Python wheels between build attempts, but that cache is not stored in the final image.
- No Docker socket, host root, company corpus, `.env`, generated chunks, indexes, or model weights enter the image.
- Ollama receives no document mount. Only its model directory is persisted.
- Port 8000 is published for the API. Ollama port 11434 is available only to Compose services.
- Telemetry is disabled for Hugging Face clients in the API environment. Ragas is not installed in the production image.
