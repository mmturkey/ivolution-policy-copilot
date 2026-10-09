import json

import pytest

from app.evaluation import benchmark as evaluation
from app.evaluation.benchmark import BenchmarkCase, evaluate_pipeline, evaluate_retrieval
from app.generation.models import Citation, GroundedAnswer
from app.generation.ollama import GenerationError
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from scripts import evaluate_benchmark as cli


class SyntheticRetriever:
    def __init__(self, outcomes):
        self.outcomes = outcomes

    def search(self, question, *, top_k=5):
        outcome = self.outcomes[question]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome[:top_k]


class SyntheticService:
    def __init__(self, answers=None):
        self.answers = answers or {}
        self.calls = []

    def answer(self, question, evidence):
        self.calls.append(question)
        outcome = self.answers.get(question, refusal())
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def refusal():
    return GroundedAnswer(status="refused", answer=None, citations=[], reason="insufficient_evidence")


def case(case_id, *, category="factual", expected_status="answered"):
    return BenchmarkCase(
        id=case_id, question=case_id, category=category,
        answerable=expected_status != "refused", expected_status=expected_status,
        required_chunk_ids=[] if expected_status == "refused" else (
            ["synthetic-gold", "synthetic-other"] if expected_status == "conflict" else ["synthetic-gold"]
        ),
        expected_terms=[] if expected_status == "refused" else ["annual"],
        reference_answer="Synthetic reference only.",
    )


def result(chunk_id="synthetic-gold", rank=1):
    chunk = DocumentChunk(
        chunk_id=chunk_id, text="Employees receive 24 days of annual leave.",
        source_filename="synthetic-policy.pdf", source_path="synthetic://policy.pdf",
        page_numbers=[1], section_path=["Leave"],
    )
    return RetrievalResult(rank=rank, chunk_id=chunk_id, score=1.0 / rank, chunk=chunk)


@pytest.mark.parametrize("category,status", [
    ("factual", "answered"), ("versioned", "answered"),
    ("conflict", "conflict"), ("out_of_corpus", "refused"),
])
def test_pipeline_retrieval_exception_is_operational_and_not_semantically_scored(monkeypatch, category, status):
    failed = case("synthetic-failure", category=category, expected_status=status)
    service = SyntheticService()

    def semantic_scoring_must_not_run(*args, **kwargs):
        raise AssertionError("Retrieval exceptions must bypass semantic scoring.")

    monkeypatch.setattr(evaluation, "_pipeline_case_result", semantic_scoring_must_not_run)
    evaluated = evaluate_pipeline("bm25", SyntheticRetriever({failed.question: RuntimeError("SYNTHETIC_ERROR_DETAIL")}), service, [failed])
    report = evaluated.report
    [record] = report["cases"]
    assert report["status"] == "incomplete"
    assert report["infrastructure_errors"] == 1
    assert report["failures"] == {"retrieval_error": 1}
    assert record["actual_status"] == "error"
    assert record["retrieval_error_type"] == "RuntimeError"
    assert record["generation_error_type"] is None
    for name in ("status_correct", "grounded", "citations_valid", "citation_evidence_match", "citation_complete", "expected_terms_match"):
        assert record[name] is None
    for name in ("status_accuracy", "refusal_recall", "false_refusal_rate", "groundedness", "citation_validity", "citation_evidence_match", "citation_completeness", "expected_term_match", "conflict_detection"):
        assert report["metrics"][name] is None
    assert report["metrics"]["total_cases"] == 1
    assert report["metrics"]["generated_answer_denominator"] == 0
    assert report["categories"] == {}
    assert record["citation_checks"] == []
    assert record["generation_latency_seconds"] == 0
    assert record["retrieval_latency_seconds"] >= 0
    assert record["total_latency_seconds"] >= record["retrieval_latency_seconds"]
    assert service.calls == []
    assert evaluated.ragas_records == ()
    assert "SYNTHETIC_ERROR_DETAIL" not in json.dumps(report)


def test_mixed_pipeline_keeps_valid_answer_and_refusal_scoring_without_failed_cases():
    cases = [case("synthetic-answer"), case("synthetic-refusal", category="out_of_corpus", expected_status="refused"),
             case("synthetic-failed-answer"), case("synthetic-failed-refusal", category="out_of_corpus", expected_status="refused")]
    evidence = result()
    answer = GroundedAnswer(status="answered", answer=evidence.chunk.text, reason="supported",
                            citations=[Citation(chunk_id=evidence.chunk_id, source_filename=evidence.chunk.source_filename,
                                                page_numbers=[1], section_path=["Leave"])])
    service = SyntheticService({cases[0].question: answer})
    retriever = SyntheticRetriever({cases[0].question: [evidence], cases[1].question: [],
                                    cases[2].question: RuntimeError(), cases[3].question: RuntimeError()})
    evaluated = evaluate_pipeline("bm25", retriever, service, cases)
    metrics = evaluated.report["metrics"]
    assert evaluated.report["infrastructure_errors"] == 2
    assert metrics["status_accuracy"] == 1
    assert metrics["refusal_recall"] == 1
    assert metrics["false_refusal_rate"] == 0
    assert metrics["groundedness"] == metrics["citation_validity"] == metrics["citation_evidence_match"] == metrics["citation_completeness"] == 1
    assert metrics["generated_answer_denominator"] == metrics["answerable_denominator"] == metrics["expected_refusal_denominator"] == 1
    assert metrics["total_cases"] == 4
    assert evaluated.report["categories"]["factual"]["cases"] == 1
    assert evaluated.report["categories"]["out_of_corpus"]["cases"] == 1
    assert service.calls == [cases[0].question, cases[1].question]
    assert [record.case_id for record in evaluated.ragas_records] == [cases[0].id, cases[1].id]


def test_legitimate_unsupported_refusal_still_gets_normal_credit():
    unsupported = case("synthetic-unsupported", category="out_of_corpus", expected_status="refused")
    evaluated = evaluate_pipeline("bm25", SyntheticRetriever({unsupported.question: []}), SyntheticService(), [unsupported])
    assert evaluated.report["status"] == "completed"
    assert evaluated.report["infrastructure_errors"] == 0
    assert evaluated.report["metrics"]["status_accuracy"] == evaluated.report["metrics"]["refusal_recall"] == 1
    assert evaluated.report["failures"] == {}
    assert evaluated.report["cases"][0]["actual_status"] == "refused"
    assert evaluated.ragas_records[0].status == "refused"


def test_empty_successful_retrieval_is_still_a_semantic_miss_and_false_refusal():
    missing = case("synthetic-miss")
    retriever = SyntheticRetriever({missing.question: []})
    retrieval = evaluate_retrieval("bm25", retriever, [missing], top_ks=(1, 3, 5, 10))
    assert retrieval["status"] == "completed"
    assert retrieval["infrastructure_errors"] == 0
    assert retrieval["failures"] == {"retrieval_miss": 1}
    assert retrieval["metrics"]["hit@10"] == retrieval["metrics"]["full_evidence@10"] == retrieval["metrics"]["mrr"] == retrieval["metrics"]["mrr@10"] == 0
    pipeline = evaluate_pipeline("bm25", retriever, SyntheticService(), [missing]).report
    assert pipeline["status"] == "completed"
    assert pipeline["infrastructure_errors"] == 0
    assert pipeline["failures"] == {"false_refusal": 1}
    assert pipeline["metrics"]["status_accuracy"] == 0
    assert pipeline["metrics"]["false_refusal_rate"] == 1


def test_successful_retrieval_preserves_top_k_mrr_latency_and_miss_classification(monkeypatch):
    question = case("synthetic-ranked")
    records = [result(f"synthetic-distractor-{rank}", rank) for rank in range(1, 7)] + [result(rank=7)]
    ticks = iter((10.0, 10.25))
    monkeypatch.setattr(evaluation.time, "perf_counter", lambda: next(ticks))
    report = evaluate_retrieval("bm25", SyntheticRetriever({question.question: records}), [question], top_ks=(1, 3, 5, 10))
    metrics = report["metrics"]
    assert report["status"] == "completed"
    assert report["infrastructure_errors"] == 0
    assert [metrics[f"hit@{k}"] for k in (1, 3, 5, 10)] == [0, 0, 0, 1]
    assert [metrics[f"full_evidence@{k}"] for k in (1, 3, 5, 10)] == [0, 0, 0, 1]
    assert metrics["mrr"] == 0
    assert metrics["mrr@10"] == round(1 / 7, 6)
    assert metrics["mean_latency_seconds"] == metrics["p95_latency_seconds"] == 0.25
    assert report["failures"] == {"retrieval_miss": 1}


def test_retrieval_report_excludes_exception_from_metrics_but_preserves_success():
    good, failed = case("synthetic-good"), case("synthetic-failed")
    report = evaluate_retrieval("bm25", SyntheticRetriever({good.question: [result()], failed.question: RuntimeError()}), [good, failed], top_ks=(1, 3, 5, 10))
    assert report["status"] == "incomplete"
    assert report["infrastructure_errors"] == 1
    assert report["failures"] == {"retrieval_error": 1}
    assert report["metrics"]["hit@10"] == report["metrics"]["full_evidence@10"] == report["metrics"]["mrr"] == 1
    assert report["metrics"]["answerable_denominator"] == report["metrics"]["full_evidence_denominator"] == 1
    assert report["categories"]["factual"]["cases"] == 1
    assert report["cases"][1]["hits"] == report["cases"][1]["full_evidence"] == {}
    assert report["cases"][1]["reciprocal_rank"] is None


def test_model_service_failure_bookkeeping_is_unchanged():
    unsupported = case("synthetic-model-failed", category="out_of_corpus", expected_status="refused")
    evaluated = evaluate_pipeline("bm25", SyntheticRetriever({unsupported.question: []}),
                                  SyntheticService({unsupported.question: GenerationError("ollama_timeout")}), [unsupported])
    report = evaluated.report
    assert report["status"] == "incomplete"
    assert report["infrastructure_errors"] == 1
    assert report["failures"] == {"generation_error": 1}
    assert report["metrics"]["refusal_recall"] == report["metrics"]["status_accuracy"] == 0
    assert report["metrics"]["expected_refusal_denominator"] == 1
    assert report["cases"][0]["generation_error_type"] == "GenerationError"
    assert report["cases"][0]["retrieval_error_type"] is None
    assert report["cases"][0]["status_correct"] is False
    assert evaluated.ragas_records == ()


@pytest.mark.parametrize("mode,failure", [
    ("retrieval", "retrieval"), ("full", "retrieval"), ("both", "retrieval"),
    ("full", "generation"), ("both", "generation"),
    ("retrieval", None), ("full", None), ("both", None),
])
def test_cli_propagates_real_evaluator_incomplete_status_and_preserves_success(monkeypatch, capsys, mode, failure):
    unsupported = case("synthetic-cli", category="out_of_corpus", expected_status="refused")
    retriever = SyntheticRetriever({unsupported.question: RuntimeError("SYNTHETIC_ERROR_DETAIL") if failure == "retrieval" else []})
    service = SyntheticService({unsupported.question: GenerationError("ollama_timeout")} if failure == "generation" else None)
    args = cli.parse_args(["--synthetic", "--mode", mode, "--retrieval-config", "bm25", "--pipeline-config", "bm25", "--run-ragas"])
    captured_payloads, ragas_inputs = [], []
    monkeypatch.setattr(cli, "parse_args", lambda: args)
    monkeypatch.setattr(cli, "_load_chunks", lambda args: [result().chunk])
    monkeypatch.setattr(cli, "load_benchmark_jsonl", lambda path: [unsupported])
    monkeypatch.setattr(cli, "_build_retrievers", lambda *args, **kwargs: {"bm25": retriever})
    monkeypatch.setattr(cli, "_build_evidence_selector", lambda *args: None)
    monkeypatch.setattr(cli, "_build_ollama_generator", lambda *args: None)
    monkeypatch.setattr(cli, "GroundedGenerationService", lambda *args, **kwargs: service)
    monkeypatch.setattr(cli, "write_private_results", lambda payload, *args, **kwargs: captured_payloads.append(payload))
    monkeypatch.setattr(cli, "LocalRagasEvaluator", lambda *args: object())

    async def fake_ragas(records, evaluator):
        ragas_inputs.append(records)
        return {"metrics": {}, "num_records": 0, "num_evaluated": 0, "num_excluded": 0, "average_latency_seconds": 0}

    monkeypatch.setattr(cli, "evaluate_records", fake_ragas)
    if failure:
        with pytest.raises(SystemExit) as exited:
            cli.main()
        assert exited.value.code == 1
    else:
        cli.main()
    output = capsys.readouterr()
    summary = json.loads(output.out)
    assert summary["status"] == ("incomplete" if failure else "completed")
    expected_errors = 2 if mode == "both" and failure == "retrieval" else int(bool(failure))
    assert summary["infrastructure_errors"] == expected_errors
    assert len(captured_payloads) == 1
    if mode != "retrieval":
        assert ragas_inputs == [[]]
        if failure:
            assert captured_payloads[0]["pipeline"]["cases"][0]["actual_status"] == "error"
    if failure == "retrieval":
        assert service.calls == []
    assert output.err == ""
    assert "SYNTHETIC_ERROR_DETAIL" not in output.out
