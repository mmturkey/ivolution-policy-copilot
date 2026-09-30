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

NEGATION_PATTERN = re.compile(r"\b(?:not|no|never|cannot)\b")
CONTRACTION_PATTERNS = (
    (re.compile(r"\bdon['\u2019]t\b"), "do not"),
    (re.compile(r"\bdoesn['\u2019]t\b"), "does not"),
    (re.compile(r"\bcan['\u2019]t\b"), "cannot"),
    (re.compile(r"\bisn['\u2019]t\b"), "is not"),
    (re.compile(r"\baren['\u2019]t\b"), "are not"),
)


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

    if not _has_compatible_polarity(answer, cited_evidence, min_token_overlap):
        return False

    supported = sum(1 for token in answer_tokens if token in evidence_tokens)
    return supported / len(answer_tokens) >= min_token_overlap


def _material_tokens(text: str) -> list[str]:
    return [
        token
        for token in tokenize(text)
        if token not in STOPWORDS and len(token) > 1
    ]


def _has_compatible_polarity(
    answer: str,
    evidence: str,
    min_token_overlap: float,
) -> bool:
    """Apply a lightweight negation guard; this is not semantic entailment."""
    answer_statements = _statement_polarities(answer)
    evidence_statements = _statement_polarities(evidence)

    for answer_tokens, answer_is_negated in answer_statements:
        candidates = [
            evidence_is_negated
            for evidence_tokens, evidence_is_negated in evidence_statements
            if _token_overlap(answer_tokens, evidence_tokens) >= min_token_overlap
        ]
        if candidates and answer_is_negated not in candidates:
            return False

    return True


def _statement_polarities(text: str) -> list[tuple[set[str], bool]]:
    normalized = _normalize_negation(text)
    statements: list[tuple[set[str], bool]] = []

    for statement in re.split(r"[.!?;\n]+", normalized):
        tokens = {
            token
            for token in _material_tokens(statement)
            if token not in {"not", "no", "never", "cannot"}
        }
        if tokens:
            statements.append((tokens, bool(NEGATION_PATTERN.search(statement))))

    return statements


def _normalize_negation(text: str) -> str:
    normalized = text.lower()
    for pattern, replacement in CONTRACTION_PATTERNS:
        normalized = pattern.sub(replacement, normalized)
    return re.sub(r"\bnot\s+only\b", "only", normalized)


def _token_overlap(answer_tokens: set[str], evidence_tokens: set[str]) -> float:
    if not answer_tokens:
        return 0.0
    return len(answer_tokens & evidence_tokens) / len(answer_tokens)
