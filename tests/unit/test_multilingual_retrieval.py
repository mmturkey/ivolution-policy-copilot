import inspect
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from app.evaluation.benchmark import BenchmarkCase, load_benchmark_jsonl, load_document_chunks_jsonl
from app.evaluation.multilingual import evaluate_multilingual_configuration
from app.ingestion import DocumentChunk
from app.retrieval import BM25Retriever, DenseRetriever, ReciprocalRankFusionRetriever, RerankingRetriever, CrossEncoderReranker
from app.retrieval.dense import SentenceTransformerEmbeddingModel
from app.retrieval.rerank import SentenceTransformersCrossEncoderModel
from app.retrieval import multilingual as models
from scripts import evaluate_multilingual_retrieval as cli


class FakeEmbedding:
    def __init__(self):
        self.inputs = []

    def encode(self, texts, **kwargs):
        self.inputs.append(list(texts))
        return np.asarray([[1., float("approval" in text), float("\u0627" in text)] for text in texts])


class FakeReranker:
    def predict(self, pairs, **kwargs):
        return np.asarray([[float("approval" in evidence)] for _, evidence in pairs])


def corpus():
    chunks = [DocumentChunk(chunk_id="SYN-1", text="Employees require approval.",
                            source_filename="SYNTHETIC_SECRET_FILE.pdf", source_path="SYNTHETIC_SECRET_PATH",
                            page_numbers=[1], metadata={"chunk_index": 1}),
              DocumentChunk(chunk_id="SYN-2", text="\u0627\u0644\u0645\u0648\u0638\u0641 \u064a\u062d\u062a\u0627\u062c \u0645\u0648\u0627\u0641\u0642\u0629.",
                            source_filename="synthetic-ar.pdf", source_path="synthetic://ar", metadata={"chunk_index": 1})]
    cases = [BenchmarkCase(id="SYN-Q1", category="paraphrase", question="SYNTHETIC_SECRET_QUESTION approval?",
                           required_chunk_ids=["SYN-1"], reference_answer="SYNTHETIC_SECRET_ANSWER",
                           expected_terms=["SYNTHETIC_SECRET_TERM"], notes="SYNTHETIC_SECRET_NOTE")]
    return chunks, cases


@pytest.mark.parametrize("text,language", [("approval", "en"), ("\u0645\u0648\u0627\u0641\u0642\u0629", "ar"),
    ("\u062e\u062f\u0645\u0629 Kubernetes", "mixed"), ("1234", "unknown")])
def test_language_detection_does_not_translate(text, language):
    assert models.detect_query_language(text) == language


def test_normalization_is_deterministic_conservative_and_query_only():
    query = "\u0625\u0640\u0650\u062c\u064e\u0627\u0632\u0629 TLS-1.3 2027-11-20 45%"
    normalized = models.normalize_arabic_query(query)
    assert normalized == "\u0627\u062c\u0627\u0632\u0629 TLS-1.3 2027-11-20 45%"
    assert models.normalize_arabic_query(normalized) == normalized
    assert query != normalized
    assert models.normalize_arabic_query("employee approvals") == "employee approvals"


@pytest.mark.parametrize("query", ["\u0645\u0648\u0627\u0641\u0642\u0629 \u0627\u0644\u0645\u062f\u064a\u0631", "\u062e\u062f\u0645\u0629 PostgreSQL 16.2"])
def test_arabic_and_mixed_queries_reach_embedding_model_unchanged(query):
    encoder = FakeEmbedding()
    wrapped = models.MeasuredEmbeddingModel(encoder)
    assert wrapped.encode([query]).shape == (1, 3)
    assert encoder.inputs == [[query]]


@pytest.mark.parametrize("configuration", list(models.CONFIGURATIONS))
def test_configuration_switching_and_identical_pipeline_depth(configuration, tmp_path):
    chunks, cases = corpus()
    requested = []
    def loader(name, *, kind, **kwargs):
        requested.append((name, kind))
        return FakeEmbedding() if kind == "dense" else FakeReranker()
    reports = evaluate_multilingual_configuration(chunks, cases, configuration,
        multilingual_cache=tmp_path, loader=loader, excluded_chunk_ids={"SYN-2"})
    spec = models.CONFIGURATIONS[configuration]
    assert requested == [(spec.dense_model, "dense"), (spec.reranker_model, "reranker")]
    assert [report["normalization"] for report in reports] == ["off", "on"]
    assert all(report["retrieval_depth"] == 20 and report["rrf_k"] == 60 for report in reports)
    assert all(report["indexed_chunk_count"] == 2 and report["excluded_candidate_count"] == 1 for report in reports)
    assert all(report["cases"][0]["chunk_ids"] == ["SYN-1"] for report in reports)
    assert all(not report["neighbor_expansion_enabled"] and report["generation_calls"] == 0 for report in reports)


def test_baseline_default_models_and_ranking_are_unchanged(tmp_path):
    assert inspect.signature(SentenceTransformerEmbeddingModel).parameters["model_name"].default == models.CURRENT_DENSE
    assert inspect.signature(SentenceTransformersCrossEncoderModel).parameters["model_name"].default == models.CURRENT_RERANKER
    chunks, cases = corpus()
    embedding, scoring = models.MeasuredEmbeddingModel(FakeEmbedding()), models.MeasuredRerankerModel(FakeReranker())
    baseline = RerankingRetriever(ReciprocalRankFusionRetriever([
        BM25Retriever(chunks), DenseRetriever(chunks, embedding_model=embedding)], retrieval_depth=20, rrf_k=60),
        CrossEncoderReranker(scoring), candidate_depth=20)
    expected = [result.chunk_id for result in baseline.search(cases[0].question, top_k=10)]
    report = evaluate_multilingual_configuration(chunks, cases, "A", multilingual_cache=tmp_path,
        normalizations=(False,), loader=lambda name, kind, **kwargs: FakeEmbedding() if kind == "dense" else FakeReranker())[0]
    assert report["cases"][0]["chunk_ids"] == expected


@pytest.mark.parametrize("output", [np.asarray([2., -3.]), np.asarray([[2.], [-3.]])])
def test_single_logit_reranker_output_handling(output):
    class Scorer:
        def predict(self, pairs, **kwargs):
            return output
    assert models.MeasuredRerankerModel(Scorer()).predict([("q", "a"), ("q", "b")]).tolist() == [2., -3.]


@pytest.mark.parametrize("output", [np.asarray([[1., 2.]]), np.asarray([float("nan")]), np.asarray([])])
def test_invalid_reranker_outputs_fail_without_pair_content(output):
    class Scorer:
        def predict(self, pairs, **kwargs):
            return output
    with pytest.raises(models.ExperimentError, match="^invalid_reranker_output$"):
        models.MeasuredRerankerModel(Scorer()).predict([("SYNTHETIC_SECRET", "SYNTHETIC_SECRET")])


def test_missing_model_fails_offline_without_raw_exception(monkeypatch, tmp_path):
    import huggingface_hub
    calls = []
    def unavailable(*args, **kwargs):
        calls.append(kwargs)
        raise OSError("SYNTHETIC_SECRET_PATH")
    monkeypatch.setattr(huggingface_hub, "snapshot_download", unavailable)
    with pytest.raises(models.ExperimentError) as failure:
        models.load_offline_model(models.MULTILINGUAL_DENSE, kind="dense", multilingual_cache=tmp_path)
    assert str(failure.value) == "model_unavailable_offline"
    assert calls[0]["local_files_only"] is True


def test_manually_downloaded_model_folder_is_used_offline(tmp_path, monkeypatch):
    directory = tmp_path / "bge-reranker-v2-m3"
    directory.mkdir()
    (directory / "config.json").write_text("{}")
    (directory / "model.safetensors").write_bytes(b"synthetic placeholder")
    recorded = []
    fake = FakeReranker()
    def constructor(path, **kwargs):
        recorded.append((path, kwargs))
        return fake
    monkeypatch.setitem(sys.modules, "sentence_transformers", SimpleNamespace(CrossEncoder=constructor))
    assert models.load_offline_model(models.MULTILINGUAL_RERANKER, kind="reranker", multilingual_cache=tmp_path / "cache") is fake
    assert recorded[0][0] == str(directory)
    assert recorded[0][1]["local_files_only"] is True and recorded[0][1]["trust_remote_code"] is False


def test_diagnostics_allow_only_safe_case_fields_and_no_source_content(tmp_path):
    chunks, cases = corpus()
    report = evaluate_multilingual_configuration(chunks, cases, "A", multilingual_cache=tmp_path,
        loader=lambda name, kind, **kwargs: FakeEmbedding() if kind == "dense" else FakeReranker())[0]
    assert "SECRET" not in json.dumps(report) and "synthetic://" not in json.dumps(report)
    assert set(report["cases"][0]) == {"case_id", "detected_query_language", "chunk_ids", "hits", "full_evidence", "mrr@10"}


def test_unanswerable_cases_stay_out_of_retrieval_denominators(tmp_path):
    chunks, cases = corpus()
    cases.append(BenchmarkCase(id="SYN-REFUSE", category="out_of_corpus", question="Unavailable synthetic rule?",
                               answerable=False, expected_status="refused"))
    report = evaluate_multilingual_configuration(chunks, cases, "A", multilingual_cache=tmp_path,
        loader=lambda name, kind, **kwargs: FakeEmbedding() if kind == "dense" else FakeReranker())[0]
    assert report["overall"]["case_count"] == 2 and report["overall"]["answerable_denominator"] == 1
    assert report["cases"][1]["hits"] == {} and report["cases"][1]["mrr@10"] is None


def test_synthetic_benchmark_balanced_nontrivial_and_complete():
    root = Path(__file__).resolve().parents[2]
    chunks = load_document_chunks_jsonl(root / "evaluation/examples/multilingual_chunks.jsonl")
    cases = load_benchmark_jsonl(root / "evaluation/examples/multilingual_benchmark.jsonl")
    by_id = {chunk.chunk_id: chunk for chunk in chunks}
    directions = {}
    for case in cases:
        direction = (models.primary_language(case.question), models.primary_language(by_id[case.required_chunk_ids[0]].text))
        directions[direction] = directions.get(direction, 0) + 1
        assert set(case.required_chunk_ids) <= set(by_id)
    assert len(cases) == 24 and len(chunks) == 58
    assert directions == {("en", "en"): 6, ("ar", "ar"): 6, ("en", "ar"): 6, ("ar", "en"): 6}
    assert any(len(case.required_chunk_ids) > 1 for case in cases)


def test_cli_rejects_neighbor_expansion_and_sanitizes_argument_errors():
    with pytest.raises(models.ExperimentError, match="^invalid_arguments$"):
        cli.parse_args(["--synthetic", "--neighbor-expansion", "SYNTHETIC_SECRET"])


def test_missing_candidates_do_not_break_existing_baseline(monkeypatch):
    chunks, cases = corpus()
    monkeypatch.setattr(cli, "load_document_chunks_jsonl", lambda path: chunks)
    monkeypatch.setattr(cli, "load_benchmark_jsonl", lambda path: cases)
    def evaluate(chunks, cases, configuration, **kwargs):
        if configuration == "B":
            raise models.ExperimentError("model_unavailable_offline")
        return [{"configuration": configuration, "status": "completed", "cases": []}]
    monkeypatch.setattr(cli, "evaluate_multilingual_configuration", evaluate)
    report = cli.run(cli.parse_args(["--synthetic", "--configuration", "A", "--configuration", "B", "--aggregate-only"]))
    assert report["status"] == "partial"
    assert report["results"][0] == {"configuration": "A", "status": "completed"}
    assert report["results"][1]["reason"] == "model_unavailable_offline"


@pytest.mark.parametrize("error", [OSError("SYNTHETIC_SECRET_PATH"),
                                  ValueError("SYNTHETIC_SECRET_QUESTION_AND_CONTEXT")])
def test_cli_sanitizes_input_and_execution_failures(monkeypatch, capsys, error):
    monkeypatch.setattr(sys, "argv", ["evaluate_multilingual_retrieval.py", "--synthetic"])
    def fail(args):
        raise error
    monkeypatch.setattr(cli, "run", fail)
    with pytest.raises(SystemExit) as failure:
        cli.main()
    assert failure.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert json.loads(output.err) == {"status": "failed", "reason": "experiment_failed"}
    assert "SECRET" not in output.err
