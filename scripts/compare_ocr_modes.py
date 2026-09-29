from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLI = PROJECT_ROOT / "scripts" / "ingest_documents.py"
OUTPUT_DIR = PROJECT_ROOT / "artifacts" / "ocr_compare"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.generate_synthetic_ocr_fixtures import main as generate_fixtures


CASES = [
    {
        "case": "A_native_selectable",
        "pdf": PROJECT_ROOT / "data" / "ocr_compare" / "A_native_selectable.pdf",
        "extra": ["--disable-table-structure"],
        "expected_terms": ["Selectable native text", "DELTA-42"],
    },
    {
        "case": "B_scanned_image_only",
        "pdf": PROJECT_ROOT / "data" / "ocr_compare" / "B_scanned_image_only.pdf",
        "extra": ["--disable-table-structure"],
        "expected_terms": ["SCANNED NOTICE ALPHA", "Image only content beta gamma"],
    },
    {
        "case": "C_mixed_selectable_and_scanned",
        "pdf": PROJECT_ROOT / "data" / "ocr_compare" / "C_mixed_selectable_and_scanned.pdf",
        "extra": ["--disable-table-structure"],
        "expected_terms": ["MACHINE-77", "SCANNED PANEL OMEGA", "PUMP-99"],
    },
    {
        "case": "D_scanned_table",
        "pdf": PROJECT_ROOT / "data" / "ocr_compare" / "D_scanned_table.pdf",
        "extra": [],
        "expected_terms": ["SYN-100", "Valve Plate", "18 Nm"],
    },
]


MODES = [
    ("ordinary", []),
    ("full_page", ["--full-page-ocr"]),
]


def main() -> None:
    generate_fixtures()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []

    for case in CASES:
        for mode_name, mode_args in MODES:
            output_path = OUTPUT_DIR / f"{case['case']}_{mode_name}.jsonl"
            started = time.perf_counter()
            completed = subprocess.run(
                [
                    sys.executable,
                    str(CLI),
                    str(case["pdf"]),
                    "--ocr-backend",
                    "rapidocr",
                    "--output",
                    str(output_path),
                    "--max-tokens",
                    "256",
                    *case["extra"],
                    *mode_args,
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=240,
            )
            elapsed = time.perf_counter() - started
            chunks = read_chunks(output_path) if output_path.exists() else []
            text = "\n".join(chunk["text"] for chunk in chunks)
            tables = [table for chunk in chunks for table in chunk["metadata"].get("tables", [])]
            result = {
                "case": case["case"],
                "mode": mode_name,
                "returncode": completed.returncode,
                "seconds": round(elapsed, 2),
                "chunk_count": len(chunks),
                "source_filenames": sorted({chunk["source_filename"] for chunk in chunks}),
                "pages": sorted({page for chunk in chunks for page in chunk["page_numbers"]}),
                "sections": sorted({section for chunk in chunks for section in chunk["section_path"]}),
                "content_types": sorted({chunk["content_type"] for chunk in chunks}),
                "expected_terms_found": {
                    term: term.lower() in text.lower() for term in case["expected_terms"]
                },
                "duplicate_signal": duplicate_signal(text),
                "text": text,
                "tables": tables,
                "stdout_tail": completed.stdout[-600:],
                "stderr_tail": completed.stderr[-1200:],
            }
            results.append(result)
            print(json.dumps(result, ensure_ascii=False))

    summary_path = OUTPUT_DIR / "summary.json"
    summary_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {summary_path}")


def read_chunks(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def duplicate_signal(text: str) -> dict[str, int]:
    lowered = text.lower()
    markers = ["syn-100", "machine-77", "scanned", "selectable"]
    return {marker: lowered.count(marker) for marker in markers if marker in lowered}


if __name__ == "__main__":
    main()
