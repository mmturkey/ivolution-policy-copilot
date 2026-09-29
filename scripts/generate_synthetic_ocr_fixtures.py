from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUTPUT_DIR = Path("data/ocr_compare")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fonts = load_fonts()

    write_pdf(
        OUTPUT_DIR / "A_native_selectable.pdf",
        [
            {
                "lines": [
                    ("Native OCR Comparison", 22, 72, 730),
                    ("Overview", 16, 72, 690),
                    ("Selectable native text alpha beta gamma.", 11, 72, 660),
                    ("Details", 16, 72, 620),
                    ("Native page two value is DELTA-42.", 11, 72, 590),
                ]
            }
        ],
    )
    write_pdf(
        OUTPUT_DIR / "B_scanned_image_only.pdf",
        [
            {
                "image": notice_image(
                    [
                        ("SCANNED NOTICE ALPHA", fonts["big"]),
                        ("Image only content beta gamma.", fonts["medium"]),
                        ("Synthetic OCR page.", fonts["medium"]),
                    ]
                ),
                "image_box": (45, 80, 520, 675),
            }
        ],
    )
    write_pdf(
        OUTPUT_DIR / "C_mixed_selectable_and_scanned.pdf",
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
    write_pdf(
        OUTPUT_DIR / "D_scanned_table.pdf",
        [
            {
                "image": table_image(fonts["small"]),
                "image_box": (45, 230, 520, 405),
            }
        ],
    )

    for path in sorted(OUTPUT_DIR.glob("*.pdf")):
        print(path)


def load_fonts() -> dict[str, ImageFont.ImageFont]:
    try:
        return {
            "big": ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 72),
            "medium": ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 54),
            "small": ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 42),
        }
    except OSError:
        fallback = ImageFont.load_default()
        return {"big": fallback, "medium": fallback, "small": fallback}


def notice_image(lines: list[tuple[str, ImageFont.ImageFont]]) -> Image.Image:
    image = Image.new("RGB", (1700, 2200), "white")
    draw = ImageDraw.Draw(image)
    y = 160
    for text, font in lines:
        draw.text((120, y), text, fill="black", font=font)
        y += 150
    return image


def table_image(font: ImageFont.ImageFont) -> Image.Image:
    image = Image.new("RGB", (1800, 1400), "white")
    draw = ImageDraw.Draw(image)
    xs = [100, 600, 1120, 1600]
    ys = [120, 320, 520, 720, 920]
    for x in xs:
        draw.line((x, ys[0], x, ys[-1]), fill="black", width=5)
    for y in ys:
        draw.line((xs[0], y, xs[-1], y), fill="black", width=5)

    rows = [
        ["Part Number", "Description", "Torque"],
        ["SYN-100", "Valve Plate", "12 Nm"],
        ["SYN-200", "Bearing Cap", "18 Nm"],
        ["SYN-300", "Seal Ring", "9 Nm"],
    ]
    for row_index, row in enumerate(rows):
        for column_index, text in enumerate(row):
            draw.text((xs[column_index] + 30, ys[row_index] + 55), text, fill="black", font=font)
    return image


def write_pdf(path: Path, pages: list[dict]) -> Path:
    objects: list[str | bytes] = []

    def add_object(value: str | bytes) -> int:
        objects.append(value)
        return len(objects)

    font_id = add_object("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_specs = []
    for page in pages:
        image_id = None
        if page.get("image") is not None:
            image = page["image"]
            width, height = image.size
            data = jpeg_bytes(image)
            image_id = add_object(
                (
                    f"<< /Type /XObject /Subtype /Image /Width {width} /Height {height} "
                    f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode "
                    f"/Length {len(data)} >>\nstream\n"
                ).encode("latin-1")
                + data
                + b"\nendstream"
            )
        page_specs.append((page, image_id))

    parent_id = len(objects) + len(page_specs) * 2 + 1
    page_ids = []
    for page, image_id in page_specs:
        content, page_template = make_page_objects(page, font_id, parent_id, image_id)
        content_id = add_object(content)
        page_ids.append(add_object(page_template.replace("{content}", str(content_id))))

    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    pages_id = add_object(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>")
    catalog_id = add_object(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")

    payload = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(payload))
        payload.extend(f"{index} 0 obj\n".encode("latin-1"))
        payload.extend(obj if isinstance(obj, bytes) else obj.encode("latin-1"))
        payload.extend(b"\nendobj\n")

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


def make_page_objects(page: dict, font_id: int, parent_id: int, image_id: int | None) -> tuple[str, str]:
    operations = [
        f"BT /F1 {size} Tf {x} {y} Td ({escape_pdf_text(text)}) Tj ET"
        for text, size, x, y in page.get("lines", [])
    ]
    resources = f"/Font << /F1 {font_id} 0 R >>"
    if image_id is not None:
        x, y, width, height = page.get("image_box", (72, 300, 468, 330))
        operations.append(f"q {width} 0 0 {height} {x} {y} cm /Im1 Do Q")
        resources += f" /XObject << /Im1 {image_id} 0 R >>"

    stream = "\n".join(operations)
    content = f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream"
    page_template = (
        f"<< /Type /Page /Parent {parent_id} 0 R /MediaBox [0 0 612 792] "
        f"/Resources << {resources} >> /Contents {{content}} 0 R >>"
    )
    return content, page_template


def jpeg_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=95)
    return buffer.getvalue()


def escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


if __name__ == "__main__":
    main()
