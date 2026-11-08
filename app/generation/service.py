from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, fields
from typing import Protocol

from app.generation.authority import DocumentAuthorityCatalog
from app.generation.comparison import comparison_conflict, construct_comparison_answer, expand_comparison_sections, resolve_version_comparison
from app.generation.intent import detect_query_intent
from app.generation.relevance import topic_alignment
from app.generation.coverage import complete_selection
from app.generation.conflicts import analyze_conflicts
from app.generation.grounding import (
    GenerationValidationError,
    assess_grounding,
    build_citations,
    parse_model_generation,
)
from app.generation.models import GenerationMode, GroundedAnswer
from app.generation.extractive import construct_extractive_answer, select_evidence_ids
from app.generation.ollama import GenerationError
from app.generation.semantic import SemanticSupportScorer
from app.generation.evidence import StatementEvidenceSelector
from app.generation.repair import plan_repair, rewrite_preserves_coverage, select_repair_evidence
from app.ingestion import DocumentChunk
from app.generation.prompting import (
    build_citation_repair_prompt,
    build_grounded_prompt,
    build_extractive_prompt,
)
from app.retrieval.models import RetrievalResult
from app.retrieval.neighbors import ContextualNeighborExpander


class LocalGenerator(Protocol):
    def generate(self, prompt: str) -> str:
        ...


@dataclass
class GenerationDiagnostics:
    """Call-local controlled fields only; no model or document text."""
    repair_attempted: bool = False
    repair_type: str = "none"
    repair_eligibility_reason: str = "not_applicable"
    initial_grounding_reason: str = "not_applicable"
    final_grounding_reason: str = "not_applicable"
    generation_calls: int = 0
    evidence_selection_seconds: float = 0.0
    evidence_candidate_count: int = 0
    evidence_selected_count: int = 0
    evidence_excluded_count: int = 0
    selected_chunk_ids: tuple[str, ...] = ()
    seed_chunk_ids: tuple[str, ...] = ()
    expanded_chunk_ids: tuple[str, ...] = ()
    neighbor_added_count: int = 0
    neighbor_skipped_boilerplate_count: int = 0
    neighbor_skipped_boundary_count: int = 0
    neighbor_skipped_metadata_count: int = 0
    deduplicated_count: int = 0
    neighbor_expansion_seconds: float = 0.0
    deduplicated_statement_count: int = 0
    final_selected_unit_ids: tuple[str, ...] = ()


class GroundedGenerationService:
    def __init__(
        self,
        generator: LocalGenerator,
        *,
        min_evidence_count: int = 1,
        min_token_overlap: float = 0.65,
        authority_chunks: Sequence[DocumentChunk] = (),
        semantic_scorer: SemanticSupportScorer | None = None,
        min_semantic_score: float | None = None,
        evidence_selector: StatementEvidenceSelector | None = None,
        generation_mode: GenerationMode = "extractive",
        neighbor_expander: ContextualNeighborExpander | None = None,
        evidence_mode: str = "selector",
        full_context_packer=None,
    ) -> None:
        if evidence_mode not in {"selector", "full_context"}:
            raise ValueError("Invalid evidence mode.")
        if evidence_mode == "full_context" and (full_context_packer is None or generation_mode != "extractive"):
            raise ValueError("Full-context mode requires an explicit token-budget packer and extractive generation.")
        self.evidence_mode = evidence_mode
        self.full_context_packer = full_context_packer
        if generation_mode not in {"extractive", "freeform"}:
            raise ValueError("Invalid generation mode.")
        self.generation_mode = generation_mode
        self.generator = generator
        self.min_evidence_count = min_evidence_count
        self.min_token_overlap = min_token_overlap
        self.authority_catalog = DocumentAuthorityCatalog(authority_chunks)
        if min_semantic_score is not None and not 0 < min_semantic_score <= 1:
            raise ValueError("Semantic threshold must be in (0, 1].")
        self.semantic_scorer = semantic_scorer if generation_mode == "freeform" else None
        self.min_semantic_score = min_semantic_score if generation_mode == "freeform" else None
        self.evidence_selector = evidence_selector
        self.neighbor_expander = neighbor_expander

    def answer(
        self,
        question: str,
        evidence: Sequence[RetrievalResult],
        *,
        authority_catalog: DocumentAuthorityCatalog | None = None,
        semantic_scorer: SemanticSupportScorer | None = None,
        diagnostics: GenerationDiagnostics | None = None,
        evidence_selector: StatementEvidenceSelector | None = None,
        neighbor_expander: ContextualNeighborExpander | None = None,
    ) -> GroundedAnswer:
        trace = GenerationDiagnostics()
        try:
            result = self._answer(question, evidence, authority_catalog=authority_catalog,
                                  semantic_scorer=semantic_scorer, trace=trace,
                                  evidence_selector=evidence_selector or self.evidence_selector,
                                  neighbor_expander=neighbor_expander or self.neighbor_expander)
        except GenerationError:
            trace.final_grounding_reason = "generation_failed"
            if diagnostics is not None:
                for field in fields(trace):
                    setattr(diagnostics, field.name, getattr(trace, field.name))
            raise
        if trace.final_grounding_reason == "not_applicable":
            if result.status == "conflict":
                trace.final_grounding_reason = "conflict"
            elif result.reason in {"empty_question", "insufficient_evidence", "empty_answer", "malformed_model_output"}:
                trace.final_grounding_reason = result.reason
            elif result.reason.startswith("unknown_citation:"):
                trace.final_grounding_reason = "invalid_citation"
            else:
                trace.final_grounding_reason = "model_refused" if result.status == "refused" else "supported"
        if diagnostics is not None:
            for field in fields(trace):
                setattr(diagnostics, field.name, getattr(trace, field.name))
        return result

    def _generate(self, prompt: str, trace: GenerationDiagnostics) -> str:
        if trace.generation_calls >= 2:
            raise RuntimeError("generation_call_limit")
        trace.generation_calls += 1
        try:
            output = self.generator.generate(prompt)
            if not isinstance(output, str) or not output.strip():
                raise GenerationError("malformed_model_output")
            return output
        except GenerationError:
            raise
        except Exception as exc:
            raise GenerationError("generation_failed") from exc

    def _answer(
        self,
        question: str,
        evidence: Sequence[RetrievalResult],
        *,
        authority_catalog: DocumentAuthorityCatalog | None,
        semantic_scorer: SemanticSupportScorer | None,
        trace: GenerationDiagnostics,
        evidence_selector: StatementEvidenceSelector | None,
        neighbor_expander: ContextualNeighborExpander | None,
    ) -> GroundedAnswer:
        if not question.strip():
            return _refusal("empty_question")

        if len(evidence) < self.min_evidence_count:
            return _refusal("insufficient_evidence")

        catalog = authority_catalog or self.authority_catalog
        comparison = self.generation_mode == "extractive" and detect_query_intent(question).comparison
        authority = resolve_version_comparison(question, evidence, catalog) if comparison else catalog.resolve(question, evidence)
        if authority.status == "conflict":
            return GroundedAnswer(
                status="conflict",
                answer="Document authority could not be established deterministically.",
                citations=build_citations(authority.conflict_ids, evidence),
                reason=authority.reason,
            )
        generation_evidence = authority.evidence
        if not generation_evidence:
            return _refusal("insufficient_comparison_evidence" if comparison else "insufficient_evidence")
        if comparison and evidence_selector is not None:
            generation_evidence = expand_comparison_sections(question, authority, catalog,
                excluded_chunk_ids=getattr(evidence_selector, "excluded_chunk_ids", ()))
        required_scopes = {item.chunk.metadata["comparison_scope"] for item in generation_evidence} if comparison else set()
        scope_families = {item.chunk.metadata["comparison_scope"]: item.chunk.metadata["comparison_family"]
                          for item in generation_evidence} if comparison else {}
        # Generic single-version neighbor expansion is unchanged.
        if neighbor_expander is not None and not comparison:
            expansion = neighbor_expander.expand(question, generation_evidence, catalog)
            generation_evidence = expansion.evidence
            details = expansion.diagnostics
            trace.seed_chunk_ids, trace.expanded_chunk_ids = details.seed_chunk_ids, details.expanded_chunk_ids
            trace.neighbor_added_count = details.neighbor_added_count
            trace.neighbor_skipped_boilerplate_count = details.neighbor_skipped_boilerplate_count
            trace.neighbor_skipped_boundary_count = details.neighbor_skipped_boundary_count
            trace.neighbor_skipped_metadata_count = details.neighbor_skipped_metadata_count
            trace.deduplicated_count = details.deduplicated_count
            trace.neighbor_expansion_seconds = details.expansion_seconds
            if not generation_evidence:
                return _refusal("insufficient_evidence")
        conflict = comparison_conflict(question, generation_evidence) if comparison else analyze_conflicts(question, generation_evidence, resolve_authority=False)

        if conflict and conflict.status == "conflict":
            try:
                citations = build_citations(
                    conflict.chunk_ids,
                    generation_evidence,
                )
            except GenerationValidationError:
                citations = []

            return GroundedAnswer(
                status="conflict",
                answer=(
                    "The supplied evidence contains unresolved "
                    "conflicting policy values."
                ),
                citations=citations,
                reason=conflict.reason,
            )

        if conflict and conflict.status == "superseded":
            allowed_ids = set(conflict.chunk_ids)

            generation_evidence = [
                result
                for result in generation_evidence
                if result.chunk_id in allowed_ids
            ]

        pack = None
        if evidence_selector is not None:
            # Resolve/filter the full candidate pool before any relevance selection.
            authoritative = generation_evidence if comparison else select_repair_evidence(question, generation_evidence, catalog)
            try:
                packer = self.full_context_packer if self.evidence_mode == "full_context" else evidence_selector
                pack = packer.select(question, authoritative, deduplicate_statements=True) if neighbor_expander is not None else packer.select(question, authoritative)
            except Exception:
                trace.final_grounding_reason = "evidence_selection_failed"
                return _refusal("evidence_selection_failed")
            trace.evidence_selection_seconds = pack.selection_seconds
            trace.evidence_candidate_count = pack.candidate_count
            trace.evidence_selected_count = len(pack.units)
            trace.evidence_excluded_count = pack.excluded_count
            trace.deduplicated_statement_count = pack.deduplicated_statement_count
            generation_evidence = list(pack.evidence)
            if not generation_evidence:
                return _refusal("insufficient_evidence")
        trace.selected_chunk_ids = tuple(result.chunk_id for result in generation_evidence)

        if self.generation_mode == "extractive":
            if pack is None or not 1 <= len(pack.units) <= (256 if self.evidence_mode == "full_context" else 8):
                trace.final_grounding_reason = "evidence_selection_required"
                return _refusal("evidence_selection_required")
            try:
                # The selector's plan owns requirements and representative IDs all
                # the way through prompt mapping and deterministic completion.
                raw_output = self._generate(build_extractive_prompt(question, pack.units,
                    coverage_groups=pack.coverage_groups, coverage_plan=pack.coverage_plan), trace)
                if self.evidence_mode == "full_context":
                    from app.generation.full_context import FullContextDecision
                    selected = select_evidence_ids(raw_output, pack.units, coverage_plan=pack.coverage_plan,
                                                   decision_schema=FullContextDecision)
                else:
                    selected = select_evidence_ids(raw_output, pack.units, coverage_plan=pack.coverage_plan)
                # Only the model-selected units can establish topic representation;
                # unselected candidates and completeness must not rescue a mismatch.
                if selected and topic_alignment(question, selected) is False:
                    trace.final_grounding_reason = "topic_anchor_mismatch"
                    return _refusal("topic_anchor_mismatch")
                if selected and not evidence_selector.selection_is_relevant(question, selected, pack):
                    trace.final_grounding_reason = "irrelevant_evidence_selection"
                    return _refusal("irrelevant_evidence_selection")
                if self.evidence_mode != "full_context":
                    selected = complete_selection(selected, pack, is_relevant=lambda units:
                        evidence_selector.selection_is_relevant(question, units, pack))
                if selected and not evidence_selector.selection_answers_question(question, selected, pack):
                    trace.final_grounding_reason = "insufficient_question_support"
                    return _refusal("insufficient_question_support")
                trace.final_selected_unit_ids = tuple(unit.unit_id for unit in selected)
                if comparison:
                    result = construct_comparison_answer(selected, generation_evidence,
                        min_token_overlap=self.min_token_overlap, required_scopes=required_scopes,
                        scope_families=scope_families)
                else:
                    result = construct_extractive_answer(
                        selected, generation_evidence, min_token_overlap=self.min_token_overlap,
                        reason=authority.reason if authority.status == "selected" else "supported",
                    )
            except GenerationValidationError as exc:
                if str(exc) == "malformed_model_output":
                    raise GenerationError("malformed_model_output") from exc
                trace.final_grounding_reason = str(exc)
                return _refusal(str(exc))
            except GenerationError:
                raise
            trace.initial_grounding_reason = "supported" if result.status == "answered" else "model_refused"
            trace.final_grounding_reason = trace.initial_grounding_reason
            return result

        prompt = build_grounded_prompt(
            question,
            generation_evidence,
        )

        try:
            raw_output = self._generate(prompt, trace)

            model_generation = parse_model_generation(
                raw_output
            )

            citations = build_citations(
                model_generation.citation_chunk_ids,
                generation_evidence,
            )

        except GenerationValidationError as exc:
            if str(exc) == "malformed_model_output":
                raise GenerationError("malformed_model_output") from exc
            return _refusal(str(exc))

        if model_generation.status == "refused":
            return GroundedAnswer(
                status="refused",
                answer=None,
                citations=[],
                reason=(
                    model_generation.reason
                    or "model_refused"
                ),
            )

        if model_generation.status == "conflict":
            return GroundedAnswer(
                status="conflict",
                answer=model_generation.answer,
                citations=citations,
                reason=(
                    model_generation.reason
                    or "model_reported_conflict"
                ),
            )

        if not model_generation.answer:
            return _refusal("empty_answer")

        assessment = assess_grounding(
            model_generation.answer,
            model_generation.citation_chunk_ids,
            generation_evidence,
            min_token_overlap=self.min_token_overlap,
            semantic_scorer=semantic_scorer or self.semantic_scorer,
            min_semantic_score=self.min_semantic_score,
        )
        trace.initial_grounding_reason = assessment.reason
        trace.final_grounding_reason = assessment.reason

        if not assessment.supported:
            repair_evidence = select_repair_evidence(question, generation_evidence, catalog)
            # A removed candidate cannot justify citation repair through a cached assessment.
            repair_assessment = assess_grounding(
                model_generation.answer, [chunk_id for chunk_id in model_generation.citation_chunk_ids if chunk_id in {item.chunk_id for item in repair_evidence}],
                repair_evidence, min_token_overlap=self.min_token_overlap,
                semantic_scorer=semantic_scorer or self.semantic_scorer, min_semantic_score=self.min_semantic_score,
            ) if len(repair_evidence) != len(generation_evidence) else assessment
            repair = plan_repair(model_generation.answer, repair_evidence, repair_assessment)
            trace.repair_eligibility_reason = repair.reason
            if not repair.eligible:
                return _refusal("unsupported_answer")
            trace.repair_attempted = True
            trace.repair_type = repair.repair_type
            repair_prompt = build_citation_repair_prompt(
                question,
                repair_evidence,
                previous_answer=model_generation.answer,
                repair_type=repair.repair_type,
                candidate_chunk_ids=repair.candidate_chunk_ids,
            )

            try:
                repair_raw_output = self._generate(repair_prompt, trace)

                repaired_generation = parse_model_generation(
                    repair_raw_output
                )

                repaired_citations = build_citations(
                    repaired_generation.citation_chunk_ids,
                    repair_evidence,
                )

            except GenerationValidationError as exc:
                if str(exc) == "malformed_model_output":
                    raise GenerationError("malformed_model_output") from exc
                trace.final_grounding_reason = "invalid_citation" if str(exc).startswith("unknown_citation:") else "malformed_model_output"
                return _refusal(
                    "unsupported_answer"
                )

            if repaired_generation.status == "refused":
                trace.final_grounding_reason = "model_refused"
                return GroundedAnswer(
                    status="refused",
                    answer=None,
                    citations=[],
                    reason=(
                        repaired_generation.reason
                        or "citation_repair_refused"
                    ),
                )

            if repaired_generation.status == "conflict":
                trace.final_grounding_reason = "conflict"
                return _refusal("unsupported_answer")

            if not repaired_generation.answer:
                trace.final_grounding_reason = "empty_answer"
                return _refusal(
                    "unsupported_answer"
                )

            repaired_supported = assess_grounding(
                repaired_generation.answer,
                repaired_generation.citation_chunk_ids,
                generation_evidence,
                min_token_overlap=self.min_token_overlap,
                semantic_scorer=semantic_scorer or self.semantic_scorer,
                min_semantic_score=self.min_semantic_score,
            )
            trace.final_grounding_reason = repaired_supported.reason

            if not repaired_supported.supported:
                return _refusal(
                    "unsupported_answer"
                )
            if not rewrite_preserves_coverage(model_generation.answer, repaired_generation.answer, repair, repaired_supported):
                trace.final_grounding_reason = "repair_coverage_mismatch"
                return _refusal("unsupported_answer")

            model_generation = repaired_generation
            citations = repaired_citations

        return GroundedAnswer(
            status="answered",
            answer=model_generation.answer,
            citations=citations,
            reason=(
                authority.reason
                if authority.status == "selected"
                else conflict.reason
                if conflict
                and conflict.status == "superseded"
                else "supported"
            ),
        )


def _refusal(
    reason: str,
) -> GroundedAnswer:
    return GroundedAnswer(
        status="refused",
        answer=None,
        citations=[],
        reason=reason,
    )
