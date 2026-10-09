# FastAPI Service Layer

The API orchestrates the existing local ingestion, hybrid retrieval, reranking, grounded generation, citation validation, refusal, and conflict logic. Route handlers contain no RAG business logic.

## Architecture

```text
POST /ingest
  -> API-key dependency
  -> local path confinement
  -> Docling ingestion
  -> BM25 + dense + RRF + cross-encoder construction
  -> atomic active-state replacement

POST /query
  -> API-key dependency
  -> active retriever snapshot
  -> BM25 + dense -> RRF -> cross-encoder
  -> local Ollama generation
  -> citation validation and grounding
  -> SSE of the finalized result
```

`GET /health` is unauthenticated so local process and container health checks can use it. It returns only coarse service readiness and never includes secrets, paths, document names, document counts, or model configuration.

## Configuration

Copy the variable names from `.env.example` into your local environment. The application does not load `.env` automatically and does not contain a default API secret.

Required for authenticated endpoints:

```text
RAG_API_KEY=<locally-issued-secret>
```

Important defaults:

```text
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:8b-instruct-q4_K_M
RAG_SOURCE_DIR=./data/source
RAG_INDEX_DIR=./artifacts/indexes
RAG_RETRIEVAL_TOP_K=20
RAG_RERANK_TOP_K=5
```

Loopback Ollama URLs and the local Compose `ollama` hostname are accepted. Use loopback for host execution; `.env.example` uses the Compose hostname and container paths. The index directory is reserved for later persistence; indexes remain in memory.

## Authentication

`POST /ingest` and `POST /query` require `X-API-Key`. With a real server key configured, missing and incorrect client keys return HTTP 401. Comparison uses `secrets.compare_digest`, and keys are never logged or returned. If `RAG_API_KEY` is absent, empty, or a recognized placeholder, authenticated endpoints return HTTP 503.

## Local Ingestion

`POST /ingest` accepts relative PDF paths under `RAG_SOURCE_DIR`. These placeholder filenames are not shipped documents; supply local files before using the example:

```json
{"files":["POLICY-001.pdf","DOC-EXAMPLE.pdf"]}
```

URLs, absolute paths, UNC paths, traversal outside the source root, missing files, and non-PDF extensions are rejected. This is deliberately not a file-upload endpoint.

Batch ingestion is all-or-nothing. Conversion and all four retrieval layers are built before the active state changes. If any document or index build fails, the previous active index remains available and the response contains only a sanitized failure message.

Indexes are currently in memory. Restarting the process requires re-ingestion. Concurrent ingestions are serialized. A query during rebuilding snapshots and uses the previous complete index; it never sees a partially built replacement.

Successful responses contain counts and warnings only, never text or paths:

```json
{"status":"completed","documents_processed":2,"chunks_created":18,"warnings":[]}
```

## Query And SSE

`POST /query` accepts:

```json
{"question":"<enter a question for your local documents>"}
```

Questions must be nonblank and at most 2,000 characters by default. Debug data, scores, embeddings, prompts, and internal paths are not exposed.

The endpoint uses Server-Sent Events because named events keep status, answer text, citations, and completion metadata structurally separate. Retrieval and generation complete first. Only the final validated `GroundedAnswer` is then divided into `answer_delta` events, preventing unverified model output from reaching the client.

```text
event: status
data: {"status":"answered"}

event: answer_delta
data: {"text":"<validated answer text>"}

event: citation
data: {"chunk_id":"DOC-EXAMPLE-CHUNK","source_filename":"POLICY-001.pdf","page_numbers":[1],"section_path":["Example section"]}

event: complete
data: {"reason":"supported"}
```

Refusal and conflict are successful HTTP 200 application outcomes. A refusal sends `status` and `complete` without answer or citation events. A conflict may include the safe conflict explanation and all validated conflicting citations.

## Errors

- `401`: missing or incorrect API key
- `422`: malformed request, unsafe ingestion path, or failed all-or-nothing ingestion
- `503`: retrieval not initialized, authentication not configured, or local Ollama/model failure
- `500`: unexpected internal failure with a generic response

Validation responses omit submitted values. Internal exception messages, stack traces, arbitrary model reasons, and hallucinated citation IDs are not returned.

## Run Locally

```powershell
$env:RAG_API_KEY = python -c "import secrets; print(secrets.token_urlsafe(32))"
uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Use the generated key in client requests. OpenAPI is available at `/docs`. Keep the development server bound to localhost. See [Docker deployment](DOCKER_DEPLOYMENT.md) for Compose networking; retrieval state still needs rebuilding after a process restart.

Optional synthetic end-to-end check:

```powershell
python scripts/test_local_api.py
```

## Security Assumptions And Limitations

- The process and configured source directory must be protected by operating-system permissions.
- API-key authentication provides one shared local secret, not users, roles, rotation, or audit identity.
- In-memory indexes are process-local and are lost on restart.
- SSE is post-validation streaming, so time-to-first-answer is not token-stream latency.
- One process owns one active index; multi-worker synchronization is not implemented.
- TLS and a production reverse proxy are outside this milestone.
- Health reflects current Ollama reachability but does not execute a generation request.
