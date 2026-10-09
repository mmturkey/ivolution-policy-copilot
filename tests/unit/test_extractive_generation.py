from app.generation.ollama import GenerationError
"""Synthetic ID-only generation contracts; no model loading or external calls."""
import json

import pytest

from app.evaluation.benchmark import BenchmarkCase
from app.evaluation.extractive_generation import (
    FixedOrderScorer, ScriptedGenerator, compare_scripted_generation, synthetic_evidence,
)
from app.evaluation.evidence_selection import synthetic_selection_cases
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units, project_evidence
from app.generation.extractive import construct_extractive_answer, select_evidence_ids
from app.generation.grounding import GenerationValidationError, assess_grounding
from app.generation.models import EvidenceSelectionGeneration, ModelGeneration
from app.generation.ollama import OllamaGenerator
from app.generation.service import GenerationDiagnostics, GroundedGenerationService
from app.retrieval.models import RetrievalResult
from scripts.diagnose_generation import diagnose_cases


def run(items, *, ids=("E1",), raw=None, question="What are the leave, expense, travel and parking rules?", authority_chunks=()):
    generator = ScriptedGenerator(raw if raw is not None else json.dumps(dict(status="answered", evidence_ids=ids)))
    service = GroundedGenerationService(generator, authority_chunks=authority_chunks,
        evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
    trace = GenerationDiagnostics()
    answer = service.answer(question, items, diagnostics=trace)
    return answer, generator, trace


def test_e2_returns_exact_statement_and_original_citation_metadata():
    items = synthetic_evidence("Parking permits expire annually.", "Employees receive 24 days of annual leave.")
    answer, generator, trace = run(items, ids=["E2"], question="What annual leave do employees receive?")
    assert answer.status == "answered" and answer.answer == items[1].chunk.text
    assert [c.chunk_id for c in answer.citations] == [items[1].chunk_id]
    citation = answer.citations[0]
    assert citation.source_filename == items[1].chunk.source_filename
    assert citation.page_numbers == [2] and citation.section_path == ["Synthetic Rules"]
    assert answer.statement_chunk_ids == [items[1].chunk_id]
    assert trace.generation_calls == len(generator.prompts) == 1
    assert not trace.repair_attempted
    assert "E2" not in answer.model_dump_json() and "statement_chunk_ids" not in answer.model_dump()


def test_paraphrase_question_gets_source_wording_and_lexical_support():
    items = synthetic_evidence("Employees receive annual leave.")
    answer, _, _ = run(items, question="What annual vacation do staff obtain?")
    assert answer.status == "answered" and answer.answer == items[0].chunk.text
    assessment = assess_grounding(answer.answer, [items[0].chunk_id], items)
    assert assessment.supported and all(c.support_path == "lexical" for c in assessment.claims)


def test_e1_e4_both_preserved_in_ranking_order_despite_model_order():
    items = synthetic_evidence("Finance reviews expense requests.", "Printers use paper.",
        "Parking permits expire annually.", "Managers approve travel requests.")
    answer, _, _ = run(items, ids=["E4", "E1"])
    assert answer.status == "answered"
    assert answer.answer == items[0].chunk.text + "\n" + items[3].chunk.text
    assert answer.statement_chunk_ids == [items[0].chunk_id, items[3].chunk_id]
    assert [c.chunk_id for c in answer.citations] == answer.statement_chunk_ids


def test_duplicate_ids_and_same_chunk_citations_deduplicated_without_losing_statements():
    items = synthetic_evidence("Finance reviews expense requests. Managers approve travel requests.")
    answer, _, _ = run(items, ids=["E2", "E1", "E2"])
    assert answer.status == "answered"
    assert len(answer.answer.splitlines()) == 2
    assert len(answer.citations) == 1
    assert answer.statement_chunk_ids == [items[0].chunk_id] * 2


def test_table_row_preserves_headers_values_and_original_table_context():
    items = synthetic_evidence("| Bolt | Torque |\n| --- | --- |\n| M8 | 18 Nm |")
    items[0].chunk.metadata["tables"] = [{"headers": ["Bolt", "Torque"], "rows": [["M8", "18 Nm"]]}]
    answer, _, _ = run(items, question="What torque does bolt M8 require?")
    assert answer.status == "answered"
    assert answer.answer == "Table row: Bolt = M8; Torque = 18 Nm"
    units = extract_evidence_units(items)
    assert project_evidence(units)[0].chunk.metadata["tables"][0]["headers"] == ["Bolt", "Torque"]
    assert answer.citations[0].page_numbers == [1]


@pytest.mark.parametrize("payload", [
    {"status": "answered", "evidence_ids": ["E8"]},
    {"status": "answered", "evidence_ids": []},
    {"status": "refused", "evidence_ids": ["E1"]},
    {"status": "answered", "evidence_ids": ["E1"], "answer": "SYNTHETIC_INJECTED_PROSE"},
    {"status": "answered", "evidence_ids": ["E1"], "reason": "SYNTHETIC_INJECTED_REASON"},
    {"status": "answered", "evidence_ids": ["E1"] * 9},
    {"status": "answered", "evidence_ids": [1]},
    {"status": "answered", "evidence_ids": "E1"},
    {"status": "conflict", "evidence_ids": []},
    {"status": "answered"},
])
def test_invalid_contract_fails_closed_without_repair_or_content_echo(payload):
    if payload == {"status": "answered", "evidence_ids": ["E8"]}:
        answer, _, _ = run(synthetic_evidence("Employees receive leave."), raw=json.dumps(payload))
        assert answer.status == "refused" and answer.reason == "invalid_evidence_selection"
    else:
        with pytest.raises(GenerationError, match="malformed_model_output"):
            run(synthetic_evidence("Employees receive leave."), raw=json.dumps(payload))


def test_malformed_json_is_sanitized():
    with pytest.raises(GenerationError, match="malformed_model_output"):
        run(synthetic_evidence("Employees receive leave."), raw="SYNTHETIC_SECRET_INVALID_JSON")


def test_refusal_is_preserved_despite_high_ranked_evidence():
    answer, generator, _ = run(synthetic_evidence("Employees receive leave."),
        raw='{"status":"refused","evidence_ids":[]}', question="Is dental insurance provided?")
    assert answer.status == "refused" and answer.answer is None and not answer.citations
    assert len(generator.prompts) == 1


def test_superseded_and_metadata_only_chunks_are_not_selectable():
    case = next(c for c in synthetic_selection_cases() if c.category == "versioned")
    items = [RetrievalResult(rank=i, score=1, chunk_id=c.chunk_id, chunk=c)
             for i, c in enumerate(case.chunks, 1)]
    answer, generator, _ = run(items, question=case.question, authority_chunks=[*case.chunks, *case.metadata_chunks])
    assert answer.status == "answered" and answer.citations[0].chunk_id == "syn-current"
    assert "18 days" not in generator.prompts[0] and "Version:" not in generator.prompts[0]
    assert "24 days" in answer.answer


def test_no_selector_fails_closed_without_automatic_answer_or_model_call():
    generator = ScriptedGenerator('{"status":"answered","evidence_ids":["E1"]}')
    answer = GroundedGenerationService(generator).answer("Leave?", synthetic_evidence("Employees receive leave."))
    assert answer.reason == "evidence_selection_required" and generator.prompts == []


def test_extractive_default_and_freeform_explicit_experimental_mode():
    assert GroundedGenerationService(None).generation_mode == "extractive"
    assert OllamaGenerator().output_schema is EvidenceSelectionGeneration
    assert OllamaGenerator(generation_mode="freeform").output_schema is ModelGeneration
    items = synthetic_evidence("Employees receive leave.")
    prose = ModelGeneration(status="answered", answer=items[0].chunk.text, citation_chunk_ids=[items[0].chunk_id]).model_dump_json()
    with pytest.raises(GenerationError, match="malformed_model_output"):
        run(items, raw=prose)
    service = GroundedGenerationService(ScriptedGenerator(prose), generation_mode="freeform")
    assert service.answer("Leave?", items).status == "answered"


def test_semantic_support_not_used_even_if_experimental_scorer_is_supplied():
    class ForbiddenScorer:
        def score(self, *args):
            raise AssertionError("Semantic grounding must not be used.")
    items = synthetic_evidence("Employees receive leave.")
    service = GroundedGenerationService(ScriptedGenerator('{"status":"answered","evidence_ids":["E1"]}'),
        semantic_scorer=ForbiddenScorer(), min_semantic_score=.92,
        evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
    assert service.answer("Leave?", items).status == "answered"
    assert service.min_token_overlap == .65


def test_wrong_source_unit_cannot_borrow_support_from_another_cited_chunk():
    items = synthetic_evidence("Employees receive 24 days of annual leave.", "Employees receive 18 days of annual leave.")
    units = extract_evidence_units(items)
    from dataclasses import replace
    corrupted = replace(units[0], text=units[1].text)
    with pytest.raises(GenerationValidationError):
        construct_extractive_answer([corrupted, units[1]], items)


def test_diagnostic_has_no_question_answer_evidence_or_temporary_ids(capsys):
    items = synthetic_evidence("SYNTHETIC_SECRET_EVIDENCE employees receive annual leave.")
    case = BenchmarkCase(id="SYN-safe", category="factual", question="SYNTHETICSECRETQUESTION annual leave?",
                         required_chunk_ids=[items[0].chunk_id])
    class Retriever:
        def search(self, query, *, top_k=5):
            return items
    [record] = diagnose_cases([case], [items[0].chunk], Retriever(),
        generator=ScriptedGenerator('{"status":"answered","evidence_ids":["E1"]}'),
        evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
    serialized = json.dumps(record)
    assert record["generation_calls"] == 1 and record["actual_status"] == "answered"
    assert record["generations"][0]["claims"][0]["citation_support"]
    assert "SECRET" not in serialized and "annual leave" not in serialized and '"E1"' not in serialized
    assert capsys.readouterr().out == ""


def test_model_selection_cannot_return_wrong_identifier_evidence():
    question = "What torque does bolt M10 require?"
    items = synthetic_evidence("Table row: Bolt = M8; Torque = 18 Nm")
    answer, generator, trace = run(items, question=question)
    assert answer.status == "refused" and answer.reason == "irrelevant_evidence_selection"
    assert trace.generation_calls == len(generator.prompts) == 1


def test_sanitized_model_failure_preserves_api_unavailable_reason():
    from app.generation.ollama import GenerationError
    class Unavailable:
        def generate(self, prompt):
            raise GenerationError("ollama_timeout")
    service = GroundedGenerationService(Unavailable(), evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
    with pytest.raises(GenerationError, match="ollama_timeout"):
        service.answer("Leave?", synthetic_evidence("Employees receive leave."))


def test_ollama_adapter_uses_id_only_schema_without_contacting_server(monkeypatch):
    import app.generation.ollama as ollama
    requests = []
    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def read(self):
            return b'{"response":"{\\"status\\":\\"refused\\",\\"evidence_ids\\":[]}"}'
    def local_stub(request, *, timeout):
        requests.append(json.loads(request.data))
        return Response()
    monkeypatch.setattr(ollama.urllib.request, "urlopen", local_stub)
    assert json.loads(OllamaGenerator().generate("Synthetic prompt"))["status"] == "refused"
    assert set(requests[0]["format"]["properties"]) == {"status", "evidence_ids"}
    assert requests[0]["format"]["additionalProperties"] is False
    assert requests[0]["options"]["temperature"] == 0


@pytest.mark.parametrize("replacement", [
    "Employees receive 25 days of annual leave.",
    "Employees do not receive 24 days of annual leave.",
    "Employees receive 24 hours of annual leave.",
])
def test_backend_still_validates_every_unit_against_its_original_source(replacement):
    from dataclasses import replace
    items = synthetic_evidence("Employees receive 24 days of annual leave.")
    unit = replace(extract_evidence_units(items)[0], text=replacement)
    with pytest.raises(GenerationValidationError):
        construct_extractive_answer([unit], items)


def test_authority_conflict_stops_before_id_selection_or_generation():
    items = synthetic_evidence(
        "Document: Synthetic Policy\nVersion: 2\nEffective: 2024-01-01\nEmployees receive leave.",
        "Document: Synthetic Policy\nVersion: 1\nEffective: 2025-01-01\nEmployees receive leave.")
    answer, generator, trace = run(items, question="Current leave policy?", authority_chunks=[i.chunk for i in items])
    assert answer.status == "conflict" and trace.generation_calls == 0 and generator.prompts == []


def test_scripted_comparison_is_deterministic_and_keeps_failure_controls():
    report = compare_scripted_generation()
    assert report == compare_scripted_generation()
    assert report["cases"] == 10
    for metrics in report["metrics"].values():
        assert metrics["refusal_recall"] == 1
        assert metrics["false_refusal_rate"] > 0
        assert metrics["citation_completeness"] < 1
    assert report["metrics"]["extractive"]["groundedness"] == 1
