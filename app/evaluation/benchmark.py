from __future__ import annotations

import json
import math
import time
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol
from types import SimpleNamespace

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

from app.evaluation.ragas_eval import RagasEvaluationRecord
from app.generation.grounding import answer_is_supported
from app.generation.comparison import comparison_answer_is_supported
from app.generation.models import AnswerStatus, GroundedAnswer
from app.generation.service import GenerationDiagnostics, GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult


BenchmarkCategory = Literal[
    "factual",
    "paraphrase",
    "lexical",
    "table",
    "versioned",
    "conflict",
    "multi_chunk",
    "out_of_corpus",
]

FAILURE_TYPES = {
    "retrieval_error",
    "retrieval_miss",
    "partial_evidence",
    "wrong_version",
    "reranker_error",
    "false_refusal",
    "failed_refusal",
    "grounding_failure",
    "invalid_citation",
    "wrong_citation",
    "conflict_not_detected",
    "unexpected_conflict",
    "generation_error",
    "model_unavailable",
    "expected_term_miss",
}


class BenchmarkCase(BaseModel):
    id: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    category: BenchmarkCategory
    question: str = Field(min_length=1, max_length=4000)
    answerable: bool = True
    expected_status: AnswerStatus = "answered"
    reference_answer: str | None = None
    required_chunk_ids: list[str] = Field(default_factory=list)
    acceptable_chunk_ids: list[str] = Field(default_factory=list)
    expected_terms: list[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator(
        "question",
        "reference_answer",
        "notes",
        mode="before",
    )
    @classmethod
    def strip_text(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value

    @field_validator("required_chunk_ids", "acceptable_chunk_ids", "expected_terms")
    @classmethod
    def normalize_unique_values(cls, values: list[str]) -> list[str]:
        normalized = [value.strip() for value in values if value.strip()]
        if len(normalized) != len(set(normalized)):
            raise ValueError("Values must be unique.")
        return normalized

    @model_validator(mode="after")
    def validate_gold_labels(self) -> "BenchmarkCase":
        relevant = set(self.required_chunk_ids) | set(self.acceptable_chunk_ids)
        if self.answerable and not relevant:
            raise ValueError("Answerable cases require manually assigned gold chunk IDs.")
        if not self.answerable:
            if self.expected_status != "refused":
                raise ValueError("Unanswerable cases must expect refused status.")
            if relevant:
                raise ValueError("Unanswerable cases must not define gold chunk IDs.")
        if self.answerable and self.expected_status == "refused":
            raise ValueError("Answerable cases cannot expect refused status.")
        if self.expected_status == "conflict" and len(self.required_chunk_ids) < 2:
            raise ValueError("Conflict cases require at least two conflicting chunk IDs.")
        return self

    @property
    def relevant_chunk_ids(self) -> set[str]:
        return set(self.required_chunk_ids) | set(self.acceptable_chunk_ids)


class Searcher(Protocol):
    def search(self, query: str, *, top_k: int = 5) -> list[RetrievalResult]:
        ...


class GenerationService(Protocol):
    def answer(self, question: str, evidence: Sequence[RetrievalResult]) -> GroundedAnswer:
        ...


@dataclass(frozen=True)
class PipelineEvaluation:
    report: dict[str, Any]
    ragas_records: tuple[RagasEvaluationRecord, ...]


def load_benchmark_jsonl(path: str | Path) -> list[BenchmarkCase]:
    benchmark_path = Path(path).expanduser().resolve()
    if not benchmark_path.is_file():
        raise FileNotFoundError(f"Benchmark file does not exist: {benchmark_path}")

    cases: list[BenchmarkCase] = []
    seen_ids: set[str] = set()
    for line_number, raw_line in enumerate(
        benchmark_path.read_text(encoding="utf-8").splitlines(),
        start=1,
    ):
        if not raw_line.strip():
            continue
        try:
            payload = json.loads(raw_line)
            case = BenchmarkCase.model_validate(payload)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(f"Invalid benchmark record at line {line_number}.") from exc
        if case.id in seen_ids:
            raise ValueError(f"Duplicate benchmark ID at line {line_number}: {case.id}")
        seen_ids.add(case.id)
        cases.append(case)

    if not cases:
        raise ValueError("Benchmark file contains no records.")
    return cases


def load_document_chunks_jsonl(path: str | Path) -> list[DocumentChunk]:
    """Load locally ingested chunks without exposing record content in errors."""
    chunk_path = Path(path).expanduser().resolve()
    if not chunk_path.is_file():
        raise FileNotFoundError("Chunk JSONL file does not exist or is not readable.")

    chunks: list[DocumentChunk] = []
    seen_ids: set[str] = set()
    try:
        with chunk_path.open("r", encoding="utf-8") as chunk_file:
            for line_number, raw_line in enumerate(chunk_file, start=1):
                if not raw_line.strip():
                    continue
                try:
                    payload = json.loads(raw_line)
                    chunk = DocumentChunk.model_validate(payload)
                except (json.JSONDecodeError, ValidationError) as exc:
                    raise ValueError(
                        f"Invalid chunk record at line {line_number}."
                    ) from exc
                if chunk.chunk_id in seen_ids:
                    raise ValueError(f"Duplicate chunk ID at line {line_number}.")
                seen_ids.add(chunk.chunk_id)
                chunks.append(chunk)
    except (OSError, UnicodeError) as exc:
        raise ValueError("Chunk JSONL file could not be read as UTF-8 text.") from exc

    if not chunks:
        raise ValueError("Chunk JSONL file contains no records.")
    return chunks


def benchmark_composition(cases: Sequence[BenchmarkCase]) -> dict[str, Any]:
    categories = Counter(case.category for case in cases)
    return {
        "total_questions": len(cases),
        "answerable": sum(case.answerable for case in cases),
        "unanswerable": sum(not case.answerable for case in cases),
        "table_cases": categories["table"],
        "conflict_version_cases": categories["conflict"] + categories["versioned"],
        "multi_chunk_cases": categories["multi_chunk"],
        "categories": dict(sorted(categories.items())),
    }


def evaluate_retrieval(
    name: str,
    retriever: Searcher,
    cases: Sequence[BenchmarkCase],
    *,
    top_ks: Sequence[int] = (1, 3, 5),
) -> dict[str, Any]:
    ks = _validate_top_ks(top_ks)
    max_k = max(ks)
    case_results: list[dict[str, Any]] = []

    for case in cases:
        started = time.perf_counter()
        error_type = None
        try:
            results = retriever.search(case.question, top_k=max_k)
        except Exception as exc:
            results = []
            error_type = exc.__class__.__name__
        elapsed = time.perf_counter() - started
        retrieved_ids = [result.chunk_id for result in results]
        relevant = case.relevant_chunk_ids
        required = set(case.required_chunk_ids)
        hit_values = {f"hit@{k}": bool(set(retrieved_ids[:k]) & relevant) for k in ks}
        full_values = {
            f"full_evidence@{k}": bool(required) and required <= set(retrieved_ids[:k])
            for k in ks
        }
        reciprocal_rank = next(
            (1.0 / rank for rank, chunk_id in enumerate(retrieved_ids[:5], start=1) if chunk_id in relevant),
            0.0,
        )
        failure = "retrieval_error" if error_type else None
        if case.answerable and not error_type:
            failure = classify_retrieval_failure(case, retrieved_ids, k=min(5, max_k))

        case_results.append(
            {
                "case_id": case.id,
                "category": case.category,
                "answerable": case.answerable,
                "retrieved_chunk_ids": retrieved_ids,
                "hits": hit_values if case.answerable and not error_type else {},
                "full_evidence": full_values if case.answerable and required and not error_type else {},
                "reciprocal_rank": reciprocal_rank if case.answerable and not error_type else None,
                "reciprocal_rank_deep": next((1 / rank for rank, chunk_id in enumerate(retrieved_ids, 1) if chunk_id in relevant), 0.0) if case.answerable and not error_type else None,
                "latency_seconds": elapsed,
                "failure_type": failure,
                "error_type": error_type,
            }
        )

    answerable = [result for result in case_results if result["answerable"] and not result["error_type"]]
    required_cases = [
        result
        for result, case in zip(case_results, cases, strict=True)
        if case.answerable and case.required_chunk_ids and not result["error_type"]
    ]
    latencies = [result["latency_seconds"] for result in case_results]
    metrics: dict[str, Any] = {
        **{
            f"hit@{k}": _ratio(result["hits"][f"hit@{k}"] for result in answerable)
            for k in ks
        },
        **{
            f"full_evidence@{k}": _ratio(
                result["full_evidence"][f"full_evidence@{k}"] for result in required_cases
            )
            for k in ks
        },
        "mrr": _mean([result["reciprocal_rank"] for result in answerable]),
        "mean_latency_seconds": _mean(latencies),
        "p95_latency_seconds": _percentile(latencies, 0.95),
        "answerable_denominator": len(answerable),
        "full_evidence_denominator": len(required_cases),
    }
    if max_k > 5:
        metrics[f"mrr@{max_k}"] = _mean([result["reciprocal_rank_deep"] for result in answerable])
    return {
        "status": "incomplete" if any(result["error_type"] for result in case_results) else "completed",
        "infrastructure_errors": sum(bool(result["error_type"]) for result in case_results),
        "configuration": name,
        "metrics": metrics,
        "categories": _retrieval_categories(case_results, cases, ks),
        "failures": _failure_counts(case_results),
        "cases": case_results,
    }


def evaluate_pipeline(
    name: str,
    retriever: Searcher,
    generation_service: GenerationService,
    cases: Sequence[BenchmarkCase],
    *,
    top_k: int = 5,
) -> PipelineEvaluation:
    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    case_results: list[dict[str, Any]] = []
    ragas_records: list[RagasEvaluationRecord] = []
    for case in cases:
        total_started = time.perf_counter()
        retrieval_started = time.perf_counter()
        try:
            evidence = retriever.search(case.question, top_k=top_k)
            retrieval_error = None
        except Exception as exc:
            evidence = []
            retrieval_error = exc.__class__.__name__
        retrieval_latency = time.perf_counter() - retrieval_started

        if retrieval_error:
            case_results.append(_retrieval_error_case_result(
                case, retrieval_error, retrieval_latency, time.perf_counter() - total_started,
            ))
            continue

        generation_started = time.perf_counter()
        trace = GenerationDiagnostics()
        try:
            if isinstance(generation_service, GroundedGenerationService):
                answer = generation_service.answer(case.question, evidence, diagnostics=trace)
            else:
                answer = generation_service.answer(case.question, evidence)
            generation_error = None
        except Exception as exc:
            answer = SimpleNamespace(status="error", answer=None, citations=[], reason="generation_error")
            generation_error = exc.__class__.__name__
        generation_latency = time.perf_counter() - generation_started
        total_latency = time.perf_counter() - total_started

        result = _pipeline_case_result(
            case,
            answer,
            evidence,
            retrieval_latency=retrieval_latency,
            generation_latency=generation_latency,
            total_latency=total_latency,
            retrieval_error=retrieval_error,
            generation_error=generation_error,
            top_k=top_k,
            authority_catalog=getattr(generation_service, "authority_catalog", None),
            generation_diagnostics=trace,
        )
        result["evidence_selection_seconds"] = trace.evidence_selection_seconds
        result["evidence_selected_count"] = trace.evidence_selected_count
        case_results.append(result)
        if not generation_error and not retrieval_error:
            ragas_records.append(
                RagasEvaluationRecord(
                    case_id=case.id,
                    question=case.question,
                    response=answer.answer,
                    reference_answer=case.reference_answer,
                    retrieval_results=tuple(evidence),
                    status=answer.status,
                    deterministic_grounded=result["grounded"],
                )
            )

    report = {
        "status": "incomplete" if any(r["generation_error_type"] or r["retrieval_error_type"] for r in case_results) else "completed",
        "infrastructure_errors": sum(bool(r["generation_error_type"] or r["retrieval_error_type"]) for r in case_results),
        "configuration": name,
        "metrics": _pipeline_metrics(case_results, cases),
        "categories": _pipeline_categories(case_results),
        "failures": _failure_counts(case_results),
        "latency": {
            "evidence_selection_mean_seconds": _mean([r["evidence_selection_seconds"] for r in case_results]),
            "evidence_selection_p95_seconds": _percentile([r["evidence_selection_seconds"] for r in case_results], .95),
            "retrieval_mean_seconds": _mean([r["retrieval_latency_seconds"] for r in case_results]),
            "retrieval_p95_seconds": _percentile(
                [r["retrieval_latency_seconds"] for r in case_results], 0.95
            ),
            "generation_mean_seconds": _mean([r["generation_latency_seconds"] for r in case_results]),
            "generation_p95_seconds": _percentile(
                [r["generation_latency_seconds"] for r in case_results], 0.95
            ),
            "total_mean_seconds": _mean([r["total_latency_seconds"] for r in case_results]),
            "total_p95_seconds": _percentile([r["total_latency_seconds"] for r in case_results], 0.95),
            "model_warmup_excluded": True,
        },
        "cases": case_results,
    }
    return PipelineEvaluation(report=report, ragas_records=tuple(ragas_records))


def warm_up_pipeline(
    retriever: Searcher,
    generation_service: GenerationService,
    cases: Sequence[BenchmarkCase],
    *,
    top_k: int = 5,
) -> None:
    case = next((item for item in cases if item.answerable), None)
    if case is None:
        return
    evidence = retriever.search(case.question, top_k=top_k)
    generation_service.answer(case.question, evidence)


def _retrieval_error_case_result(
    case: BenchmarkCase, error_type: str, retrieval_latency: float, total_latency: float,
) -> dict[str, Any]:
    """Record an operational failure without generation or semantic scoring."""
    return {
        "case_id": case.id,
        "category": case.category,
        "answerable": case.answerable,
        "expected_status": case.expected_status,
        "actual_status": "error",
        "status_correct": None,
        "retrieved_chunk_ids": [],
        "final_evidence_chunk_ids": [],
        "final_selected_unit_ids": [],
        "final_evidence_provenance_source": "retrieval_failed",
        "final_evidence": [],
        "unresolved_final_evidence_chunk_ids": [],
        "citation_chunk_ids": [],
        "citation_checks": [],
        "citation_check_details": [],
        "citations_valid": None,
        "citation_evidence_match": None,
        "citation_complete": None,
        "grounded": None,
        "expected_terms_match": None,
        "retrieval_latency_seconds": retrieval_latency,
        "generation_latency_seconds": 0.0,
        "total_latency_seconds": total_latency,
        "failure_type": "retrieval_error",
        "retrieval_error_type": error_type,
        "generation_error_type": None,
        "evidence_selection_seconds": 0.0,
        "evidence_selected_count": 0,
    }


def classify_retrieval_failure(
    case: BenchmarkCase,
    retrieved_chunk_ids: Sequence[str],
    *,
    k: int,
) -> str | None:
    retrieved = set(retrieved_chunk_ids[:k])
    required = set(case.required_chunk_ids)
    relevant = case.relevant_chunk_ids
    if required and retrieved & required and not required <= retrieved:
        return "partial_evidence"
    if not retrieved & relevant:
        return "wrong_version" if case.category == "versioned" else "retrieval_miss"
    return None


def classify_pipeline_failure(
    case: BenchmarkCase,
    *,
    answer: GroundedAnswer,
    retrieval_failure: str | None,
    citations_valid: bool | None,
    citation_evidence_match: bool | None,
    grounded: bool | None,
    expected_terms_match: bool | None,
) -> str | None:
    reason = answer.reason.lower()
    if answer.status == "refused" and case.expected_status != "refused" and any(
        marker in reason for marker in ("ollama", "timeout", "unavailable", "connection", "urlopen")
    ):
        return "model_unavailable"
    if case.expected_status == "refused" and answer.status != "refused":
        return "failed_refusal"
    if case.answerable and answer.status == "refused":
        return "false_refusal"
    if case.expected_status == "conflict" and answer.status != "conflict":
        return "conflict_not_detected"
    if case.expected_status != "conflict" and answer.status == "conflict":
        return "unexpected_conflict"
    if retrieval_failure:
        return retrieval_failure
    if citations_valid is False:
        return "invalid_citation"
    if citation_evidence_match is False:
        return "wrong_citation"
    if grounded is False:
        return "grounding_failure"
    if answer.status != case.expected_status:
        return "generation_error"
    if expected_terms_match is False:
        return "expected_term_miss"
    return None


def _pipeline_case_result(
    case: BenchmarkCase,
    answer: GroundedAnswer,
    evidence: Sequence[RetrievalResult],
    *,
    retrieval_latency: float,
    generation_latency: float,
    total_latency: float,
    retrieval_error: str | None,
    generation_error: str | None,
    top_k: int,
    authority_catalog=None,
    generation_diagnostics: GenerationDiagnostics | None = None,
) -> dict[str, Any]:
    retrieved_ids = [result.chunk_id for result in evidence]
    # The production trace is the allowlist, not the authority catalog. Catalog
    # membership alone never establishes that a chunk entered this query's path.
    final_ids = (list(generation_diagnostics.selected_chunk_ids)
                 if generation_diagnostics and generation_diagnostics.selected_chunk_ids
                 else retrieved_ids)
    final_id_set = set(final_ids)
    evidence_by_id = {
        chunk.chunk_id: chunk for chunk in getattr(authority_catalog, "chunks", ())
        if chunk.chunk_id in final_id_set
    }
    evidence_by_id.update({result.chunk_id: result.chunk for result in evidence
                           if result.chunk_id in final_id_set})
    citation_ids = [citation.chunk_id for citation in answer.citations]
    citation_details = []
    for citation in answer.citations:
        chunk = evidence_by_id.get(citation.chunk_id)
        checks = {
            "chunk_id": chunk is not None,
            "source_filename": citation.source_filename == chunk.source_filename if chunk else None,
            "page_numbers": citation.page_numbers == chunk.page_numbers if chunk else None,
            "section_path": citation.section_path == chunk.section_path if chunk else None,
        }
        citation_details.append({"citation": citation.model_dump(), "checks": checks})
    citation_checks = [all(item["checks"].values()) for item in citation_details]
    citations_valid = all(citation_checks) if answer.citations else None
    relevant = case.relevant_chunk_ids
    citation_evidence_match = (
        all(chunk_id in relevant for chunk_id in citation_ids) if citation_ids and relevant else None
    )
    citation_complete = (
        set(case.required_chunk_ids) <= set(citation_ids) if case.required_chunk_ids and citation_ids else None
    )
    grounded = None
    if answer.status == "answered" and answer.answer:
        if answer.reason == "version_comparison":
            grounded = comparison_answer_is_supported(case.question, answer, evidence, authority_catalog)
        else:
            # Reuse citation validity's resolved allowlist; missing IDs stay excluded.
            grounding_evidence = [
                RetrievalResult(rank=rank, chunk_id=chunk_id, score=0.0, chunk=evidence_by_id[chunk_id])
                for rank, chunk_id in enumerate(final_ids, start=1) if chunk_id in evidence_by_id
            ] if generation_diagnostics and generation_diagnostics.selected_chunk_ids else evidence
            grounded = answer_is_supported(answer.answer, citation_ids, grounding_evidence)
    expected_terms_match = None
    if case.expected_terms:
        answer_text = (answer.answer or "").lower()
        expected_terms_match = all(term.lower() in answer_text for term in case.expected_terms)

    retrieval_failure = classify_retrieval_failure(case, retrieved_ids, k=top_k) if case.answerable else None
    failure = classify_pipeline_failure(
        case,
        answer=answer,
        retrieval_failure=retrieval_failure,
        citations_valid=citations_valid,
        citation_evidence_match=citation_evidence_match,
        grounded=grounded,
        expected_terms_match=expected_terms_match,
    )
    if generation_error:
        failure = "generation_error"

    return {
        "case_id": case.id,
        "category": case.category,
        "answerable": case.answerable,
        "expected_status": case.expected_status,
        "actual_status": "error" if generation_error or retrieval_error else answer.status,
        "status_correct": not (generation_error or retrieval_error) and answer.status == case.expected_status,
        "retrieved_chunk_ids": retrieved_ids,
        "final_evidence_chunk_ids": final_ids,
        "final_selected_unit_ids": list(generation_diagnostics.final_selected_unit_ids) if generation_diagnostics else [],
        "final_evidence_provenance_source": "generation_diagnostics" if generation_diagnostics and generation_diagnostics.selected_chunk_ids else "original_retrieval",
        "final_evidence": [
            {"chunk_id": chunk_id,
             "origin": "original_retrieval" if chunk_id in retrieved_ids else "post_retrieval",
             "source_filename": evidence_by_id[chunk_id].source_filename,
             "page_numbers": evidence_by_id[chunk_id].page_numbers,
             "section_path": evidence_by_id[chunk_id].section_path}
            for chunk_id in final_ids if chunk_id in evidence_by_id
        ],
        "unresolved_final_evidence_chunk_ids": [chunk_id for chunk_id in final_ids if chunk_id not in evidence_by_id],
        "citation_chunk_ids": citation_ids,
        "citation_checks": citation_checks,
        "citation_check_details": citation_details,
        "citations_valid": citations_valid,
        "citation_evidence_match": citation_evidence_match,
        "citation_complete": citation_complete,
        "grounded": grounded,
        "expected_terms_match": expected_terms_match,
        "retrieval_latency_seconds": retrieval_latency,
        "generation_latency_seconds": generation_latency,
        "total_latency_seconds": total_latency,
        "failure_type": failure,
        "retrieval_error_type": retrieval_error,
        "generation_error_type": generation_error,
    }


def _pipeline_metrics(
    results: Sequence[dict[str, Any]],
    cases: Sequence[BenchmarkCase],
) -> dict[str, Any]:
    # Retrieval failed before an answer could be evaluated. Keep model-service
    # error scoring unchanged; only retrieval exceptions are inapplicable here.
    results = [result for result in results if not result["retrieval_error_type"]]
    expected_refusals = [result for result in results if result["expected_status"] == "refused"]
    answerable = [result for result in results if result["answerable"]]
    expected_conflicts = [result for result in results if result["expected_status"] == "conflict"]
    generated = [result for result in results if result["grounded"] is not None]
    citations = [check for result in results for check in result["citation_checks"]]
    evidence_matches = [
        result["citation_evidence_match"]
        for result in results
        if result["citation_evidence_match"] is not None
    ]
    complete_citations = [
        result["citation_complete"] for result in results if result["citation_complete"] is not None
    ]
    expected_terms = [
        result["expected_terms_match"]
        for result in results
        if result["expected_terms_match"] is not None
    ]
    return {
        "status_accuracy": _ratio(result["status_correct"] for result in results),
        "refusal_recall": _ratio(result["actual_status"] == "refused" for result in expected_refusals),
        "false_refusal_rate": _ratio(result["actual_status"] == "refused" for result in answerable),
        "groundedness": _ratio(result["grounded"] for result in generated),
        "citation_validity": _ratio(citations),
        "citation_evidence_match": _ratio(evidence_matches),
        "citation_completeness": _ratio(complete_citations),
        "conflict_detection": _ratio(
            result["actual_status"] == "conflict" for result in expected_conflicts
        ),
        "expected_term_match": _ratio(expected_terms),
        "total_cases": len(cases),
        "expected_refusal_denominator": len(expected_refusals),
        "answerable_denominator": len(answerable),
        "generated_answer_denominator": len(generated),
        "citation_denominator": len(citations),
        "expected_conflict_denominator": len(expected_conflicts),
    }


def _retrieval_categories(
    results: Sequence[dict[str, Any]],
    cases: Sequence[BenchmarkCase],
    ks: Sequence[int],
) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for result, case in zip(results, cases, strict=True):
        # Retrieval relevance metrics are undefined for cases with no gold evidence.
        if case.answerable and not result["error_type"]:
            grouped[case.category].append(result)
    return {
        category: {
            "cases": len(items),
            **{
                f"hit@{k}": _ratio(item["hits"][f"hit@{k}"] for item in items)
                for k in ks
            },
        }
        for category, items in sorted(grouped.items())
    }


def _pipeline_categories(results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for result in results:
        if result["retrieval_error_type"]:
            continue
        # Pipeline status metrics include refusals; inapplicable claim/citation metrics remain N/A.
        grouped[result["category"]].append(result)
    output: dict[str, Any] = {}
    for category, items in sorted(grouped.items()):
        grounded = [item["grounded"] for item in items if item["grounded"] is not None]
        evidence_match = [
            item["citation_evidence_match"]
            for item in items
            if item["citation_evidence_match"] is not None
        ]
        output[category] = {
            "cases": len(items),
            "status_accuracy": _ratio(item["status_correct"] for item in items),
            "groundedness": _ratio(grounded),
            "citation_evidence_match": _ratio(evidence_match),
        }
    return output


def _failure_counts(results: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    return dict(sorted(Counter(result.get("failure_type") for result in results if result.get("failure_type")).items()))


def _validate_top_ks(top_ks: Sequence[int]) -> tuple[int, ...]:
    ks = tuple(sorted(set(top_ks)))
    if not ks or any(k <= 0 for k in ks):
        raise ValueError("top_ks must contain positive integers.")
    return ks


def _ratio(values: Sequence[bool] | Any) -> float | None:
    items = list(values)
    if not items:
        return None
    return round(sum(bool(value) for value in items) / len(items), 4)


def _mean(values: Sequence[float | None]) -> float | None:
    items = [float(value) for value in values if value is not None]
    if not items:
        return None
    return round(sum(items) / len(items), 6)


def _percentile(values: Sequence[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(percentile * len(ordered)) - 1)
    return round(ordered[index], 6)
