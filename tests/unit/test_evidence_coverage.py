"""Second completeness pass: entirely synthetic, no model or private data access."""
import json
from dataclasses import replace

import pytest

from app.generation.coverage import complete_selection, derive_coverage_groups
from app.generation.evidence import EvidencePack, StatementEvidenceSelector, extract_evidence_units, focus_table_units, project_evidence
from app.generation.grounding import GenerationValidationError, assess_grounding
from app.generation.service import GroundedGenerationService
from test_evidence_completeness import Generator, Scorer, item, versions


def test_dominant_entitlement_source_reserves_sibling_sections_beyond_near_ties():
    evidence = [item("holiday", "Employee entitlement includes annual holidays. Additional holidays require approval.", "Holiday entitlement"),
                item("medical", "Employee entitlement includes medical absence.", "Medical entitlement"),
                item("parental", "Employee entitlement includes parental absence.", "Parental entitlement"),
                item("admin", "Employee entitlement requests use the portal.", "Administration"),
                item("noise1", "Application entitlement cache refreshes nightly.", "Entitlement cache", "SYN_Software.pdf"),
                item("noise2", "Application entitlement tokens expire periodically.", "Entitlement tokens", "SYN_Software.pdf")]
    scorer = Scorer({"annual holidays": 15, "Additional holidays": 14, "cache": 13,
                     "tokens": 12, "medical": 9, "parental": 8, "portal": 7})
    pack = StatementEvidenceSelector(scorer).select("Give an overview of employee entitlement.", evidence)
    assert {"Holiday entitlement", "Medical entitlement", "Parental entitlement"} <= {
        unit.chunk.section_path[-1] for unit in pack.units}
    assert all(unit.chunk.source_filename == "SYN_Programme.pdf" for unit in pack.units)
    assert len(pack.units) == 5 and len(scorer.calls) == 1


def severity_table(*, alternate=False):
    headers = (["Band", "Meaning", "Response deadline", "Refresh frequency", "Escalation path"] if alternate else
               ["Severity", "Definition", "Acknowledgement target", "Update cadence", "Escalation"])
    values = [["Critical", "Service unavailable to every user", "10 minutes", "30 minutes", "Duty manager"],
              ["Major", "Core features unavailable to some users", "25 minutes", "60 minutes", "Team lead"],
              ["Minor", "Cosmetic defect with a working workaround", "90 minutes", "240 minutes", "Support desk"]]
    table = dict(self_ref="#/tables/0", headers=headers, row_records=[dict(zip(headers, row)) for row in values])
    return item("severity-table", "", "Incident classification", metadata={"tables": [table]})


@pytest.mark.parametrize("alternate", [False, True])
def test_definition_projection_covers_every_row_without_operational_columns(alternate):
    source = severity_table(alternate=alternate)
    generator = Generator(ids=["E1"])
    service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("What determines the severity classification?", [source])
    assert answer.status == "answered"
    for label in ("Critical", "Major", "Minor"):
        assert label in answer.answer
    assert "unavailable" in answer.answer and "workaround" in answer.answer
    supplied = generator.prompts[0].split("EVIDENCE_JSON\n", 1)[1]
    for forbidden in ("minutes", "Duty manager", "Team lead", "cadence", "Escalation", "deadline"):
        assert forbidden not in answer.answer and forbidden not in supplied
    assert answer.citations[0].chunk_id == source.chunk_id
    assert answer.citations[0].page_numbers == [2]
    assert len(source.chunk.metadata["tables"][0]["headers"]) == 5


@pytest.mark.parametrize("query,field,value", [
    ("What are the acknowledgement targets?", "Acknowledgement target", "10 minutes"),
    ("What is the update frequency?", "Update cadence", "30 minutes"),
    ("Who handles escalation?", "Escalation", "Duty manager"),
])
def test_operational_query_projects_corresponding_field(query, field, value):
    source = severity_table()
    pack = StatementEvidenceSelector(Scorer()).select(query, [source])
    unit = next(unit for unit in pack.units if "Critical" in unit.text)
    assert unit.table["headers"] == ["Severity", field]
    assert unit.table["row_key"] == {"Severity": "Critical"}
    assert unit.table["projected_fields"] == [field]
    assert value in unit.text
    assert len(unit.table["original_row_record"]) == 5
    assert unit.chunk is source.chunk
    assert assess_grounding(unit.text, [source.chunk_id], project_evidence([unit])).supported


def test_payment_and_duration_projection_use_generic_semantics():
    table = {"headers": ["Tier", "Meaning", "Fee", "Duration", "Colour"], "row_records": [
        {"Tier": "Premium", "Meaning": "Dedicated service", "Fee": "40 USD", "Duration": "5 days", "Colour": "Blue"}]}
    evidence = [item("pricing", "", metadata={"tables": [table]})]
    for question, header in (("What amount is payable?", "Fee"), ("What duration applies?", "Duration")):
        pack = StatementEvidenceSelector(Scorer()).select(question, evidence)
        assert pack.units[0].table["headers"] == ["Tier", header]


def test_named_classification_row_does_not_require_other_rows():
    units = focus_table_units("Define the Critical category.", extract_evidence_units([severity_table()]))
    assert not any(group.kind == "classification_row" for group in derive_coverage_groups("Define the Critical category.", units))


def test_broad_pack_covers_sections_before_repeating_high_score_section():
    sources = [item("first", "Programme awards use the portal. Programme awards need a form. Programme awards require a signature.", "Awards"),
               item("second", "Programme applicants need active employment.", "Eligibility"),
               item("third", "Programme payment follows approval.", "Payment")]
    pack = StatementEvidenceSelector(Scorer({"awards": 20, "applicants": 8, "payment": 7}), max_statements=3).select(
        "Give an overview of the programme.", sources)
    assert len({tuple(unit.chunk.section_path) for unit in pack.units}) == 3


def eligibility_pack():
    evidence = [item("rule1", "Applicants require active employment.", "Eligibility"),
                item("rule2", "Applicants require completed probation.", "Eligibility"),
                item("rule3", "Applicants require manager approval.", "Eligibility"),
                item("rule4", "Applicants require a signed application.", "Eligibility"),
                item("logo", "The logo uses blue ink.", "Branding"),
                item("contact", "The help desk operates daily.", "Contact")]
    units = tuple(extract_evidence_units(evidence))
    return EvidencePack(units, project_evidence(units), 6, 0, 0,
                        coverage_groups=derive_coverage_groups("Who is eligible?", units))


def test_four_eligibility_rules_complete_but_no_distractors_added():
    pack = eligibility_pack()
    visited = []
    def compatible(units):
        visited.append(tuple(unit.unit_id for unit in units))
        return True
    selected = complete_selection([pack.units[0]], pack, is_relevant=compatible)
    assert {unit.chunk.chunk_id for unit in selected} == {"rule1", "rule2", "rule3", "rule4"}
    assert len(visited) == 2


def test_service_completes_eligibility_rules_with_one_call_and_unchanged_grounding():
    pack = eligibility_pack()
    generator = Generator(ids=["E1"])
    class Selector(StatementEvidenceSelector):
        def select(self, question, evidence):
            return pack
        def selection_is_relevant(self, question, selected, supplied):
            return all(unit in supplied.units for unit in selected)
    service = GroundedGenerationService(generator, evidence_selector=Selector(Scorer()))
    answer = service.answer("Who is eligible?", list(pack.evidence))
    assert answer.status == "answered"
    assert len(answer.answer.splitlines()) == 4
    assert {citation.chunk_id for citation in answer.citations} == {"rule1", "rule2", "rule3", "rule4"}
    assert len(generator.prompts) == 1 and service.min_token_overlap == .65
    assert "COVERAGE_REQUIREMENTS_JSON" in generator.prompts[0]
    assert assess_grounding(answer.answer, [citation.chunk_id for citation in answer.citations], pack.evidence).supported


def test_refusal_never_augmented_and_augmentation_cannot_override_veto():
    pack = eligibility_pack()
    assert complete_selection([], pack, is_relevant=lambda _: True) == ()
    with pytest.raises(GenerationValidationError, match="irrelevant_evidence_selection"):
        complete_selection([pack.units[0]], pack, is_relevant=lambda units: len(units) == 1)
    generator = Generator(refused=True)
    service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(Scorer()))
    assert service.answer("List eligibility rules.", list(pack.evidence)).status == "refused"


def test_out_of_pack_required_id_fails_closed():
    pack = eligibility_pack()
    groups = (replace(pack.coverage_groups[0], unit_ids=("missing",)),)
    with pytest.raises(GenerationValidationError, match="incomplete_evidence_coverage"):
        complete_selection([pack.units[0]], replace(pack, coverage_groups=groups), is_relevant=lambda _: True)


def test_old_only_selection_adds_current_counterpart_from_pack():
    evidence, chunks = versions()
    generator = Generator(ids=["E2"])
    service = GroundedGenerationService(generator, authority_chunks=chunks,
                                        evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("Compare current and previous leave policy versions.", evidence)
    assert answer.status == "answered"
    assert "24 annual leave days" in answer.answer and "18 annual leave days" in answer.answer
    assert {citation.chunk_id for citation in answer.citations} == {"current-rule", "old-rule"}


def paired_rows(*, missing=False):
    evidence, chunks = versions()
    headers = ["Tier", "Amount"]
    rows = [["Basic", "10 USD"], ["Plus", "20 USD"], ["Premium", "30 USD"]]
    results = []
    for scope_index, result in enumerate(evidence):
        values = rows if scope_index else [[label, str(int(amount.split()[0]) + 5) + " USD"] for label, amount in rows]
        if missing and scope_index == 0:
            values = values[1:]
        table = {"headers": headers, "row_records": [dict(zip(headers, row)) for row in values]}
        results.append(result.model_copy(update={"chunk": result.chunk.model_copy(update={"text": "", "metadata": {"tables": [table]}})}))
    return results, chunks


def test_several_rows_pack_pairs_and_model_selects_only_old_row():
    evidence, chunks = paired_rows()
    class OldOnlyGenerator(Generator):
        def generate(self, prompt):
            self.prompts.append(prompt)
            records = json.loads(prompt.split("EVIDENCE_JSON\n", 1)[1])
            return json.dumps({"status": "answered", "evidence_ids": [
                row["evidence_id"] for row in records if row.get("authority_role") == "comparison_only"]})
    generator = OldOnlyGenerator()
    service = GroundedGenerationService(generator, authority_chunks=chunks,
                                        evidence_selector=StatementEvidenceSelector(Scorer({"15 USD": 18, "10 USD": 4})))
    answer = service.answer("Compare amounts in the current and previous leave policy versions.", evidence)
    assert answer.status == "answered"
    for amount in (10, 15, 20, 25, 30, 35):
        assert f"{amount} USD" in answer.answer
    rows = json.loads(generator.prompts[0].split("EVIDENCE_JSON\n", 1)[1])
    assert len(rows) == 6
    assert len(answer.citations) == 2


def test_comparison_cannot_pair_different_row_keys_to_fill_missing_side():
    evidence, chunks = paired_rows(missing=True)
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.comparison import resolve_version_comparison
    decision = resolve_version_comparison("Compare current and previous versions.", evidence, DocumentAuthorityCatalog(chunks))
    units = tuple(focus_table_units("Compare amounts in current and previous versions.", extract_evidence_units(decision.evidence)))
    pack = EvidencePack(units, project_evidence(units), len(units), 0, 0,
                        coverage_groups=derive_coverage_groups("Compare current and previous versions.", units))
    old_basic = next(unit for unit in units if "Basic" in unit.text)
    with pytest.raises(GenerationValidationError, match="incomplete_version_comparison"):
        complete_selection([old_basic], pack, is_relevant=lambda _: True)


def test_normal_authority_remains_current_only():
    evidence, chunks = versions()
    generator = Generator()
    service = GroundedGenerationService(generator, authority_chunks=chunks,
                                        evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("What is the current annual leave entitlement?", evidence)
    assert answer.status == "answered" and [c.chunk_id for c in answer.citations] == ["current-rule"]
    assert "18 annual" not in generator.prompts[0]


def test_mismatched_sections_refuse_instead_of_inventing_a_counterpart():
    evidence, chunks = versions()
    evidence[1] = evidence[1].model_copy(update={"chunk": evidence[1].chunk.model_copy(update={
        "section_path": ["Programme", "Travel"], "text": "Employees submit travel receipts."})})
    generator = Generator()
    service = GroundedGenerationService(generator, authority_chunks=chunks,
                                        evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("Compare current and previous leave policy versions.", evidence)
    assert answer.status == "refused" and answer.reason == "incomplete_version_comparison"
    assert not answer.citations


def test_direct_comparison_construction_rejects_two_scopes_with_unmatched_facets():
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.comparison import construct_comparison_answer, resolve_version_comparison
    evidence, chunks = paired_rows()
    decision = resolve_version_comparison("Compare current and previous versions.", evidence, DocumentAuthorityCatalog(chunks))
    units = focus_table_units("Compare amounts in current and previous versions.", extract_evidence_units(decision.evidence))
    wrong_pair = [unit for unit in units if (unit.chunk.metadata["authority_role"] == "current" and "Basic" in unit.text)
                  or (unit.chunk.metadata["authority_role"] == "comparison_only" and "Premium" in unit.text)]
    with pytest.raises(GenerationValidationError, match="incomplete_version_comparison"):
        construct_comparison_answer(wrong_pair, decision.evidence, min_token_overlap=.65,
                                    required_scopes={item.chunk.metadata["comparison_scope"] for item in decision.evidence})


def test_counterpart_must_be_curated_even_if_available_in_raw_sources():
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.comparison import resolve_version_comparison
    evidence, chunks = versions()
    decision = resolve_version_comparison("Compare current and previous versions.", evidence, DocumentAuthorityCatalog(chunks))
    old = next(unit for unit in extract_evidence_units(decision.evidence)
               if unit.chunk.metadata["authority_role"] == "comparison_only")
    pack = EvidencePack((old,), project_evidence([old]), 2, 0, 0,
                        coverage_groups=derive_coverage_groups("Compare current and previous versions.", [old]))
    with pytest.raises(GenerationValidationError, match="incomplete_version_comparison"):
        complete_selection([old], pack, is_relevant=lambda _: True)


def test_changed_units_in_single_paired_section_still_check_each_original_scope():
    evidence, chunks = versions()
    evidence[1] = evidence[1].model_copy(update={"chunk": evidence[1].chunk.model_copy(update={
        "text": "Employees receive 18 annual leave hours."})})
    generator = Generator(ids=["E2"])
    service = GroundedGenerationService(generator, authority_chunks=chunks,
                                        evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("Compare current and previous leave policy versions.", evidence)
    assert answer.status == "answered"
    assert "24 annual leave days" in answer.answer and "18 annual leave hours" in answer.answer


def test_dominance_is_score_offset_invariant_not_a_positive_score_threshold():
    sources = [item("a", "Programme funding requires approval.", "Funding"),
               item("b", "Programme eligibility requires employment.", "Eligibility"),
               item("c", "Programme payment follows approval.", "Payment"),
               item("d", "Printers require ink.", "Hardware", "SYN_Printer.pdf")]
    expected = None
    for offset in (0, -100):
        scores = {"funding": 10 + offset, "eligibility": 9 + offset,
                  "payment": 8 + offset, "Printers": 7 + offset}
        pack = StatementEvidenceSelector(Scorer(scores)).select("Give an overview of the programme.", sources)
        actual = tuple(unit.unit_id for unit in pack.units)
        expected = actual if expected is None else expected
        assert actual == expected


def test_comparison_character_and_slot_limits_never_split_a_valid_pair():
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.comparison import resolve_version_comparison
    evidence, chunks = paired_rows()
    decision = resolve_version_comparison("Compare current and previous versions.", evidence, DocumentAuthorityCatalog(chunks))
    question = "Compare amounts in current and previous versions."
    for budget in (2, 3, 4, 5, 6):
        pack = StatementEvidenceSelector(Scorer(), max_statements=budget).select(question, decision.evidence)
        assert len(pack.units) <= budget and len(pack.units) % 2 == 0
        assert all(group.complete for group in pack.coverage_groups)
    pack = StatementEvidenceSelector(Scorer(), max_chars=5).select(question, decision.evidence)
    assert not pack.units


def test_high_rank_unmatched_row_is_visible_as_incomplete_not_silently_hidden():
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.comparison import resolve_version_comparison
    evidence, chunks = paired_rows(missing=True)
    question = "Compare amounts in current and previous versions."
    decision = resolve_version_comparison(question, evidence, DocumentAuthorityCatalog(chunks))
    pack = StatementEvidenceSelector(Scorer({"Basic": 20})).select(question, decision.evidence)
    old_basic = next(unit for unit in pack.units if "Basic" in unit.text)
    assert any(not group.complete and old_basic.unit_id in group.unit_ids for group in pack.coverage_groups)
    with pytest.raises(GenerationValidationError, match="incomplete_version_comparison"):
        complete_selection([old_basic], pack, is_relevant=lambda _: True)


def test_candidate_ambiguity_cannot_be_hidden_by_curating_one_member_per_scope():
    from app.generation.authority import DocumentAuthorityCatalog
    from app.generation.comparison import resolve_version_comparison
    evidence, chunks = paired_rows()
    question = "Compare amounts in current and previous versions."
    decision = resolve_version_comparison(question, evidence, DocumentAuthorityCatalog(chunks))
    units = focus_table_units(question, extract_evidence_units(decision.evidence))
    basic = [unit for unit in units if "Basic" in unit.text]
    duplicate = replace(basic[0], unit_id="ambiguous-extra", text=basic[0].text + "; note = separate rule")
    groups = derive_coverage_groups(question, basic, candidate_units=[*units, duplicate])
    assert len(groups) == 1 and not groups[0].complete
    pack = EvidencePack(tuple(basic), project_evidence(basic), 7, 0, 0, coverage_groups=groups)
    with pytest.raises(GenerationValidationError, match="incomplete_version_comparison"):
        complete_selection([basic[1]], pack, is_relevant=lambda _: True)
