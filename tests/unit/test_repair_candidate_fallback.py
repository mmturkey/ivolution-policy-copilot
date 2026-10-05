"""Synthetic investigation of anchor loss and unique-candidate retry safety."""
import json

import pytest

from app.evaluation import BenchmarkCase
from app.generation.grounding import assess_grounding, diagnose_claim_grounding
from app.generation.repair import _anchors, plan_repair
from scripts.diagnose_generation import diagnose_cases
from tests.unit.test_generation_rewrite_repair import Generator, evidence, output, run


def plan(claim, items):
    assessment = assess_grounding(claim, [item.chunk_id for item in items], items)
    return plan_repair(claim, items, assessment)


def test_filtering_can_remove_every_anchor_without_removing_claim_meaning():
    assert _anchors("staff obtain 24 days") == set()
    assert _anchors("staff work 18 hours") == set()
    assert _anchors("staff obtain annual vacation") == {"vacation"}
    assert _anchors("employees receive annual leave") == {"leave"}
    # Previously no_rule_anchor conflated empty anchors with nonmatching synonyms.


def test_repair_only_inflections_and_spelling_are_normalized():
    assert _anchors("leave entitlements") == _anchors("leave entitlement")
    assert _anchors("leave requests") == _anchors("leave request")
    assert _anchors("carry-over") == _anchors("carry_over") == _anchors("carryover")
    assert _anchors("Carry-Over") == _anchors("carryover")
    assert _anchors("Leave entitlement, please!") == {"leave", "entitlement", "please"}
    assert _anchors("business") == {"business"}  # No blind trailing-s stripping.


def test_inflection_normalization_does_not_modify_final_grounding():
    items = evidence("Employees receive leave entitlement.")
    claim = "Staff obtain yearly leave entitlements."
    before = assess_grounding(claim, [items[0].chunk_id], items)
    assert not before.supported
    assert plan(claim, items).reason == "anchor_match"
    assert assess_grounding(claim, [items[0].chunk_id], items) == before
    result, trace, _ = run(claim, items[0].chunk.text, items)
    assert result.status == "answered" and trace.repair_eligibility_reason == "anchor_match"


@pytest.mark.parametrize(("claim", "source", "rewritten"), [
    ("Staff obtain annual vacation.", "Employees receive annual leave.", "Employees receive annual leave."),
    ("Staff obtain 24 days.", "Employees receive 24 annual leave days.", "Employees receive 24 days."),
])
def test_unique_no_usable_anchor_paraphrase_can_be_rewritten_and_accepted(claim, source, rewritten):
    items = evidence(source)
    first = assess_grounding(claim, [items[0].chunk_id], items)
    [metrics] = diagnose_claim_grounding(claim, [items[0].chunk_id], items)
    assert not first.supported
    assert all((metrics.authoritative.numeric_consistent, metrics.authoritative.date_unit_consistent,
                metrics.authoritative.value_consistent, metrics.authoritative.polarity_consistent))
    assert plan(claim, items).reason == "unique_candidate_fallback"
    result, trace, _ = run(claim, rewritten, items)
    assert result.status == "answered" and trace.generation_calls == 2
    assert trace.repair_eligibility_reason == "unique_candidate_fallback"
    assert assess_grounding(rewritten, [items[0].chunk_id], items).supported
    assert trace.initial_grounding_reason == "insufficient_claim_support"
    assert trace.final_grounding_reason == "supported"


@pytest.mark.parametrize("sources", [
    ("Employees receive annual leave.", "Employees receive an annual bonus."),
    ("Employees receive annual leave.", "Employees receive annual leave."),
    ("Employees receive annual leave.", "Employees receive annual paid vacation."),
])
def test_multiple_plausible_candidates_block_anchor_free_fallback(sources):
    items = evidence(*sources)
    claim = "Staff obtain annual vacation."
    decision = plan(claim, items)
    # A fully matching anchor may disambiguate the third case (Path A).
    if sources[1] == "Employees receive annual paid vacation.":
        assert decision.reason == "anchor_match"
    else:
        assert not decision.eligible and decision.reason == "ambiguous_candidate"
        _, trace, _ = run(claim, sources[0], items)
        assert not trace.repair_attempted and trace.generation_calls == 1


def test_lower_ranked_plausible_candidate_also_blocks_fallback():
    items = evidence("Employees receive annual leave.", "Staff receive a bonus.")
    # Scores differ, but both candidates share words and pass the hard gates.
    decision = plan("Staff obtain annual vacation.", items)
    assert not decision.eligible and decision.reason == "ambiguous_candidate"


@pytest.mark.parametrize(("claim", "source"), [
    ("Staff never obtain annual vacation.", "Employees receive annual leave."),
    ("Staff obtain 25 days of annual vacation.", "Employees receive 24 annual leave days."),
    ("Staff obtain 18 EUR for annual vacation.", "Employees receive 18 USD for annual leave."),
    ("Staff obtain 12 hours of annual vacation.", "Employees receive 12 days of annual leave."),
    ("Annual vacation starts on 2031-01-02.", "Annual leave starts on 2031-02-01."),
    ("Managers obtain annual vacation.", "Employees receive annual leave."),
    ("Staff can obtain annual vacation.", "Employees receive annual leave."),
    ("Staff obtain 18 hours.", "Employees work 18 hours."),
])
def test_unique_candidate_hard_conflict_never_retries(claim, source):
    items = evidence(source)
    decision = plan(claim, items)
    assert not decision.eligible and decision.reason == "hard_gate_failure"
    result, trace, _ = run(claim, source, items)
    assert result.status == "refused" and not trace.repair_attempted and trace.generation_calls == 1
    assert trace.repair_eligibility_reason == "hard_gate_failure"


def test_obsolete_only_unique_candidate_cannot_enable_fallback():
    items = evidence("Employees receive annual leave.")
    items[0].chunk.source_filename = "SYN-policy_superseded.pdf"
    result, trace, _ = run("Staff obtain annual vacation.", items[0].chunk.text, items)
    assert result.status == "refused" and not trace.repair_attempted


def test_model_refusal_and_invalid_citations_never_retry():
    from app.generation.service import GenerationDiagnostics, GroundedGenerationService
    items = evidence("Employees receive annual leave.")
    for raw in (output(None, [], status="refused"), output("Staff obtain annual vacation.", ["unknown"])):
        generator = Generator([raw])
        trace = GenerationDiagnostics()
        assert GroundedGenerationService(generator, generation_mode="freeform").answer("Synthetic policy?", items, diagnostics=trace).status == "refused"
        assert trace.generation_calls == 1 and not trace.repair_attempted


def test_unique_fallback_retry_still_below_threshold_refuses_without_third_call():
    items = evidence("Employees receive annual leave.")
    result, trace, _ = run("Staff obtain annual vacation.", "Staff obtain annual vacation.", items)
    assert result.status == "refused" and trace.repair_attempted
    assert trace.final_grounding_reason == "insufficient_claim_support" and trace.generation_calls == 2


@pytest.mark.parametrize("rewritten", [
    "Employees receive paid annual leave.",
    "Employees receive annual leave. Dental care is free.",
    "Employees receive 24 annual leave days.",
])
def test_unique_fallback_cannot_materially_expand_answer(rewritten):
    items = evidence("Employees receive annual leave.")
    result, trace, _ = run("Staff obtain annual vacation.", rewritten, items)
    assert result.status == "refused" and trace.generation_calls == 2


def test_unique_fallback_cannot_turn_different_topic_into_supported_answer():
    # A generic shared word nominates a candidate, but cannot justify accepting a changed topic.
    items = evidence("Employees receive annual leave.")
    result, trace, _ = run("Staff receive dental coverage.", items[0].chunk.text, items)
    assert result.status == "refused" and trace.repair_attempted
    assert trace.final_grounding_reason == "repair_coverage_mismatch"


def test_phrase_equivalence_is_scoped_not_general_vacation_to_any_leave():
    items = evidence("Employees receive medical leave.")
    result, trace, _ = run("Staff receive vacation.", items[0].chunk.text, items)
    assert result.status == "refused" and trace.generation_calls <= 2


def test_multiclaim_fallback_keeps_complete_ordered_coverage():
    items = evidence("Employees receive annual leave.", "Personal travel is not reimbursed.")
    original = "Staff obtain annual vacation. Personal travel is not reimbursed."
    result, trace, _ = run(original, "Employees receive annual leave. Personal travel is not reimbursed.", items)
    assert result.status == "answered" and trace.repair_eligibility_reason == "unique_candidate_fallback"
    for bad in ("Employees receive annual leave.",
                "Employees receive annual leave. Employees receive annual leave.",
                "Personal travel is not reimbursed. Employees receive annual leave."):
        result, trace, _ = run(original, bad, items)
        assert result.status == "refused" and trace.generation_calls == 2


def test_structured_headers_do_not_manufacture_body_candidates():
    items = evidence("")
    items[0].chunk.section_path = ["Annual leave"]
    decision = plan("Staff obtain annual vacation.", items)
    assert not decision.eligible and decision.reason == "no_candidate"


def test_alphanumeric_entity_changes_remain_blocked():
    items = evidence("AB-12 torque is 18 Nm.")
    decision = plan("AB-13 obtains 18 Nm.", items)
    assert not decision.eligible


def test_diagnostics_emit_only_safe_fallback_labels_and_values():
    items = evidence("Employees receive annual leave.")
    items[0].chunk.source_filename = "SYNTHETIC-SECRET-FILENAME.pdf"
    items[0].chunk.source_path = "SYNTHETIC-SECRET-PATH"
    class Retriever:
        def search(self, query, *, top_k=5):
            return items
    case = BenchmarkCase(id="SYN-fallback", category="factual", question="SYNTHETIC-SECRET-QUESTION", required_chunk_ids=[items[0].chunk_id])
    generator = Generator([output("Staff obtain annual vacation.", [items[0].chunk_id]), output(items[0].chunk.text, [items[0].chunk_id])])
    [record] = diagnose_cases([case], [items[0].chunk], Retriever(), generation_mode="freeform", generator=generator)
    assert record["repair_eligibility_reason"] == "unique_candidate_fallback"
    assert record["generation_calls"] == 2 and record["actual_status"] == "answered"
    serialized = json.dumps(record)
    assert "SYNTHETIC-SECRET" not in serialized
    assert "annual vacation" not in serialized and "annual leave" not in serialized
    assert "Staff" not in serialized and "Employees" not in serialized
