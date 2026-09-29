from pathlib import Path
from types import SimpleNamespace

import pytest

from app.ingestion import chunk_document, ingest_pdf, resolve_pdf_paths


def write_synthetic_pdf(path: Path) -> Path:
    path.write_bytes(
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Count 0 >> endobj\n"
        b"trailer << /Root 1 0 R >>\n%%EOF\n"
    )
    return path


class FakeConverter:
    def convert(self, path: Path):
        return SimpleNamespace(document=SimpleNamespace(source_path=path))


class FakeChunker:
    def chunk(self, document):
        table_label = SimpleNamespace(name="TABLE")
        text_label = SimpleNamespace(name="TEXT")
        first_item = SimpleNamespace(label=table_label, prov=[SimpleNamespace(page_no=2)])
        second_item = SimpleNamespace(label=text_label, prov=[SimpleNamespace(page_no=3)])

        yield SimpleNamespace(
            text="ignored raw text",
            meta=SimpleNamespace(
                headings=["Pump Assembly", "Torque Specs"],
                origin=SimpleNamespace(page_no=2),
                doc_items=[first_item],
            ),
        )
        yield SimpleNamespace(
            text="ignored raw text",
            meta=SimpleNamespace(
                headings=["Inspection"],
                origin=None,
                doc_items=[second_item],
            ),
        )

    def contextualize(self, chunk):
        return " | ".join(chunk.meta.headings)


def test_resolve_pdf_paths_rejects_remote_urls():
    with pytest.raises(ValueError, match="Only local PDF files"):
        resolve_pdf_paths(["https://example.com/manual.pdf"])


def test_chunk_document_extracts_source_page_section_and_type(tmp_path):
    pdf_path = write_synthetic_pdf(tmp_path / "synthetic-manual.pdf")
    chunks = chunk_document(SimpleNamespace(), pdf_path, FakeChunker())

    assert chunks[0].source_filename == "synthetic-manual.pdf"
    assert chunks[0].page_numbers == [2]
    assert chunks[0].section_path == ["Pump Assembly", "Torque Specs"]
    assert chunks[0].content_type == "table"
    assert chunks[1].page_numbers == [3]
    assert chunks[1].section_path == ["Inspection"]


def test_ingest_pdf_uses_injected_converter_and_chunker(tmp_path):
    pdf_path = write_synthetic_pdf(tmp_path / "synthetic-scan.pdf")
    result = ingest_pdf(pdf_path, converter=FakeConverter(), chunker=FakeChunker())

    assert result.source_filename == "synthetic-scan.pdf"
    assert result.chunk_count == 2
    assert result.chunks[0].chunk_id == "synthetic-scan-0001"
