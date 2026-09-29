import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scripts.generate_synthetic_ocr_fixtures import (
    load_fonts,
    notice_image,
    write_pdf as write_synthetic_pdf,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CLI = PROJECT_ROOT / "scripts" / "ingest_documents.py"
TABLEFORMER_ACCURATE_WEIGHTS = (
    PROJECT_ROOT
    / "models"
    / "docling-project--docling-models"
    / "model_artifacts"
    / "tableformer"
    / "accurate"
    / "tableformer_accurate.safetensors"
)


def test_local_tableformer_accurate_weights_are_readable():
    assert TABLEFORMER_ACCURATE_WEIGHTS.is_file()
    assert TABLEFORMER_ACCURATE_WEIGHTS.stat().st_size > 100_000_000
    with TABLEFORMER_ACCURATE_WEIGHTS.open("rb") as weights_file:
        assert weights_file.read(8)


def test_cli_ingests_native_pdf_with_pages_and_sections(tmp_path):
    pdf_path = write_native_pdf(
        tmp_path / "native_headings_multi_page.pdf",
        [
            [
                ("Pump Assembly Guide", 22, 72, 730),
                ("Overview", 16, 72, 690),
                ("Synthetic page one describes pump casing inspection and seal checks.", 11, 72, 660),
                ("Safety Notes", 16, 72, 620),
                ("Lockout procedure must be confirmed before maintenance.", 11, 72, 590),
            ],
            [
                ("Maintenance Steps", 22, 72, 730),
                ("Step One", 16, 72, 690),
                ("Remove the synthetic cover plate and inspect the gasket.", 11, 72, 660),
                ("Step Two", 16, 72, 620),
                ("Reassemble using synthetic torque guidance only.", 11, 72, 590),
            ],
        ],
    )
    output_path = tmp_path / "native_chunks.jsonl"

    run_cli(pdf_path, output_path, "--disable-ocr", "--disable-table-structure")

    chunks = read_chunks(output_path)
    assert {chunk["source_filename"] for chunk in chunks} == {"native_headings_multi_page.pdf"}
    assert {tuple(chunk["page_numbers"]) for chunk in chunks} == {(1,), (2,)}
    assert_no_duplicate_chunk_texts(chunks)
    assert {"Overview", "Safety Notes", "Step One", "Step Two"} <= {
        section for chunk in chunks for section in chunk["section_path"]
    }
    assert any("pump casing inspection" in chunk["text"] for chunk in chunks)
    assert any("Reassemble using synthetic torque guidance" in chunk["text"] for chunk in chunks)


def test_cli_ingests_scanned_pdf_with_local_ocr(tmp_path):
    pdf_path = write_scanned_pdf(tmp_path / "scanned_ocr_notice.pdf")
    output_path = tmp_path / "scanned_chunks.jsonl"

    run_cli(pdf_path, output_path, "--ocr-backend", "rapidocr", "--disable-table-structure")

    chunks = read_chunks(output_path)
    assert len(chunks) == 1
    assert chunks[0]["source_filename"] == "scanned_ocr_notice.pdf"
    assert chunks[0]["page_numbers"] == [1]
    assert "SCANNED SAFETY NOTICE" in chunks[0]["text"]
    assert "Motor alignment must be checked" in chunks[0]["text"]


def test_cli_ingests_scanned_pdf_with_forced_full_page_ocr(tmp_path):
    pdf_path = write_scanned_pdf(tmp_path / "scanned_full_page_ocr_notice.pdf")
    output_path = tmp_path / "scanned_full_page_chunks.jsonl"

    run_cli(
        pdf_path,
        output_path,
        "--ocr-backend",
        "rapidocr",
        "--full-page-ocr",
        "--disable-table-structure",
    )

    chunks = read_chunks(output_path)
    assert len(chunks) == 1
    assert chunks[0]["source_filename"] == "scanned_full_page_ocr_notice.pdf"
    assert chunks[0]["page_numbers"] == [1]
    assert "SCANNED SAFETY NOTICE" in chunks[0]["text"]
    assert "Motor alignment must be checked" in chunks[0]["text"]


def test_cli_ingests_mixed_pdf_without_dropping_native_or_scanned_text(tmp_path):
    fonts = load_fonts()
    pdf_path = write_synthetic_pdf(
        tmp_path / "mixed_selectable_and_scanned.pdf",
        [
            {
                "lines": [
                    ("Mixed Native Heading", 22, 72, 730),
                    ("Selectable line says MACHINE-77.", 12, 72, 690),
                ],
                "image": notice_image(
                    [
                        ("SCANNED PANEL OMEGA", fonts["big"]),
                        ("Image region says PUMP-99.", fonts["medium"]),
                    ]
                ),
                "image_box": (70, 160, 470, 420),
            }
        ],
    )
    output_path = tmp_path / "mixed_chunks.jsonl"

    run_cli(pdf_path, output_path, "--ocr-backend", "rapidocr", "--disable-table-structure")

    chunks = read_chunks(output_path)
    joined_text = "\n".join(chunk["text"] for chunk in chunks)
    assert {chunk["source_filename"] for chunk in chunks} == {"mixed_selectable_and_scanned.pdf"}
    assert {tuple(chunk["page_numbers"]) for chunk in chunks} == {(1,)}
    assert "Mixed Native Heading" in joined_text
    assert "Selectable line says MACHINE-77." in joined_text
    assert "SCANNED PANEL OMEGA" in joined_text
    assert "Image region says PUMP-99." in joined_text
    assert any(chunk["metadata"].get("recovered_from") == "unchunked_docling_text" for chunk in chunks)
    assert_no_duplicate_chunk_texts(chunks)


def test_cli_ingests_table_pdf_as_structured_table_chunk(tmp_path):
    pdf_path = write_native_pdf(
        tmp_path / "structured_table_specs.pdf",
        [
            [
                ("Synthetic Parts Table", 22, 72, 730),
                ("Part Number", 12, 72, 680),
                ("Description", 12, 200, 680),
                ("Torque", 12, 370, 680),
                ("SYN-100", 11, 72, 650),
                ("Valve Plate", 11, 200, 650),
                ("12 Nm", 11, 370, 650),
                ("SYN-200", 11, 72, 620),
                ("Bearing Cap", 11, 200, 620),
                ("18 Nm", 11, 370, 620),
                ("SYN-300", 11, 72, 590),
                ("Seal Ring", 11, 200, 590),
                ("9 Nm", 11, 370, 590),
            ]
        ],
    )
    output_path = tmp_path / "table_chunks.jsonl"

    run_cli(pdf_path, output_path, "--disable-ocr")

    chunks = read_chunks(output_path)
    assert len(chunks) == 1
    assert chunks[0]["source_filename"] == "structured_table_specs.pdf"
    assert chunks[0]["page_numbers"] == [1]
    assert chunks[0]["content_type"] == "table"
    assert chunks[0]["section_path"] == ["Synthetic Parts Table"]
    assert "SYN-200, Description = Bearing Cap" in chunks[0]["text"]

    tables = chunks[0]["metadata"]["tables"]
    assert len(tables) == 1
    assert tables[0]["headers"] == ["Part Number", "Description", "Torque"]
    assert tables[0]["rows"] == [
        ["SYN-100", "Valve Plate", "12 Nm"],
        ["SYN-200", "Bearing Cap", "18 Nm"],
        ["SYN-300", "Seal Ring", "9 Nm"],
    ]
    assert tables[0]["row_records"] == [
        {"Part Number": "SYN-100", "Description": "Valve Plate", "Torque": "12 Nm"},
        {"Part Number": "SYN-200", "Description": "Bearing Cap", "Torque": "18 Nm"},
        {"Part Number": "SYN-300", "Description": "Seal Ring", "Torque": "9 Nm"},
    ]
    assert tables[0]["num_rows"] == 4
    assert tables[0]["num_cols"] == 3


def assert_no_duplicate_chunk_texts(chunks: list[dict]) -> None:
    normalized = [" ".join(chunk["text"].lower().split()) for chunk in chunks]
    assert len(normalized) == len(set(normalized))


def run_cli(pdf_path: Path, output_path: Path, *extra_args: str) -> None:
    command = [
        sys.executable,
        str(CLI),
        str(pdf_path),
        "--output",
        str(output_path),
        "--max-tokens",
        "256",
        *extra_args,
    ]
    completed = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


def read_chunks(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def write_native_pdf(path: Path, pages: list[list[tuple[str, int, int, int]]]) -> Path:
    objects: list[str] = []

    def add_object(value: str) -> int:
        objects.append(value)
        return len(objects)

    font_id = add_object("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    content_ids: list[int] = []
    page_ids: list[int] = []

    for lines in pages:
        stream_lines = [
            f"BT /F1 {size} Tf {x} {y} Td ({escape_pdf_text(text)}) Tj ET"
            for text, size, x, y in lines
        ]
        stream = "\n".join(stream_lines)
        content_ids.append(add_object(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream"))

    pages_id = len(objects) + len(content_ids) + 1
    for content_id in content_ids:
        page_ids.append(
            add_object(
                f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>"
            )
        )

    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    actual_pages_id = add_object(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>")
    catalog_id = add_object(f"<< /Type /Catalog /Pages {actual_pages_id} 0 R >>")

    payload = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(payload))
        payload.extend(f"{index} 0 obj\n{obj}\nendobj\n".encode("latin-1"))

    xref_offset = len(payload)
    payload.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for offset in offsets[1:]:
        payload.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))
    payload.extend(
        f"trailer << /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("latin-1")
    )
    path.write_bytes(payload)
    return path


def write_scanned_pdf(path: Path) -> Path:
    image = Image.new("RGB", (1700, 2200), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 72)
    except OSError:
        font = ImageFont.load_default()

    draw.text((120, 180), "SCANNED SAFETY NOTICE", fill="black", font=font)
    draw.text((120, 330), "Motor alignment must be checked.", fill="black", font=font)
    draw.text((120, 470), "Synthetic OCR sample only.", fill="black", font=font)
    image.save(path, "PDF", resolution=200)
    return path


def escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
