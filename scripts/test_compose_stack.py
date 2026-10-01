from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = PROJECT_ROOT / "local_documents"
BASE_URL = os.getenv("RAG_API_TEST_URL", "http://127.0.0.1:8000").rstrip("/")

SYNTHETIC_PDFS = {
    "compose-leave.pdf": [
        "Synthetic Leave Policy 2025",
        "Annual Leave",
        "The 2025 leave policy grants employees 24 annual leave days.",
    ],
    "compose-equipment.pdf": [
        "Synthetic Equipment Table",
        "Tag | Component | Torque",
        "VX-9 | Isolation Valve | 18 Nm",
    ],
    "compose-spend-a.pdf": [
        "Synthetic Spend Policy A",
        "The equipment purchase limit is 300 USD.",
    ],
    "compose-spend-b.pdf": [
        "Synthetic Spend Policy B",
        "The equipment purchase limit is 500 USD.",
    ],
}


def main() -> None:
    api_key = os.getenv("RAG_API_KEY") or _read_env_value("RAG_API_KEY")
    if not api_key or api_key == "replace-with-generated-key":
        raise RuntimeError("Set a non-placeholder RAG_API_KEY in .env before running this test.")

    SOURCE_DIR.mkdir(exist_ok=True)
    generated = [SOURCE_DIR / filename for filename in SYNTHETIC_PDFS]
    try:
        for path, lines in zip(generated, SYNTHETIC_PDFS.values(), strict=True):
            _write_native_pdf(path, lines)

        health = _json_request("GET", "/health")
        _expect(health.get("ollama") == "ok", "Ollama is not ready.")
        _expect(health.get("model") == "available", "The configured Ollama model is missing.")

        unauthorized_status, unauthorized_body = _raw_request(
            "POST", "/ingest", {"files": list(SYNTHETIC_PDFS)}, api_key="incorrect-synthetic-key"
        )
        _expect(unauthorized_status == 401, "An incorrect API key was not rejected.")
        _expect(api_key not in unauthorized_body, "The configured API key leaked in a response.")

        ingest = _json_request(
            "POST", "/ingest", {"files": list(SYNTHETIC_PDFS)}, api_key=api_key
        )
        _expect(ingest.get("status") == "completed", "Synthetic ingestion did not complete.")
        _expect(ingest.get("documents_processed") == 4, "Not all synthetic PDFs were ingested.")

        query_results = {}
        cases = {
            "supported": ("How many annual leave days are granted in 2025?", "answered"),
            "table": ("What torque is listed for VX-9?", "answered"),
            "unavailable": ("What is the dental insurance copay?", "refused"),
            "conflict": ("What is the equipment purchase limit?", "conflict"),
        }
        for case_id, (question, expected_status) in cases.items():
            status, body = _raw_request("POST", "/query", {"question": question}, api_key=api_key)
            _expect(status == 200, f"{case_id} query returned HTTP {status}.")
            _expect("/app/" not in body and "local_documents" not in body, "A source path leaked.")
            events = _parse_sse(body)
            actual_status = events[0]["data"]["status"]
            _expect(actual_status == expected_status, f"{case_id} returned {actual_status}.")
            citations = [event["data"] for event in events if event["event"] == "citation"]
            for citation in citations:
                _expect(
                    set(citation) == {"chunk_id", "source_filename", "page_numbers", "section_path"},
                    "A citation was not structured as expected.",
                )
            query_results[case_id] = {
                "status": actual_status,
                "citation_count": len(citations),
            }

        print(
            json.dumps(
                {
                    "health": health,
                    "authentication": {"invalid_key": "rejected", "valid_key": "accepted"},
                    "ingest": ingest,
                    "queries": query_results,
                    "path_leakage": "not_detected",
                },
                indent=2,
            )
        )
    finally:
        for path in generated:
            path.unlink(missing_ok=True)


def _read_env_value(name: str) -> str | None:
    env_path = PROJECT_ROOT / ".env"
    if not env_path.is_file():
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == name:
            return value.strip().strip('"').strip("'")
    return None


def _json_request(
    method: str,
    path: str,
    payload: dict | None = None,
    *,
    api_key: str | None = None,
) -> dict:
    status, body = _raw_request(method, path, payload, api_key=api_key)
    _expect(status == 200, f"{path} returned HTTP {status}.")
    return json.loads(body)


def _raw_request(
    method: str,
    path: str,
    payload: dict | None = None,
    *,
    api_key: str | None = None,
) -> tuple[int, str]:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    if api_key is not None:
        headers["X-API-Key"] = api_key
    request = urllib.request.Request(BASE_URL + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


def _parse_sse(body: str) -> list[dict]:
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


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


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
    payload.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets[1:]:
        payload.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))
    payload.extend(f"trailer << /Size 6 /Root 5 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("latin-1"))
    path.write_bytes(payload)


if __name__ == "__main__":
    main()
