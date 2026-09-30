from __future__ import annotations

import re
from typing import Any

from app.ingestion.documents import DocumentChunk


TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


def chunk_to_index_text(chunk: DocumentChunk) -> str:
    parts: list[str] = []
    parts.extend(chunk.section_path)
    parts.append(chunk.text)
    parts.extend(_table_lines(chunk.metadata.get("tables", [])))
    return "\n".join(part for part in parts if part.strip())


def _table_lines(tables: Any) -> list[str]:
    lines: list[str] = []
    if not isinstance(tables, list):
        return lines

    for table in tables:
        if not isinstance(table, dict):
            continue

        headers = _clean_values(table.get("headers", []))
        if headers:
            lines.append("Table columns: " + "; ".join(headers))

        row_records = table.get("row_records", [])
        if isinstance(row_records, list) and row_records:
            for record in row_records:
                if isinstance(record, dict):
                    cells = [f"{key} = {value}" for key, value in record.items() if str(value).strip()]
                    if cells:
                        lines.append("Table row: " + "; ".join(cells))
            continue

        rows = table.get("rows", [])
        if isinstance(rows, list):
            for row in rows:
                cells = _clean_values(row)
                if cells:
                    lines.append("Table row: " + "; ".join(cells))

    return lines


def _clean_values(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    return [str(value).strip() for value in values if str(value).strip()]
