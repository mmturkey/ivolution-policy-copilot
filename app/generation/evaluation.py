from __future__ import annotations

import time
from collections.abc import Sequence
from typing import Any

from app.generation.models import GroundedAnswer
from app.generation.ollama import GenerationError
from app.generation.synthetic import GenerationEvaluationCase
from app.retrieval.models import RetrievalResult


def evaluate_generation_service(
    service: Any,
    cases: Sequence[GenerationEvaluationCase],
    evidence_by_case: dict[str, list[RetrievalResult]],
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    start = time.perf_counter()

    for case in cases:
        case_start = time.perf_counter()
        try:
            answer = service.answer(case.question, evidence_by_case[case.case_id])
        except GenerationError as exc:
            results.append({"case_id": case.case_id, "expected_status": case.expected_status,
                            "status": "error", "status_correct": False, "citations_correct": False,
                            "answer_terms_present": False, "error_type": type(exc).__name__,
                            "reason": str(exc), "elapsed_seconds": round(time.perf_counter() - case_start, 4)})
        else:
            results.append(_case_result(case, answer, time.perf_counter() - case_start))

    total_elapsed = time.perf_counter() - start
    return {
        "status": "incomplete" if any(r["status"] == "error" for r in results) else "completed",
        "infrastructure_errors": sum(r["status"] == "error" for r in results),
        "num_cases": len(cases),
        "metrics": _metrics(results),
        "average_latency_seconds": round(total_elapsed / len(cases), 4) if cases else 0.0,
        "cases": results,
    }


def _case_result(
    case: GenerationEvaluationCase,
    answer: GroundedAnswer,
    elapsed_seconds: float,
) -> dict[str, Any]:
    citation_ids = [citation.chunk_id for citation in answer.citations]
    answer_text = answer.answer or ""
    return {
        "case_id": case.case_id,
        "expected_status": case.expected_status,
        "status": answer.status,
        "status_correct": answer.status == case.expected_status,
        "citation_ids": citation_ids,
        "citations_correct": citation_ids == case.expected_citation_ids,
        "answer_terms_present": all(term.lower() in answer_text.lower() for term in case.expected_answer_terms),
        "reason": answer.reason,
        "elapsed_seconds": round(elapsed_seconds, 4),
    }


def _metrics(results: Sequence[dict[str, Any]]) -> dict[str, float]:
    supported = [result for result in results if result["expected_status"] == "answered"]
    refused = [result for result in results if result["expected_status"] == "refused"]
    conflicts = [result for result in results if result["expected_status"] == "conflict"]
    return {
        "supported_answer_success": _ratio(
            result["status_correct"] and result["answer_terms_present"] for result in supported
        ),
        "grounded_answers": _ratio(result["status_correct"] for result in supported),
        "valid_citations": _ratio(result["citations_correct"] for result in results),
        "refusal_correctness": _ratio(result["status_correct"] for result in refused),
        "conflict_correctness": _ratio(result["status_correct"] for result in conflicts),
    }


def _ratio(values) -> float:
    value_list = list(values)
    if not value_list:
        return 0.0
    return sum(1 for value in value_list if value) / len(value_list)
