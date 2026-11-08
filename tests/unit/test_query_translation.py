import json
import logging
import urllib.error
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.config import Settings
from app.generation.models import GroundedAnswer
from app.generation.synthetic import build_generation_corpus
from app.retrieval.models import RetrievalResult
from app.services.query_translation import (
    QueryTranslationError, QueryTranslationService, TranslationDiagnostics,
    TRANSLATION_SYSTEM, contains_arabic_script,
)
from app.services.rag_service import (
    QueryTranslationServiceError, QueryValidationError, RagService, RetrievalState,
)


CASES = [json.loads(line) for line in (Path(__file__).resolve().parents[2] /
         "evaluation/examples/arabic_query_translation.jsonl").read_text(encoding="utf-8").splitlines()]


def settings(tmp_path, **changes):
    return replace(Settings(api_key="synthetic-key", ollama_base_url="http://localhost:11434",
                            ollama_model="synthetic-model", source_dir=tmp_path, index_dir=tmp_path,
                            model_artifacts_dir=tmp_path), **changes)


def service(tmp_path, **changes):
    generation = Mock()
    generation.answer.return_value = GroundedAnswer(status="refused", answer=None, citations=[], reason="insufficient_evidence")
    rag = RagService(settings(tmp_path, **changes), generation_service=generation)
    retriever = Mock()
    retriever.search.return_value = []
    rag._state = RetrievalState(retriever, 1)
    return rag, retriever, generation


def transport(monkeypatch, output):
    calls = []
    def request(req, *, timeout):
        calls.append((json.loads(req.data), timeout, req.full_url))
        if isinstance(output, Exception):
            raise output
        return BytesIO(json.dumps({"response": output}).encode())
    monkeypatch.setattr("urllib.request.urlopen", request)
    return calls


@pytest.mark.parametrize("query,expected", [
    ("English VPN / SSO / MFA / HR / API?", False), ("Policy ٢٤ / ۱۲?", False),
    ("؟،؛٪", False), ("", False), ("  ", False), ("Café policy?", False),
    ("هل يمكن؟", True), ("ينفع VPN؟", True), ("هَلْ", True),
    ("\u064e", True), ("\ufefb", True), ("\U0001ee00", True),
])
def test_script_detection(query, expected):
    assert contains_arabic_script(query) is expected


@pytest.mark.parametrize("query", ["How many leave days?", "Policy ٢٤?", "Café policy?"])
def test_english_bypasses_translation_service(tmp_path, query):
    rag, retriever, generation = service(tmp_path)
    rag._translation_service.translate = Mock(side_effect=AssertionError("must bypass"))
    trace = TranslationDiagnostics()
    rag.query("  " + query + "  ", translation_diagnostics=trace)
    rag._translation_service.translate.assert_not_called()
    retriever.search.assert_called_once_with(query, top_k=5)
    generation.answer.assert_called_once_with(query, [])
    assert trace.translation_llm_calls == 0
    assert trace.translation_status == "bypassed"


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_arabic_one_call_and_translated_pipeline_input(tmp_path, monkeypatch, caplog, case):
    calls = transport(monkeypatch, case["expected_translation"])
    rag, retriever, generation = service(tmp_path)
    trace = TranslationDiagnostics()
    with caplog.at_level(logging.INFO, logger="app.services.rag_service"):
        rag.query(case["query"], translation_diagnostics=trace)
    retriever.search.assert_called_once_with(case["expected_translation"], top_k=5)
    generation.answer.assert_called_once_with(case["expected_translation"], [])
    assert len(calls) == trace.translation_llm_calls == 1
    payload, timeout, url = calls[0]
    assert payload["system"] == TRANSLATION_SYSTEM
    assert json.loads(payload["prompt"].split("\n", 1)[1]) == case["query"]
    assert case["query"] in payload["prompt"]  # Give the model Arabic letters, not Unicode escape text.
    assert case["query"] not in payload["system"]
    assert payload["stream"] is False and "format" not in payload
    assert payload["model"] == "synthetic-model" and timeout == 30
    assert url == "http://localhost:11434/api/generate"
    assert trace.translation_applied and trace.arabic_script_present
    assert trace.translation_status == "succeeded" and trace.translation_seconds >= 0
    record = caplog.records[-1]
    assert record.translation_llm_calls == 1
    assert case["query"] not in str(record.__dict__)
    assert case["expected_translation"] not in str(record.__dict__)


@pytest.mark.parametrize("output", ["", "  ", None, [], "null", "None", "true", "false", "{}", '{"query":"Hello"}', "123", "مرحبا",
    "```English```", "<think>reasoning</think>Question?", "Question?\nCommentary", "Translation: Question?",
    "English\x00query", "English\u2028query", "x" * 8001])
def test_invalid_translation_fails_closed(tmp_path, monkeypatch, output):
    calls = transport(monkeypatch, output)
    rag, retriever, generation = service(tmp_path)
    trace = TranslationDiagnostics()
    with pytest.raises(QueryTranslationServiceError):
        rag.query("كام يوم إجازة؟", translation_diagnostics=trace)
    retriever.search.assert_not_called()
    generation.answer.assert_not_called()
    assert len(calls) == trace.translation_llm_calls == 1
    assert trace.translation_status == "failed" and not trace.translation_applied


@pytest.mark.parametrize("failure", [TimeoutError("secret"), urllib.error.URLError("secret"),
    urllib.error.HTTPError("http://localhost", 404, "secret missing model", {}, None)])
def test_translation_failure_is_sanitized_before_sse(tmp_path, monkeypatch, failure):
    calls = transport(monkeypatch, failure)
    rag, retriever, generation = service(tmp_path)
    client = TestClient(create_app(settings=rag.settings, rag_service=rag))
    response = client.post("/query", json={"question": "كام يوم؟"}, headers={"X-API-Key": "synthetic-key"})
    assert response.status_code == 503
    assert response.json() == {"detail": QueryTranslationServiceError.public_message}
    assert "secret" not in response.text and "event:" not in response.text
    assert len(calls) == 1
    retriever.search.assert_not_called()
    generation.answer.assert_not_called()


@pytest.mark.parametrize("raw", [b"[]", b"null", b"not json", b"\xff"])
def test_invalid_ollama_envelope(tmp_path, monkeypatch, raw):
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: BytesIO(raw))
    with pytest.raises(QueryTranslationError):
        QueryTranslationService(settings(tmp_path)).translate("كام يوم؟", diagnostics=TranslationDiagnostics())


@pytest.mark.parametrize("query,output", [
    ("حسب HR-2025-04 إيه المطلوب؟", "What is required under HR policy 2025-04?"),
    ("ينفع VPN من غير MFA؟", "Can I use VPN without authentication?"),
    ("إيه القاعدة في 2025-06-01؟", "What is the rule on June 1st, 2025?"),
])
def test_changed_identifiers_dates_or_acronyms_fail_closed(tmp_path, monkeypatch, query, output):
    calls = transport(monkeypatch, output)
    rag, retriever, generation = service(tmp_path)
    with pytest.raises(QueryTranslationServiceError):
        rag.query(query)
    assert len(calls) == 1
    retriever.search.assert_not_called()
    generation.answer.assert_not_called()


def test_disabled_preserves_original_arabic_query(tmp_path, monkeypatch):
    calls = transport(monkeypatch, AssertionError("no calls"))
    rag, retriever, generation = service(tmp_path, arabic_query_translation_enabled=False)
    trace = TranslationDiagnostics()
    rag.query("  كام يوم؟  ", translation_diagnostics=trace)
    retriever.search.assert_called_once_with("كام يوم؟", top_k=5)
    generation.answer.assert_called_once_with("كام يوم؟", [])
    assert not calls and trace.translation_status == "disabled"
    assert trace.arabic_script_present and trace.translation_llm_calls == 0


@pytest.mark.parametrize("query", ["", "   ", "\t\n", "س" * 2001])
def test_invalid_queries_do_not_translate(tmp_path, query):
    rag, retriever, generation = service(tmp_path)
    rag._translation_service.translate = Mock()
    with pytest.raises(QueryValidationError):
        rag.query(query)
    rag._translation_service.translate.assert_not_called()
    retriever.search.assert_not_called()


def test_translation_settings(monkeypatch, tmp_path):
    monkeypatch.setenv("ARABIC_QUERY_TRANSLATION_ENABLED", "false")
    monkeypatch.setenv("ARABIC_TRANSLATION_MODEL", "  translator:local  ")
    monkeypatch.setenv("ARABIC_TRANSLATION_TIMEOUT_SECONDS", "45")
    configured = Settings.from_env()
    assert not configured.arabic_query_translation_enabled
    translator = QueryTranslationService(configured)
    assert translator.model == "translator:local"
    assert translator.generator.config.timeout_seconds == 45
    assert QueryTranslationService(settings(tmp_path, arabic_translation_model=" ")).model == "synthetic-model"


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf")])
def test_invalid_translation_timeout(tmp_path, timeout):
    with pytest.raises(ValueError, match="ARABIC_TRANSLATION_TIMEOUT_SECONDS"):
        settings(tmp_path, arabic_translation_timeout_seconds=timeout)


@pytest.mark.parametrize("generation_output", [
    {"status": "answered", "answer": "Employees receive 24 annual leave days.", "citation_chunk_ids": ["hr-leave-2025-0001"], "reason": "supported"},
    {"status": "answered", "answer": "Employees receive 24 annual leave days.", "citation_chunk_ids": ["invented"], "reason": "supported"},
    {"status": "refused", "answer": None, "citation_chunk_ids": [], "reason": "insufficient_evidence"},
])
def test_english_and_arabic_generation_citations_and_sse_equivalence(tmp_path, monkeypatch, generation_output):
    english = "How many leave days?"
    calls = []
    def request(req, **kwargs):
        payload = json.loads(req.data)
        calls.append(payload)
        return BytesIO(json.dumps({"response": english if "system" in payload else json.dumps(generation_output)}).encode())
    monkeypatch.setattr("urllib.request.urlopen", request)
    chunk = next(c for c in build_generation_corpus() if c.chunk_id == "hr-leave-2025-0001")
    evidence = [RetrievalResult(rank=1, chunk_id=chunk.chunk_id, score=1, chunk=chunk)]
    results, requests = [], []
    for enabled, query in [(False, english), (True, english), (True, "كام يوم إجازة؟")]:
        rag = RagService(settings(tmp_path, generation_mode="freeform", arabic_query_translation_enabled=enabled))
        retriever = Mock()
        retriever.search.return_value = evidence
        rag._state = RetrievalState(retriever, 1)
        calls.clear()
        client = TestClient(create_app(settings=rag.settings, rag_service=rag))
        response = client.post("/query", json={"question": query}, headers={"X-API-Key": "synthetic-key"})
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        retriever.search.assert_called_once_with(english, top_k=5)
        results.append(response.text)
        requests.append(list(calls))
    assert results[0] == results[1] == results[2]
    assert requests[0] == requests[1]  # Includes the exact original generation payload/schema.
    assert not any("system" in call for call in requests[1])
    assert len(requests[2]) == len(requests[1]) + 1
    assert requests[2][1:] == requests[1]
