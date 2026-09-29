# Document Ingestion Module

This module is the first stage of a RAG pipeline. It stops at structured chunks and does not implement retrieval, embeddings, generation, agents, or API routes.

## Architecture

```text
local PDF paths
  -> path validation
  -> Docling PDF conversion with local OCR and table structure
  -> Docling HybridChunker
  -> app-level DocumentChunk records
  -> JSONL artifact for inspection or a future indexing step
```

## Dependencies

- `docling[chunking]`: PDF conversion, OCR-aware parsing, table structure extraction, and chunking.
- A local OCR backend:
  - Default: `tesseract_cli`, which requires the Tesseract binary installed on the machine.
  - Alternatives exposed by the script: `easyocr` or `rapidocr`.
  - RapidOCR requires `onnxruntime`, which is pinned in `requirements.txt`.
- A tokenizer model for chunk sizing. The default tokenizer is `sentence-transformers/all-MiniLM-L6-v2`. It is used to count tokens; document content is not uploaded.

Remote Docling services are disabled in the converter.

When table structure extraction is enabled from the CLI, `PdfPipelineOptions.artifacts_path` points to the local `models/` directory by default. The `models/` directory is ignored by git and must not be committed.

## Run

```powershell
python scripts/ingest_documents.py path\to\manual.pdf --output artifacts\ingestion\chunks.jsonl
```

For a different local OCR backend:

```powershell
python scripts/ingest_documents.py path\to\scan.pdf --ocr-backend rapidocr
```

Ordinary Docling OCR mode is the default. Full-page OCR is explicit:

```powershell
python scripts/ingest_documents.py path\to\scan.pdf --ocr-backend rapidocr --full-page-ocr
```

For native PDFs where OCR is unnecessary:

```powershell
python scripts/ingest_documents.py path\to\native.pdf --disable-ocr --disable-table-structure
```

If Docling table-structure model artifacts are not available locally, table extraction can still run as text/table-labeled chunks with:

```powershell
python scripts/ingest_documents.py path\to\table.pdf --disable-ocr --disable-table-structure
```

With local TableFormer artifacts available:

```powershell
python scripts/ingest_documents.py path\to\table.pdf --disable-ocr
```

## Verify Metadata

Open `artifacts/ingestion/chunks.jsonl` and inspect each JSON object:

- `source_filename`: original PDF filename.
- `source_path`: resolved local PDF path.
- `page_numbers`: source pages Docling associated with the chunk.
- `section_path`: heading breadcrumb when Docling detected sections.
- `content_type`: `text`, `table`, `image`, or `mixed`.
- `metadata.chunk_index`: stable order within the source document.
- `metadata.tables`: structured table headers, rows, row records, and dimensions.

The tests use synthetic PDF files and fake Docling objects so we can verify our metadata normalization without using private documents.

## OCR Mode Notes

Synthetic comparisons showed:

- Native selectable PDFs: ordinary OCR preserved selectable text; forced full-page OCR produced no chunks in the measured fixture.
- Fully scanned image-only PDFs: ordinary OCR and forced full-page OCR both extracted the synthetic text.
- Mixed selectable plus scanned PDFs: Docling conversion preserves both native and scanned text, but HybridChunker can omit section-header-like text that has no body item. The ingestion module recovers unchunked Docling text items with page provenance and deduplicates them against emitted chunk text and headings.
- Scanned table PDFs: both OCR modes produced structured table chunks; ordinary OCR preserved the final torque value spacing more accurately in the measured fixture.

For production ingestion, choose OCR mode per document class and inspect a sample before bulk ingestion.
