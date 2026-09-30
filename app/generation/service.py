from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.generation.conflicts import analyze_conflicts
from app.generation.grounding import (
    GenerationValidationError,
    answer_is_supported,
    build_citations,
    parse_model_generation,
)
from app.generation.models import GroundedAnswer
from app.generation.prompting import build_grounded_prompt
from app.retrieval.models import RetrievalResult


class LocalGenerator(Protocol):
    def generate(self, prompt: str) -> str:
        ...


class GroundedGenerationService:
    def __init__(
        self,
        generator: LocalGenerator,
        *,
        min_evidence_count: int = 1,
        min_token_overlap: float = 0.65,
    ) -> None:
        self.generator = generator
        self.min_evidence_count = min_evidence_count
        self.min_token_overlap = min_token_overlap

    def answer(self, question: str, evidence: Sequence[RetrievalResult]) -> GroundedAnswer:
        if not question.strip():
            return _refusal("empty_question")
        if len(evidence) < self.min_evidence_count:
            return _refusal("insufficient_evidence")

        conflict = analyze_conflicts(question, evidence)
        generation_evidence = evidence
        if conflict and conflict.status == "conflict":
            try:
                citations = build_citations(conflict.chunk_ids, evidence)
            except GenerationValidationError:
                citations = []
            return GroundedAnswer(
                status="conflict",
                answer="The supplied evidence contains unresolved conflicting policy values.",
                citations=citations,
                reason=conflict.reason,
            )
        if conflict and conflict.status == "superseded":
            generation_evidence = [result for result in evidence if result.chunk_id in set(conflict.chunk_ids)]

        prompt = build_grounded_prompt(question, generation_evidence)
        try:
            raw_output = self.generator.generate(prompt)
            model_generation = parse_model_generation(raw_output)
            citations = build_citations(model_generation.citation_chunk_ids, generation_evidence)
        except GenerationValidationError as exc:
            return _refusal(str(exc))
        except Exception as exc:
            return _refusal(str(exc) or exc.__class__.__name__)

        if model_generation.status == "refused":
            return GroundedAnswer(
                status="refused",
                answer=None,
                citations=[],
                reason=model_generation.reason or "model_refused",
            )

        if model_generation.status == "conflict":
            return GroundedAnswer(
                status="conflict",
                answer=model_generation.answer,
                citations=citations,
                reason=model_generation.reason or "model_reported_conflict",
            )

        if not model_generation.answer:
            return _refusal("empty_answer")
        if not answer_is_supported(
            model_generation.answer,
            model_generation.citation_chunk_ids,
            generation_evidence,
            min_token_overlap=self.min_token_overlap,
        ):
            return _refusal("unsupported_answer")

        return GroundedAnswer(
            status="answered",
            answer=model_generation.answer,
            citations=citations,
            reason=conflict.reason if conflict and conflict.status == "superseded" else "supported",
        )


def _refusal(reason: str) -> GroundedAnswer:
    return GroundedAnswer(
        status="refused",
        answer=None,
        citations=[],
        reason=reason,
    )
