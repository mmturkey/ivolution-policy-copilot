"""Opt-in, conservative footer annotations; raw ingestion records are never deleted."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence

from app.ingestion.documents import DocumentChunk


_ARABIC = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]")
_AUTHORITY_LABEL = re.compile(
    r"\b(?:document|version|effective(?: date)?|owner|supersedes|replaces)\s*:", re.I
)
_ENGLISH_LINES = [
    r"(?:page\s+)?\d{1,4}\s*(?:of|/)\s*\d{1,4}",
    r"page\s+\d{1,4}",
    r"confidential(?:\s*[-|:]\s*internal use only)?",
    r"(?:for )?internal use only",
    r"all rights reserved\.?",
    r"(?:\u00a9|copyright)\s+\d{4}\s+[a-z][a-z .&-]{1,60}(?:\s*[-|.]\s*all rights reserved\.?)?",
    r"(?:email|contact)\s*:\s*[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}",
    r"(?:website\s*:\s*)?(?:https?://|www\.)[a-z0-9.-]+(?:/)?",
    r"(?:document control|revision history|uncontrolled copy)",
    r"printed copies are uncontrolled\.?",
]
_ARABIC_LINES = [
    r"\u0633\u0631\u064a",  # Confidential.
    r"\u0644\u0644\u0627\u0633\u062a\u062e\u062f\u0627\u0645\s+\u0627\u0644\u062f\u0627\u062e\u0644\u064a\s+\u0641\u0642\u0637",
    r"\u062c\u0645\u064a\u0639\s+\u0627\u0644\u062d\u0642\u0648\u0642\s+\u0645\u062d\u0641\u0648\u0638\u0629",
    r"\u0635\u0641\u062d\u0629\s+\d{1,4}\s+\u0645\u0646\s+\d{1,4}",
]
_FOOTER_LINE = re.compile("(?:" + "|".join(_ENGLISH_LINES + _ARABIC_LINES) + ")", re.I)


def retrieval_index_chunks(chunks: Sequence[DocumentChunk]) -> list[DocumentChunk]:
    """Keep only index-eligible records. Only a literal boolean True excludes a record."""
    return [chunk for chunk in chunks if chunk.metadata.get("retrieval_excluded") is not True]


def _is_footer(chunk: DocumentChunk) -> bool:
    """Require every line to be a known footer; mixed substantive content fails closed."""
    if chunk.content_type != "text" or chunk.metadata.get("tables") or "|" in chunk.text:
        return False
    if chunk.metadata.get("document_metadata") or _AUTHORITY_LABEL.search(chunk.text):
        return False
    lines = [line.strip() for line in chunk.text.splitlines() if line.strip()]
    return bool(lines) and all(_FOOTER_LINE.fullmatch(line) for line in lines)


def _structural_retention_reasons(chunk: DocumentChunk) -> list[str]:
    """English-only eligibility guards; no footer phrase is required."""
    reasons = []
    if chunk.content_type != "text":
        reasons.append("non_text_content")
    if chunk.metadata.get("tables") or "|" in chunk.text:
        reasons.append("table_or_pipe_content")
    if (chunk.metadata.get("document_metadata") or chunk.metadata.get("metadata_only") is True
            or _AUTHORITY_LABEL.search(chunk.text)
            or re.search(r"\b(?:supersedes?|superseded|replaces?|replaced|obsolete|effective|version)\b", chunk.text, re.I)):
        reasons.append("authority_metadata")
    # Treat any alphabetic section heading as meaningful rather than guessing its purpose.
    if (any(any(char.isalpha() for char in heading) for heading in chunk.section_path)
            or chunk.metadata.get("header_only") is True
            or re.search(r"(?m)^\s*#{1,6}\s+\S", chunk.text)):
        reasons.append("meaningful_header_context")
    if len([line for line in chunk.text.splitlines() if line.strip()]) != 1:
        reasons.append("not_single_nonblank_line")
    if len(chunk.text) > 80:
        reasons.append("over_character_limit")
    if len(re.findall(r"\b\w+\b", chunk.text)) > 12:
        reasons.append("over_word_limit")
    return reasons


def mark_boilerplate(chunks: Sequence[DocumentChunk]) -> list[DocumentChunk]:
    """Return all records, annotating proven footer candidates without mutating inputs.

    English documents use the final three chunks AND structural guards. Arabic/mixed
    documents use content proof only, irrespective of position or document names.
    Unknown scripts are retained. Explicit language metadata can identify English
    documents containing only numbering. Ambiguous chunk order uses input order.
    """
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for position, chunk in enumerate(chunks):
        groups[(chunk.source_path, chunk.source_filename)].append(position)
    marked = list(chunks)
    for positions in groups.values():
        indexes = [chunks[position].metadata.get("chunk_index") for position in positions]
        if all(type(index) is int and index > 0 for index in indexes) and len(set(indexes)) == len(indexes):
            positions = sorted(positions, key=lambda position: chunks[position].metadata["chunk_index"])
        document_text = "\n".join(chunks[position].text for position in positions)
        languages = {str(chunks[position].metadata.get("language", "")).lower() for position in positions}
        arabic = bool(_ARABIC.search(document_text)) or bool(languages & {"ar", "arabic"})
        english = not arabic and (
            bool(languages & {"en", "english"})
            or (bool(re.search(r"[a-z]", document_text, re.I))
                and not any(char.isalpha() and not char.isascii() for char in document_text))
        )
        candidates = positions if arabic else positions[-3:] if english else []
        for position in candidates:
            chunk = chunks[position]
            eligible = _is_footer(chunk) if arabic else not _structural_retention_reasons(chunk)
            if chunk.metadata.get("retrieval_excluded") is True or not eligible:
                continue
            marked[position] = chunk.model_copy(update={"metadata": {
                **chunk.metadata,
                "retrieval_excluded": True,
                "retrieval_exclusion_reason": "content_boilerplate" if arabic else "tail_boilerplate",
            }})
    return marked
