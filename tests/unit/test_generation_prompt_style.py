"""Synthetic prompt contracts and deterministic grounding; no model inference."""
import pytest

from app.generation.grounding import assess_grounding
from app.generation.models import ModelGeneration
from app.generation.prompting import build_citation_repair_prompt, build_grounded_prompt
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult


def evidence(*texts):
    return [RetrievalResult(rank=i, score=1, chunk_id=f"synthetic-style-{i}", chunk=DocumentChunk(
        chunk_id=f"synthetic-style-{i}", text=text, source_filename="synthetic_style.pdf",
        source_path="synthetic_style.pdf", page_numbers=[i],
    )) for i, text in enumerate(texts, 1)]


def assess(answer, items, ids=None):
    return assess_grounding(answer, ids if ids is not None else [item.chunk_id for item in items], items)


class ScriptedGenerator:
    def __init__(self, answer, citation_batches):
        self.answer = answer
        self.citation_batches = citation_batches
        self.prompts = []

    def generate(self, prompt):
        index = len(self.prompts)
        self.prompts.append(prompt)
        return ModelGeneration(status="answered", answer=self.answer,
                               citation_chunk_ids=self.citation_batches[index]).model_dump_json()


def test_grounded_prompt_requests_atomic_source_aligned_claims_without_changing_schema():
    items = evidence("Employees receive annual leave.")
    prompt = build_grounded_prompt("What leave is available?", items)
    for requirement in (
        "short, atomic factual sentences", "one distinct rule per sentence",
        "important nouns, verbs, roles, policy terminology", "Avoid unnecessary synonyms",
        "actors, negation, requirements, conditions, and exceptions",
        "Preserve numbers, dates, and units", "not long verbatim passages",
        "For each factual sentence", "union of those supporting chunk IDs",
        "do not put chunk IDs or citation markers inside answer text",
        "evidence is inadequate", 'return status "conflict"',
    ):
        assert requirement in prompt
    assert "CHUNK_ID: synthetic-style-1" in prompt
    assert set(ModelGeneration.model_fields) == {"status", "answer", "citation_chunk_ids", "reason"}


@pytest.mark.parametrize(("source", "paraphrase", "aligned"), [
    ("Employees receive annual leave.", "Staff obtain annual vacation.", "Employees receive annual leave."),
    ("Staff can work remotely with manager approval.", "Employees may work from home after their supervisor approves.", "Staff can work remotely with manager approval."),
    ("Submit expense receipts to finance.", "Send proof of expenditure to the finance team.", "Submit expense receipts to finance."),
])
def test_synthetic_paraphrase_fails_but_evidence_aligned_answer_passes(source, paraphrase, aligned):
    items = evidence(source)
    before, after = assess(paraphrase, items), assess(aligned, items)
    assert not before.supported and before.reason == "insufficient_claim_support"
    assert after.supported and after.claims[0].support_path == "lexical"
    before_generator = ScriptedGenerator(paraphrase, [[items[0].chunk_id], [items[0].chunk_id]])
    after_generator = ScriptedGenerator(aligned, [[items[0].chunk_id]])
    assert GroundedGenerationService(before_generator, generation_mode="freeform").answer("Synthetic rule?", items).status == "refused"
    service = GroundedGenerationService(after_generator, generation_mode="freeform")
    assert service.min_token_overlap == 0.65
    assert service.semantic_scorer is None and service.min_semantic_score is None
    assert service.answer("Synthetic rule?", items).status == "answered"
    assert 1 <= len(before_generator.prompts) <= 2
    assert len(after_generator.prompts) == 1


@pytest.mark.parametrize(("source", "claim", "reason"), [
    ("Finance reviews expense requests.", "A travel agency reviews expense requests.", "insufficient_claim_support"),
    ("Employees receive 24 annual leave days.", "Employees do not receive 24 annual leave days.", "polarity_mismatch"),
    ("Personal travel is not reimbursed.", "Personal travel is reimbursed.", "polarity_mismatch"),
    ("Employees receive 24 annual leave days.", "Employees receive 25 annual leave days.", "numeric_mismatch"),
    ("Travel allowance is 18 USD.", "Travel allowance is 18 EUR.", "numeric_mismatch"),
    ("Duration limit is 12 hours.", "Duration limit is 12 days.", "numeric_mismatch"),
    ("Effective date is 2031-01-02.", "Effective date is 2031-02-01.", "numeric_mismatch"),
])
def test_evidence_aligned_style_does_not_make_unsafe_claims_supported(source, claim, reason):
    items = evidence(source)
    assessment = assess(claim, items)
    assert not assessment.supported and not assessment.repairable
    assert assessment.reason == reason
    generator = ScriptedGenerator(claim, [[items[0].chunk_id]])
    assert GroundedGenerationService(generator, generation_mode="freeform").answer("Synthetic rule?", items).status == "refused"
    assert len(generator.prompts) == 1


@pytest.mark.xfail(strict=True, reason="Known lexical limitation: a single-word actor change can retain overlap above 0.65.")
def test_known_single_word_actor_substitution_is_not_solved_by_prompting():
    items = evidence("Finance reviews expense requests.")
    assert not assess("Payroll reviews expense requests.", items).supported


def test_atomic_claims_have_individual_direct_support_and_complete_citation_union():
    items = evidence("Employees receive 24 annual leave days.", "Personal travel is not reimbursed.")
    answer = "Employees receive 24 annual leave days. Personal travel is not reimbursed."
    result = assess(answer, items)
    assert result.supported and len(result.claims) == 2
    assert [claim.supporting_chunk_ids for claim in result.claims] == [(items[0].chunk_id,), (items[1].chunk_id,)]
    assert all(claim.support_path == "lexical" for claim in result.claims)
    missing = assess(answer, items, [items[0].chunk_id])
    assert not missing.supported and missing.repairable
    assert missing.reason == "missing_citation_support"
    assert not missing.claims[1].supported
    extra = assess(answer + " Dental care is free.", items)
    assert len(extra.claims) == 3 and not extra.supported and not extra.repairable


def test_unknown_citation_is_still_invalid():
    items = evidence("Employees receive annual leave.")
    assert assess(items[0].chunk.text, items, ["unknown"]).reason == "invalid_citation"


def test_repair_prompt_uses_direct_authoritative_support_and_preserves_answer_contract():
    items = evidence("Employees receive 24 annual leave days.", "Personal travel is not reimbursed.")
    answer = "Employees receive 24 annual leave days. Personal travel is not reimbursed."
    prompt = build_citation_repair_prompt("Synthetic rule?", items, previous_answer=answer)
    for requirement in ("short, atomic factual sentences", "citation-only repair", "do not rewrite, shorten, split, or paraphrase",
                        "supporting authoritative chunk's nouns, verbs, roles", "Change only citation_chunk_ids",
                        "Return the same answer text verbatim", "another version of a document"):
        assert requirement in prompt
    assert answer in prompt
    generator = ScriptedGenerator(answer, [[items[0].chunk_id], [item.chunk_id for item in items]])
    result = GroundedGenerationService(generator, generation_mode="freeform").answer("Synthetic rules?", items)
    assert result.status == "answered" and result.answer == answer
    assert [citation.chunk_id for citation in result.citations] == [item.chunk_id for item in items]
    assert [citation.page_numbers for citation in result.citations] == [[1], [2]]
    assert len(generator.prompts) == 2
    assert "citation-only repair" in generator.prompts[1]
