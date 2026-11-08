"""One public synthetic topic through ingestion/query and real refusal bookkeeping.

The encoder and generator are injected: no downloads, private data or Ollama.
The generator deliberately selects evidence even for unsupported questions.
"""
import pytest

from app.evaluation import BenchmarkCase, evaluate_pipeline
from app.generation.answerability import CONTENT_FREE_RESPONSES, support_requirements
from app.generation.ollama import GenerationError
from app.generation.relevance import question_components
from app.generation.service import GenerationDiagnostics
from test_generation_runtime import Scenario, chunk, runtime, scenario


CASES = [
    ("supported", "How many annual leave days do employees receive?", "answered"),
    ("business", "What is the dental insurance copay?", "refused"),
    ("world", "How do I bake a chocolate cake?", "refused"),
    ("overlap", "How many days does the employee policy allow for submitting dental insurance claims?", "refused"),
    ("paraphrase", "How much paid time off do staff get each year?", "answered"),
    ("broad", "List the annual leave rules.", "answered"),
    ("eligibility_timing", "Who qualifies for annual leave and when must requests be submitted?", "answered"),
]


def normalize(text):
    return text.casefold().strip(" .?!")


def tiny_runtime(tmp_path, monkeypatch, question):
    sources = [chunk(f"tiny-{i}", text, section, "Synthetic Annual Leave.pdf")
               for i, (section, text) in enumerate([
                   ("Entitlement", "Employees receive 24 annual leave days each year."),
                   ("Eligibility", "Employees qualify for annual leave after six months of service."),
                   ("Requests", "Annual leave requests must be submitted 14 days before departure."),
               ])]
    data = Scenario(question, sources, sources, {}, "24 annual", 0, set())
    service, model, scorer, retriever, captured, generation, selector = runtime(tmp_path, monkeypatch, data)
    supported = {normalize(part) for _, q, status in CASES if status == "answered"
                 for part in support_requirements(q)}
    unrelated = {normalize(part) for kind, q, _ in CASES if kind in {"business", "world"}
                 for part in question_components(q)}
    trap = normalize(CASES[3][1])

    def predict(pairs):
        scorer.calls += 1
        if not any(text in CONTENT_FREE_RESPONSES for _, text in pairs):
            return [9 if "24 annual" in text else 8 for _, text in pairs]
        values = []
        for q, text in pairs:
            if text in CONTENT_FREE_RESPONSES:
                values.append(CONTENT_FREE_RESPONSES.index(text) - 2)
            elif normalize(q) in supported:
                values.append(8)
            elif normalize(q) in unrelated:
                values.append(-8)
            elif normalize(q) == trap:
                # Shared words make this beat abstention, but the absent subject
                # is responsible for a much larger contextual contrast.
                values.append(2)
            else:
                values.append(10 if normalize(question) == trap else 0)
        return values

    monkeypatch.setattr(scorer, "predict", predict)
    generation.evidence_selector = selector
    return service, model, scorer, retriever, captured, generation


@pytest.mark.parametrize("kind,question,status", CASES)
def test_tiny_corpus_answerability(tmp_path, monkeypatch, kind, question, status):
    service, model, scorer, retriever, captured, generation = tiny_runtime(tmp_path, monkeypatch, question)
    trace = GenerationDiagnostics()
    original = generation.answer
    monkeypatch.setattr(generation, "answer", lambda *a, **kw: original(*a, **kw, diagnostics=trace))
    answer = service.query(question)
    assert retriever.results and captured.pack.units  # Existence alone is not acceptance.
    assert answer.status == status
    assert len(model.prompts) == trace.generation_calls == 1 and scorer.calls == 2
    assert retriever.calls == [12]
    if status == "answered":
        assert answer.citations and answer.answer
        assert trace.final_grounding_reason == "supported"
        if kind in {"supported", "paraphrase", "broad"}:
            assert "24 annual" in answer.answer
    else:
        assert answer.answer is None and answer.citations == []
        assert answer.reason == "model_refused"  # Existing public reason mapping.
        assert trace.final_grounding_reason == "insufficient_question_support"
        assert trace.final_selected_unit_ids == ()


def unsupported_case(question):
    return BenchmarkCase(id="synthetic-unsupported", category="out_of_corpus", question=question,
                         answerable=False, expected_status="refused")


def test_real_gate_refusal_receives_normal_semantic_credit(tmp_path, monkeypatch):
    question = CASES[1][1]
    _, _, _, retriever, _, generation = tiny_runtime(tmp_path, monkeypatch, question)
    evaluated = evaluate_pipeline("synthetic", retriever, generation, [unsupported_case(question)])
    assert evaluated.report["status"] == "completed"
    assert evaluated.report["infrastructure_errors"] == 0
    assert evaluated.report["metrics"]["refusal_recall"] == 1
    assert evaluated.report["metrics"]["status_accuracy"] == 1
    assert evaluated.report["cases"][0]["actual_status"] == "refused"
    assert evaluated.ragas_records[0].status == "refused"


@pytest.mark.parametrize("failure", ["retrieval", "generator", "support_encoder"])
def test_operational_failures_never_get_semantic_refusal_credit(tmp_path, monkeypatch, failure):
    question = CASES[1][1]
    _, model, scorer, retriever, _, generation = tiny_runtime(tmp_path, monkeypatch, question)
    def fail(*args, **kwargs):
        raise GenerationError("generation_failed")
    if failure == "retrieval":
        def retrieval_failure(*args, **kwargs):
            raise RuntimeError("Synthetic retrieval failure")
        monkeypatch.setattr(retriever, "search", retrieval_failure)
    elif failure == "generator":
        monkeypatch.setattr(model, "generate", fail)
    else:
        original = scorer.predict
        def support_failure(pairs):
            if any(text in CONTENT_FREE_RESPONSES for _, text in pairs):
                raise RuntimeError("Synthetic support encoder failure")
            return original(pairs)
        monkeypatch.setattr(scorer, "predict", support_failure)
    evaluated = evaluate_pipeline("synthetic", retriever, generation, [unsupported_case(question)])
    assert evaluated.report["status"] == "incomplete"
    assert evaluated.report["infrastructure_errors"] == 1
    assert evaluated.report["cases"][0]["actual_status"] == "error"
    assert evaluated.report["metrics"]["refusal_recall"] in {None, 0}
    assert not evaluated.ragas_records
    assert evaluated.report["failures"] == {
        "retrieval_error" if failure == "retrieval" else "generation_error": 1}
    if failure == "retrieval":
        assert model.prompts == []


def test_version_comparison_keeps_both_authoritative_scopes(tmp_path, monkeypatch):
    data = scenario("comparison")
    service, model, scorer, _, _, _, _ = runtime(tmp_path, monkeypatch, data)
    answer = service.query(data.question)
    assert answer.status == "answered" and "Historical comparison only" in answer.answer
    assert {citation.chunk_id for citation in answer.citations} == data.expected
    assert len(model.prompts) == 1 and scorer.calls == 2


@pytest.mark.parametrize("question,text,section,filename", [
    ("What release naming convention is available?", "Stable labels identify each release.",
     "Release naming", "Release Naming Policy.pdf"),
    ("What versioning scheme is available?", "Services use stable identifiers.",
     "Versioning", "Service Versioning Policy.pdf"),
])
def test_structural_fallback_still_answers(tmp_path, monkeypatch, question, text, section, filename):
    sources = [chunk("structural", text, section, filename)]
    service, *_ = runtime(tmp_path, monkeypatch, Scenario(question, sources, sources, {}, text, 0, set()))
    assert service.query(question).status == "answered"
