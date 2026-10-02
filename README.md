# iVolution RAG Assignment

Standalone ingestion, retrieval, grounded local generation, evaluation, and FastAPI project for a production-style RAG pipeline.

The project processes local PDF files with Docling, supports scanned pages through local OCR, preserves table structure where possible, and emits structured chunks with filename, page, and section metadata.

It deliberately does not implement agents, a frontend, cloud deployment, or Kubernetes.

## Project Structure

```text
app/ingestion/          ingestion models and functions
app/retrieval/          BM25, dense retrieval, RRF, local reranking, synthetic evaluation
app/generation/         local generation, citations, grounding, refusal, conflict handling
app/evaluation/         offline local Ragas sample conversion and semantic evaluation
app/api/                FastAPI routes, auth, schemas, and validated SSE output
app/services/           RAG orchestration and atomic in-memory index lifecycle
scripts/                local CLI helpers
tests/                  synthetic tests only
docs/                   design and usage notes
data/                   local input area, ignored by git
local_documents/        read-only Docker source mount; documents ignored by git
```

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

Install a local OCR backend before processing scanned PDFs. The default script option uses `tesseract_cli`, which requires the Tesseract binary on your machine.
The included RapidOCR path uses the Python packages in `requirements.txt`, including `onnxruntime`.

## Run Tests

```powershell
python -m pytest
```

## Ingest Local PDFs

```powershell
python scripts/ingest_documents.py path\to\manual.pdf --output artifacts\ingestion\chunks.jsonl
```

For native PDFs that already contain selectable text:

```powershell
python scripts/ingest_documents.py path\to\native.pdf --disable-ocr --disable-table-structure
```

For scanned PDFs with local RapidOCR:

```powershell
python scripts/ingest_documents.py path\to\scan.pdf --ocr-backend rapidocr --disable-table-structure
```

Ordinary Docling OCR mode is the default. To force full-page OCR:

```powershell
python scripts/ingest_documents.py path\to\scan.pdf --ocr-backend rapidocr --full-page-ocr --disable-table-structure
```

For accurate table extraction, place Docling model artifacts under `models/` and run:

```powershell
python scripts/ingest_documents.py path\to\table.pdf --disable-ocr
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
$env:RAG_API_KEY = "your-local-secret"
uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

The API provides `GET /health`, authenticated `POST /ingest`, and authenticated `POST /query` with post-validation SSE. See [docs/RAG_API.md](docs/RAG_API.md).

## Docker Quickstart

Docker Compose runs the API and a private local Ollama service without requiring host Python packages:

```powershell
Copy-Item .env.example .env
# Replace RAG_API_KEY in .env with a locally generated random key.
docker compose up -d ollama
docker compose exec ollama ollama pull llama3:8b-instruct-q4_K_M
docker compose up -d rag-api
docker compose ps
```

Place PDFs in `local_documents/` and send their relative filenames to `/ingest`. The mount is read-only, documents are not copied into either image, and API retrieval state must be rebuilt after an API-container restart.

See [docs/DOCKER_DEPLOYMENT.md](docs/DOCKER_DEPLOYMENT.md) for key generation, health states, API examples, CPU/GPU notes, clean rebuilds, and the synthetic stack test.

## Final Benchmark Evaluation

Run the committed synthetic benchmark in retrieval-only mode:

```powershell
python scripts/evaluate_benchmark.py --synthetic --mode retrieval
```

For the private final benchmark, keep the JSONL file under `evaluation/private/` and detailed output under `evaluation/results/`; both are Git ignored. Use `--sanitized-report docs/EVALUATION_RESULTS.md` only when an aggregate-only Markdown report is intentionally required.

See [docs/FINAL_EVALUATION_GUIDE.md](docs/FINAL_EVALUATION_GUIDE.md) for the schema, manual gold-evidence process, 30-40 question composition, retrieval/full-pipeline modes, metric definitions, and optional local Ragas subset.
