"""Local private review files; only controlled counts/reasons may reach console."""

from collections import defaultdict
from collections.abc import Sequence
import csv
from pathlib import Path
import subprocess

from app.evaluation.tail_chunks import _language
from app.ingestion.documents import DocumentChunk
from app.retrieval.boilerplate import mark_boilerplate, _structural_retention_reasons


COLUMNS = (
    "source_filename", "chunk_id", "chunk_index", "distance_from_document_end",
    "detected_language", "character_count", "word_count", "content_type",
    "header_context_present", "exclusion_reason", "chunk_text", "manual_decision",
)


class ReviewError(ValueError):
    def __init__(self, reason: str, *, counts: dict | None = None):
        super().__init__(reason)
        self.reason = reason
        self.counts = counts or {}


def _review_rows(chunks: Sequence[DocumentChunk]) -> list[dict[str, str]]:
    import re

    marked = mark_boilerplate(chunks)
    groups = defaultdict(list)
    for position, chunk in enumerate(chunks):
        groups[(chunk.source_path, chunk.source_filename)].append(position)
    rows = []
    for positions in groups.values():
        indexes = [chunks[position].metadata.get("chunk_index") for position in positions]
        if all(type(index) is int and index > 0 for index in indexes) and len(set(indexes)) == len(indexes):
            positions.sort(key=lambda position: chunks[position].metadata["chunk_index"])
        language = _language([chunks[position] for position in positions])
        for ordinal, position in enumerate(positions):
            chunk = marked[position]
            if chunk.metadata.get("retrieval_excluded") is not True:
                continue
            values = (
                chunk.source_filename, chunk.chunk_id,
                chunk.metadata.get("chunk_index") if type(chunk.metadata.get("chunk_index")) is int else "",
                len(positions) - ordinal - 1, language, len(chunk.text),
                len(re.findall(r"\b\w+\b", chunk.text)), chunk.content_type,
                "meaningful_header_context" in _structural_retention_reasons(chunk),
                chunk.metadata.get("retrieval_exclusion_reason", ""), chunk.text, "",
            )
            rows.append(dict(zip(COLUMNS, map(str, values), strict=True)))
    return rows


def export_review(chunks: Sequence[DocumentChunk], output: Path, *, project_root: Path) -> int:
    """Export full text only to an ignored private CSV; never overwrite decisions."""
    root, output = project_root.resolve(), output.resolve()
    if not output.is_relative_to(root / "evaluation" / "private") or output.suffix.lower() != ".csv":
        raise ReviewError("output_must_be_private_csv")
    ignored = subprocess.run(
        ["git", "-C", str(root), "check-ignore", "--quiet", "--", str(output)],
        capture_output=True, check=False,
    )
    if ignored.returncode != 0:
        raise ReviewError("output_must_be_git_ignored_and_untracked")
    rows = _review_rows(chunks)
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output.open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
    except FileExistsError:
        raise ReviewError("review_already_exists_no_overwrite") from None
    return len(rows)


def load_review(path: Path, *, expected_count: int | None = None) -> list[dict[str, str]]:
    """Validate exact schema and complete REMOVE/KEEP decisions, without echoing data."""
    if expected_count is not None and expected_count < 0:
        raise ReviewError("invalid_expected_count")
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            if reader.fieldnames != list(COLUMNS):
                raise ReviewError("invalid_review_columns")
            rows = list(reader)
    except (OSError, UnicodeError, csv.Error):
        raise ReviewError("review_unreadable_or_malformed") from None
    seen = set()
    counts = {"reviewed_chunk_count": len(rows), "manually_removed_count": 0,
              "manually_kept_count": 0, "unreviewed_count": 0}
    for row in rows:
        if set(row) != set(COLUMNS) or any(value is None for value in row.values()):
            raise ReviewError("invalid_review_row")
        chunk_id = row["chunk_id"]
        if not chunk_id.strip() or chunk_id in seen:
            raise ReviewError("missing_or_duplicate_chunk_id")
        seen.add(chunk_id)
        decision = row["manual_decision"].strip()
        if decision not in {"REMOVE", "KEEP", ""}:
            raise ReviewError("invalid_manual_decision_use_REMOVE_or_KEEP")
        row["manual_decision"] = decision
        counts[{"REMOVE": "manually_removed_count", "KEEP": "manually_kept_count", "": "unreviewed_count"}[decision]] += 1
    if expected_count is not None and len(rows) != expected_count:
        raise ReviewError("review_row_count_mismatch", counts=counts)
    if counts["unreviewed_count"]:
        raise ReviewError("incomplete_review_fill_all_blank_decisions", counts=counts)
    return rows


def review_counts(rows: Sequence[dict[str, str]]) -> dict:
    return {"reviewed_chunk_count": len(rows),
            "manually_removed_count": sum(row["manual_decision"] == "REMOVE" for row in rows),
            "manually_kept_count": sum(row["manual_decision"] == "KEEP" for row in rows),
            "unreviewed_count": sum(not row["manual_decision"] for row in rows)}


def apply_review(chunks: Sequence[DocumentChunk], rows: Sequence[dict[str, str]]) -> list[DocumentChunk]:
    """Bind decisions to the current candidates; change metadata only on index copies."""
    if any(row["manual_decision"] not in {"REMOVE", "KEEP"} for row in rows):
        raise ReviewError("incomplete_or_invalid_review")
    expected = {row["chunk_id"]: row for row in _review_rows(chunks)}
    supplied = {row["chunk_id"]: row for row in rows}
    if len(supplied) != len(rows) or set(supplied) != set(expected):
        raise ReviewError("review_candidates_mismatch_reexport_required")
    for chunk_id, row in supplied.items():
        if any(row[column] != expected[chunk_id][column] for column in COLUMNS if column != "manual_decision"):
            raise ReviewError("review_content_changed_reexport_required")
    indexed = []
    for chunk in chunks:
        metadata = dict(chunk.metadata)
        metadata.pop("retrieval_exclusion_reason", None)
        removed = chunk.chunk_id in supplied and supplied[chunk.chunk_id]["manual_decision"] == "REMOVE"
        metadata["retrieval_excluded"] = removed
        if removed:
            metadata["retrieval_exclusion_reason"] = "manual_boilerplate_review"
        indexed.append(chunk.model_copy(update={"metadata": metadata}))
    return indexed
