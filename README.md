# iVolution RAG Assignment

Standalone ingestion, retrieval, grounded local generation, evaluation, and FastAPI project for a production-style RAG pipeline.

The project processes local PDF files with Docling, supports scanned pages through local OCR, preserves table structure where possible, and emits structured chunks with filename, page, and section metadata.

The default pipeline has no agent loop. An opt-in query-decomposition retrieval experiment and a [React frontend](frontend/README.md) are available; cloud deployment and Kubernetes are outside scope.

## Project Structure

```text
app/ingestion/          ingestion models and functions
app/retrieval/          BM25, dense retrieval, RRF, local reranking, synthetic evaluation
app/generation/         local generation, citations, grounding, refusal, conflict handling
app/evaluation/         offline local Ragas sample conversion and semantic evaluation
app/api/                FastAPI routes, auth, schemas, and validated SSE output
app/services/           RAG orchestration and atomic in-memory index lifecycle
frontend/               React and Vite client; run separately from Compose
scripts/                local CLI helpers
tests/                  synthetic tests only
docs/                   design and usage notes
data/                   local input area, ignored by git
local_documents/        read-only Docker source mount; documents ignored by git
```

## Setup

Run all commands from the repository root. Use Python 3.13 (the Docker image and local validation environment use this version) and Git on PATH. The examples below use PowerShell; on POSIX shells, activate the environment with `source .venv/bin/activate`.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m pip check
```

`requirements.txt` contains runtime dependencies; `requirements-dev.txt` includes those runtime requirements and adds pytest, API test clients, and optional local Ragas evaluation dependencies. Including the runtime requirements keeps both sets in the same dependency resolution, so evaluation dependencies cannot replace the ML stack's dependencies with incompatible versions. The commands above install both sets for tests. These files pin direct dependencies, not a complete platform-specific lockfile.

Install a local OCR backend before processing scanned PDFs. The default script option uses `tesseract_cli`, which requires the Tesseract binary on your machine.
The alternative `--ocr-backend rapidocr` uses the explicitly pinned `rapidocr` and `onnxruntime`. RapidOCR 3.9.2 matches the Docker installation and retains the language-resolution API required by Docling 2.130.0. A host Tesseract installation is not needed for this backend.

## Local Model Prerequisites

Model weights are not included in Git. Initial package/model provisioning needs internet access; document processing and model inference run locally. Disable `HF_HUB_OFFLINE` and `TRANSFORMERS_OFFLINE` during initial downloads if previously set.

Provision layout and TableFormer artifacts for CLI table extraction:

```powershell
docling-tools models download layout tableformer --output-dir models
```

This is the `models download` interface provided by the pinned Docling package. Keep the downloaded directory structure intact. The integration suite specifically requires this readable accurate TableFormer weight file, together with the rest of the model artifacts:

```text
models/docling-project--docling-models/model_artifacts/tableformer/accurate/tableformer_accurate.safetensors
```

CLI table extraction defaults to `models/`. Disabling table structure does not eliminate layout or tokenizer requirements: those runs use Docling's default cache unless `--artifacts-path` is supplied. Populate the default layout/OCR cache for the existing integration commands:

```powershell
docling-tools models download layout rapidocr
```

The tokenizer/dense model and reranker use the default Sentence Transformers cache. To provision the exact defaults used by this repository without processing documents:

```powershell
python -c "from sentence_transformers import SentenceTransformer, CrossEncoder; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')"
```

Generation additionally requires a local Ollama service with `llama3:8b-instruct-q4_K_M`. The Docker setup below automatically provisions the configured model; host-only setups must provision it separately. Ollama and real model weights are not needed for the mocked tests below. Multilingual models are optional; see [the multilingual experiment](docs/MULTILINGUAL_RETRIEVAL_EXPERIMENT.md).

## Run Tests

After dependency installation, the unit tests and synthetic production-path tests use fake models and do not require downloaded model weights, PDFs, or Ollama. Some privacy-workflow unit tests invoke Git in temporary repositories, so Git must be installed.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
python -m pytest tests/unit tests/integration/test_generation_runtime.py tests/integration/test_topic_anchor_runtime.py -q
```

`tests/integration/test_cli_ingestion_e2e.py` runs real Docling/OCR on generated synthetic PDFs. It requires the assets above, a locally cached tokenizer, and working RapidOCR/ONNX inference. It unconditionally checks for the accurate TableFormer weight; it does not skip when assets are missing. OCR fixtures currently try Windows Arial and otherwise use Pillow's default font, so equivalent OCR results on other systems need separate verification.

Only after provisioning those requirements, run the complete suite:

```powershell
python -m pytest -q
```

Offline tests use the host's previously provisioned assets; they are not a clean-machine proof. The separate [Docker validation record](docs/DOCKER_DEPLOYMENT.md#recorded-deployment-validation) distinguishes fresh-volume provisioning from the subsequent successful memory-qualified warmup and first-query checks.

## Ingest Local PDFs

All filenames below are illustrative placeholders, not shipped documents. Supply your own local PDF under the ignored input directory after provisioning the required models.

```powershell
python scripts/ingest_documents.py local_documents/POLICY-001.pdf --output artifacts/ingestion/chunks.jsonl
```

For native PDFs that already contain selectable text:

```powershell
python scripts/ingest_documents.py local_documents/DOC-EXAMPLE.pdf --disable-ocr --disable-table-structure
```

For scanned PDFs with local RapidOCR:

```powershell
python scripts/ingest_documents.py local_documents/DOC-EXAMPLE.pdf --ocr-backend rapidocr --disable-table-structure
```

Ordinary Docling OCR mode is the default. To force full-page OCR:

```powershell
python scripts/ingest_documents.py local_documents/DOC-EXAMPLE.pdf --ocr-backend rapidocr --full-page-ocr --disable-table-structure
```

For accurate table extraction, place Docling model artifacts under `models/` and run:

```powershell
python scripts/ingest_documents.py local_documents/DOC-EXAMPLE.pdf --disable-ocr
```

The script accepts only local PDF paths. It does not upload document content to any service.

For mixed PDFs containing both selectable text and scanned regions, verify output carefully. The ingestion module recovers Docling text items that HybridChunker omits, while preserving page provenance and avoiding duplicate chunk text.

## Verify Output

Inspect each JSONL record for:

- `source_filename`
- `source_path`
- `page_numbers`
- `section_path`
- `content_type`
- `metadata.chunk_index`
- `metadata.tables`: structured table headers, rows, row records, and table dimensions when Docling table extraction is available

See [docs/RAG_INGESTION.md](docs/RAG_INGESTION.md) for the architecture notes.

## Evaluate Retrieval On Synthetic Chunks

```powershell
python scripts/evaluate_retrieval.py
```

This evaluates BM25, local dense retrieval, RRF, and local cross-encoder reranking on fictional synthetic chunks only. See [docs/RAG_RETRIEVAL.md](docs/RAG_RETRIEVAL.md).

## Evaluate Grounded Generation On Synthetic Evidence

```powershell
python scripts/evaluate_generation.py
```

For optional local Ollama integration:

```powershell
python scripts/test_local_generation.py
```

See [docs/RAG_GENERATION.md](docs/RAG_GENERATION.md).

## Run Local Ragas Evaluation

With Ollama running locally and `llama3:8b-instruct-q4_K_M` already available:

```powershell
python scripts/evaluate_ragas.py
```

This optional, synthetic-only evaluation adds Faithfulness, Context Precision, and Context Recall without replacing Hit@K or deterministic generation checks. It rejects non-local evaluator endpoints and disables Ragas and LangChain tracing. See [docs/RAG_EVALUATION.md](docs/RAG_EVALUATION.md).

## Run The Local API

Set a locally issued key and start the development server on loopback:

```powershell
$env:RAG_API_KEY = python -c "import secrets; print(secrets.token_urlsafe(32))"
uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Use that generated key in the client's `X-API-Key` header. The host application does not automatically read `.env`; `.env.example` contains Compose-specific paths and the `ollama` service hostname. Host defaults use `http://localhost:11434` and `data/source` for source PDFs. Configure host environment variables explicitly when using another local input directory.

The API provides `GET /health`, authenticated `POST /ingest`, and authenticated `POST /query` with post-validation SSE. See [docs/RAG_API.md](docs/RAG_API.md).

Arabic, Egyptian Arabic, and mixed Arabic-English queries have an optional query-only translation step before the existing retrieval pipeline. English queries bypass translation without an extra model request. Configure `ARABIC_QUERY_TRANSLATION_ENABLED` (default `true`), `ARABIC_TRANSLATION_MODEL` (empty reuses `OLLAMA_MODEL`), and `ARABIC_TRANSLATION_TIMEOUT_SECONDS` (default `30`). Answers retain the existing evidence-grounded English behavior. See [docs/ARABIC_QUERY_TRANSLATION.md](docs/ARABIC_QUERY_TRANSLATION.md) for configuration, failure handling, diagnostics, and validation limits.

## Docker Quickstart

Docker Compose runs the API and a private local Ollama service without requiring host Python packages:

```powershell
Copy-Item .env.example .env
# Replace RAG_API_KEY in .env with a locally generated random key.
# CPU reviewers should start with OLLAMA_TIMEOUT_SECONDS=600 (the example default).
docker compose up -d
docker compose ps
```

The one-shot `ollama-model-init` service waits for Ollama, checks `OLLAMA_MODEL` (default `llama3:8b-instruct-q4_K_M`), and pulls it only if missing. The init service then runs one real inference asking for `OK`, with a 600-second warmup limit and no warmup retries. The API starts only after inference succeeds with a nonempty response. `OLLAMA_KEEP_ALIVE=30m` keeps the loaded model resident for a bounded period; `OLLAMA_TIMEOUT_SECONDS=600` is a defensive CPU request timeout. Ollama weights persist in the dedicated `ivolution_ollama_models` volume; no external volume is required. CPU-only operation is the baseline and GPU acceleration is optional. The API is exposed at `http://127.0.0.1:8000`; Ollama is not published to the host. The frontend is run separately; see [frontend/README.md](frontend/README.md).

Place PDFs in `local_documents/` and send their relative filenames to `/ingest`. The mount is read-only, documents are not copied into either image, and the retrieval index is in API memory: re-ingest after every API-container restart. API model downloads persist in `ivolution_rag_model_cache`, mounted at the image's cache directory owned by `rag`. Installed OCR dependencies also bundle ONNX weights in the image.

A real non-placeholder `RAG_API_KEY` is required for authenticated requests. Compose does not validate the key's value; the application returns HTTP 503 for unconfigured authentication. Creating `.env` alone does not configure a usable key.

`GET /health` is public and returns HTTP 200 even when its JSON says `status=degraded`. Docker's API healthcheck requires `api=ok`, `ollama=ok`, `model=available`, and `status=ok`; it does not require `retrieval_ready=true` or check authentication. A healthy container can accept ingestion before an index exists. Model availability checks the installed tag, not successful inference; querying additionally requires configured authentication and an ingested index.

See [docs/DOCKER_DEPLOYMENT.md](docs/DOCKER_DEPLOYMENT.md) for key generation, health states, API examples, CPU/GPU notes, clean rebuilds, and the synthetic stack test.

## Final Benchmark Evaluation

Run the committed synthetic benchmark in retrieval-only mode:

```powershell
python scripts/evaluate_benchmark.py --synthetic --mode retrieval
```

For the private final benchmark, keep the JSONL file under `evaluation/private/` and detailed output under `evaluation/results/`; both are Git ignored. Use `--sanitized-report docs/EVALUATION_RESULTS.md` only when an aggregate-only Markdown report is intentionally required.

Private benchmark inputs, ingested chunks, manual reviews, and detailed result files are user-supplied/generated and do not ship with the repository. Examples referencing them require prior local preparation; only placeholder files are tracked in the private/result directories.

See [docs/FINAL_EVALUATION_GUIDE.md](docs/FINAL_EVALUATION_GUIDE.md) for the schema, manual gold-evidence process, 30-40 question composition, retrieval/full-pipeline modes, metric definitions, and optional local Ragas subset.
