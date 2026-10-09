"""Synthetic bounded repair scenarios; no private files or model inference."""
import json
from dataclasses import asdict

import pytest

from app.evaluation import BenchmarkCase
from app.generation.grounding import assess_grounding
from app.generation.models import ModelGeneration
from app.generation.repair import plan_repair
from app.generation.service import GenerationDiagnostics, GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from scripts.diagnose_generation import diagnose_cases


def evidence(*texts):
    return [RetrievalResult(rank=i, score=1, chunk_id=f"synthetic-repair-{i}", chunk=DocumentChunk(
        chunk_id=f"synthetic-repair-{i}", text=text, source_filename="synthetic.pdf", source_path="synthetic.pdf", page_numbers=[i]
    )) for i, text in enumerate(texts, 1)]


class Generator:
    def __init__(self, outputs):
        self.outputs, self.prompts = outputs, []
    def generate(self, prompt):
        self.prompts.append(prompt)
        assert len(self.prompts) <= 2, "More than one repair attempted."
        output = self.outputs[len(self.prompts)-1]
        if isinstance(output, Exception):
            raise output
        return output


def output(answer, ids, status="answered"):
    return ModelGeneration(status=status, answer=answer, citation_chunk_ids=ids).model_dump_json()


def run(initial, repaired, items, *, initial_ids=None, repaired_ids=None, chunks=None):
    ids = [item.chunk_id for item in items]
    generator = Generator([output(initial, ids if initial_ids is None else initial_ids),
                           output(repaired, ids if repaired_ids is None else repaired_ids)])
    service = GroundedGenerationService(generator, generation_mode="freeform", authority_chunks=chunks or [item.chunk for item in items])
    trace = GenerationDiagnostics()
    result = service.answer("Synthetic current policy?", items, diagnostics=trace)
    assert service.min_token_overlap == 0.65 and service.min_semantic_score is None
    assert service.semantic_scorer is None
    assert trace.generation_calls == len(generator.prompts) <= 2
    return result, trace, generator


def test_legitimate_low_overlap_paraphrase_gets_one_verified_rewrite():
    items = evidence("Employees receive annual leave.")
    before = assess_grounding("Staff obtain yearly leave.", [items[0].chunk_id], items)
    assert not before.supported and before.reason == "insufficient_claim_support"
    result, trace, generator = run("Staff obtain yearly leave.", items[0].chunk.text, items)
    assert result.status == "answered" and result.answer == items[0].chunk.text
    assert trace.repair_attempted and trace.repair_type == "rewrite"
    assert trace.initial_grounding_reason == "insufficient_claim_support"
    assert trace.final_grounding_reason == "supported" and trace.generation_calls == 2
    assert "ONE BOUNDED REWRITE REPAIR" in generator.prompts[1]
    assert "Keep every original factual claim represented" in generator.prompts[1]
    assert "If the whole answer cannot be safely reconstructed" in generator.prompts[1]
    assert [citation.page_numbers for citation in result.citations] == [[1]]


@pytest.mark.parametrize(("initial", "source"), [
    ("Staff never obtain yearly leave.", "Employees receive annual leave."),
    ("Staff obtain 25 days of yearly leave.", "Employees receive 24 annual leave days."),
    ("Travel stipend totals 18 EUR.", "Travel allowance is 18 USD."),
    ("Duration lasts 12 days.", "Duration limit is 12 hours."),
    ("Start date is 2031-01-02.", "Effective date is 2031-02-01."),
    ("Spending allowance totals 500 USD.", "Spending limit is 1,500 USD."),
    ("A travel agency reviews expense requests.", "Finance reviews expense requests."),
    ("Staff obtain yearly leave without approval.", "Employees receive annual leave with approval."),
])
def test_hard_conflicts_do_not_get_rewrite(initial, source):
    result, trace, generator = run(initial, source, evidence(source))
    assert result.status == "refused"
    assert not trace.repair_attempted and trace.repair_type == "none"
    assert len(generator.prompts) == 1


@pytest.mark.parametrize("initial", [
    "Dental care is free.",
    "Finance gives free dental care.", # An actor alone is not a supporting rule anchor.
    "Staff obtain yearly leave payouts.", # A related topic cannot hide an unsupported rule noun.
])
def test_no_plausible_rule_candidate_never_repairs(initial):
    result, trace, _ = run(initial, "Employees receive annual leave.", evidence("Employees receive 24 annual leave days."))
    assert result.status == "refused" and not trace.repair_attempted


def test_tied_different_rule_candidates_refuse_instead_of_guessing():
    items = evidence("Employees receive annual leave.", "Employees receive paid leave.")
    result, trace, _ = run("Staff obtain yearly leave.", items[0].chunk.text, items)
    assert result.status == "refused" and not trace.repair_attempted
    assessment = assess_grounding("Staff obtain yearly leave.", [item.chunk_id for item in items], items)
    assert plan_repair("Staff obtain yearly leave.", items, assessment).reason == "ambiguous_candidate"


def version(source, version, date, text):
    return [DocumentChunk(chunk_id=f"{source}-{i:04d}", text=content, source_filename=f"{source}.pdf", source_path=f"{source}.pdf")
            for i, content in enumerate([f"Document: Synthetic Leave Policy\nVersion: {version}\nEffective: {date}", text], 1)]


def test_only_obsolete_evidence_cannot_enable_rewrite():
    old = version("SYN-202_Leave_Policy_superseded", 1, "2024-01-01", "Employees receive annual leave.")
    active = version("SYN-101_Leave_Policy", 2, "2025-01-01", "Employees receive paid holidays.")
    items = [RetrievalResult(rank=1, score=1, chunk_id=c.chunk_id, chunk=c) for c in (old[1], active[1])]
    result, trace, generator = run("Staff obtain yearly leave.", active[1].text, items,
                                   initial_ids=[active[1].chunk_id], chunks=old+active)
    assert result.status == "refused" and not trace.repair_attempted
    assert old[1].chunk_id not in generator.prompts[0]


def test_lone_obsolete_filename_is_not_an_authoritative_retry_candidate():
    items = evidence("Employees receive annual leave.")
    items[0].chunk.source_filename = "SYN-002_Leave_Policy_superseded.pdf"
    items[0].chunk.source_path = items[0].chunk.source_filename
    result, trace, _ = run("Staff obtain yearly leave.", items[0].chunk.text, items)
    assert result.status == "refused" and not trace.repair_attempted


def test_historical_authority_can_still_repair_the_applicable_old_version():
    old = version("SYN-202_Leave_Policy_superseded", 1, "2024-01-01", "Employees receive annual leave.")
    active = version("SYN-101_Leave_Policy", 2, "2025-01-01", "Employees receive paid holidays.")
    items = [RetrievalResult(rank=1, score=1, chunk_id=c.chunk_id, chunk=c) for c in (old[1], active[1])]
    generator = Generator([output("Staff obtain yearly leave.", [old[1].chunk_id]), output(old[1].text, [old[1].chunk_id])])
    trace = GenerationDiagnostics()
    result = GroundedGenerationService(generator, generation_mode="freeform", authority_chunks=old+active).answer("Leave policy in 2024?", items, diagnostics=trace)
    assert result.status == "answered" and trace.repair_type == "rewrite"
    assert result.citations[0].chunk_id == old[1].chunk_id


def test_unresolved_authority_prevents_all_generation_calls():
    old = version("SYN-old", 2, "2024-01-01", "Employees receive annual leave.")
    new = version("SYN-new", 1, "2025-01-01", "Employees receive paid holidays.")
    items = [RetrievalResult(rank=1, score=1, chunk_id=c.chunk_id, chunk=c) for c in (old[1], new[1])]
    result, trace, generator = run("Staff obtain yearly leave.", old[1].text, items, chunks=old+new)
    assert result.status == "conflict" and not trace.repair_attempted
    assert generator.prompts == [] and trace.generation_calls == 0


def test_citation_only_failure_still_uses_one_identical_answer_repair():
    items = evidence("Employees receive annual leave.", "Personal travel is not reimbursed.")
    result, trace, generator = run(items[1].chunk.text, items[1].chunk.text, items,
                                   initial_ids=[items[0].chunk_id], repaired_ids=[items[1].chunk_id])
    assert result.status == "answered" and trace.repair_type == "citation"
    assert trace.initial_grounding_reason == "missing_citation_support"
    assert trace.final_grounding_reason == "supported" and trace.generation_calls == 2
    assert "Return the same answer text verbatim" in generator.prompts[1]


def test_rewrite_still_failing_verifier_is_refused_with_no_third_call():
    items = evidence("Employees receive annual leave.")
    result, trace, _ = run("Staff obtain yearly leave.", "Staff obtain yearly leave.", items)
    assert result.status == "refused" and trace.generation_calls == 2
    assert trace.final_grounding_reason == "insufficient_claim_support"


def test_one_hallucinated_claim_prevents_rewrite_of_entire_answer():
    items = evidence("Employees receive annual leave.")
    result, trace, _ = run("Staff obtain yearly leave. Dental care is free.", items[0].chunk.text, items)
    assert result.status == "refused" and not trace.repair_attempted
    assert trace.generation_calls == 1


@pytest.mark.parametrize("repaired", [
    "Employees receive annual leave.",
    "Employees receive annual leave. Employees receive annual leave.",
    "Personal travel is not reimbursed. Employees receive annual leave.",
])
def test_rewrite_cannot_drop_duplicate_or_reorder_claims(repaired):
    items = evidence("Employees receive annual leave.", "Personal travel is not reimbursed.")
    result, trace, _ = run("Staff obtain yearly leave. Personal travel is not reimbursed.", repaired, items)
    assert result.status == "refused" and trace.final_grounding_reason == "repair_coverage_mismatch"
    assert trace.generation_calls == 2


def test_all_original_claims_can_be_rewritten_and_verified_individually():
    items = evidence("Employees receive annual leave.", "Personal travel is not reimbursed.")
    repaired = "Employees receive annual leave. Personal travel is not reimbursed."
    result, trace, _ = run("Staff obtain yearly leave. Personal travel is not reimbursed.", repaired, items)
    assert result.status == "answered" and trace.repair_type == "rewrite"
    assert len(assess_grounding(repaired, [item.chunk_id for item in items], items).claims) == 2


@pytest.mark.parametrize("repaired", ["Employees receive 24 annual leave days.", "Employees receive annual leave. Dental care is free."])
def test_rewrite_cannot_introduce_values_or_unsupported_facts(repaired):
    # The first rewrite itself passes ordinary support, but adds a previously absent value.
    items = evidence("Employees receive 24 annual leave days.")
    result, trace, _ = run("Staff obtain yearly leave.", repaired, items)
    assert result.status == "refused" and trace.generation_calls == 2


def test_rewrite_cannot_add_rule_qualifiers_even_if_lexical_verifier_would_pass():
    items = evidence("Employees receive annual leave.")
    assert assess_grounding("Employees receive paid annual leave.", [items[0].chunk_id], items).supported
    result, trace, _ = run("Staff obtain yearly leave.", "Employees receive paid annual leave.", items)
    assert result.status == "refused" and trace.final_grounding_reason == "repair_coverage_mismatch"


@pytest.mark.parametrize("repair_output", [
    "not valid json",
    output("Employees receive annual leave.", ["unknown"]),
    output(None, [], status="refused"),
    output("Synthetic conflicting explanation.", [], status="conflict"),
    RuntimeError("SYNTHETIC-SECRET-ERROR"),
])
def test_failed_retry_stops_at_two_and_trace_never_exposes_errors(repair_output):
    items = evidence("Employees receive annual leave.")
    generator = Generator([output("Staff obtain yearly leave.", [items[0].chunk_id]), repair_output])
    trace = GenerationDiagnostics()
    from app.generation.ollama import GenerationError
    service = GroundedGenerationService(generator, generation_mode="freeform")
    if isinstance(repair_output, Exception) or repair_output == "not valid json":
        with pytest.raises(GenerationError):
            service.answer("Synthetic policy?", items, diagnostics=trace)
    else:
        result = service.answer("Synthetic policy?", items, diagnostics=trace)
        assert result.status == "refused"
    assert trace.generation_calls == 2
    assert "SYNTHETIC-SECRET" not in json.dumps(asdict(trace))


def test_explicit_model_refusal_never_retries():
    items = evidence("Employees receive annual leave.")
    generator = Generator([output(None, [], status="refused")])
    trace = GenerationDiagnostics()
    result = GroundedGenerationService(generator, generation_mode="freeform").answer("Synthetic policy?", items, diagnostics=trace)
    assert result.status == "refused" and not trace.repair_attempted and trace.generation_calls == 1


def test_privacy_safe_diagnostic_records_rewrite_initial_and_final_reasons():
    items = evidence("Employees receive annual leave.")
    items[0].chunk.source_filename = "SYNTHETIC-SECRET-FILE.pdf"
    items[0].chunk.source_path = "SYNTHETIC-SECRET-PATH"
    class Retriever:
        def search(self, query, *, top_k=5):
            return items
    case = BenchmarkCase(id="SYN-rewrite", category="factual", question="SYNTHETIC-SECRET-QUESTION", required_chunk_ids=[items[0].chunk_id])
    generator = Generator([output("Staff obtain yearly leave.", [items[0].chunk_id]), output(items[0].chunk.text, [items[0].chunk_id])])
    [record] = diagnose_cases([case], [items[0].chunk], Retriever(), generation_mode="freeform", generator=generator)
    assert record["repair_attempted"] and record["repair_type"] == "rewrite"
    assert record["initial_grounding_reason"] == "insufficient_claim_support"
    assert record["final_grounding_reason"] == "supported" and record["generation_calls"] == 2
    assert record["generations"][0]["repair_eligible"]
    assert not record["generations"][1]["repair_eligible"]
    dumped = json.dumps(record)
    for secret in ("SYNTHETIC-SECRET", "Staff obtain yearly leave", items[0].chunk.text):
        assert secret not in dumped
    assert set(asdict(GenerationDiagnostics())) == {
        "repair_attempted", "repair_type", "repair_eligibility_reason", "initial_grounding_reason",
        "final_grounding_reason", "generation_calls", "evidence_selection_seconds", "evidence_candidate_count",
        "evidence_selected_count", "evidence_excluded_count", "selected_chunk_ids", "final_selected_unit_ids",
        "seed_chunk_ids", "expanded_chunk_ids", "neighbor_added_count",
        "neighbor_skipped_boilerplate_count", "neighbor_skipped_boundary_count",
        "neighbor_skipped_metadata_count", "deduplicated_count",
        "neighbor_expansion_seconds", "deduplicated_statement_count",
    }
    assert record["final_selected_unit_ids"] == ()
