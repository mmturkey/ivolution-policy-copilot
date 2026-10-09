from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.evaluation import (
    BenchmarkCase,
    benchmark_composition,
    classify_pipeline_failure,
    evaluate_pipeline,
    evaluate_retrieval,
    load_benchmark_jsonl,
    load_document_chunks_jsonl,
    render_sanitized_markdown,
    write_private_results,
)
from app.generation.models import Citation, GroundedAnswer
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from scripts import evaluate_benchmark as benchmark_cli


class StaticRetriever:
    def __init__(self, results_by_question):
        self.results_by_question = results_by_question

    def search(self, query, *, top_k=5):
        return self.results_by_question.get(query, [])[:top_k]


class StaticGenerationService:
    def __init__(self, answers):
        self.answers = answers

    def answer(self, question, _evidence):
        return self.answers[question]


def test_load_benchmark_jsonl_applies_defaults(tmp_path):
    path = tmp_path / "benchmark.jsonl"
    path.write_text(
        json.dumps(
            {
                "id": "Q001",
                "category": "factual",
                "question": "Synthetic question?",
                "required_chunk_ids": ["chunk-a"],
            }
        ),
        encoding="utf-8",
    )

    [case] = load_benchmark_jsonl(path)

    assert case.answerable is True
    assert case.expected_status == "answered"
    assert case.acceptable_chunk_ids == []


@pytest.mark.parametrize(
    "content",
    [
        "not-json",
        json.dumps({"id": "Q001", "category": "factual", "question": "Missing gold"}),
        json.dumps(
            {
                "id": "Q001",
                "category": "out_of_corpus",
                "question": "Unavailable?",
                "answerable": False,
                "expected_status": "answered",
            }
        ),
    ],
)
def test_malformed_benchmark_records_report_only_line_number(tmp_path, content):
    path = tmp_path / "private-benchmark.jsonl"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="line 1") as exc_info:
        load_benchmark_jsonl(path)

    assert "Missing gold" not in str(exc_info.value)
    assert "Unavailable" not in str(exc_info.value)


def test_duplicate_benchmark_ids_are_rejected(tmp_path):
    record = _case("Q001", "factual", "Question", required=["chunk-a"]).model_dump_json()
    path = tmp_path / "benchmark.jsonl"
    path.write_text(record + "\n" + record, encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate benchmark ID"):
        load_benchmark_jsonl(path)


def test_load_document_chunks_jsonl_returns_validated_chunks(tmp_path):
    chunks = [
        _chunk("chunk-a", "Synthetic annual leave policy."),
        _chunk("chunk-b", "Synthetic travel policy."),
    ]
    path = tmp_path / "chunks.jsonl"
    path.write_text(
        "\n".join(chunk.model_dump_json() for chunk in chunks) + "\n",
        encoding="utf-8",
    )

    loaded = load_document_chunks_jsonl(path)

    assert loaded == chunks
    assert all(isinstance(chunk, DocumentChunk) for chunk in loaded)


@pytest.mark.parametrize(
    "content",
    [
        "SYNTHETIC-SECRET-NOT-JSON",
        json.dumps({"chunk_id": "SYNTHETIC-SECRET-INCOMPLETE"}),
    ],
)
def test_malformed_chunk_jsonl_reports_only_line_number(tmp_path, content):
    path = tmp_path / "synthetic-private-name.jsonl"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="line 1") as exc_info:
        load_document_chunks_jsonl(path)

    message = str(exc_info.value)
    assert "SYNTHETIC-SECRET" not in message
    assert str(path) not in message


def test_chunks_file_and_source_dir_are_mutually_exclusive(capsys):
    with pytest.raises(SystemExit):
        benchmark_cli.parse_args(
            [
                "--chunks-file",
                "synthetic-chunks.jsonl",
                "--source-dir",
                "synthetic-pdfs",
            ]
        )

    error = capsys.readouterr().err
    assert "not allowed with argument" in error
    assert "synthetic-chunks.jsonl" not in error
    assert "synthetic-pdfs" not in error


def test_retrieval_workflow_reuses_chunks_without_ingestion(tmp_path, monkeypatch):
    chunk = _chunk("leave-policy", "Employees receive 24 days of annual leave.")
    chunks_path = tmp_path / "chunks.jsonl"
    chunks_path.write_text(chunk.model_dump_json() + "\n", encoding="utf-8")
    benchmark_path = tmp_path / "benchmark.jsonl"
    benchmark_path.write_text(
        _case(
            "Q001",
            "factual",
            "How many days of annual leave do employees receive?",
            required=[chunk.chunk_id],
        ).model_dump_json()
        + "\n",
        encoding="utf-8",
    )

    def fail_if_ingestion_runs(*_args, **_kwargs):
        raise AssertionError("The pre-ingested chunk path invoked PDF ingestion.")

    monkeypatch.setattr(benchmark_cli, "build_docling_pdf_converter", fail_if_ingestion_runs)
    monkeypatch.setattr(benchmark_cli, "build_hybrid_chunker", fail_if_ingestion_runs)
    monkeypatch.setattr(benchmark_cli, "ingest_pdfs", fail_if_ingestion_runs)
    monkeypatch.setattr(benchmark_cli, "write_private_results", lambda *_args, **_kwargs: None)
    args = benchmark_cli.parse_args(
        [
            "--benchmark",
            str(benchmark_path),
            "--chunks-file",
            str(chunks_path),
            "--mode",
            "retrieval",
            "--retrieval-config",
            "bm25",
        ]
    )

    summary = benchmark_cli.run(args)

    assert summary["status"] == "completed"
    assert summary["retrieval_metrics"]["bm25"]["hit@1"] == 1.0


def test_retrieval_metrics_exclude_unanswerable_and_measure_hit_full_recall_and_mrr():
    a, b, c = _chunk("chunk-a"), _chunk("chunk-b"), _chunk("chunk-c")
    cases = [
        _case("Q1", "factual", "single", required=["chunk-a"]),
        _case("Q2", "multi_chunk", "multi", required=["chunk-a", "chunk-b"]),
        _case("Q3", "out_of_corpus", "unavailable", answerable=False, status="refused"),
    ]
    retriever = StaticRetriever(
        {
            "single": [_result(c, 1), _result(a, 2)],
            "multi": [_result(a, 1), _result(c, 2), _result(b, 3)],
            "unavailable": [_result(c, 1)],
        }
    )

    report = evaluate_retrieval("bm25", retriever, cases)

    assert report["metrics"]["answerable_denominator"] == 2
    assert report["metrics"]["hit@1"] == 0.5
    assert report["metrics"]["hit@3"] == 1.0
    assert report["metrics"]["full_evidence@1"] == 0.0
    assert report["metrics"]["full_evidence@3"] == 1.0
    assert report["metrics"]["mrr"] == 0.75
    assert report["cases"][1]["failure_type"] is None
    assert report["cases"][2]["hits"] == {}
    assert "out_of_corpus" not in report["categories"]


def test_partial_multi_evidence_is_classified_separately():
    a = _chunk("chunk-a")
    case = _case("Q1", "multi_chunk", "multi", required=["chunk-a", "chunk-b"])

    report = evaluate_retrieval("bm25", StaticRetriever({"multi": [_result(a, 1)]}), [case])

    assert report["metrics"]["hit@5"] == 1.0
    assert report["metrics"]["full_evidence@5"] == 0.0
    assert report["failures"] == {"partial_evidence": 1}


def test_pipeline_metrics_cover_status_refusal_grounding_citations_and_conflict():
    a = _chunk("chunk-a", "Employees receive 24 days of annual leave.")
    b = _chunk("chunk-b", "The equipment purchase limit is 300 USD.")
    c = _chunk("chunk-c", "The equipment purchase limit is 500 USD.")
    cases = [
        _case(
            "Q1",
            "factual",
            "leave",
            required=["chunk-a"],
            terms=["24"],
            reference="24 days",
        ),
        _case("Q2", "out_of_corpus", "dental", answerable=False, status="refused"),
        _case(
            "Q3",
            "conflict",
            "limit",
            required=["chunk-b", "chunk-c"],
            status="conflict",
        ),
    ]
    retriever = StaticRetriever(
        {
            "leave": [_result(a, 1)],
            "dental": [],
            "limit": [_result(b, 1), _result(c, 2)],
        }
    )
    service = StaticGenerationService(
        {
            "leave": GroundedAnswer(
                status="answered",
                answer="Employees receive 24 days of annual leave.",
                citations=[_citation(a)],
                reason="supported",
            ),
            "dental": GroundedAnswer(
                status="refused", answer=None, citations=[], reason="insufficient_evidence"
            ),
            "limit": GroundedAnswer(
                status="conflict",
                answer="The evidence contains conflicting limits.",
                citations=[_citation(b), _citation(c)],
                reason="unresolved_conflict",
            ),
        }
    )

    evaluation = evaluate_pipeline("rrf_rerank", retriever, service, cases)
    metrics = evaluation.report["metrics"]

    assert metrics["status_accuracy"] == 1.0
    assert metrics["refusal_recall"] == 1.0
    assert metrics["false_refusal_rate"] == 0.0
    assert metrics["groundedness"] == 1.0
    assert metrics["citation_validity"] == 1.0
    assert metrics["citation_evidence_match"] == 1.0
    assert metrics["citation_completeness"] == 1.0
    assert metrics["conflict_detection"] == 1.0
    assert metrics["expected_term_match"] == 1.0
    out_of_corpus = evaluation.report["categories"]["out_of_corpus"]
    assert out_of_corpus["cases"] == 1
    assert out_of_corpus["status_accuracy"] == 1.0
    assert out_of_corpus["groundedness"] is None
    assert out_of_corpus["citation_evidence_match"] is None
    assert evaluation.report["latency"]["total_p95_seconds"] is not None


def test_false_refusal_and_failed_refusal_are_distinct():
    a = _chunk("chunk-a")
    answerable = _case("Q1", "factual", "answerable", required=["chunk-a"])
    unavailable = _case(
        "Q2", "out_of_corpus", "unavailable", answerable=False, status="refused"
    )
    retriever = StaticRetriever(
        {"answerable": [_result(a, 1)], "unavailable": [_result(a, 1)]}
    )
    service = StaticGenerationService(
        {
            "answerable": GroundedAnswer(
                status="refused", answer=None, citations=[], reason="insufficient_evidence"
            ),
            "unavailable": GroundedAnswer(
                status="answered", answer="Invented answer", citations=[_citation(a)], reason="supported"
            ),
        }
    )

    report = evaluate_pipeline("rrf", retriever, service, [answerable, unavailable]).report

    assert report["metrics"]["refusal_recall"] == 0.0
    assert report["metrics"]["false_refusal_rate"] == 1.0
    assert report["failures"] == {"failed_refusal": 1, "false_refusal": 1}


def test_citation_validity_is_separate_from_evidence_match():
    a = _chunk("chunk-a", "Correct evidence")
    b = _chunk("chunk-b", "Wrong but retrieved evidence")
    case = _case("Q1", "factual", "question", required=["chunk-a"])
    retriever = StaticRetriever({"question": [_result(a, 1), _result(b, 2)]})
    answer = GroundedAnswer(
        status="answered",
        answer="Wrong but retrieved evidence",
        citations=[_citation(b)],
        reason="supported",
    )

    report = evaluate_pipeline(
        "rrf", retriever, StaticGenerationService({"question": answer}), [case]
    ).report

    assert report["metrics"]["citation_validity"] == 1.0
    assert report["metrics"]["citation_evidence_match"] == 0.0
    assert report["failures"] == {"wrong_citation": 1}


def test_invalid_citation_metadata_is_detected():
    a = _chunk("chunk-a")
    case = _case("Q1", "factual", "question", required=["chunk-a"])
    invalid = Citation(
        chunk_id="chunk-a",
        source_filename="wrong.pdf",
        page_numbers=[999],
        section_path=["Wrong"],
    )
    answer = GroundedAnswer(status="answered", answer=a.text, citations=[invalid], reason="supported")

    report = evaluate_pipeline(
        "rrf",
        StaticRetriever({"question": [_result(a, 1)]}),
        StaticGenerationService({"question": answer}),
        [case],
    ).report

    assert report["metrics"]["citation_validity"] == 0.0
    assert report["failures"] == {"invalid_citation": 1}


def test_model_unavailability_has_a_sanitized_failure_category():
    case = _case("Q1", "factual", "question", required=["chunk-a"])
    answer = GroundedAnswer(
        status="refused", answer=None, citations=[], reason="ollama_unavailable"
    )

    failure = classify_pipeline_failure(
        case,
        answer=answer,
        retrieval_failure=None,
        citations_valid=None,
        citation_evidence_match=None,
        grounded=None,
        expected_terms_match=None,
    )

    assert failure == "model_unavailable"


def test_benchmark_composition_counts_supported_categories():
    cases = [
        _case("Q1", "table", "table", required=["a"]),
        _case("Q2", "versioned", "version", required=["b"]),
        _case("Q3", "conflict", "conflict", required=["b", "c"], status="conflict"),
        _case("Q4", "multi_chunk", "multi", required=["a", "b"]),
        _case("Q5", "out_of_corpus", "none", answerable=False, status="refused"),
    ]

    composition = benchmark_composition(cases)

    assert composition["total_questions"] == 5
    assert composition["answerable"] == 4
    assert composition["unanswerable"] == 1
    assert composition["conflict_version_cases"] == 2


def test_sanitized_report_cannot_copy_private_fields():
    secret = "FAKE-SECRET-QUESTION-ALPHA"
    private_markers = {
        "FAKE-REFERENCE-ANSWER-BETA",
        "FAKE-EXPECTED-TERM-GAMMA",
        "FAKE-ANALYST-NOTE-DELTA",
        "FAKE-RAW-CONTEXT-EPSILON",
        "private-chunk-id-zeta",
        "private-source-eta.pdf",
        "C:\\private\\source-theta.pdf",
        "FAKE-API-KEY-IOTA",
        "RAG_API_KEY=FAKE-ENV-VALUE-KAPPA",
    }
    payload = {
        "benchmark": {
            "total_questions": 1,
            "answerable": 1,
            "unanswerable": 0,
            "table_cases": 0,
            "conflict_version_cases": 0,
            "multi_chunk_cases": 0,
            "categories": {"factual": 1},
        },
        "retrieval": [
            {
                "configuration": "bm25",
                "metrics": {
                    "hit@1": 1.0,
                    "hit@3": 1.0,
                    "hit@5": 1.0,
                    "full_evidence@5": 1.0,
                    "mrr": 1.0,
                    "mean_latency_seconds": 0.01,
                },
                "failures": {},
                "cases": [
                    {
                        "question": secret,
                        "reference_answer": "FAKE-REFERENCE-ANSWER-BETA",
                        "expected_terms": ["FAKE-EXPECTED-TERM-GAMMA"],
                        "notes": "FAKE-ANALYST-NOTE-DELTA",
                        "raw_context": "FAKE-RAW-CONTEXT-EPSILON",
                        "retrieved_chunk_ids": ["private-chunk-id-zeta"],
                        "source_filename": "private-source-eta.pdf",
                        "source_path": "C:\\private\\source-theta.pdf",
                    }
                ],
            }
        ],
        "pipeline": None,
        "private_question": secret,
        "api_key": "FAKE-API-KEY-IOTA",
        "env": "RAG_API_KEY=FAKE-ENV-VALUE-KAPPA",
    }

    markdown = render_sanitized_markdown(payload)

    assert secret not in markdown
    assert all(marker not in markdown for marker in private_markers)


def test_detailed_results_are_confined_to_ignored_directories(tmp_path):
    allowed = tmp_path / "evaluation" / "results" / "result.json"
    outside = tmp_path / "docs" / "private-result.json"

    written = write_private_results({"safe": True}, allowed, project_root=tmp_path)

    assert json.loads(written.read_text(encoding="utf-8")) == {"safe": True}
    with pytest.raises(ValueError, match="must stay under"):
        write_private_results({"safe": False}, outside, project_root=tmp_path)


def test_committed_synthetic_benchmark_has_all_categories():
    root = Path(__file__).resolve().parents[2]
    cases = load_benchmark_jsonl(root / "evaluation" / "examples" / "synthetic_benchmark.jsonl")

    assert len(cases) == 13
    assert {case.category for case in cases} == {
        "factual",
        "paraphrase",
        "lexical",
        "table",
        "versioned",
        "conflict",
        "multi_chunk",
        "out_of_corpus",
    }
    assert sum(not case.answerable for case in cases) == 3


def _case(
    case_id,
    category,
    question,
    *,
    required=None,
    acceptable=None,
    answerable=True,
    status="answered",
    terms=None,
    reference=None,
):
    return BenchmarkCase(
        id=case_id,
        category=category,
        question=question,
        answerable=answerable,
        expected_status=status,
        reference_answer=reference,
        required_chunk_ids=required or [],
        acceptable_chunk_ids=acceptable or [],
        expected_terms=terms or [],
    )


def _chunk(chunk_id, text=None):
    return DocumentChunk(
        chunk_id=chunk_id,
        text=text or f"Synthetic content for {chunk_id}",
        source_filename=f"{chunk_id}.pdf",
        source_path=f"synthetic://{chunk_id}.pdf",
        page_numbers=[1],
        section_path=["Synthetic"],
    )


def _result(chunk, rank):
    return RetrievalResult(rank=rank, chunk_id=chunk.chunk_id, score=1.0 / rank, chunk=chunk)


def _citation(chunk):
    return Citation(
        chunk_id=chunk.chunk_id,
        source_filename=chunk.source_filename,
        page_numbers=chunk.page_numbers,
        section_path=chunk.section_path,
    )


@pytest.mark.parametrize("cited_id,valid", [("seed", True), ("expanded", True), ("unrelated", False)])
def test_citation_validity_uses_only_recorded_final_evidence(cited_id, valid):
    from app.evaluation.benchmark import _pipeline_case_result
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.service import GenerationDiagnostics

    chunks = {key: _chunk(key) for key in ("seed", "expanded", "unrelated")}
    trace = GenerationDiagnostics(selected_chunk_ids=("seed", "expanded"),
                                  final_selected_unit_ids=("expanded:s1",))
    result = _pipeline_case_result(
        _case("synthetic-final", "factual", "Synthetic question", required=["expanded"]),
        GroundedAnswer(status="answered", reason="supported", answer=chunks[cited_id].text, citations=[_citation(chunks[cited_id])]),
        [_result(chunks["seed"], 1)], retrieval_latency=0, generation_latency=0,
        total_latency=0, retrieval_error=None, generation_error=None, top_k=1,
        authority_catalog=DocumentAuthorityCatalog(tuple(chunks.values())), generation_diagnostics=trace,
    )
    assert result["citation_checks"] == [valid]
    assert result["grounded"] is valid
    assert result["retrieved_chunk_ids"] == ["seed"]
    assert result["final_evidence_chunk_ids"] == ["seed", "expanded"]
    assert result["final_selected_unit_ids"] == ["expanded:s1"]
    assert result["final_evidence"][1]["origin"] == "post_retrieval"
    assert result["failure_type"] == "retrieval_miss"


@pytest.mark.parametrize("cited_id", ["missing", "seed"])
def test_ordinary_grounding_does_not_resolve_missing_final_ids_from_original_retrieval(cited_id):
    from app.evaluation.benchmark import _pipeline_case_result
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.service import GenerationDiagnostics

    seed = _chunk("seed", "Employees receive 24 days of annual leave.")
    missing = _chunk("missing", seed.text)
    cited = missing if cited_id == "missing" else seed
    result = _pipeline_case_result(
        _case("synthetic-unresolved", "factual", "How much annual leave?", required=["seed"]),
        GroundedAnswer(status="answered", reason="supported", answer=cited.text, citations=[_citation(cited)]),
        [_result(seed, 1)], retrieval_latency=0, generation_latency=0, total_latency=0,
        retrieval_error=None, generation_error=None, top_k=1,
        authority_catalog=DocumentAuthorityCatalog((seed,)),
        generation_diagnostics=GenerationDiagnostics(selected_chunk_ids=("missing",)),
    )
    assert result["unresolved_final_evidence_chunk_ids"] == ["missing"]
    assert result["final_evidence"] == []
    assert result["citation_checks"] == [False]
    assert result["grounded"] is False
    assert result["retrieved_chunk_ids"] == ["seed"]


@pytest.mark.parametrize("cited_id,grounded", [("seed", True), ("catalog-only", False)])
def test_service_without_final_evidence_diagnostics_keeps_original_grounding(cited_id, grounded):
    from app.generation.authority import DocumentAuthorityCatalog

    chunks = {key: _chunk(key, "Employees receive 24 days of annual leave.")
              for key in ("seed", "catalog-only")}
    case = _case("synthetic-fallback", "factual", "How much annual leave?", required=["seed"])
    answer = GroundedAnswer(status="answered", reason="supported", answer=chunks[cited_id].text,
                            citations=[_citation(chunks[cited_id])])
    service = StaticGenerationService({case.question: answer})
    service.authority_catalog = DocumentAuthorityCatalog(tuple(chunks.values()))
    evaluation = evaluate_pipeline(
        "synthetic", StaticRetriever({case.question: [_result(chunks["seed"], 1)]}), service, [case], top_k=1,
    )
    [result] = evaluation.report["cases"]
    assert result["final_evidence_provenance_source"] == "original_retrieval"
    assert result["final_evidence_chunk_ids"] == ["seed"]
    assert result["grounded"] is grounded
    assert result["citations_valid"] is grounded
    assert evaluation.ragas_records[0].retrieval_results == (_result(chunks["seed"], 1),)


@pytest.mark.parametrize("field,value", [("source_filename", "wrong.pdf"), ("page_numbers", [99]),
                                         ("section_path", ["Wrong section"])])
def test_final_evidence_citation_preserves_metadata_checks(field, value):
    from app.evaluation.benchmark import _pipeline_case_result
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.service import GenerationDiagnostics

    seed, expanded = _chunk("seed"), _chunk("expanded")
    citation = _citation(expanded).model_copy(update={field: value})
    result = _pipeline_case_result(
        _case("synthetic-metadata", "factual", "Synthetic question", required=["expanded"]),
        GroundedAnswer(status="answered", reason="supported", answer=expanded.text, citations=[citation]), [_result(seed, 1)],
        retrieval_latency=0, generation_latency=0, total_latency=0, retrieval_error=None,
        generation_error=None, top_k=1, authority_catalog=DocumentAuthorityCatalog((seed, expanded)),
        generation_diagnostics=GenerationDiagnostics(selected_chunk_ids=("expanded",)),
    )
    assert result["citation_checks"] == [False]
    checks = result["citation_check_details"][0]["checks"]
    assert checks[field] is False and checks["chunk_id"] is True
