from __future__ import annotations

import json
import re
from collections.abc import Sequence
from typing import Any

from pydantic import ValidationError

from app.generation.models import Citation, ModelGeneration
from app.retrieval.models import RetrievalResult
from app.retrieval.text import chunk_to_index_text, tokenize


class GenerationValidationError(ValueError):
    pass


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "be",
    "by",
    "can",
    "do",
    "does",
    "for",
    "from",
    "in",
    "is",
    "it",
    "must",
    "of",
    "or",
    "should",
    "that",
    "the",
    "to",
    "what",
    "when",
    "where",
    "with",
}


def parse_model_generation(raw_output: str) -> ModelGeneration:
    try:
        payload: Any = json.loads(raw_output)
        return ModelGeneration.model_validate(payload)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise GenerationValidationError("malformed_model_output") from exc


def build_citations(citation_chunk_ids: Sequence[str], evidence: Sequence[RetrievalResult]) -> list[Citation]:
    evidence_by_id = {result.chunk_id: result.chunk for result in evidence}
    citations: list[Citation] = []
    seen: set[str] = set()

    for chunk_id in citation_chunk_ids:
        if chunk_id in seen:
            continue
        if chunk_id not in evidence_by_id:
            raise GenerationValidationError(f"unknown_citation:{chunk_id}")

        chunk = evidence_by_id[chunk_id]
        citations.append(
            Citation(
                chunk_id=chunk.chunk_id,
                source_filename=chunk.source_filename,
                page_numbers=chunk.page_numbers,
                section_path=chunk.section_path,
            )
        )
        seen.add(chunk_id)

    return citations


def answer_is_supported(
    answer: str,
    cited_chunk_ids: Sequence[str],
    evidence: Sequence[RetrievalResult],
    *,
    min_token_overlap: float = 0.65,
) -> bool:
    if not answer.strip() or not cited_chunk_ids:
        return False

    cited_evidence = " ".join(
        chunk_to_index_text(result.chunk)
        for result in evidence
        if result.chunk_id in set(cited_chunk_ids)
    )
    if not cited_evidence.strip():
        return False

    answer_tokens = _material_tokens(answer)
    if not answer_tokens:
        return False

    evidence_tokens = set(tokenize(cited_evidence))
    answer_numbers = set(re.findall(r"\d+(?:\.\d+)?", answer.lower()))
    evidence_numbers = set(re.findall(r"\d+(?:\.\d+)?", cited_evidence.lower()))
    if not answer_numbers <= evidence_numbers:
        return False

    supported = sum(1 for token in answer_tokens if token in evidence_tokens)
    return supported / len(answer_tokens) >= min_token_overlap


def _material_tokens(text: str) -> list[str]:
    return [
        token
        for token in tokenize(text)
        if token not in STOPWORDS and len(token) > 1
    ]
