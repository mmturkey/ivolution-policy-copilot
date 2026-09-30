from __future__ import annotations

from collections.abc import Sequence

from app.retrieval.models import RetrievalResult
from app.retrieval.text import chunk_to_index_text


def build_grounded_prompt(question: str, evidence: Sequence[RetrievalResult]) -> str:
    evidence_blocks = "\n\n".join(_format_evidence(result) for result in evidence)
    return f"""QUESTION
{question}

EVIDENCE
{evidence_blocks}

OUTPUT FORMAT
Return only valid JSON with this shape:
{{
  "status": "answered" | "refused" | "conflict",
  "answer": string | null,
  "citation_chunk_ids": ["chunk-id"],
  "reason": string
}}

RULES
- Answer only from supplied evidence.
- Do not use general knowledge.
- Do not fill gaps.
- Do not invent policy rules, numbers, dates, limits, requirements, or exceptions.
- Do not invent citations.
- Use only chunk IDs supplied with the evidence.
- If the answer is not supported by evidence, return status "refused".
- If evidence conflicts and precedence cannot be established, return status "conflict".
- Do not arbitrarily prefer a newer filename, date, or version unless evidence establishes authority.
- Keep answers concise and factual.
"""


def _format_evidence(result: RetrievalResult) -> str:
    chunk = result.chunk
    section = " > ".join(chunk.section_path) if chunk.section_path else "none"
    pages = ", ".join(str(page) for page in chunk.page_numbers) if chunk.page_numbers else "unknown"
    return (
        f"CHUNK_ID: {chunk.chunk_id}\n"
        f"SOURCE_FILENAME: {chunk.source_filename}\n"
        f"PAGES: {pages}\n"
        f"SECTION: {section}\n"
        f"TEXT:\n{chunk_to_index_text(chunk)}"
    )
