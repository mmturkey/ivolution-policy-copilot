from __future__ import annotations

from collections.abc import Sequence

from app.retrieval.models import RetrievalResult
from app.retrieval.text import chunk_to_index_text


def build_grounded_prompt(
    question: str,
    evidence: Sequence[RetrievalResult],
) -> str:
    evidence_blocks = "\n\n".join(
        _format_evidence(result)
        for result in evidence
    )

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
- Cite every chunk required to support the full answer.
- Every number, date, limit, threshold, requirement, or exception in the answer must be supported by at least one cited chunk.
- If the answer is not supported by evidence, return status "refused".
- If evidence conflicts and precedence cannot be established, return status "conflict".
- Do not arbitrarily prefer a newer filename, date, or version unless evidence establishes authority.
- Keep answers concise and factual.

ANSWER STYLE
- Write a natural employee-facing answer using short, atomic factual sentences.
- State one distinct rule per sentence; use separate sentences for separate rules.
- Keep important nouns, verbs, roles, policy terminology, limits, and conditions close to the supporting evidence's wording.
- Avoid unnecessary synonyms, stylistic paraphrasing, and unsupported explanations or introductory filler.
- Preserve the meaning of actors, negation, requirements, conditions, and exceptions; never broaden a conditional rule into an unconditional one.
- Preserve numbers, dates, and units from the directly supporting statement; do not substitute values from another version.
- Use concise evidence-aligned wording, not long verbatim passages or entire copied paragraphs.
- For each factual sentence, identify the supplied chunk or chunks that directly support that sentence.
- Return the union of those supporting chunk IDs in citation_chunk_ids; do not put chunk IDs or citation markers inside answer text.
- Omit unsupported extra facts. If the evidence is inadequate to answer the question, refuse rather than paraphrasing around the gap.
"""


def build_citation_repair_prompt(
    question: str,
    evidence: Sequence[RetrievalResult],
    *,
    previous_answer: str | None = None,
    repair_type: str = "citation",
    candidate_chunk_ids: Sequence[Sequence[str]] = (),
) -> str:
    if repair_type not in {"citation", "rewrite"}:
        raise ValueError("Invalid repair type.")
    base_prompt = build_grounded_prompt(
        question,
        evidence,
    )

    if repair_type == "rewrite":
        candidates = "\n".join(f"Claim {index}: {', '.join(ids)}" for index, ids in enumerate(candidate_chunk_ids, 1))
        return f"""{base_prompt}

ONE BOUNDED REWRITE REPAIR
The previous wording failed verification. Candidate availability does not prove support.
Preserve its intended factual meaning ONLY if directly supported by the supplied authoritative evidence.
Rewrite using short atomic sentences and terminology close to each supporting statement.
Preserve actors, negation, conditions, exceptions, numbers, dates, and units in meaning.
Keep every original factual claim represented in the same order; do not silently omit, merge, replace, or duplicate claims.
Do not add any new fact, explanation, number, or value. Do not use filtered or obsolete versions.
Cite every rewritten claim with its exact authoritative supporting chunk(s).
If the whole answer cannot be safely reconstructed and fully supported, return status "refused".
Do not return the previous wording merely to keep the answer identical.

AUTHORITATIVE CANDIDATES BY ORIGINAL CLAIM
{candidates}

PREVIOUS ANSWER
{previous_answer or ""}
"""
    return f"""{base_prompt}

RETRY INSTRUCTION
The previous answer has support in authoritative evidence, but its cited chunks do not support every claim.

Repair citation_chunk_ids for the unchanged answer below using supplied evidence only.
Return the same answer text verbatim. If it cannot be supported, refuse.

PREVIOUS ANSWER
{previous_answer or ""}

Additional requirements:
- This is a citation-only repair: do not rewrite, shorten, split, or paraphrase the previous answer, even to improve its style.
- Use the supporting authoritative chunk's nouns, verbs, roles, and policy terminology to locate direct support for each existing claim.
- Change only citation_chunk_ids as needed; do not add new facts, explanations, or values.
- Check every factual claim before answering.
- Check every number, date, limit, threshold, requirement, and exception.
- Cite every chunk needed to support the full answer.
- Do not provide only one representative citation when another claim depends on another chunk.
- Do not cite a chunk unless it actually supports the answer.
- Do not introduce a value merely because it appeared in another version of a document.
- If a fully supported and fully cited answer cannot be produced, return status "refused".
"""


def _format_evidence(
    result: RetrievalResult,
) -> str:
    chunk = result.chunk

    section = (
        " > ".join(chunk.section_path)
        if chunk.section_path
        else "none"
    )

    pages = (
        ", ".join(
            str(page)
            for page in chunk.page_numbers
        )
        if chunk.page_numbers
        else "unknown"
    )

    return (
        f"CHUNK_ID: {chunk.chunk_id}\n"
        f"SOURCE_FILENAME: {chunk.source_filename}\n"
        f"PAGES: {pages}\n"
        f"SECTION: {section}\n"
        f"TEXT:\n{chunk_to_index_text(chunk)}"
    )
