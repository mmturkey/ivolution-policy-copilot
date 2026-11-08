"""Strict ID selection and exact-source construction; no models or logging."""
from __future__ import annotations

from collections.abc import Sequence

from pydantic import ValidationError

from app.generation.evidence import EvidenceUnit
from app.generation.grounding import GenerationValidationError, assess_grounding, build_citations
from app.generation.models import EvidenceSelectionGeneration, GroundedAnswer
from app.retrieval.models import RetrievalResult


def select_evidence_ids(raw: str, units: Sequence[EvidenceUnit], *, coverage_plan=None, decision_schema=EvidenceSelectionGeneration) -> tuple[EvidenceUnit, ...]:
    """Validate the response; deduplicate and return units in evidence ranking order."""
    try:
        decision = decision_schema.model_validate_json(raw)
    except ValidationError:
        raise GenerationValidationError("malformed_model_output") from None
    ids = coverage_plan.evidence_ids(units) if coverage_plan is not None else {unit.unit_id: f"E{i}" for i, unit in enumerate(units, 1)}
    available = {ids[unit.unit_id]: unit for unit in units}
    selected = set(decision.evidence_ids)
    if not selected <= available.keys():
        raise GenerationValidationError("invalid_evidence_selection")
    return tuple(unit for evidence_id, unit in available.items() if evidence_id in selected)


def construct_extractive_answer(
    units: Sequence[EvidenceUnit],
    authoritative_evidence: Sequence[RetrievalResult],
    *,
    min_token_overlap: float = 0.65,
    reason: str = "supported",
) -> GroundedAnswer:
    """Check every unit against its own cited authoritative chunk, then the whole answer.

    The verifier is unchanged and neither semantic support path is supplied.
    The ordered internal statement mapping preserves traceability with deduped citations.
    """
    if not units:
        return GroundedAnswer(status="refused", reason="model_refused")
    by_id = {item.chunk_id: item for item in authoritative_evidence}
    for unit in units:
        origin = by_id.get(unit.chunk.chunk_id)
        if origin is None:
            raise GenerationValidationError("invalid_evidence_selection")
        assessment = assess_grounding(
            unit.text, [origin.chunk_id], [origin], min_token_overlap=min_token_overlap,
        )
        if not assessment.supported:
            raise GenerationValidationError(assessment.reason)
    answer = "\n".join(unit.text for unit in units)
    ids = [unit.chunk.chunk_id for unit in units]
    assessment = assess_grounding(answer, ids, authoritative_evidence, min_token_overlap=min_token_overlap)
    if not assessment.supported:
        raise GenerationValidationError(assessment.reason)
    return GroundedAnswer(
        status="answered", answer=answer, citations=build_citations(ids, authoritative_evidence),
        reason=reason, statement_chunk_ids=ids,
    )
