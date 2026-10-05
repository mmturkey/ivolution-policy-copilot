import json

import pytest

from app.generation.grounding import (
    GenerationValidationError,
    answer_is_supported,
    build_citations,
)
from app.ingestion.documents import DocumentChunk
from app.generation.models import ModelGeneration
from app.generation.service import GroundedGenerationService
from app.generation.synthetic import build_generation_corpus
from app.retrieval.models import RetrievalResult


CHUNKS = {chunk.chunk_id: chunk for chunk in build_generation_corpus()}


class StaticGenerator:
    def __init__(self, output):
        self.output = output

    def generate(self, prompt: str) -> str:
        if isinstance(self.output, Exception):
            raise self.output
        return self.output


def test_supported_answer_succeeds_with_structured_citation_metadata():
    service = GroundedGenerationService(
        StaticGenerator(
            _raw(
                status="answered",
                answer="Employees receive 24 annual leave days.",
                citation_chunk_ids=["hr-leave-2025-0001"],
                reason="supported",
            )
        ), generation_mode="freeform"
    )

    answer = service.answer("How many leave days?", [_result("hr-leave-2025-0001")])

    assert answer.status == "answered"
    assert answer.citations[0].chunk_id == "hr-leave-2025-0001"
    assert answer.citations[0].source_filename == "hr_leave_policy_2025.pdf"
    assert answer.citations[0].page_numbers == [2]
    assert answer.citations[0].section_path == ["Human Resources", "Leave Policy", "2025 Version"]


def test_valid_duplicate_citation_ids_are_normalized():
    citations = build_citations(
        ["hr-leave-2025-0001", "hr-leave-2025-0001"],
        [_result("hr-leave-2025-0001")],
    )

    assert [citation.chunk_id for citation in citations] == ["hr-leave-2025-0001"]


def test_hallucinated_citation_id_is_rejected_as_refusal():
    service = GroundedGenerationService(
        StaticGenerator(
            _raw(
                status="answered",
                answer="Employees receive 24 annual leave days.",
                citation_chunk_ids=["fake-chunk-999"],
                reason="supported",
            )
        ), generation_mode="freeform"
    )

    answer = service.answer("How many leave days?", [_result("hr-leave-2025-0001")])

    assert answer.status == "refused"
    assert answer.citations == []
    assert "unknown_citation" in answer.reason


def test_unsupported_claim_is_refused_even_with_valid_citation():
    service = GroundedGenerationService(
        StaticGenerator(
            _raw(
                status="answered",
                answer="Employees receive 24 annual leave days and may carry over 10 unused days.",
                citation_chunk_ids=["hr-leave-2025-0001"],
                reason="supported",
            )
        ), generation_mode="freeform"
    )

    answer = service.answer("What is the leave policy?", [_result("hr-leave-2025-0001")])

    assert answer.status == "refused"
    assert answer.reason == "unsupported_answer"


def test_out_of_corpus_question_is_refused_without_evidence():
    service = GroundedGenerationService(StaticGenerator("{}"), generation_mode="freeform")

    answer = service.answer("What is the dental insurance copay?", [])

    assert answer.status == "refused"
    assert answer.reason == "insufficient_evidence"


def test_explicit_policy_supersession_uses_superseding_policy():
    service = GroundedGenerationService(
        StaticGenerator(
            _raw(
                status="answered",
                answer="The current policy grants 24 annual leave days.",
                citation_chunk_ids=["leave-2026-superseding-0001"],
                reason="supported",
            )
        ), generation_mode="freeform"
    )

    answer = service.answer(
        "How many annual leave days does the current policy grant?",
        [_result("leave-2024-superseded-0001"), _result("leave-2026-superseding-0001")],
    )

    assert answer.status == "answered"
    assert [citation.chunk_id for citation in answer.citations] == ["leave-2026-superseding-0001"]
    assert answer.reason == "explicit_supersession"


def test_unresolved_contradiction_returns_conflict_and_cites_both():
    service = GroundedGenerationService(StaticGenerator("{}"), generation_mode="freeform")

    answer = service.answer(
        "What is the equipment purchase limit?",
        [_result("spend-policy-a-0001"), _result("spend-policy-b-0001")],
    )

    assert answer.status == "conflict"
    assert {citation.chunk_id for citation in answer.citations} == {
        "spend-policy-a-0001",
        "spend-policy-b-0001",
    }


def test_unrelated_policy_conflict_does_not_override_table_answer():
    service = GroundedGenerationService(
        StaticGenerator(
            _raw(
                status="answered",
                answer="VX-9 has a torque of 18 Nm.",
                citation_chunk_ids=["equipment-table-0001"],
                reason="supported",
            )
        ), generation_mode="freeform"
    )

    answer = service.answer(
        "What torque is listed for VX-9?",
        [
            _result("equipment-table-0001"),
            _result("spend-policy-a-0001"),
            _result("spend-policy-b-0001"),
        ],
    )

    assert answer.status == "answered"
    assert [citation.chunk_id for citation in answer.citations] == ["equipment-table-0001"]


def test_unrelated_policy_conflict_does_not_override_refusal():
    service = GroundedGenerationService(
        StaticGenerator(_raw(status="refused", answer=None, citation_chunk_ids=[], reason="insufficient_evidence")), generation_mode="freeform"
    )

    answer = service.answer(
        "What is the dental insurance copay?",
        [_result("spend-policy-a-0001"), _result("spend-policy-b-0001")],
    )

    assert answer.status == "refused"
    assert answer.reason == "insufficient_evidence"


def test_table_derived_answer_is_supported():
    service = GroundedGenerationService(
        StaticGenerator(
            _raw(
                status="answered",
                answer="VX-9 has a torque of 18 Nm.",
                citation_chunk_ids=["equipment-table-0001"],
                reason="supported",
            )
        ), generation_mode="freeform"
    )

    answer = service.answer("What torque is listed for VX-9?", [_result("equipment-table-0001")])

    assert answer.status == "answered"
    assert answer.citations[0].source_filename == "synthetic_equipment_table.pdf"
    assert answer.citations[0].page_numbers == [9]
    assert answer.citations[0].section_path == ["Technical Specifications", "Equipment Inspection Table"]


def test_malformed_model_output_is_handled_safely():
    service = GroundedGenerationService(StaticGenerator("not json"), generation_mode="freeform")

    answer = service.answer("How many leave days?", [_result("hr-leave-2025-0001")])

    assert answer.status == "refused"
    assert answer.reason == "malformed_model_output"


def test_generator_failure_is_handled_explicitly():
    service = GroundedGenerationService(StaticGenerator(TimeoutError("local_timeout")), generation_mode="freeform")

    answer = service.answer("How many leave days?", [_result("hr-leave-2025-0001")])

    assert answer.status == "refused"
    assert answer.reason == "local_timeout"


@pytest.mark.parametrize(
    ("evidence_text", "claim", "expected"),
    [
        (
            "Employees receive 24 days of annual leave.",
            "Employees receive 24 days of annual leave.",
            True,
        ),
        (
            "Employees receive 24 days of annual leave.",
            "Employees do not receive 24 days of annual leave.",
            False,
        ),
        (
            "Employees do not receive reimbursement for personal travel.",
            "Personal travel is not reimbursed.",
            True,
        ),
        (
            "Employees do not receive reimbursement for personal travel.",
            "Employees receive reimbursement for personal travel.",
            False,
        ),
    ],
    ids=[
        "matching-positive-polarity",
        "positive-evidence-negated-claim",
        "matching-negative-polarity",
        "negative-evidence-positive-claim",
    ],
)
def test_answer_support_requires_matching_polarity(evidence_text, claim, expected):
    evidence = _synthetic_result(evidence_text)

    assert answer_is_supported(claim, [evidence.chunk_id], [evidence]) is expected


@pytest.mark.parametrize(
    ("evidence_text", "negated_claim"),
    [
        ("Employees receive reimbursement.", "Employees do not receive reimbursement."),
        ("Employees receive reimbursement.", "Employees don't receive reimbursement."),
        ("An employee does receive reimbursement.", "An employee does not receive reimbursement."),
        ("An employee does receive reimbursement.", "An employee doesn't receive reimbursement."),
        ("Employees receive reimbursement.", "No employees receive reimbursement."),
        ("Employees receive reimbursement.", "Employees never receive reimbursement."),
        ("Employees receive reimbursement.", "Employees cannot receive reimbursement."),
        ("Employees receive reimbursement.", "Employees can't receive reimbursement."),
        ("Personal travel is reimbursed.", "Personal travel is not reimbursed."),
        ("Personal travel is reimbursed.", "Personal travel isn't reimbursed."),
        ("Travel expenses are reimbursed.", "Travel expenses are not reimbursed."),
        ("Travel expenses are reimbursed.", "Travel expenses aren't reimbursed."),
    ],
)
def test_common_negation_forms_contradict_positive_evidence(evidence_text, negated_claim):
    evidence = _synthetic_result(evidence_text)

    assert not answer_is_supported(negated_claim, [evidence.chunk_id], [evidence])


def _result(chunk_id: str) -> RetrievalResult:
    return RetrievalResult(rank=1, chunk_id=chunk_id, score=1.0, chunk=CHUNKS[chunk_id])


def _synthetic_result(text: str) -> RetrievalResult:
    chunk = DocumentChunk(
        chunk_id="synthetic-grounding-0001",
        text=text,
        source_filename="synthetic_grounding.pdf",
        source_path="data/synthetic/synthetic_grounding.pdf",
        page_numbers=[1],
        section_path=["Synthetic Grounding"],
    )
    return RetrievalResult(rank=1, chunk_id=chunk.chunk_id, score=1.0, chunk=chunk)


def _raw(**kwargs) -> str:
    return json.dumps(ModelGeneration(**kwargs).model_dump())
