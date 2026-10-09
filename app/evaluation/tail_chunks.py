"""Allowlisted metadata/statistics only; never serialize text or regex matches."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import PureWindowsPath
import re

from app.ingestion.documents import DocumentChunk
from app.retrieval.boilerplate import (
    _ARABIC, _ARABIC_LINES, _AUTHORITY_LABEL, _FOOTER_LINE, _is_footer,
    _structural_retention_reasons,
)


_SIGNALS = {
    "page_number_fragment": re.compile(r"\bpage\s+\d+|\b\d+\s*(?:of|/)\s*\d+\b", re.I),
    "confidentiality_marker": re.compile(r"\bconfidential\b|\b(?:for )?internal use only\b", re.I),
    "copyright_legal_marker": re.compile(r"\bcopyright\b|\u00a9|\ball rights reserved\b", re.I),
    "contact_marker": re.compile(r"\b(?:email|contact|website)\s*:|[\w.+-]+@[\w.-]+|\bhttps?://|\bwww\.", re.I),
    "document_control_marker": re.compile(r"\b(?:revision history|document control|uncontrolled copy|printed copies are uncontrolled)\b", re.I),
    "arabic_footer_marker": re.compile("(?:" + "|".join(_ARABIC_LINES) + ")"),
}
_CONTENT_TYPES = {"text", "table", "mixed", "list", "picture", "heading", "header", "footer"}
_REASONS = {"tail_boilerplate", "content_boilerplate"}
_METADATA_LINE = re.compile(r"^(?:document|version|effective(?: date)?|owner|supersedes|replaces)\s*:", re.I)
_LENGTH_BUCKETS = ("empty", "1-80", "81-200", "201-500", "501-1000", "over_1000")


def _filename(value: str) -> str:
    # Filenames are explicitly allowed, but paths/control characters are not.
    return "".join(char for char in PureWindowsPath(value).name if char.isprintable())


def _language(chunks: Sequence[DocumentChunk]) -> str:
    """Mirror current filter language rules using script statistics, not phrases."""
    arabic = any(_ARABIC.search(chunk.text) for chunk in chunks)
    latin = any(re.search(r"[a-z]", chunk.text, re.I) for chunk in chunks)
    languages = {str(chunk.metadata.get("language", "")).lower() for chunk in chunks}
    arabic = arabic or bool(languages & {"ar", "arabic"})
    if arabic:
        return "mixed_arabic_english" if latin else "arabic"
    english = bool(languages & {"en", "english"}) or (
        latin and not any(char.isalpha() and not char.isascii() for chunk in chunks for char in chunk.text)
    )
    return "english" if english else "unknown"


def _length_bucket(length: int) -> str:
    for limit, bucket in zip((0, 80, 200, 500, 1000), _LENGTH_BUCKETS, strict=False):
        if length <= limit:
            return bucket
    return "over_1000"


def diagnose_tail_chunks(
    chunks: Sequence[DocumentChunk], *, known_arabic_documents: Sequence[str] = (),
) -> dict:
    """Return one allowlisted row per final-three chunk and aggregate statistics.

    Current decisions reuse the existing footer predicate, unmodified. Its
    document-wide language/script checks are retained for an accurate comparison;
    footer checks, new content signals, repetition, and statistics inspect tails only.
    No ML models, retrieval, PDF conversion, or generation are involved.
    Optional known-Arabic basenames affect diagnostic safety flags only; no
    corpus-specific names are inferred and current filter decisions are unchanged.
    """
    known_arabic_names = {_filename(name).casefold() for name in known_arabic_documents}
    groups = defaultdict(list)
    for position, chunk in enumerate(chunks):
        groups[(chunk.source_path, chunk.source_filename)].append(position)
    rows = []
    signals, failures, languages, lengths, content_types = (Counter() for _ in range(5))
    for positions in groups.values():
        indexes = [chunks[position].metadata.get("chunk_index") for position in positions]
        indexed_order = all(type(index) is int and index > 0 for index in indexes) and len(set(indexes)) == len(indexes)
        if indexed_order:
            positions = sorted(positions, key=lambda position: chunks[position].metadata["chunk_index"])
        language = _language([chunks[position] for position in positions])
        tails = positions[-3:]
        normalized = {position: " ".join(chunks[position].text.casefold().split()) for position in tails}
        repetitions = Counter(normalized.values())
        line_repetitions = Counter(line for position in tails for line in {
            line.strip().casefold() for line in chunks[position].text.splitlines() if line.strip()
        })
        for distance, position in enumerate(reversed(tails)):
            chunk = chunks[position]
            lines = [line.strip() for line in chunk.text.splitlines() if line.strip()]
            headings = {heading.lstrip("#").strip().casefold() for heading in chunk.section_path}
            header_lines = [line for line in lines if line.lstrip("#").strip().casefold() in headings]
            other_lines = [line for line in lines if line not in header_lines]
            indicators = [name for name, pattern in _SIGNALS.items() if pattern.search(chunk.text)]
            if normalized[position] and len(chunk.text) <= 200 and repetitions[normalized[position]] > 1:
                indicators.append("repeated_short_tail_text")
            if any(_FOOTER_LINE.fullmatch(line) and line_repetitions[line.casefold()] > 1 for line in lines):
                indicators.append("repeated_generic_footer_line")
            retained = []
            if chunk.content_type != "text":
                retained.append("non_text_content")
            if chunk.metadata.get("tables"):
                retained.append("structured_table")
            if "|" in chunk.text:
                retained.append("pipe_delimited_text")
            if chunk.metadata.get("document_metadata") or _AUTHORITY_LABEL.search(chunk.text):
                retained.append("authority_metadata")
            unmatched = sum(_FOOTER_LINE.fullmatch(line) is None for line in lines)
            if unmatched:
                retained.append("unmatched_lines")
            if not lines:
                retained.append("empty_text")
            if language == "unknown":
                retained.append("unknown_language")
            structural_reasons = _structural_retention_reasons(chunk)
            if language == "english":
                retained = structural_reasons
            already_excluded = chunk.metadata.get("retrieval_excluded") is True
            eligible = not structural_reasons if language == "english" else (
                language != "unknown" and _is_footer(chunk)
            )
            excluded = already_excluded or eligible
            reason = chunk.metadata.get("retrieval_exclusion_reason") if already_excluded else (
                "tail_boilerplate" if language == "english" else "content_boilerplate"
            )
            known_arabic = _filename(chunk.source_filename).casefold() in known_arabic_names
            content_type = chunk.content_type if chunk.content_type in _CONTENT_TYPES else "other"
            row = {
                "source_filename": _filename(chunk.source_filename),
                "detected_language": language,
                "known_arabic_document": known_arabic,
                "positional_exclusion_allowed": language == "english" and not known_arabic,
                "positional_safety_warning": known_arabic and language == "english",
                "chunk_index": chunk.metadata.get("chunk_index") if type(chunk.metadata.get("chunk_index")) is int else None,
                "document_chunk_position": positions.index(position) + 1,
                "order_basis": "chunk_index" if indexed_order else "input_order",
                "distance_from_document_end": distance,
                "character_count": len(chunk.text),
                "word_count": len(re.findall(r"\b\w+\b", chunk.text)),
                "content_type": content_type,
                "is_table": bool(chunk.metadata.get("tables")) or chunk.content_type == "table" or bool(re.search(r"\|[^\n]+\|\s*\n\s*\|[-: |]+\|", chunk.text)),
                "metadata_only": bool(other_lines) and all(_METADATA_LINE.match(line) for line in other_lines),
                "header_only": bool(lines) and len(header_lines) == len(lines),
                "header_context_present": bool(header_lines),
                "meaningful_header_context": "meaningful_header_context" in structural_reasons,
                "line_count": len(chunk.text.splitlines()),
                "nonempty_line_count": len(lines),
                "matching_footer_line_count": len(lines) - unmatched,
                "unmatched_line_count": unmatched,
                "generic_indicators_fired": bool(indicators),
                "english_structural_candidate": language == "english" and not structural_reasons,
                "indicator_names": sorted(indicators),
                "current_filter_excluded": excluded,
                "current_filter_reason": (reason if isinstance(reason, str) and reason in _REASONS else "other_existing_exclusion") if excluded else "retained",
                "retention_reasons": sorted(retained) if not excluded else [],
            }
            rows.append(row)
            signals.update(indicators)
            if indicators and not excluded:
                failures.update(retained)
            languages[language] += 1
            lengths[_length_bucket(len(chunk.text))] += 1
            content_types[content_type] += 1
    return {"rows": rows, "aggregate": {
        "document_count": len(groups), "tail_chunks_inspected": len(rows),
        "english_tail_chunks_inspected": languages["english"],
        "arabic_tail_chunks_inspected": languages["arabic"] + languages["mixed_arabic_english"],
        "unknown_language_tail_chunks_inspected": languages["unknown"],
        "known_arabic_document_tail_chunks": sum(row["known_arabic_document"] for row in rows),
        "candidates_by_signal": {name: signals[name] for name in (*_SIGNALS, "repeated_short_tail_text", "repeated_generic_footer_line")},
        "excluded_by_current_filter": sum(row["current_filter_excluded"] for row in rows),
        "english_structural_candidates": sum(row["english_structural_candidate"] for row in rows),
        "indicator_candidates_retained": sum(row["generic_indicators_fired"] and not row["current_filter_excluded"] for row in rows),
        "candidate_retention_reasons": dict(sorted(failures.items())),
        "tail_length_distribution": {bucket: lengths[bucket] for bucket in _LENGTH_BUCKETS},
        "content_type_distribution": dict(sorted(content_types.items())),
        "positional_safety_warnings": sum(row["positional_safety_warning"] for row in rows),
    }}
