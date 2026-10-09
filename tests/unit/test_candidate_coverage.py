"""Pre-pack coverage regression fixtures are wholly synthetic."""
from dataclasses import replace
import json

import pytest

from app.generation.authority import DocumentAuthorityCatalog
from app.generation.comparison import resolve_version_comparison
from app.generation.coverage import complete_selection
from app.generation.evidence import StatementEvidenceSelector
from app.generation.intent import detect_query_intent
from app.generation.service import GroundedGenerationService
from test_evidence_completeness import Generator, Scorer, item, versions


@pytest.mark.parametrize("question", [
    "What leave entitlement is available?",
    "What benefits are available?",
    "What protections apply?",
    "What options does the policy provide?",
    "What services does the plan offer?",
    "What assistance is offered?",
    "What categories are applicable?",
    "How does the current policy differ from the previous version?",
    "What changed between the current and previous versions?",
])
def test_open_set_question_shapes_are_broad(question):
    assert detect_query_intent(question).broad


@pytest.mark.parametrize("question", [
    "What is the limit?",
    "When is payment made?",
    "How many days are available?",
    "How much funding is available?",
    "What amount is available?",
    "What is the deadline for all requests?",
    "What benefit is available for category B?",
    "What protection applies to option AX-3?",
    "What benefits apply to the Premium tier?",
    "What protections apply at grade 3?",
    "What does the word available mean?",
    "What does apply mean?",
    "Compare amounts in current and previous versions.",
    "How does the current entitlement differ from the previous version?",
])
def test_scalar_named_member_and_specific_comparison_are_not_broad(question):
    assert not detect_query_intent(question).broad


def test_broad_entitlement_requirements_exist_before_model_and_cover_siblings():
    evidence = [item("one", "Employees receive annual holidays.", "Holiday entitlement"),
                item("two", "Employees receive medical absence.", "Medical entitlement"),
                item("three", "Employees receive parental absence.", "Parental entitlement")]
    selector = StatementEvidenceSelector(Scorer({"annual": 20, "medical": 9, "parental": 8}))
    pack = selector.select("What employee entitlement is available?", evidence)
    planned = [group for group in pack.candidate_coverage_groups if group.required]
    assert len(planned) == 3 and all(group.reserved_unit_ids for group in planned)
    assert {group.group_id for group in pack.coverage_groups if group.required} == {group.group_id for group in planned}
    generator = Generator(ids=["E1"])
    service = GroundedGenerationService(generator, evidence_selector=selector)
    answer = service.answer("What employee entitlement is available?", evidence)
    assert answer.status == "answered" and len(answer.citations) == 3
    coverage = json.loads(generator.prompts[0].split("COVERAGE_REQUIREMENTS_JSON\n", 1)[1].split("\nEVIDENCE_JSON", 1)[0])
    assert len([group for group in coverage if group["required"]]) == 3


def four_row_table():
    rows = [{"Severity": label, "Definition": definition, "Acknowledgement target": target, "Escalation": "Duty manager"}
            for label, definition, target in [
                ("Critical", "All services unavailable", "5 minutes"),
                ("Major", "Core features unavailable", "15 minutes"),
                ("Minor", "A working workaround exists", "60 minutes"),
                ("Informational", "No service impact", "240 minutes")]]
    raw = "\n".join(f"Acknowledgement target is {row['Acknowledgement target']}." for row in rows)
    raw += "\nEscalation: Duty manager.\nEmployees report incidents online."
    return item("table", raw, "Classification", metadata={"tables": [{
        "self_ref": "#/tables/0", "headers": list(rows[0]), "row_records": rows}]})


def test_four_definition_rows_reserved_before_raw_fragments_can_take_slots():
    source = four_row_table()
    scorer = Scorer({"Acknowledgement": 30, "Escalation": 29, "report incidents": 25,
                     "All services": 12, "Core features": 9, "workaround": 5, "No service": 1})
    pack = StatementEvidenceSelector(scorer).select("What determines severity classification?", [source])
    rows = [unit for unit in pack.units if unit.table]
    assert len(rows) == 4 and len(pack.units) <= 6
    assert {unit.table["row_key"]["Severity"] for unit in rows} == {"Critical", "Major", "Minor", "Informational"}
    required = [group for group in pack.candidate_coverage_groups if group.required and group.kind == "classification_row"]
    assert len(required) == 4
    assert not any("Acknowledgement" in text or "Escalation" in text for _, text in scorer.calls[0])
    assert "Acknowledgement" in source.chunk.text
    assert len(source.chunk.metadata["tables"][0]["headers"]) == 4


def test_whole_definition_answer_retains_all_four_rows_with_one_model_choice():
    source = four_row_table()
    class FirstDefinition(Generator):
        def generate(self, prompt):
            self.prompts.append(prompt)
            rows = json.loads(prompt.split("EVIDENCE_JSON\n", 1)[1])
            selected = next(row["evidence_id"] for row in rows if "Definition =" in row["text"])
            return json.dumps({"status": "answered", "evidence_ids": [selected]})
    generator = FirstDefinition()
    service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("What determines severity classification?", [source])
    assert answer.status == "answered"
    assert all(label in answer.answer for label in ("Critical", "Major", "Minor", "Informational"))
    assert "minutes" not in answer.answer and "Duty manager" not in answer.answer
    assert len(generator.prompts) == 1 and service.min_token_overlap == .65


def prerequisite_evidence():
    return [item("intro", "To participate, employees must complete probation.", "How it works"),
            item("training", "Employees must complete safety training.", "Operational boundaries"),
            item("employment", "Only permanent employees may apply.", "Scope"),
            item("approval", "Employees require written approval.", "Conditions"),
            item("tax", "Awards are taxable income.", "Financial treatment")]


def test_intro_and_three_restrictions_outside_named_eligibility_heading_are_required():
    evidence = prerequisite_evidence()
    scorer = Scorer({"taxable": 25, "probation": 8, "training": 10, "permanent": 9, "written": 7})
    pack = StatementEvidenceSelector(scorer).select("Who qualifies to participate?", evidence)
    assert {unit.chunk.chunk_id for unit in pack.units} == {"intro", "training", "employment", "approval"}
    assert len([group for group in pack.candidate_coverage_groups if group.required]) == 4
    assert not any("taxable" in text for _, text in scorer.calls[0])
    generator = Generator(ids=["E1"])
    answer = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(scorer)).answer(
        "Who qualifies to participate?", evidence)
    assert answer.status == "answered" and len(answer.citations) == 4
    assert "taxable" not in answer.answer


def test_admin_is_retained_when_explicitly_requested_or_a_real_prerequisite():
    evidence = [item("prereq", "Applicants require a tax-registration certificate.", "Scope"),
                item("tax", "Awards are taxable income.", "Financial treatment")]
    selector = StatementEvidenceSelector(Scorer())
    pack = selector.select("Who qualifies and what tax treatment applies?", evidence)
    assert {unit.chunk.chunk_id for unit in pack.units} == {"prereq", "tax"}


def test_distinct_related_external_prerequisite_can_receive_one_required_slot():
    evidence = [item("intro", "Lab access applicants require completed induction.", "Introduction"),
                item("training", "Lab access applicants require training.", "Scope"),
                item("approval", "Lab access applicants require manager approval.", "Conditions"),
                item("clearance", "Lab access applicants require medical clearance.", "Scope", "SYN_Clearance.pdf"),
                item("noise", "Parking applicants require a permit.", "Scope", "SYN_Parking.pdf")]
    pack = StatementEvidenceSelector(Scorer({"medical": 8, "Parking": 7})).select("Who qualifies for lab access?", evidence)
    required = {identifier for group in pack.candidate_coverage_groups if group.required for identifier in group.reserved_unit_ids}
    assert "clearance:s1" in required and "noise:s1" not in required


def comparison_evidence():
    originals, chunks = versions()
    evidence = []
    facts = [("Entitlement", "Employees receive 24 annual leave days.", "Employees receive 18 annual leave days."),
             ("Request procedure", "Employees submit requests online.", "Employees submit requests on paper."),
             ("Carry-over", "Employees carry over 5 leave days.", "Employees carry over 2 leave days."),
             ("Purpose", "The programme supports employees.", "Purpose: The programme supports employees.")]
    for section, current_text, old_text in facts:
        for source, text in zip(originals, (current_text, old_text)):
            evidence.append(item(f"{source.chunk_id}-{section}", text, section, source.chunk.source_filename))
    return evidence, chunks


def test_broad_comparison_reserves_three_distinct_differences_not_purpose():
    evidence, chunks = comparison_evidence()
    question = "How does the current policy differ from the previous version?"
    decision = resolve_version_comparison(question, evidence, DocumentAuthorityCatalog(chunks))
    selector = StatementEvidenceSelector(Scorer({"supports": 30, "receive": 8, "submit": 7, "carry over": 6}))
    pack = selector.select(question, decision.evidence)
    assert len(pack.units) == 6
    assert {unit.chunk.section_path[-1] for unit in pack.units} == {"Entitlement", "Request procedure", "Carry-over"}
    required = [group for group in pack.candidate_coverage_groups if group.required]
    assert len(required) == 3 and all(group.all_members and group.complete for group in required)
    assert all(len(group.reserved_unit_ids) == 2 for group in required)
    purpose = [group for group in pack.candidate_coverage_groups if "Purpose" in group.unit_ids[0]]
    assert len(purpose) == 1 and not purpose[0].required
    completed = complete_selection([pack.units[0]], pack, is_relevant=lambda _: True)
    assert len(completed) == 6


def test_broad_comparison_one_model_choice_covers_all_required_difference_pairs():
    evidence, chunks = comparison_evidence()
    generator = Generator(ids=["E1"])
    service = GroundedGenerationService(generator, authority_chunks=chunks,
                                        evidence_selector=StatementEvidenceSelector(Scorer({"supports": 30})))
    answer = service.answer("How does the current policy differ from the previous version?", evidence)
    assert answer.status == "answered" and len(answer.citations) == 6
    assert all(value in answer.answer for value in ("24", "18", "online", "paper", "5 leave", "2 leave"))
    assert "supports employees" not in answer.answer


def test_refusal_is_never_overridden_by_prepack_requirements():
    generator = Generator(refused=True)
    service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("Who qualifies?", prerequisite_evidence())
    assert answer.status == "refused" and not answer.citations and len(generator.prompts) == 1


def test_missing_required_group_is_not_silently_downgraded_after_packing():
    from app.generation.coverage_planning import curated_coverage_groups
    from app.generation.grounding import GenerationValidationError
    pack = StatementEvidenceSelector(Scorer()).select("Who qualifies?", prerequisite_evidence())
    smaller = pack.units[:1]
    groups = curated_coverage_groups(pack.candidate_coverage_groups, smaller)
    assert any(group.required and not group.complete for group in groups)
    with pytest.raises(GenerationValidationError, match="incomplete_evidence_coverage"):
        complete_selection(smaller, replace(pack, units=smaller, coverage_groups=groups), is_relevant=lambda _: True)


@pytest.mark.parametrize("current,old", [
    ("Employees receive 10% of the allowance.", "Employees receive 10 of the allowance."),
    ("The balance must be >= 10.", "The balance must be <= 10."),
    ("The adjustment is -5 USD.", "The adjustment is 5 USD."),
    ("Employees may apply.", "Employees may not apply."),
])
def test_difference_detection_preserves_units_comparator_signs_and_negation(current, old):
    from app.generation.coverage_planning import difference_bearing
    from app.generation.coverage import comparison_groups
    from app.generation.evidence import extract_evidence_units
    evidence, chunks = versions()
    evidence = [result.model_copy(update={"chunk": result.chunk.model_copy(update={"text": text})})
                for result, text in zip(evidence, (current, old))]
    decision = resolve_version_comparison("Compare current and previous versions.", evidence, DocumentAuthorityCatalog(chunks))
    units = extract_evidence_units(decision.evidence)
    groups = comparison_groups(units)
    assert groups[0].complete
    assert difference_bearing(groups[0], {unit.unit_id: unit for unit in units})


def test_table_document_control_only_change_is_not_a_required_difference():
    from app.generation.coverage_planning import difference_bearing
    from app.generation.coverage import comparison_groups
    from app.generation.evidence import extract_evidence_units
    evidence, chunks = versions()
    updated = []
    for result, revision in zip(evidence, ("2", "1")):
        table = {"headers": ["Purpose", "Meaning", "Document revision"], "row_records": [
            {"Purpose": "Employee support", "Meaning": "Supports employees", "Document revision": revision}]}
        updated.append(result.model_copy(update={"chunk": result.chunk.model_copy(update={
            "text": "", "metadata": {"tables": [table]}})}))
    decision = resolve_version_comparison("Compare current and previous versions.", updated, DocumentAuthorityCatalog(chunks))
    units = extract_evidence_units(decision.evidence)
    group = comparison_groups(units)[0]
    assert group.complete and not difference_bearing(group, {unit.unit_id: unit for unit in units})


def test_broad_pair_allocation_prefers_other_sections_before_repeat_entitlement_facet():
    evidence, chunks = comparison_evidence()
    originals, _ = versions()
    for result, text in zip(originals, ("Employees receive 4 additional leave days.", "Employees receive 1 additional leave days.")):
        evidence.append(item(result.chunk_id + "-additional", text, "Entitlement", result.chunk.source_filename))
    question = "How does the current policy differ from the previous version?"
    decision = resolve_version_comparison(question, evidence, DocumentAuthorityCatalog(chunks))
    pack = StatementEvidenceSelector(Scorer({"additional": 20, "receive": 19, "submit": 8, "carry over": 7})).select(question, decision.evidence)
    assert len(pack.units) == 6
    assert {unit.chunk.section_path[-1] for unit in pack.units} == {"Entitlement", "Request procedure", "Carry-over"}


def test_budget_limited_candidate_groups_remain_visible_in_prepack_plan():
    evidence = [item(f"rule-{index}", f"Applicants require certification {index}.", "Scope") for index in range(8)]
    pack = StatementEvidenceSelector(Scorer()).select("Who qualifies?", evidence)
    assert len(pack.units) == 6
    assert len(pack.candidate_coverage_groups) == 8
    assert sum(group.required for group in pack.candidate_coverage_groups) == 6
    assert sum(group.reason == "coverage_budget_not_reserved" for group in pack.candidate_coverage_groups) == 2


def test_topical_eligibility_mentions_are_not_required_qualification_rules():
    evidence = [*prerequisite_evidence(),
                item("mention", "Eligibility is described on the website.", "Introduction"),
                item("brochure", "Applicants receive programme brochures.", "Administration")]
    pack = StatementEvidenceSelector(Scorer({"website": 20, "brochures": 19})).select("Who qualifies?", evidence)
    required = {identifier for group in pack.candidate_coverage_groups if group.required for identifier in group.reserved_unit_ids}
    assert {"intro:s1", "training:s1", "employment:s1", "approval:s1"} <= required
    assert "mention:s1" not in required and "brochure:s1" not in required
