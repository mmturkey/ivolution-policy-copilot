import asyncio
from types import SimpleNamespace

import pytest

from app.evaluation.ragas_eval import (
    LocalRagasConfig,
    MetricEvaluation,
    RagasEvaluationRecord,
    evaluate_records,
    parse_metric_score,
    to_ragas_sample,
)
from app.ingestion.documents import DocumentChunk
from app.retrieval.models import RetrievalResult


class FakeEvaluator:
    def __init__(self, result=None):
        self.config = LocalRagasConfig()
        self.result = result or MetricEvaluation(
            scores={
                "faithfulness": 1.0,
                "context_precision": 0.75,
                "context_recall": 0.5,
            }
        )

    async def evaluate(self, sample):
        return self.result


def test_answered_record_maps_contexts_and_reference_in_rank_order():
    record = _record(
        results=(
            _result("first", "First evidence", rank=1),
            _result("second", "Second evidence", rank=2),
        )
    )

    sample = to_ragas_sample(record)

    assert sample is not None
    assert sample.user_input == "How many synthetic days?"
    assert sample.response == "There are 24 synthetic days."
    assert sample.reference == "The policy grants 24 synthetic days."
    assert sample.retrieved_contexts == (
        "Synthetic Section\nFirst evidence",
        "Synthetic Section\nSecond evidence",
    )


@pytest.mark.parametrize("status", ["refused", "conflict"])
def test_refusal_and_conflict_records_are_excluded(status):
    record = _record(status=status, response=None, reference=None)

    report = asyncio.run(evaluate_records([record], FakeEvaluator()))

    assert report["num_evaluated"] == 0
    assert report["num_excluded"] == 1
    assert report["cases"][0]["exclusion_reason"] == (
        f"status_{status}_has_no_single_supported_answer"
    )


@pytest.mark.parametrize(
    ("raw_result", "expected"),
    [
        (0.25, 0.25),
        ({"score": 0.5}, 0.5),
        ({"value": 0.75}, 0.75),
        (SimpleNamespace(value=1.0), 1.0),
    ],
)
def test_metric_result_parsing(raw_result, expected):
    assert parse_metric_score(raw_result) == expected


@pytest.mark.parametrize("raw_result", [None, float("nan"), -0.1, 1.1, {"unexpected": 1}])
def test_invalid_metric_results_are_rejected(raw_result):
    with pytest.raises(ValueError):
        parse_metric_score(raw_result)


def test_local_evaluator_configuration_is_explicit_and_safe():
    config = LocalRagasConfig()

    assert config.safe_summary() == {
        "provider": "Ollama",
        "base_url": "http://localhost:11434",
        "model": "llama3:8b-instruct-q4_K_M",
    }


@pytest.mark.parametrize(
    "base_url",
    [
        "https://api.openai.com",
        "http://example.com:11434",
        "http://localhost.example.com:11434",
    ],
)
def test_non_local_evaluator_endpoint_is_rejected(base_url):
    with pytest.raises(ValueError, match="localhost Ollama"):
        LocalRagasConfig(base_url=base_url)


def test_report_averages_scores_and_reports_grounding_disagreement():
    records = [_record(case_id="agrees"), _record(case_id="disagrees", grounded=False)]

    report = asyncio.run(evaluate_records(records, FakeEvaluator()))

    assert report["metrics"] == {
        "faithfulness": 1.0,
        "context_precision": 0.75,
        "context_recall": 0.5,
    }
    assert report["cases"][0]["faithfulness_disagreement"] is False
    assert report["cases"][1]["faithfulness_disagreement"] is True


def test_evaluator_errors_remain_visible_and_do_not_create_scores():
    evaluator = FakeEvaluator(
        MetricEvaluation(
            scores={"context_recall": 0.5},
            errors={"faithfulness": "TimeoutError: local evaluator timed out"},
        )
    )

    report = asyncio.run(evaluate_records([_record()], evaluator))

    assert report["metrics"]["faithfulness"] is None
    assert report["metrics"]["context_recall"] == 0.5
    assert "TimeoutError" in report["cases"][0]["errors"]["faithfulness"]


def _record(
    *,
    case_id="synthetic-case",
    status="answered",
    response="There are 24 synthetic days.",
    reference="The policy grants 24 synthetic days.",
    results=None,
    grounded=True,
):
    return RagasEvaluationRecord(
        case_id=case_id,
        question="How many synthetic days?",
        response=response,
        reference_answer=reference,
        retrieval_results=results or (_result("evidence", "The policy grants 24 synthetic days."),),
        status=status,
        deterministic_grounded=grounded,
    )


def _result(chunk_id, text, rank=1):
    chunk = DocumentChunk(
        chunk_id=chunk_id,
        text=text,
        source_filename="synthetic_evaluation.pdf",
        source_path="synthetic://synthetic_evaluation.pdf",
        page_numbers=[1],
        section_path=["Synthetic Section"],
    )
    return RetrievalResult(rank=rank, chunk_id=chunk_id, score=1.0, chunk=chunk)
