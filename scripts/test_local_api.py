import json
import os
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.config import Settings
from app.services import RagService


API_KEY = "synthetic-local-integration-key"


SYNTHETIC_PDFS = {
    "leave.pdf": [
        "Synthetic Leave Policy 2025",
        "Annual Leave",
        "The 2025 leave policy grants employees 24 annual leave days.",
    ],
    "equipment.pdf": [
        "Synthetic Equipment Table",
        "Tag | Component | Torque",
        "VX-9 | Isolation Valve | 18 Nm",
    ],
    "spend-a.pdf": [
        "Synthetic Spend Policy A",
        "The equipment purchase limit is 300 USD.",
    ],
    "spend-b.pdf": [
        "Synthetic Spend Policy B",
        "The equipment purchase limit is 500 USD.",
    ],
}


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="ivolution-api-synthetic-") as temp_dir:
        source_dir = Path(temp_dir) / "source"
        source_dir.mkdir()
        for filename, lines in SYNTHETIC_PDFS.items():
            _write_native_pdf(source_dir / filename, lines)

        settings = Settings(
            api_key=API_KEY,
            ollama_base_url="http://localhost:11434",
            ollama_model="llama3:8b-instruct-q4_K_M",
            source_dir=source_dir,
            index_dir=Path(temp_dir) / "indexes",
            model_artifacts_dir=PROJECT_ROOT / "models",
            ollama_timeout_seconds=120,
            ocr_backend="rapidocr",
        )
        client = TestClient(create_app(settings=settings, rag_service=RagService(settings)))
        headers = {"X-API-Key": API_KEY}

        health_before = client.get("/health").json()
        ingest = client.post(
            "/ingest",
            json={"files": list(SYNTHETIC_PDFS)},
            headers=headers,
        )
        ingest.raise_for_status()

        query_results = {}
        for case_id, question in {
            "supported": "How many annual leave days are granted in 2025?",
            "table": "What torque is listed for VX-9?",
            "unavailable": "What is the dental insurance copay?",
            "conflict": "What is the equipment purchase limit?",
        }.items():
            response = client.post("/query", json={"question": question}, headers=headers)
            response.raise_for_status()
            events = _parse_events(response.text)
            query_results[case_id] = {
                "status": events[0]["data"]["status"],
                "citation_count": sum(event["event"] == "citation" for event in events),
            }

        print(
            json.dumps(
                {
                    "health_before": health_before,
                    "ingest": ingest.json(),
                    "queries": query_results,
                },
                indent=2,
            )
        )


def _parse_events(body: str) -> list[dict]:
    events = []
    for block in body.strip().split("\n\n"):
        lines = block.splitlines()
        events.append(
            {
                "event": lines[0].removeprefix("event: "),
                "data": json.loads(lines[1].removeprefix("data: ")),
            }
        )
    return events


def _write_native_pdf(path: Path, lines: list[str]) -> None:
    escaped = [line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines]
    stream = "\n".join(
        f"BT /F1 {20 if index == 0 else 12} Tf 72 {730 - index * 45} Td ({line}) Tj ET"
        for index, line in enumerate(escaped)
    )
    objects = [
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream",
        "<< /Type /Page /Parent 4 0 R /MediaBox [0 0 612 792] "
        "/Resources << /Font << /F1 1 0 R >> >> /Contents 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Catalog /Pages 4 0 R >>",
    ]
    payload = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(payload))
        payload.extend(f"{index} 0 obj\n{obj}\nendobj\n".encode("latin-1"))
    xref = len(payload)
    payload.extend(f"xref\n0 6\n0000000000 65535 f \n".encode("latin-1"))
    for offset in offsets[1:]:
        payload.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))
    payload.extend(f"trailer << /Size 6 /Root 5 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("latin-1"))
    path.write_bytes(payload)


if __name__ == "__main__":
    main()
