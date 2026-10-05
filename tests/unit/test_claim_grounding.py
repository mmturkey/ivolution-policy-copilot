import json

import pytest

from app.generation.grounding import assess_grounding
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult


def evidence(*texts):
    chunks = [DocumentChunk(chunk_id=f"synthetic-{index:04d}", text=text, source_filename="synthetic.pdf", source_path="synthetic://synthetic.pdf") for index, text in enumerate(texts, 1)]
    return [RetrievalResult(chunk_id=chunk.chunk_id, chunk=chunk, rank=1, score=1) for chunk in chunks]


def test_each_claim_must_be_supported_not_hidden_by_long_valid_claim():
    items = evidence("Employees receive 24 annual leave days. Leave requests require approval from the department supervisor.")
    assessment = assess_grounding("Employees receive 24 annual leave days. Leave requests require approval from the department supervisor. Dental care is free.", [items[0].chunk_id], items)
    assert not assessment.supported
    assert len(assessment.claims) == 3
    assert not assessment.repairable


def test_numbers_cannot_be_borrowed_from_unrelated_statement():
    items = evidence("Employees receive 21 annual leave days. Equipment has 24 spare bolts.")
    assessment = assess_grounding("Employees receive 24 annual leave days.", [items[0].chunk_id], items)
    assert not assessment.supported
    assert assessment.reason == "numeric_mismatch"


def test_decimal_values_remain_one_statement():
    items = evidence("Alignment tolerance is 0.5 mm.")
    assert assess_grounding("Alignment tolerance is 0.5 mm.", [items[0].chunk_id], items).supported


def test_missing_citation_support_is_distinguished_from_hallucination():
    items = evidence("Employees receive 24 annual leave days.", "Unused leave carryover is limited to 5 days.")
    answer = "Employees receive 24 annual leave days. Unused leave carryover is limited to 5 days."
    assessment = assess_grounding(answer, [items[0].chunk_id], items)
    assert not assessment.supported and assessment.repairable
    assert assessment.reason == "missing_citation_support"


class SequenceGenerator:
    def __init__(self, answer, citations, repair_citations):
        self.calls = 0
        self.answer = answer
        self.citations = [citations, repair_citations]
    def generate(self, prompt):
        ids = self.citations[min(self.calls, 1)]
        self.calls += 1
        return json.dumps({"status": "answered", "answer": self.answer, "citation_chunk_ids": ids})


def test_citation_repair_is_once_and_preserves_original_claims():
    items = evidence("Employees receive 24 annual leave days.", "Unused leave carryover is limited to 5 days.")
    text = "Employees receive 24 annual leave days. Unused leave carryover is limited to 5 days."
    generator = SequenceGenerator(text, [items[0].chunk_id], [item.chunk_id for item in items])
    assert GroundedGenerationService(generator, generation_mode="freeform").answer("Leave policy?", items).status == "answered"
    assert generator.calls == 2


@pytest.mark.parametrize("claim", ["Employees receive 99 annual leave days.", "Employees do not receive 24 annual leave days.", "Dental care is free."])
def test_hallucinations_and_polarity_do_not_trigger_repair(claim):
    items = evidence("Employees receive 24 annual leave days.")
    generator = SequenceGenerator(claim, [items[0].chunk_id], [items[0].chunk_id])
    assert GroundedGenerationService(generator, generation_mode="freeform").answer("Leave policy?", items).status == "refused"
    assert generator.calls == 1


def test_failed_repair_cannot_retry_again():
    items = evidence("Employees receive 24 annual leave days.", "Unused leave carryover is limited to 5 days.")
    generator = SequenceGenerator("Unused leave carryover is limited to 5 days.", [items[0].chunk_id], [items[0].chunk_id])
    assert GroundedGenerationService(generator, generation_mode="freeform").answer("Leave policy?", items).status == "refused"
    assert generator.calls == 2


@pytest.mark.parametrize(("text", "claim"), [
    ("Travel allowance is 18 USD.", "Travel allowance is 18 EUR."),
    ("Effective date is 2025-01-02.", "Effective date is 2025-02-01."),
    ("Employees receive reimbursement. Employees do not receive reimbursement.", "Employees receive reimbursement."),
    ("Spending limit is 1,500 USD.", "Spending limit is 500 USD."),
    ("Temperature limit is -5 C.", "Temperature limit is 5 C."),
])
def test_value_units_dates_and_conflicting_polarities_fail_closed(text, claim):
    items = evidence(text)
    assert not assess_grounding(claim, [items[0].chunk_id], items).supported


def test_citation_repair_cannot_rewrite_answer():
    items = evidence("Employees receive 24 annual leave days.", "Unused leave carryover is limited to 5 days.")
    class RewritingGenerator(SequenceGenerator):
        def generate(self, prompt):
            raw = super().generate(prompt)
            if self.calls == 2:
                payload = json.loads(raw)
                payload["answer"] = "Employees receive 24 annual leave days."
                return json.dumps(payload)
            return raw
    generator = RewritingGenerator("Unused leave carryover is limited to 5 days.", [items[0].chunk_id], [items[1].chunk_id])
    assert GroundedGenerationService(generator, generation_mode="freeform").answer("Leave policy?", items).status == "refused"
    assert generator.calls == 2
