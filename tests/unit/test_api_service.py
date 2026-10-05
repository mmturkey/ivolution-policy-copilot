import json
import threading

import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.config import Settings
from app.generation.models import Citation, GroundedAnswer
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk, IngestedDocument
from app.retrieval.models import RetrievalResult
from app.services import IngestionFailedError, IngestionSummary, RagService
from app.services.rag_service import RetrievalState


API_KEY = "synthetic-unit-test-key"


class FakeService:
    def __init__(self, answer=None, health=None, error=None):
        self.answer = answer or _answered()
        self.health_result = health or {
            "status": "ok",
            "api": "ok",
            "ollama": "ok",
            "model": "available",
            "retrieval_ready": True,
        }
        self.error = error

    def health(self):
        return self.health_result

    def ingest(self, _files):
        if self.error:
            raise self.error
        return IngestionSummary("completed", 1, 2)

    def query(self, _question):
        if self.error:
            raise self.error
        return self.answer


class StaticRetriever:
    def __init__(self, results=None):
        self.results = list(results or [])

    def search(self, _query, *, top_k=5):
        return self.results[:top_k]


class StaticGenerationService:
    def __init__(self, answer):
        self.answer_result = answer

    def answer(self, _question, _evidence):
        return self.answer_result


class StaticGenerator:
    def __init__(self, output):
        self.output = output

    def generate(self, _prompt):
        return self.output


class StaticHealthChecker:
    def __init__(self, ollama=True, model=True):
        self.result = (ollama, model)

    def check(self):
        return self.result


def _citation(chunk_id="synthetic-0001"):
    return Citation(
        chunk_id=chunk_id,
        source_filename="synthetic_policy.pdf",
        page_numbers=[4],
        section_path=["Annual Leave"],
    )


def _answered():
    return GroundedAnswer(
        status="answered",
        answer="Employees receive 24 annual leave days.",
        citations=[_citation()],
        reason="supported",
    )


def test_missing_api_key_is_rejected(tmp_path):
    response = _client(tmp_path).post("/query", json={"question": "Synthetic question?"})

    assert response.status_code == 401


def test_incorrect_api_key_is_rejected_without_echoing_key(tmp_path):
    response = _client(tmp_path).post(
        "/query",
        json={"question": "Synthetic question?"},
        headers={"X-API-Key": "wrong-secret-value"},
    )

    assert response.status_code == 401
    assert "wrong-secret-value" not in response.text
    assert API_KEY not in response.text


def test_correct_api_key_allows_request(tmp_path):
    response = _authorized(_client(tmp_path), "/query", {"question": "Synthetic question?"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")


def test_missing_server_api_key_configuration_fails_closed(tmp_path):
    settings = _settings(tmp_path, api_key="")
    client = TestClient(create_app(settings=settings, rag_service=FakeService()))

    response = client.post(
        "/query",
        json={"question": "Synthetic question?"},
        headers={"X-API-Key": API_KEY},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "API authentication is not configured."}


def test_placeholder_server_api_key_configuration_fails_closed(tmp_path):
    settings = _settings(tmp_path, api_key="replace-with-generated-key")
    client = TestClient(create_app(settings=settings, rag_service=FakeService()))

    response = client.post(
        "/query",
        json={"question": "Synthetic question?"},
        headers={"X-API-Key": "replace-with-generated-key"},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "API authentication is not configured."}


def test_non_loopback_ollama_configuration_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="loopback"):
        _settings(tmp_path, ollama_base_url="https://api.example.com")


def test_compose_ollama_service_url_is_allowed(tmp_path):
    settings = _settings(tmp_path, ollama_base_url="http://ollama:11434")

    assert settings.ollama_base_url == "http://ollama:11434"


def test_health_is_public_and_reports_healthy_state(tmp_path):
    response = _client(tmp_path).get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "api": "ok",
        "ollama": "ok",
        "model": "available",
        "retrieval_ready": True,
    }
    assert API_KEY not in response.text


def test_health_sanitizes_ollama_unavailability(tmp_path):
    service = FakeService(
        health={
            "status": "degraded",
            "api": "ok",
            "ollama": "unavailable",
            "model": "unavailable",
            "retrieval_ready": False,
        }
    )

    response = _client(tmp_path, service).get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert set(response.json()) == {"status", "api", "ollama", "model", "retrieval_ready"}


def test_health_distinguishes_missing_model_from_unavailable_ollama(tmp_path):
    settings = _settings(tmp_path)
    service = RagService(settings, health_checker=StaticHealthChecker(ollama=True, model=False))

    response = _client(tmp_path, service).get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "api": "ok",
        "ollama": "ok",
        "model": "missing",
        "retrieval_ready": False,
    }


def test_valid_local_pdf_is_ingested_without_exposing_content_or_paths(tmp_path):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    pdf_path = source_dir / "synthetic.pdf"
    pdf_path.write_bytes(b"synthetic test placeholder")
    service = _real_service(tmp_path)

    response = _authorized(
        _client(tmp_path, service),
        "/ingest",
        {"files": ["synthetic.pdf"]},
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "completed",
        "documents_processed": 1,
        "chunks_created": 1,
        "warnings": [],
    }
    assert "synthetic chunk text" not in response.text
    assert str(tmp_path) not in response.text


@pytest.mark.parametrize(
    "requested_file",
    [
        "https://example.com/document.pdf",
        "../outside.pdf",
        "\\\\server\\share\\document.pdf",
        "notes.txt",
    ],
)
def test_ingest_rejects_non_local_or_unsupported_paths(tmp_path, requested_file):
    response = _authorized(
        _client(tmp_path, _real_service(tmp_path)),
        "/ingest",
        {"files": [requested_file]},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "The ingestion request contains an invalid local PDF path."}
    assert str(tmp_path) not in response.text


def test_ingest_rejects_absolute_path_even_inside_source_directory(tmp_path):
    _prepare_source(tmp_path)
    absolute_path = str((tmp_path / "source" / "synthetic.pdf").resolve())

    response = _authorized(
        _client(tmp_path, _real_service(tmp_path)),
        "/ingest",
        {"files": [absolute_path]},
    )

    assert response.status_code == 422
    assert absolute_path not in response.text


def test_ingest_failure_is_sanitized_and_keeps_active_index(tmp_path):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    (source_dir / "synthetic.pdf").write_bytes(b"synthetic")
    service = _real_service(tmp_path, ingestion_error=RuntimeError("secret extracted content"))

    response = _authorized(
        _client(tmp_path, service),
        "/ingest",
        {"files": ["synthetic.pdf"]},
    )

    assert response.status_code == 422
    assert "secret extracted content" not in response.text
    assert response.json()["detail"] == IngestionFailedError.public_message


@pytest.mark.parametrize(
    ("answer", "expected_status", "citation_count"),
    [
        (_answered(), "answered", 1),
        (GroundedAnswer(status="refused", answer=None, citations=[], reason="insufficient_evidence"), "refused", 0),
        (
            GroundedAnswer(
                status="conflict",
                answer="The supplied evidence contains unresolved conflicting policy values.",
                citations=[_citation("policy-a"), _citation("policy-b")],
                reason="unresolved_conflict:generic_limit",
            ),
            "conflict",
            2,
        ),
    ],
)
def test_query_streams_structured_final_statuses(tmp_path, answer, expected_status, citation_count):
    response = _authorized(
        _client(tmp_path, FakeService(answer=answer)),
        "/query",
        {"question": "What does the synthetic policy say?"},
    )
    events = _events(response.text)

    assert response.status_code == 200
    assert events[0] == ("status", {"status": expected_status})
    assert sum(event == "citation" for event, _data in events) == citation_count
    assert events[-1][0] == "complete"
    assert all("source_path" not in data for _event, data in events)


def test_answer_stream_emits_deltas_then_structured_citation(tmp_path):
    response = _authorized(
        _client(tmp_path),
        "/query",
        {"question": "How many leave days?"},
    )
    events = _events(response.text)

    assert [event for event, _data in events] == ["status", "answer_delta", "citation", "complete"]
    citation = next(data for event, data in events if event == "citation")
    assert citation == {
        "chunk_id": "synthetic-0001",
        "source_filename": "synthetic_policy.pdf",
        "page_numbers": [4],
        "section_path": ["Annual Leave"],
    }


def test_refusal_stream_contains_no_answer_or_citation(tmp_path):
    answer = GroundedAnswer(status="refused", answer=None, citations=[], reason="unsupported_answer")
    response = _authorized(
        _client(tmp_path, FakeService(answer=answer)),
        "/query",
        {"question": "Unsupported question?"},
    )

    assert [event for event, _data in _events(response.text)] == ["status", "complete"]


def test_empty_question_returns_sanitized_validation_error(tmp_path):
    response = _authorized(_client(tmp_path), "/query", {"question": "   "})

    assert response.status_code == 422
    assert response.json()["detail"] == "Request validation failed."
    assert "   " not in response.text


def test_excessively_long_question_is_rejected_without_echoing_it(tmp_path):
    question = "sensitive" * 251

    response = _authorized(_client(tmp_path), "/query", {"question": question})

    assert response.status_code == 422
    assert question not in response.text


def test_query_without_active_index_returns_503(tmp_path):
    settings = _settings(tmp_path)
    service = RagService(
        settings,
        generation_service=StaticGenerationService(_answered()),
        health_checker=StaticHealthChecker(),
    )

    response = _authorized(
        _client(tmp_path, service),
        "/query",
        {"question": "Synthetic question?"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Retrieval is not ready. Ingest documents before querying."


def test_hallucinated_citation_is_refused_before_streaming(tmp_path):
    chunk = _chunk(tmp_path)
    result = RetrievalResult(rank=1, chunk_id=chunk.chunk_id, score=1.0, chunk=chunk)
    raw = json.dumps(
        {
            "status": "answered",
            "answer": "Employees receive 24 annual leave days.",
            "citation_chunk_ids": ["invented-chunk"],
            "reason": "supported",
        }
    )
    service = _real_service(
        tmp_path,
        retriever=StaticRetriever([result]),
        generation_service=GroundedGenerationService(StaticGenerator(raw), generation_mode="freeform"),
    )
    _prepare_source(tmp_path)
    service.ingest(["synthetic.pdf"])

    response = _authorized(
        _client(tmp_path, service),
        "/query",
        {"question": "How many leave days?"},
    )
    events = _events(response.text)

    assert events[0] == ("status", {"status": "refused"})
    assert all(event != "citation" for event, _data in events)
    assert "invented-chunk" not in response.text


def test_unverified_model_text_cannot_be_streamed(tmp_path):
    approved = GroundedAnswer(
        status="refused",
        answer=None,
        citations=[],
        reason="unsupported_answer",
    )
    service = FakeService(answer=approved)
    service.raw_model_text = "UNVERIFIED PRIVATE MODEL OUTPUT"

    response = _authorized(
        _client(tmp_path, service),
        "/query",
        {"question": "Synthetic question?"},
    )

    assert "UNVERIFIED PRIVATE MODEL OUTPUT" not in response.text


def test_local_model_failure_maps_to_sanitized_503(tmp_path):
    service = _real_service(
        tmp_path,
        generation_service=StaticGenerationService(
            GroundedAnswer(status="refused", answer=None, citations=[], reason="ollama_unavailable")
        ),
    )
    _prepare_source(tmp_path)
    service.ingest(["synthetic.pdf"])

    response = _authorized(
        _client(tmp_path, service),
        "/query",
        {"question": "Synthetic question?"},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "The local generation service is unavailable."}


def test_unexpected_exception_does_not_leak_details(tmp_path):
    service = FakeService(error=RuntimeError("C:\\private\\company.pdf secret content"))

    response = _authorized(
        _client(tmp_path, service, raise_server_exceptions=False),
        "/query",
        {"question": "Synthetic question?"},
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error."}
    assert "company.pdf" not in response.text


def test_ingest_atomically_replaces_state_after_build_completes(tmp_path):
    _prepare_source(tmp_path, "first.pdf")
    _prepare_source(tmp_path, "second.pdf")
    build_started = threading.Event()
    allow_build = threading.Event()
    builders = [StaticRetriever(), StaticRetriever()]
    calls = 0

    def index_builder(_chunks):
        nonlocal calls
        retriever = builders[calls]
        calls += 1
        if calls == 2:
            build_started.set()
            assert allow_build.wait(timeout=2)
        return RetrievalState(retriever=retriever, chunk_count=1)

    answer = _answered()
    service = _real_service(
        tmp_path,
        index_builder=index_builder,
        generation_service=StaticGenerationService(answer),
    )
    service.ingest(["first.pdf"])
    worker = threading.Thread(target=service.ingest, args=(["second.pdf"],))
    worker.start()
    assert build_started.wait(timeout=2)

    assert service.query("Question during rebuild?") == answer
    with service._state_lock:
        assert service._state is not None
        assert service._state.retriever is builders[0]

    allow_build.set()
    worker.join(timeout=2)
    assert not worker.is_alive()
    with service._state_lock:
        assert service._state is not None
        assert service._state.retriever is builders[1]


def _client(tmp_path, service=None, *, raise_server_exceptions=True):
    settings = _settings(tmp_path)
    app = create_app(settings=settings, rag_service=service or FakeService())
    return TestClient(app, raise_server_exceptions=raise_server_exceptions)


def test_extractive_result_preserves_json_and_sse_contracts(tmp_path):
    from app.evaluation.extractive_generation import FixedOrderScorer
    from app.generation.evidence import StatementEvidenceSelector
    from app.api.schemas import QueryResponse
    item = _chunk(tmp_path)
    generator = StaticGenerator('{"status":"answered","evidence_ids":["E1"]}')
    service = GroundedGenerationService(generator,
        evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
    answer = service.answer("How many annual leave days?", [RetrievalResult(rank=1, score=1, chunk_id=item.chunk_id, chunk=item)])
    assert answer.status == "answered"
    payload = QueryResponse.model_validate(answer.model_dump()).model_dump()
    assert set(payload) == {"status", "answer", "citations", "reason"}
    assert payload["citations"][0]["chunk_id"] == item.chunk_id
    response = _authorized(_client(tmp_path, FakeService(answer)), "/query", {"question": "Annual leave?"})
    events = _events(response.text)
    assert events[0] == ("status", {"status": "answered"})
    assert "".join(data["text"] for name, data in events if name == "answer_delta") == item.text
    assert [data["chunk_id"] for name, data in events if name == "citation"] == [item.chunk_id]
    assert events[-1][0] == "complete" and '"E1"' not in response.text


def test_api_defaults_match_extractive_service_and_ollama_schema(tmp_path):
    from app.generation.models import EvidenceSelectionGeneration
    settings = _settings(tmp_path)
    service = RagService(settings)
    assert settings.generation_mode == service._generation_service.generation_mode == "extractive"
    assert service._generation_service.generator.output_schema is EvidenceSelectionGeneration


def _authorized(client, path, payload):
    return client.post(path, json=payload, headers={"X-API-Key": API_KEY})


def _settings(tmp_path, *, api_key=API_KEY, ollama_base_url="http://localhost:11434"):
    return Settings(
        api_key=api_key,
        ollama_base_url=ollama_base_url,
        ollama_model="llama3:8b-instruct-q4_K_M",
        source_dir=(tmp_path / "source").resolve(),
        index_dir=(tmp_path / "indexes").resolve(),
        model_artifacts_dir=(tmp_path / "models").resolve(),
    )


def _real_service(
    tmp_path,
    *,
    ingestion_error=None,
    retriever=None,
    index_builder=None,
    generation_service=None,
):
    def ingestion_runner(paths):
        if ingestion_error:
            raise ingestion_error
        return [
            IngestedDocument(
                source_filename=path.name,
                source_path=str(path),
                chunk_count=1,
                chunks=[_chunk(tmp_path)],
            )
            for path in paths
        ]

    builder = index_builder or (
        lambda chunks: RetrievalState(retriever=retriever or StaticRetriever(), chunk_count=len(chunks))
    )
    return RagService(
        _settings(tmp_path),
        ingestion_runner=ingestion_runner,
        index_builder=builder,
        generation_service=generation_service or StaticGenerationService(_answered()),
        health_checker=StaticHealthChecker(),
    )


def _prepare_source(tmp_path, filename="synthetic.pdf"):
    source_dir = tmp_path / "source"
    source_dir.mkdir(exist_ok=True)
    (source_dir / filename).write_bytes(b"synthetic test placeholder")


def _chunk(tmp_path):
    return DocumentChunk(
        chunk_id="synthetic-0001",
        text="Employees receive 24 annual leave days.",
        source_filename="synthetic_policy.pdf",
        source_path=str((tmp_path / "source" / "synthetic_policy.pdf").resolve()),
        page_numbers=[4],
        section_path=["Annual Leave"],
    )


def _events(body):
    events = []
    for block in body.strip().split("\n\n"):
        lines = block.splitlines()
        event = lines[0].removeprefix("event: ")
        data = json.loads(lines[1].removeprefix("data: "))
        events.append((event, data))
    return events
