from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Literal

from pydantic import BaseModel, Field


OcrBackend = Literal["tesseract_cli", "easyocr", "rapidocr"]


class DocumentChunk(BaseModel):
    chunk_id: str
    text: str
    source_filename: str
    source_path: str
    page_numbers: list[int] = Field(default_factory=list)
    section_path: list[str] = Field(default_factory=list)
    content_type: str = "text"
    metadata: dict[str, Any] = Field(default_factory=dict)


class IngestedDocument(BaseModel):
    source_filename: str
    source_path: str
    chunk_count: int
    chunks: list[DocumentChunk]


def resolve_pdf_paths(paths: Iterable[str | Path]) -> list[Path]:
    """
    Inputs: local filesystem paths supplied by the caller.
    Output: normalized PDF paths that exist on disk.
    Purpose: keep ingestion explicitly local and reject URLs/non-PDF files early.
    """
    resolved_paths: list[Path] = []
    for raw_path in paths:
        path_text = str(raw_path)
        if "://" in path_text:
            raise ValueError(f"Only local PDF files are supported: {path_text}")

        path = Path(raw_path).expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(f"PDF file does not exist: {path}")
        if not path.is_file():
            raise ValueError(f"Expected a PDF file, got directory or special path: {path}")
        if path.suffix.lower() != ".pdf":
            raise ValueError(f"Expected a .pdf file, got: {path}")

        resolved_paths.append(path)

    return resolved_paths


def build_docling_pdf_converter(
    *,
    ocr_backend: OcrBackend = "tesseract_cli",
    do_ocr: bool = True,
    do_table_structure: bool = True,
    force_full_page_ocr: bool = False,
    artifacts_path: str | Path | None = None,
):
    """
    Inputs: OCR/table settings for the local Docling PDF pipeline.
    Output: a configured Docling DocumentConverter.
    Purpose: centralize production-sensitive options: OCR on, tables on, remote services off.
    """
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import (
        EasyOcrOptions,
        OcrMode,
        PdfPipelineOptions,
        RapidOcrOptions,
        TableFormerMode,
        TableStructureOptions,
        TesseractCliOcrOptions,
    )
    from docling.document_converter import DocumentConverter, PdfFormatOption

    ocr_mode = OcrMode.FULL_PAGE if force_full_page_ocr else OcrMode.DEFAULT

    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = do_ocr
    if do_ocr:
        if ocr_backend == "rapidocr":
            pipeline_options.ocr_options = _build_rapidocr_options(RapidOcrOptions, ocr_mode)
        else:
            ocr_options_by_backend = {
                "tesseract_cli": TesseractCliOcrOptions,
                "easyocr": EasyOcrOptions,
            }
            pipeline_options.ocr_options = ocr_options_by_backend[ocr_backend](mode=ocr_mode)
    pipeline_options.do_table_structure = do_table_structure
    if do_table_structure:
        pipeline_options.table_structure_options = TableStructureOptions(
            do_cell_matching=True,
            mode=TableFormerMode.ACCURATE,
        )
    pipeline_options.enable_remote_services = False
    if artifacts_path is not None:
        pipeline_options.artifacts_path = Path(artifacts_path).expanduser().resolve()

    return DocumentConverter(
        allowed_formats=[InputFormat.PDF],
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
        },
    )


def _build_rapidocr_options(rapidocr_options_cls: Any, ocr_mode: Any) -> Any:
    try:
        import rapidocr
    except ModuleNotFoundError:
        return rapidocr_options_cls(mode=ocr_mode)

    models_dir = Path(rapidocr.__file__).resolve().parent / "models"
    det_model = models_dir / "PP-OCRv6_det_small.onnx"
    cls_model = models_dir / "ch_ppocr_mobile_v2.0_cls_mobile.onnx"
    rec_model = models_dir / "PP-OCRv6_rec_small.onnx"

    if not all(path.is_file() for path in [det_model, cls_model, rec_model]):
        return rapidocr_options_cls(mode=ocr_mode)

    return rapidocr_options_cls(
        mode=ocr_mode,
        det_model_path=str(det_model),
        cls_model_path=str(cls_model),
        rec_model_path=str(rec_model),
    )


def convert_pdf(pdf_path: str | Path, converter: Any):
    """
    Inputs: one validated local PDF path and a Docling converter.
    Output: a DoclingDocument.
    Purpose: isolate Docling conversion from chunking so failures are easier to debug.
    """
    [path] = resolve_pdf_paths([pdf_path])
    return converter.convert(path).document


def build_hybrid_chunker(
    *,
    tokenizer_model: str = "sentence-transformers/all-MiniLM-L6-v2",
    max_tokens: int = 512,
    merge_peers: bool = True,
):
    """
    Inputs: tokenizer name and target token budget.
    Output: a Docling HybridChunker.
    Purpose: produce structure-aware RAG chunks without implementing retrieval.
    """
    from docling.chunking import HybridChunker
    from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer  # pyright: ignore[reportPrivateImportUsage]

    tokenizer = HuggingFaceTokenizer.from_pretrained(
        model_name=tokenizer_model,
        max_tokens=max_tokens,
    )
    return HybridChunker(tokenizer=tokenizer, merge_peers=merge_peers)


def chunk_document(document: Any, source_path: str | Path, chunker: Any) -> list[DocumentChunk]:
    """
    Inputs: a DoclingDocument, its local PDF path, and a Docling chunker.
    Output: normalized chunks with text and source metadata.
    Purpose: translate Docling chunk objects into stable application records.
    """
    [path] = resolve_pdf_paths([source_path])
    chunks: list[DocumentChunk] = []

    covered_refs: set[str] = set()
    for index, docling_chunk in enumerate(chunker.chunk(document), start=1):
        text = chunker.contextualize(docling_chunk).strip()
        if not text:
            continue

        chunk_metadata = _extract_chunk_metadata(docling_chunk, document)
        covered_refs.update(chunk_metadata["self_refs"])
        chunks.append(
            DocumentChunk(
                chunk_id=f"{path.stem}-{index:04d}",
                text=text,
                source_filename=path.name,
                source_path=str(path),
                page_numbers=chunk_metadata["page_numbers"],
                section_path=chunk_metadata["section_path"],
                content_type=chunk_metadata["content_type"],
                metadata={
                    "chunk_index": index,
                    "raw_headings": chunk_metadata["section_path"],
                    "docling_content_type": chunk_metadata["content_type"],
                    "tables": chunk_metadata["tables"],
                },
            )
        )

    _append_unchunked_text_items(chunks, document, path, covered_refs)
    return chunks


def ingest_pdf(
    pdf_path: str | Path,
    *,
    converter: Any | None = None,
    chunker: Any | None = None,
) -> IngestedDocument:
    """
    Inputs: one local PDF path plus optional prebuilt Docling converter/chunker.
    Output: all structured chunks for that PDF.
    Purpose: provide the single-document ingestion workflow used by scripts/tests.
    """
    [path] = resolve_pdf_paths([pdf_path])
    converter = converter or build_docling_pdf_converter()
    chunker = chunker or build_hybrid_chunker()
    document = convert_pdf(path, converter)
    chunks = chunk_document(document, path, chunker)

    return IngestedDocument(
        source_filename=path.name,
        source_path=str(path),
        chunk_count=len(chunks),
        chunks=chunks,
    )


def ingest_pdfs(
    pdf_paths: Iterable[str | Path],
    *,
    converter: Any | None = None,
    chunker: Any | None = None,
) -> list[IngestedDocument]:
    """
    Inputs: multiple local PDF paths plus optional shared Docling converter/chunker.
    Output: one ingestion result per PDF.
    Purpose: batch ingestion while reusing expensive Docling objects.
    """
    paths = resolve_pdf_paths(pdf_paths)
    converter = converter or build_docling_pdf_converter()
    chunker = chunker or build_hybrid_chunker()
    return [ingest_pdf(path, converter=converter, chunker=chunker) for path in paths]


def _extract_chunk_metadata(docling_chunk: Any, document: Any | None = None) -> dict[str, Any]:
    meta = getattr(docling_chunk, "meta", None)
    headings = _clean_strings(getattr(meta, "headings", None))
    pages = _extract_page_numbers(meta)
    content_type = _extract_content_type(meta)
    tables = _extract_table_structures(meta, document)

    return {
        "page_numbers": pages,
        "section_path": headings,
        "content_type": content_type,
        "tables": tables,
        "self_refs": _extract_self_refs(meta),
    }


def _append_unchunked_text_items(
    chunks: list[DocumentChunk],
    document: Any,
    path: Path,
    covered_refs: set[str],
) -> None:
    existing_texts = {
        normalized
        for chunk in chunks
        for normalized in [_normalize_text(chunk.text), *[_normalize_text(section) for section in chunk.section_path]]
        if normalized
    }
    next_index = len(chunks) + 1

    for item in _as_list(getattr(document, "texts", None)):
        item_ref = str(getattr(item, "self_ref", "") or "")
        item_text = str(getattr(item, "text", "") or "").strip()
        normalized_text = _normalize_text(item_text)
        if not item_text or item_ref in covered_refs or normalized_text in existing_texts:
            continue

        page_numbers = _page_numbers_from_item(item)
        chunks.append(
            DocumentChunk(
                chunk_id=f"{path.stem}-{next_index:04d}",
                text=item_text,
                source_filename=path.name,
                source_path=str(path),
                page_numbers=page_numbers,
                section_path=[],
                content_type="text",
                metadata={
                    "chunk_index": next_index,
                    "raw_headings": [],
                    "docling_content_type": "text",
                    "tables": [],
                    "recovered_from": "unchunked_docling_text",
                    "self_ref": item_ref or None,
                },
            )
        )
        covered_refs.add(item_ref)
        existing_texts.add(normalized_text)
        next_index += 1


def _extract_page_numbers(meta: Any) -> list[int]:
    pages: set[int] = set()

    origin = getattr(meta, "origin", None)
    origin_page_no = getattr(origin, "page_no", None)
    if isinstance(origin_page_no, int):
        pages.add(origin_page_no)

    for item in _as_list(getattr(meta, "doc_items", None)):
        for provenance in _as_list(getattr(item, "prov", None)):
            page_no = getattr(provenance, "page_no", None)
            if isinstance(page_no, int):
                pages.add(page_no)

    return sorted(pages)


def _extract_self_refs(meta: Any) -> set[str]:
    return {
        str(getattr(item, "self_ref", ""))
        for item in _as_list(getattr(meta, "doc_items", None))
        if getattr(item, "self_ref", None)
    }


def _page_numbers_from_item(item: Any) -> list[int]:
    pages = {
        page_no
        for provenance in _as_list(getattr(item, "prov", None))
        if isinstance((page_no := getattr(provenance, "page_no", None)), int)
    }
    return sorted(pages)


def _extract_content_type(meta: Any) -> str:
    labels: set[str] = set()
    for item in _as_list(getattr(meta, "doc_items", None)):
        label = getattr(item, "label", None)
        label_name = getattr(label, "name", None) or str(label or "")
        if label_name:
            labels.add(label_name.lower())

    if any("table" in label for label in labels):
        return "table"
    if any("picture" in label or "image" in label for label in labels):
        return "image"
    if len(labels) > 1:
        return "mixed"
    return "text"


def _extract_table_structures(meta: Any, document: Any | None = None) -> list[dict[str, Any]]:
    tables: list[dict[str, Any]] = []
    referenced_tables = _table_items_by_ref(document)
    for item in _as_list(getattr(meta, "doc_items", None)):
        label = getattr(item, "label", None)
        label_name = (getattr(label, "name", None) or str(label or "")).lower()
        if "table" not in label_name:
            continue

        table_item = referenced_tables.get(getattr(item, "self_ref", "")) or item
        table_structure = _table_item_to_structure(table_item)
        if table_structure:
            tables.append(table_structure)

    return tables


def _table_items_by_ref(document: Any | None) -> dict[str, Any]:
    return {
        str(getattr(table, "self_ref", "")): table
        for table in _as_list(getattr(document, "tables", None))
        if getattr(table, "self_ref", None)
    }


def _table_item_to_structure(table_item: Any) -> dict[str, Any] | None:
    data = getattr(table_item, "data", None)
    grid = [
        [str(getattr(cell, "text", "") or "").strip() for cell in row]
        for row in _as_list(getattr(data, "grid", None))
    ]
    grid = [row for row in grid if any(row)]
    if not grid:
        return None

    headers = grid[0]
    rows = grid[1:]
    row_records = [
        {
            headers[column_index]: cell
            for column_index, cell in enumerate(row)
            if column_index < len(headers) and headers[column_index]
        }
        for row in rows
    ]

    return {
        "self_ref": getattr(table_item, "self_ref", None),
        "headers": headers,
        "rows": rows,
        "row_records": row_records,
        "num_rows": getattr(data, "num_rows", len(grid)),
        "num_cols": getattr(data, "num_cols", len(headers)),
    }


def _clean_strings(values: Any) -> list[str]:
    return [str(value).strip() for value in _as_list(values) if str(value).strip()]


def _normalize_text(value: str) -> str:
    return " ".join(value.lower().split())


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return [value]
