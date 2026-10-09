"""Generic synthetic regression cases; no private benchmark inputs."""
from dataclasses import fields, replace

import pytest

from app.generation.authority import DocumentAuthorityCatalog
from app.generation.comparison import resolve_version_comparison
from app.generation.coverage import CoverageGroup, coverage_prompt_rows
from app.generation.coverage_planning import business_rule_text, difference_bearing
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.service import GroundedGenerationService
from app.generation.section_coverage import prerequisite_key
from test_candidate_coverage import four_row_table
from test_evidence_completeness import Generator, Scorer, item, versions


def test_one_stored_required_flag_survives_row_mapping_and_model_completion():
    source = four_row_table()
    selector = StatementEvidenceSelector(Scorer())
    pack = selector.select("What determines severity classification?", [source])
    rows = [group for group in pack.coverage_groups if group.kind == "classification_row"]
    planned = {group.group_id: group for group in pack.candidate_coverage_groups}
    assert len(rows) == 4 and all(group.required for group in rows)
    assert "required" not in {field.name for field in fields(CoverageGroup)}
    assert all(group.decision is planned[group.group_id].decision for group in rows)
    assert all(replace(group, required=False).required for group in rows)
    mapped = coverage_prompt_rows(rows, pack.units)
    assert all(row["required"] for row in mapped)
    answer = GroundedGenerationService(Generator(ids=[mapped[0]["evidence_ids"][0]]),
        evidence_selector=selector).answer("What determines severity classification?", [source])
    assert answer.status == "answered"
    assert all(name in answer.answer for name in ("Critical", "Major", "Minor", "Informational"))


def benefit_rules():
    return [item("benefit-a", "Employees receive Benefit A assistance.", "Benefit A", metadata={"chunk_index": 1}),
            item("cap", "Benefit A is available only once per year.", "Benefit A", metadata={"chunk_index": 2}),
            item("benefit-b", "Benefit B is a health allowance.", "Benefit B"),
            item("benefit-c", "Employees receive Benefit C assistance.", "Benefit C"),
            item("returns", "Employees receive instructions for returning benefits.", "Benefit return process"),
            item("interaction", "Employees receive instructions about benefit policy interactions.", "Benefit interactions")]


def test_only_primary_benefit_sections_required_even_when_followups_share_title():
    scorer = Scorer({"only once": 21, "returning": 20, "interactions": 19,
                     "Benefit A assistance": 18, "health allowance": 17, "Benefit C assistance": 16})
    pack = StatementEvidenceSelector(scorer).select("What benefits are available?", benefit_rules())
    required = [group for group in pack.candidate_coverage_groups if group.required]
    assert len(required) == 3
    assert {key for group in required for key in group.reserved_unit_ids} == {
        "benefit-a:s1", "benefit-b:s1", "benefit-c:s1"}
    followups = [group for group in pack.candidate_coverage_groups if any(
        key in {"returns:s1", "interaction:s1"} for key in group.unit_ids)]
    assert len(followups) == 2 and not any(group.required for group in followups)


def test_explicitly_requested_followup_still_available_as_required_coverage():
    pack = StatementEvidenceSelector(Scorer()).select("List the benefit return processes.", benefit_rules())
    assert any(group.required and "returns:s1" in group.unit_ids for group in pack.candidate_coverage_groups)


def test_caveat_only_section_does_not_become_required_from_parent_concept():
    sources = [item("primary", "Employees receive wellness assistance.", "Wellness benefit"),
               item("cap", "Assistance may be claimed only once per year.", "Benefit frequency cap")]
    pack = StatementEvidenceSelector(Scorer()).select("What benefits are available?", sources)
    assert {key for group in pack.candidate_coverage_groups if group.required for key in group.reserved_unit_ids} == {"primary:s1"}


@pytest.mark.parametrize("external", [
    "Users may submit applications only if they are confirmed.",
    "Users must be confirmed before submitting applications.",
])
def test_dominant_intro_prerequisite_wins_with_four_required_restrictions(external):
    sources = [item("intro", "Only confirmed users may submit applications.", "How it works"),
               item("training", "Users must complete safety training.", "Conditions"),
               item("approval", "Users require written approval.", "Conditions"),
               item("tenure", "Users require 6 months of service.", "Conditions"),
               item("certificate", "Users must hold a valid certificate.", "Conditions"),
               item("corroboration", external, "Eligibility", "SYN_Corroboration.pdf")]
    scorer = Scorer({"only if": 30, "before submitting": 30, "safety": 25, "written": 24,
                     "months": 23, "valid certificate": 22, "Only confirmed": 21})
    pack = StatementEvidenceSelector(scorer).select("Who qualifies to submit applications?", sources)
    required = {key for group in pack.candidate_coverage_groups if group.required for key in group.reserved_unit_ids}
    assert required == {"intro:s1", "training:s1", "approval:s1", "tenure:s1", "certificate:s1"}
    duplicate = [group for group in pack.candidate_coverage_groups if "corroboration:s1" in group.unit_ids]
    assert duplicate and all(not group.required for group in duplicate)
    assert "intro" in {unit.chunk.chunk_id for unit in pack.units}
    answer = GroundedGenerationService(Generator(ids=["E1"]), evidence_selector=StatementEvidenceSelector(scorer)).answer(
        "Who qualifies to submit applications?", sources)
    assert answer.status == "answered" and {citation.chunk_id for citation in answer.citations} == {
        "intro", "training", "approval", "tenure", "certificate"}


@pytest.mark.parametrize("changed", ["Only unconfirmed users may submit applications.",
    "Only confirmed contractors may submit applications.", "Only confirmed users may not submit applications.",
    "Only provisionally confirmed users may submit applications.",
    "Only confirmed users may submit applications after approval."])
def test_prerequisite_keys_preserve_status_actor_polarity_and_conditions(changed):
    original, other = extract_evidence_units([item("one", "Only confirmed users may submit applications."), item("two", changed)])
    assert prerequisite_key(original) != prerequisite_key(other)


@pytest.mark.parametrize("control", [
    "This policy replaces version 1.2.", "This policy is superseded by document SYN-777.",
    "Version 1 is superseded.", "Document ID: SYN-777", "Owner: Operations", "Document control: Controlled copy",
    "Effective date: 2025-01-01", "Version: 2.1", "This document is owned by Operations.",
])
def test_materiality_ignores_control_context_without_mutating_evidence(control):
    evidence, chunks = versions()
    text = "The programme supports employees. " + control
    current, old = [row.model_copy(update={"chunk": row.chunk.model_copy(update={
        "text": content, "section_path": ["Purpose"]})}) for row, content in zip(evidence, (text, "The programme supports employees."))]
    decision = resolve_version_comparison("Compare current and previous versions.", [current, old], DocumentAuthorityCatalog(chunks))
    from app.generation.coverage import comparison_groups
    units = extract_evidence_units(decision.evidence)
    # Compare the joined source content directly, independently of sentence splitting.
    current_unit = replace(units[0], text=text)
    old_unit = next(unit for unit in units if unit.chunk.chunk_id == old.chunk_id)
    group = comparison_groups([current_unit, old_unit])[0]
    assert not difference_bearing(group, {unit.unit_id: unit for unit in (current_unit, old_unit)})
    assert current.chunk.text == text


@pytest.mark.parametrize("rule", ["Employees receive 10% assistance.", "Employees must apply before 2025-06-01.",
                                   "Employees may not carry over leave.", "Record owners must approve requests."])
def test_materiality_does_not_strip_business_values_or_actor_rules(rule):
    assert business_rule_text(rule) == rule


@pytest.mark.parametrize("text,expected", [
    ("Document ID: SYN-101; Allowance: 100 USD", "Allowance: 100 USD"),
    ("Owner: Managers must approve requests.", "Owner: Managers must approve requests."),
    ("Status: eligible", "Status: eligible"),
    ("This policy replaces version 1 and employees receive 24 days.",
     "This policy replaces version 1 and employees receive 24 days."),
])
def test_control_stripping_preserves_unlabelled_rules_and_business_status(text, expected):
    assert business_rule_text(text) == expected


def test_followup_matching_independent_of_anchor_set_order():
    from app.generation.intent import detect_query_intent
    from app.generation.section_coverage import direct_section
    units = extract_evidence_units([item("control", "The document provides a controlled revision record.", "Document control")])
    query = detect_query_intent("List document control information.")
    assert direct_section(query, units)
    assert not direct_section(detect_query_intent("What documents are available?"), units)


def test_intro_condition_for_users_is_recognized_without_eligibility_heading():
    from app.generation.coverage_planning import qualification_rule
    unit = extract_evidence_units([item("intro", "Users must complete induction.", "How it works")])[0]
    assert qualification_rule(unit)


@pytest.mark.parametrize("current_cap,old_cap", [
    ("Leave may be claimed only once per year.", "Leave may be claimed only twice per year."),
    ("Leave is available for a maximum of 5 claims per year.", "Leave is available for a maximum of 2 claims per year."),
])
def test_material_comparison_prefers_primary_pairs_over_high_ranked_caps(current_cap, old_cap):
    originals, chunks = versions()
    sources = []
    facts = [
        ("Purpose", "The programme supports employees. Document ID: SYN-202", "The programme supports employees. Document ID: SYN-101"),
        ("Entitlement", "Employees receive 24 leave days.", "Employees receive 18 leave days."),
        ("Entitlement", current_cap, old_cap),
        ("Request process", "Employees submit requests online.", "Employees submit requests on paper."),
        ("Carry-over", "Employees carry over 5 days.", "Employees carry over 2 days."),
    ]
    for index, (section, current, old) in enumerate(facts):
        for source, text in zip(originals, (current, old)):
            sources.append(item(f"{source.chunk_id}-{index}", text, section, source.chunk.source_filename))
    question = "How does the current policy differ from the previous version?"
    decision = resolve_version_comparison(question, sources, DocumentAuthorityCatalog(chunks))
    scorer = Scorer({"supports": 30, "only once": 25, "only twice": 25, "maximum of": 25, "receive": 8, "submit": 7, "carry over": 6})
    pack = StatementEvidenceSelector(scorer).select(question, decision.evidence)
    required = [group for group in pack.coverage_groups if group.required]
    assert len(required) == 3 and len(pack.units) == 6
    assert all("only once" not in unit.text and "only twice" not in unit.text and "maximum of" not in unit.text and "supports" not in unit.text for unit in pack.units)
    assert {unit.chunk.section_path[-1] for unit in pack.units} == {"Entitlement", "Request process", "Carry-over"}


def test_primary_rule_keeps_attached_caveat_and_conditions_intact():
    source = item("combined", "Employees receive Benefit A assistance. However, claims are limited to confirmed users.", "Benefit A")
    pack = StatementEvidenceSelector(Scorer()).select("What benefits are available?", [source])
    assert len([group for group in pack.coverage_groups if group.required]) == 1
    assert len(pack.units) == 1 and "limited to confirmed users" in pack.units[0].text
