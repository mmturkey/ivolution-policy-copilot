import urllib.error
from io import BytesIO

import pytest

from app.generation.ollama import GenerationError, OllamaConfig, OllamaGenerator
from app.generation.service import GroundedGenerationService
from app.generation.synthetic import build_generation_corpus, build_generation_evaluation_cases
from app.generation.evaluation import evaluate_generation_service
from app.evaluation.benchmark import BenchmarkCase, evaluate_pipeline
from app.retrieval.models import RetrievalResult


@pytest.mark.parametrize("failure", [TimeoutError("secret"), ConnectionError("secret"), urllib.error.URLError("secret")])
@pytest.mark.parametrize("mode", ["extractive", "freeform"])
def test_transport_failure_is_typed(monkeypatch, failure, mode):
    def fail(*args, **kwargs):
        assert kwargs["timeout"] == 120
        raise failure
    monkeypatch.setattr("urllib.request.urlopen", fail)
    generator = OllamaGenerator(OllamaConfig(timeout_seconds=120), generation_mode=mode)
    with pytest.raises(GenerationError) as error:
        generator.generate("Synthetic prompt")
    assert "secret" not in str(error.value)


@pytest.mark.parametrize("body", [b"not json", b"[]", b"null", b'{"response": {}}', b'{"response": ""}', b"\xff"])
def test_unusable_ollama_envelope_is_typed(monkeypatch, body):
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **kw: BytesIO(body))
    with pytest.raises(GenerationError):
        OllamaGenerator().generate("Synthetic prompt")


def test_evaluations_do_not_credit_failure_as_refusal():
    class FailedService:
        def answer(self, *args, **kwargs):
            raise GenerationError("ollama_timeout")
    case = BenchmarkCase(id="synthetic-failure", category="out_of_corpus", question="Synthetic?",
                         answerable=False, expected_status="refused")
    class Retriever:
        def search(self, *args, **kwargs):
            return []
    pipeline = evaluate_pipeline("synthetic", Retriever(), FailedService(), [case])
    assert pipeline.report["status"] == "incomplete"
    assert pipeline.report["infrastructure_errors"] == 1
    assert pipeline.report["metrics"]["refusal_recall"] == 0
    assert pipeline.report["cases"][0]["actual_status"] == "error"
    assert pipeline.report["cases"][0]["failure_type"] == "generation_error"
    assert not pipeline.ragas_records
    cases = [c for c in build_generation_evaluation_cases() if c.expected_status == "refused"]
    report = evaluate_generation_service(FailedService(), cases, {c.case_id: [] for c in cases})
    assert report["status"] == "incomplete"
    assert report["metrics"]["refusal_correctness"] == 0


def test_timeout_configuration_from_environment(monkeypatch):
    monkeypatch.setenv("OLLAMA_TIMEOUT_SECONDS", "120")
    assert OllamaConfig.from_env().timeout_seconds == 120


@pytest.mark.parametrize("failure", [TimeoutError("secret"), ConnectionError("secret"), GenerationError("ollama_unavailable"), "not json", None])
def test_generation_and_api_propagate_operational_errors(tmp_path, failure):
    from app.config import Settings
    from app.services.rag_service import RagService, RetrievalState, ModelServiceError
    from app.api.main import create_app
    from fastapi.testclient import TestClient
    chunk = build_generation_corpus()[0]
    evidence = [RetrievalResult(rank=1, chunk_id=chunk.chunk_id, score=1, chunk=chunk)]
    class FailedGenerator:
        def generate(self, prompt):
            if isinstance(failure, Exception):
                raise failure
            return failure
    generation = GroundedGenerationService(FailedGenerator(), generation_mode="freeform")
    with pytest.raises(GenerationError):
        generation.answer("Synthetic policy?", evidence)
    settings = Settings(api_key="synthetic-key", ollama_base_url="http://localhost:11434",
                        ollama_model="synthetic", source_dir=tmp_path, index_dir=tmp_path,
                        model_artifacts_dir=tmp_path)
    service = RagService(settings, generation_service=generation)
    class Retriever:
        def search(self, *args, **kwargs):
            return evidence
    service._state = RetrievalState(Retriever(), len(evidence))
    with pytest.raises(ModelServiceError):
        service.query("Synthetic policy?")
    client = TestClient(create_app(settings=settings, rag_service=service))
    response = client.post("/query", json={"question": "Synthetic policy?"}, headers={"X-API-Key": "synthetic-key"})
    assert response.status_code == 503
    assert "secret" not in response.text
