from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from app.retrieval.models import EvaluationQuestion, RetrievalResult


def hit_at_k(results: Sequence[RetrievalResult], expected_chunk_ids: Iterable[str], k: int) -> bool:
    expected = set(expected_chunk_ids)
    if not expected or k <= 0:
        return False
    retrieved = {result.chunk_id for result in results[:k]}
    return bool(expected & retrieved)


def evaluate_retriever(
    name: str,
    retriever: Any,
    questions: Sequence[EvaluationQuestion],
    *,
    top_ks: Sequence[int] = (1, 3, 5),
) -> dict[str, Any]:
    answerable_questions = [question for question in questions if question.answerable]
    max_k = max(top_ks) if top_ks else 5
    question_results: list[dict[str, Any]] = []

    for question in questions:
        results = retriever.search(question.question, top_k=max_k)
        question_results.append(
            {
                "question_id": question.question_id,
                "category": question.category,
                "answerable": question.answerable,
                "expected_chunk_ids": question.expected_chunk_ids,
                "retrieved_chunk_ids": [result.chunk_id for result in results],
                "scores": [result.score for result in results],
                "hits": {
                    f"hit@{k}": hit_at_k(results, question.expected_chunk_ids, k)
                    for k in top_ks
                    if question.answerable
                },
            }
        )

    metrics = {
        f"hit@{k}": _average(
            _hit_ids_at_k(result["retrieved_chunk_ids"], result["expected_chunk_ids"], k)
            for result in question_results
            if result["answerable"]
        )
        for k in top_ks
    }

    return {
        "retriever": name,
        "num_questions": len(questions),
        "num_answerable": len(answerable_questions),
        "metrics": metrics,
        "questions": question_results,
    }


def _average(values: Iterable[bool]) -> float:
    value_list = list(values)
    if not value_list:
        return 0.0
    return sum(1 for value in value_list if value) / len(value_list)


def _hit_ids_at_k(retrieved_chunk_ids: Sequence[str], expected_chunk_ids: Sequence[str], k: int) -> bool:
    if not expected_chunk_ids or k <= 0:
        return False
    return bool(set(retrieved_chunk_ids[:k]) & set(expected_chunk_ids))
