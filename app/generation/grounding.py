from __future__ import annotations

import json
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.generation.models import Citation, ModelGeneration
from app.generation.semantic import SemanticSupportScorer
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
    semantic_scorer: SemanticSupportScorer | None = None,
    min_semantic_score: float | None = None,
) -> bool:
    return assess_grounding(
        answer, cited_chunk_ids, evidence, min_token_overlap=min_token_overlap,
        semantic_scorer=semantic_scorer, min_semantic_score=min_semantic_score,
    ).supported


@dataclass(frozen=True)
class ClaimAssessment:
    supported: bool
    reason: str
    supporting_chunk_ids: tuple[str, ...] = ()
    support_path: str = "none"


@dataclass(frozen=True)
class GroundingAssessment:
    supported: bool
    reason: str
    claims: tuple[ClaimAssessment, ...] = ()
    repairable: bool = False


def assess_grounding(
    answer: str,
    cited_chunk_ids: Sequence[str],
    evidence: Sequence[RetrievalResult],
    *,
    min_token_overlap: float = 0.65,
    semantic_scorer: SemanticSupportScorer | None = None,
    min_semantic_score: float | None = None,
) -> GroundingAssessment:
    """Check each statement locally; neither support path proves entailment."""
    if not 0 < min_token_overlap <= 1:
        raise ValueError("Overlap must be in (0, 1].")
    if min_semantic_score is not None and not 0 < min_semantic_score <= 1:
        raise ValueError("Semantic threshold must be in (0, 1].")
    claims = _split_claims(answer)
    if not claims:
        return GroundingAssessment(False, "empty_answer")
    cited_ids = set(cited_chunk_ids)
    if not cited_ids <= {result.chunk_id for result in evidence}:
        return GroundingAssessment(False, "invalid_citation")
    cited = [result for result in evidence if result.chunk_id in cited_ids]
    assessments = tuple(_assess_claim(claim, cited, min_token_overlap, semantic_scorer, min_semantic_score) for claim in claims)
    if all(claim.supported for claim in assessments):
        return GroundingAssessment(True, "supported", assessments)
    # Repair is useful only when every unchanged claim has authoritative support.
    all_assessments = tuple(_assess_claim(claim, evidence, min_token_overlap, semantic_scorer, min_semantic_score) for claim in claims)
    repairable = all(claim.supported for claim in all_assessments)
    assessments = tuple(
        ClaimAssessment(False, "missing_citation_support", full.supporting_chunk_ids)
        if not cited.supported and full.supported else cited
        for cited, full in zip(assessments, all_assessments)
    )
    reason = "missing_citation_support" if repairable else next(
        claim.reason for claim in all_assessments if not claim.supported
    )
    return GroundingAssessment(False, reason, assessments, repairable)


def _split_claims(text: str) -> list[str]:
    normalized = _normalize_negation(text)
    # Preserve decimal points. Split independent modal/subject clauses as well.
    pieces = re.split(r"[!?;\n]+|(?<!\d)\.(?!\d)|\.(?=\s+[A-Z])", normalized)
    claims = []
    for piece in pieces:
        claims.extend(
            part.strip() for part in re.split(
                r"\s+(?:and|but)\s+(?=(?:employees?|staff|personal|travel|it|they|may|must|can|cannot|should)\b)", piece
            ) if _claim_tokens(part)
        )
    return claims


def _claim_tokens(text: str) -> set[str]:
    # Small morphology normalization, not a learned relevance/entailment model.
    forms = {"reimbursed": "reimburse", "reimbursement": "reimburse", "receives": "receive", "grants": "receive", "granted": "receive"}
    ignored = {"not", "no", "never", "cannot", "employees", "employee", "current", "policy", "has", "days"}
    return {forms.get(token, token) for token in _material_tokens(text) if token not in ignored}


def _numbers(text: str) -> set[str]:
    return {number.replace(",", "") for number in re.findall(
        r"(?<![a-z0-9])[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?", text
    )}


def _values_match(claim: str, statement: str) -> bool:
    dates = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", claim))
    evidence_dates = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", statement))
    # Keep common measurement/currency units coupled to their numeric value.
    pattern = r"\b(\d+(?:\.\d+)?)\s*(?:(?:annual leave|unused leave)\s+)?(usd|eur|egp|nm|mm|cm|kg|volts?|amps?|minutes?|hours?|days?)(?:\b)|\b(\d+(?:\.\d+)?)\s*(%)"
    def values(text: str) -> set[tuple[str, str]]:
        return {(number or percent, unit or sign) for number, unit, percent, sign in re.findall(pattern, text)}
    claim_values = values(claim)
    evidence_values = values(statement)
    return _numbers(claim) <= _numbers(statement) and dates <= evidence_dates and claim_values <= evidence_values


def _assess_claim(claim, evidence, threshold, semantic_scorer=None, min_semantic_score=None) -> ClaimAssessment:
    return _evaluate_claim(claim, evidence, threshold, semantic_scorer, min_semantic_score)[0]


def _evaluate_claim(claim, evidence, threshold, semantic_scorer=None, min_semantic_score=None):
    """Select relevant statements first, then apply hard gates on those statements."""
    tokens = _claim_tokens(claim)
    candidates = []
    for result in evidence:
        for statement in _split_claims(chunk_to_index_text(result.chunk)):
            overlap = _token_overlap(tokens, _claim_tokens(statement))
            candidates.append((overlap, statement, result.chunk_id))
    if not candidates:
        return ClaimAssessment(False, "insufficient_claim_support"), [], None, False
    best_overlap = max(candidate[0] for candidate in candidates)
    best = [candidate for candidate in candidates if candidate[0] == best_overlap]
    if best_overlap >= threshold:
        # A semantic fallback must never rescue a failed strong lexical hard gate.
        return _gate_candidates(claim, best, "lexical"), best, None, False
    if semantic_scorer is None or min_semantic_score is None:
        return ClaimAssessment(False, "insufficient_claim_support"), best, None, False
    try:
        scores = list(semantic_scorer.score(claim, [candidate[1] for candidate in candidates]))
        if len(scores) != len(candidates) or any(not math.isfinite(score) or not -1 <= score <= 1 for score in scores):
            raise ValueError("Invalid semantic scores.")
    except Exception:
        # Fail closed without exposing scorer errors that could contain source text.
        return ClaimAssessment(False, "semantic_unavailable"), best, None, False
    score = max(scores)
    semantic_best = [candidate for candidate, value in zip(candidates, scores) if abs(value - score) <= 1e-8]
    passed = score >= min_semantic_score
    if not passed:
        return ClaimAssessment(False, "insufficient_claim_support"), semantic_best, score, False
    return _gate_candidates(claim, semantic_best, "semantic"), semantic_best, score, True


def _gate_candidates(claim, best, path) -> ClaimAssessment:
    negated = bool(NEGATION_PATTERN.search(claim))
    # A less relevant same-polarity fragment must not mask a direct contradiction.
    if any(bool(NEGATION_PATTERN.search(statement)) != negated for _, statement, _ in best):
        return ClaimAssessment(False, "polarity_mismatch")
    if path == "semantic" and any(not _values_match(claim, statement) for _, statement, _ in best):
        return ClaimAssessment(False, "numeric_mismatch")
    supporting = tuple(sorted({chunk_id for _, statement, chunk_id in best if
        bool(NEGATION_PATTERN.search(statement)) == negated and _values_match(claim, statement)
    }))
    if not supporting:
        return ClaimAssessment(False, "numeric_mismatch")
    return ClaimAssessment(True, "supported", supporting, path)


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


@dataclass(frozen=True)
class EvidenceSupportDiagnostic:
    """Text-free inspection of selected support candidates; never an acceptance rule."""
    lexical_score: float | None
    lexical_pass: bool
    numeric_consistent: bool | None
    date_unit_consistent: bool | None
    value_consistent: bool | None
    polarity_consistent: bool | None
    best_evidence_chunk_id: str | None
    best_supporting_chunk_id: str | None
    best_candidate_count: int
    supported: bool
    reason: str
    semantic_score: float | None = None
    semantic_pass: bool = False
    support_path: str = "none"


@dataclass(frozen=True)
class ClaimGroundingDiagnostic:
    claim_index: int
    support_reason: str
    citation_support: bool
    support_exists_elsewhere: bool
    repair_eligible: bool
    cited: EvidenceSupportDiagnostic
    authoritative: EvidenceSupportDiagnostic


def diagnose_claim_grounding(
    answer: str,
    cited_chunk_ids: Sequence[str],
    evidence: Sequence[RetrievalResult],
    *,
    min_token_overlap: float = 0.65,
    semantic_scorer: SemanticSupportScorer | None = None,
    min_semantic_score: float | None = None,
) -> tuple[ClaimGroundingDiagnostic, ...]:
    """Observe the same injected support rules used by the production service."""
    assessment = assess_grounding(
        answer, cited_chunk_ids, evidence, min_token_overlap=min_token_overlap,
        semantic_scorer=semantic_scorer, min_semantic_score=min_semantic_score,
    )
    cited_ids = set(cited_chunk_ids)
    invalid_citation = not cited_ids <= {result.chunk_id for result in evidence}
    cited = [result for result in evidence if result.chunk_id in cited_ids]
    elsewhere = [result for result in evidence if result.chunk_id not in cited_ids]
    diagnostics = []
    for index, claim in enumerate(_split_claims(answer), 1):
        cited_diagnostic = _diagnose_evidence_support(claim, cited, min_token_overlap, semantic_scorer, min_semantic_score)
        authoritative = _diagnose_evidence_support(claim, evidence, min_token_overlap, semantic_scorer, min_semantic_score)
        if invalid_citation:
            reason = "invalid_citation"
        elif cited_diagnostic.supported:
            reason = "supported"
        elif authoritative.supported:
            reason = "missing_citation_support"
        else:
            reason = authoritative.reason
        diagnostics.append(ClaimGroundingDiagnostic(
            claim_index=index,
            support_reason=reason,
            citation_support=cited_diagnostic.supported and not invalid_citation,
            support_exists_elsewhere=_assess_claim(claim, elsewhere, min_token_overlap, semantic_scorer, min_semantic_score).supported,
            repair_eligible=assessment.repairable,
            cited=cited_diagnostic,
            authoritative=authoritative,
        ))
    return tuple(diagnostics)


def _diagnose_evidence_support(claim, evidence, threshold, semantic_scorer=None, min_semantic_score=None) -> EvidenceSupportDiagnostic:
    candidates = [
        (_token_overlap(_claim_tokens(claim), _claim_tokens(statement)), statement, result.chunk_id)
        for result in evidence
        for statement in _split_claims(chunk_to_index_text(result.chunk))
    ]
    assessment, selected, semantic_score, semantic_pass = _evaluate_claim(claim, evidence, threshold, semantic_scorer, min_semantic_score)
    if not candidates:
        return EvidenceSupportDiagnostic(None, False, None, None, None, None, None, None, 0, assessment.supported, assessment.reason)
    score = max(candidate[0] for candidate in candidates)
    best = selected
    # Mirror production tie handling: every equally best polarity must agree,
    # and at least one of those same statements must pass all hard value checks.
    numeric = any(_numbers(claim) <= _numbers(statement) for _, statement, _ in best)
    date_unit = any(_diagnostic_date_unit_match(claim, statement) for _, statement, _ in best)
    polarity = all(bool(NEGATION_PATTERN.search(statement)) == bool(NEGATION_PATTERN.search(claim)) for _, statement, _ in best)
    return EvidenceSupportDiagnostic(
        lexical_score=score,
        lexical_pass=score >= threshold,
        numeric_consistent=numeric,
        date_unit_consistent=date_unit,
        value_consistent=any(_values_match(claim, statement) for _, statement, _ in best),
        polarity_consistent=polarity,
        best_evidence_chunk_id=min(candidate[2] for candidate in best),
        best_supporting_chunk_id=min(assessment.supporting_chunk_ids) if assessment.supporting_chunk_ids else None,
        best_candidate_count=len(best),
        supported=assessment.supported,
        reason=assessment.reason,
        semantic_score=semantic_score,
        semantic_pass=semantic_pass,
        support_path=assessment.support_path,
    )


def _diagnostic_date_unit_match(claim: str, statement: str) -> bool:
    # Diagnostic-only separation of the date/unit part of _values_match().
    dates = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", claim))
    evidence_dates = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", statement))
    pattern = r"\b(\d+(?:\.\d+)?)\s*(?:(?:annual leave|unused leave)\s+)?(usd|eur|egp|nm|mm|cm|kg|volts?|amps?|minutes?|hours?|days?)(?:\b)|\b(\d+(?:\.\d+)?)\s*(%)"
    def values(text):
        return {(number or percent, unit or sign) for number, unit, percent, sign in re.findall(pattern, text)}
    return dates <= evidence_dates and values(claim) <= values(statement)
