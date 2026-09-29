import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ingestion import ingest_pdfs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest local PDFs into structured Docling chunks.")
    parser.add_argument("pdfs", nargs="+", type=Path, help="Local PDF files to ingest.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/ingestion/chunks.jsonl"),
        help="JSONL path for extracted chunks.",
    )
    parser.add_argument(
        "--ocr-backend",
        choices=["tesseract_cli", "easyocr", "rapidocr"],
        default="tesseract_cli",
        help="Local OCR backend used by Docling.",
    )
    parser.add_argument(
        "--full-page-ocr",
        action="store_true",
        help="Force OCR over the full page instead of using Docling's default OCR mode.",
    )
    parser.add_argument(
        "--no-full-page-ocr",
        action="store_false",
        dest="full_page_ocr",
        help="Deprecated compatibility flag. Default OCR is already not full-page.",
    )
    parser.add_argument(
        "--disable-ocr",
        action="store_true",
        help="Disable OCR for native PDFs that already contain extractable text.",
    )
    parser.add_argument(
        "--disable-table-structure",
        action="store_true",
        help="Disable Docling table-structure extraction.",
    )
    parser.add_argument(
        "--artifacts-path",
        type=Path,
        default=None,
        help="Local Docling model artifacts directory. Defaults to ./models when table structure is enabled.",
    )
    parser.add_argument(
        "--tokenizer-model",
        default="sentence-transformers/all-MiniLM-L6-v2",
        help="Tokenizer used only to size chunks. Document content is not uploaded.",
    )
    parser.add_argument("--max-tokens", type=int, default=512, help="Maximum tokens per chunk.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    from app.ingestion import build_docling_pdf_converter, build_hybrid_chunker

    artifacts_path = args.artifacts_path
    if artifacts_path is None and not args.disable_table_structure:
        artifacts_path = PROJECT_ROOT / "models"

    converter = build_docling_pdf_converter(
        ocr_backend=args.ocr_backend,
        do_ocr=not args.disable_ocr,
        do_table_structure=not args.disable_table_structure,
        force_full_page_ocr=args.full_page_ocr,
        artifacts_path=artifacts_path,
    )
    chunker = build_hybrid_chunker(
        tokenizer_model=args.tokenizer_model,
        max_tokens=args.max_tokens,
    )
    ingested_documents = ingest_pdfs(args.pdfs, converter=converter, chunker=chunker)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as output_file:
        for ingested_document in ingested_documents:
            for chunk in ingested_document.chunks:
                output_file.write(json.dumps(chunk.model_dump(), ensure_ascii=False) + "\n")

    total_chunks = sum(document.chunk_count for document in ingested_documents)
    print(f"Wrote {total_chunks} chunks from {len(ingested_documents)} PDF(s) to {args.output}")


if __name__ == "__main__":
    main()
