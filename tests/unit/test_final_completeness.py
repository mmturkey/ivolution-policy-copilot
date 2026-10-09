"""Final completeness handoff fixtures contain synthetic text only."""
from dataclasses import replace
import json
from types import SimpleNamespace

import pytest

from app.generation.authority import DocumentAuthorityCatalog
from app.generation.comparison import (
    comparison_answer_is_supported, expand_comparison_sections, resolve_version_comparison,
)
from app.generation.coverage import complete_selection, coverage_prompt_rows
from app.generation.coverage_planning import curated_coverage_groups, difference_bearing
from app.generation.evidence import StatementEvidenceSelector, selector_for_retriever
from app.generation.service import GroundedGenerationService
from app.generation.section_coverage import prerequisite_key, representative
from test_candidate_coverage import four_row_table
from test_evidence_completeness import Generator, Scorer, item, versions


def test_required_decision_survives_clipping_prompt_mapping_and_one_row_selection():
    source = four_row_table()
    selector = StatementEvidenceSelector(Scorer())
    pack = selector.select("What determines severity classification?", [source])
    planned = {group.group_id: group for group in pack.candidate_coverage_groups}
    rows = [group for group in pack.coverage_groups if group.kind == "classification_row"]
    assert len(rows) == 4 and all(group.required for group in rows)
    for group in rows:
        assert group.decision is planned[group.group_id].decision
        assert group.decision.required and group.reserved_unit_ids
        assert replace(group, required=False, reason="incorrect_downgrade").required
    prompt = coverage_prompt_rows(rows, pack.units)
    assert all(group["required"] for group in prompt)
    chosen = next(unit for unit in pack.units if unit.table)
    completed = complete_selection([chosen], pack, is_relevant=lambda _: True)
    assert sum(bool(unit.table) for unit in completed) == 4
    generator = Generator(ids=[prompt[0]["evidence_ids"][0]])
    answer = GroundedGenerationService(generator, evidence_selector=selector).answer(
        "What determines severity classification?", [source])
    assert answer.status == "answered"
    assert all(label in answer.answer for label in ("Critical", "Major", "Minor", "Informational"))
    assert len(generator.prompts) == 1


def benefit_sources():
    return [item("a-primary", "Employees receive Benefit A assistance.", "Benefit A", metadata={"chunk_index": 1}),
            item("a-caveat", "However, Benefit A assistance is limited during unpaid leave.", "Benefit A", metadata={"chunk_index": 2}),
            item("b", "Employees receive Benefit B assistance.", "Benefit B"),
            item("c", "Employees receive Benefit C assistance.", "Benefit C"),
            item("return", "Employees submit a return request online.", "Return procedure"),
            item("interaction", "Managers coordinate this policy with the safety policy.", "Interaction with another policy")]


def test_concept_overview_requires_three_primary_benefit_sections_not_followups():
    selector = StatementEvidenceSelector(Scorer({"However": 10.1, "Benefit A assistance.": 10,
                                                "Benefit B": 9, "Benefit C": 8, "return request": 7}))
    pack = selector.select("What benefits are available?", benefit_sources())
    required = [group for group in pack.candidate_coverage_groups if group.required]
    assert len(required) == 3
    assert {key for group in required for key in group.reserved_unit_ids} == {"a-primary:s1", "b:s1", "c:s1"}
    optional = [group for group in pack.candidate_coverage_groups if not group.required]
    assert {"return:s1", "interaction:s1"} <= {key for group in optional for key in group.unit_ids}
    generator = Generator(ids=[next(f"E{i}" for i, unit in enumerate(pack.units, 1) if unit.chunk.chunk_id == "a-primary")])
    answer = GroundedGenerationService(generator, evidence_selector=selector).answer("What benefits are available?", benefit_sources())
    assert answer.status == "answered" and {citation.chunk_id for citation in answer.citations} == {"a-primary", "b", "c"}


def test_equal_relevance_primary_representative_uses_original_source_order():
    from app.generation.evidence import extract_evidence_units
    units = extract_evidence_units([item("z-first", "Employees receive assistance.", "Benefits", metadata={"chunk_index": 1}),
                                    item("a-second", "Employees receive support.", "Benefits", metadata={"chunk_index": 2})])
    by_id = {unit.unit_id: unit for unit in units}
    assert representative(tuple(by_id), by_id, {key: 0 for key in by_id}, set()) == "z-first:s1"
    pack = StatementEvidenceSelector(Scorer()).select("What benefits are available?", [
        item("z-first", "Employees receive Benefit A assistance.", "Benefit A", metadata={"chunk_index": 1}),
        item("a-second", "Employees receive Benefit A support.", "Benefit A", metadata={"chunk_index": 2})])
    assert [group.reserved_unit_ids for group in pack.coverage_groups if group.required] == [("z-first:s1",)]


def prerequisites():
    return [item("intro", "Employees require confirmation before applying.", "How it works"),
            item("training", "Employees must complete safety training.", "Conditions"),
            item("permanent", "Only permanent employees may apply.", "Conditions"),
            item("approval", "Employees require written approval.", "Conditions"),
            item("tenure", "Employees require 6 months of service.", "Conditions"),
            item("duplicate", "Employees may apply only after being confirmed.", "Qualification", "SYN_Companion.pdf"),
            item("tax", "Awards are taxable income.", "Financial treatment")]


def test_five_cross_section_rules_required_without_external_paraphrase_or_tax():
    sources = prerequisites()
    selector = StatementEvidenceSelector(Scorer({"taxable": 30, "safety": 20, "permanent": 19,
                                                "written": 18, "months": 17, "require confirmation": 16,
                                                "after being": 15}))
    pack = selector.select("Who qualifies to apply?", sources)
    assert {unit.chunk.chunk_id for unit in pack.units} == {"intro", "training", "permanent", "approval", "tenure"}
    required = [group for group in pack.coverage_groups if group.required]
    assert len(required) == 5 and pack.deduplicated_statement_count == 1
    answer = GroundedGenerationService(Generator(ids=["E1"]), evidence_selector=selector).answer("Who qualifies to apply?", sources)
    assert answer.status == "answered" and len(answer.citations) == 5
    assert "after being confirmed" not in answer.answer and "taxable" not in answer.answer


@pytest.mark.parametrize("text", ["Confirmation is required.", "Active status is required.",
                                 "Employees may apply if confirmed.", "Applicants must complete induction before applying."])
def test_intro_status_and_temporal_prerequisites_recognized(text):
    from app.generation.coverage_planning import qualification_rule
    from app.generation.evidence import extract_evidence_units
    assert qualification_rule(extract_evidence_units([item("intro", text, "How it works")])[0])


@pytest.mark.parametrize("text", ["Contractors may apply only after being confirmed.",
                                 "Employees may apply only after being provisionally confirmed.",
                                 "Employees may not apply only after being confirmed."])
def test_prerequisite_dedup_does_not_erase_actor_qualifier_or_polarity(text):
    from app.generation.evidence import extract_evidence_units
    original, changed = extract_evidence_units([item("one", prerequisites()[0].chunk.text), item("two", text)])
    assert prerequisite_key(original) != prerequisite_key(changed)


def comparison_catalogue():
    originals, metadata = versions()
    sources = []
    facts = [("Purpose", "The programme supports employees. This policy supersedes version 1.", "The programme supports employees."),
             ("Entitlement", "Employees receive 24 annual leave days.", "Employees receive 18 annual leave days."),
             ("Request procedure", "Employees submit requests online.", "Employees submit requests on paper."),
             ("Carry-over", "Employees carry over 5 leave days.", "Employees carry over 2 leave days.")]
    for index, (section, current, old) in enumerate(facts, 1):
        for source, text, ordinal in zip(originals, (current, old), (index, index + 2)):
            sources.append(item(f"{source.chunk_id}-{index}", text, f"{ordinal}. {section}",
                                source.chunk.source_filename, metadata={"chunk_index": index + 1}))
    return sources[:2], [*(chunk for chunk in metadata if chunk.chunk_id.endswith("-meta")),
                         *(source.chunk for source in sources)]


QUESTION = "How does the current policy differ from the previous version?"


def test_comparison_expands_only_proven_family_and_reserves_three_material_pairs():
    evidence, chunks = comparison_catalogue()
    foreign = item("foreign", "Employees receive 90 days.", "Entitlement", "SYN_Other.pdf")
    catalogue = DocumentAuthorityCatalog([*chunks, foreign.chunk])
    decision = resolve_version_comparison(QUESTION, evidence, catalogue)
    expanded = expand_comparison_sections(QUESTION, decision, catalogue)
    assert len(expanded) == 8 and "foreign" not in {row.chunk_id for row in expanded}
    assert {row.chunk.source_filename for row in expanded} == {row.chunk.source_filename for row in evidence}
    pack = StatementEvidenceSelector(Scorer({"supports": 30, "receive": 9, "submit": 8, "carry over": 7})).select(QUESTION, expanded)
    assert len(pack.units) == 6 and all("Purpose" not in unit.chunk.section_path[-1] for unit in pack.units)
    assert len([group for group in pack.coverage_groups if group.required]) == 3
    purpose = [group for group in pack.candidate_coverage_groups if "-1:s1" in group.unit_ids[0]]
    assert len(purpose) == 1 and not purpose[0].required and purpose[0].complete


def test_initial_purpose_only_comparison_produces_three_cited_business_differences():
    evidence, chunks = comparison_catalogue()
    generator = Generator(ids=["E1"])
    selector = StatementEvidenceSelector(Scorer({"supports": 30, "receive": 9, "submit": 8, "carry over": 7}))
    service = GroundedGenerationService(generator, authority_chunks=chunks, evidence_selector=selector)
    answer = service.answer(QUESTION, evidence)
    assert answer.status == "answered" and len(answer.citations) == 6
    assert all(text in answer.answer for text in ("24", "18", "online", "paper", "5 leave", "2 leave"))
    assert "supersedes" not in answer.answer and "supports employees" not in answer.answer
    assert comparison_answer_is_supported(QUESTION, answer, evidence, service.authority_catalog)
    rows = json.loads(generator.prompts[0].split("EVIDENCE_JSON\n", 1)[1])
    assert len(rows) == 6 and len(generator.prompts) == 1 and service.min_token_overlap == .65
    assert len(selector.scoring_model.calls) == 1
    assert all(citation.page_numbers == [2] and citation.section_path for citation in answer.citations)


def test_ordinary_current_policy_does_not_gain_old_rules_or_comparison_expansion():
    evidence, chunks = comparison_catalogue()
    generator = Generator()
    service = GroundedGenerationService(generator, authority_chunks=chunks, evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("What is the current policy purpose?", evidence)
    assert answer.status == "answered"
    assert {citation.source_filename for citation in answer.citations} == {evidence[0].chunk.source_filename}


def test_comparison_without_retrieved_valid_old_version_stays_refused():
    evidence, chunks = comparison_catalogue()
    generator = Generator()
    answer = GroundedGenerationService(generator, authority_chunks=chunks,
        evidence_selector=StatementEvidenceSelector(Scorer())).answer(QUESTION, evidence[:1])
    assert answer.status == "refused" and not generator.prompts


def test_comparison_expansion_bounds_deduplicates_and_blocks_metadata_and_boilerplate():
    evidence, chunks = comparison_catalogue()
    extra = []
    for index in range(20):
        for seed in evidence:
            extra.append(item(f"{seed.chunk_id}-extra-{index}", "Employees submit a form.",
                              f"Section {index + 20}. Additional rule {index}", seed.chunk.source_filename).chunk)
    for marker in ("metadata_only", "header_only", "retrieval_excluded"):
        for seed in evidence:
            extra.append(item(seed.chunk_id + marker, "Employees submit a form.", "Protected", seed.chunk.source_filename,
                              metadata={marker: True}).chunk)
    catalogue = DocumentAuthorityCatalog([*chunks, *extra, *extra])
    decision = resolve_version_comparison(QUESTION, evidence, catalogue)
    expanded = expand_comparison_sections(QUESTION, decision, catalogue, excluded_chunk_ids={extra[0].chunk_id})
    ids = [row.chunk_id for row in expanded]
    assert len(ids) <= 24 and len(ids) == len(set(ids)) and extra[0].chunk_id not in ids
    assert all(not any(row.chunk.metadata.get(key) for key in ("metadata_only", "header_only", "retrieval_excluded")) for row in expanded)
    assert not any(row.chunk_id.endswith("-meta") for row in expanded)


def test_selector_reuses_model_and_collects_postfilter_exclusions():
    model = Scorer()
    wrapper = SimpleNamespace(excluded_chunk_ids={"footer"}, retriever=SimpleNamespace())
    retriever = SimpleNamespace(reranker=SimpleNamespace(scoring_model=model),
                                retriever=SimpleNamespace(retrievers=[wrapper, wrapper]))
    selector = selector_for_retriever(retriever)
    assert selector.scoring_model is model and selector.excluded_chunk_ids == {"footer"}


def test_comparison_does_not_align_identical_leaf_titles_under_different_parents():
    evidence, chunks = comparison_catalogue()
    mismatched = []
    for seed, parent in zip(evidence, ("Medical", "Travel")):
        row = item(seed.chunk_id + "-unrelated", "Employees receive 3 days.", "Rules", seed.chunk.source_filename)
        mismatched.append(row.chunk.model_copy(update={"section_path": ["Programme", parent, "Rules"]}))
    catalog = DocumentAuthorityCatalog([*chunks, *mismatched])
    expanded = expand_comparison_sections(QUESTION, resolve_version_comparison(QUESTION, evidence, catalog), catalog)
    assert not {chunk.chunk_id for chunk in mismatched}.intersection(row.chunk_id for row in expanded)


def test_comparison_expands_beyond_already_retrieved_first_fragments():
    evidence, chunks = comparison_catalogue()
    purpose = [chunk for chunk in chunks if chunk.chunk_id in {row.chunk_id for row in evidence}]
    extras = [item(row.chunk_id + "-next", "Employees must file a request.", row.chunk.section_path[-1],
                   row.chunk.source_filename).chunk for row in evidence]
    metadata = [chunk for chunk in chunks if chunk.chunk_id.endswith("-meta")]
    catalog = DocumentAuthorityCatalog([*metadata, *purpose, *extras])
    expanded = expand_comparison_sections(QUESTION, resolve_version_comparison(QUESTION, evidence, catalog), catalog)
    assert {chunk.chunk_id for chunk in extras} <= {row.chunk_id for row in expanded}


def test_comparison_conflicting_version_metadata_remains_conflict_without_model_call():
    evidence, chunks = versions(inconsistent=True)
    generator = Generator()
    answer = GroundedGenerationService(generator, authority_chunks=chunks,
        evidence_selector=StatementEvidenceSelector(Scorer())).answer(QUESTION, evidence)
    assert answer.status == "conflict" and not generator.prompts


def test_comparison_model_refusal_never_augmented_after_section_expansion():
    evidence, chunks = comparison_catalogue()
    generator = Generator(refused=True)
    answer = GroundedGenerationService(generator, authority_chunks=chunks,
        evidence_selector=StatementEvidenceSelector(Scorer())).answer(QUESTION, evidence)
    assert answer.status == "refused" and not answer.citations and len(generator.prompts) == 1


def test_control_only_statement_does_not_make_a_material_pair_ambiguous():
    evidence, chunks = comparison_catalogue()
    evidence[0] = evidence[0].model_copy(update={"chunk": evidence[0].chunk.model_copy(update={
        "text": "The programme supports employees. Replaces version 1."})})
    catalog = DocumentAuthorityCatalog(chunks)
    expanded = expand_comparison_sections(QUESTION, resolve_version_comparison(QUESTION, evidence, catalog), catalog)
    pack = StatementEvidenceSelector(Scorer()).select(QUESTION, expanded)
    assert len([group for group in pack.candidate_coverage_groups if group.required]) == 3
    assert not any(unit.text == "Replaces version 1." for unit in pack.units)


def test_version_history_can_require_document_control_difference():
    evidence, chunks = comparison_catalogue()
    question = "Compare the version history of current and previous policy versions."
    catalog = DocumentAuthorityCatalog([chunk for chunk in chunks if chunk.chunk_id.endswith("-meta")
                                       or chunk.chunk_id in {row.chunk_id for row in evidence}])
    decision = resolve_version_comparison(question, evidence, catalog)
    pack = StatementEvidenceSelector(Scorer()).select(question, expand_comparison_sections(question, decision, catalog))
    assert len([group for group in pack.coverage_groups if group.required]) == 1


def test_unproven_third_version_never_enters_family_expansion():
    evidence, chunks = comparison_catalogue()
    third = item("third-rule", "Employees receive 90 annual leave days.", "Entitlement", "SYN-303_Leave_Policy.pdf")
    third_meta = item("third-meta", "Document: Leave Policy\nVersion: 3\nEffective: 2035-01-01\nOwner: HR", filename=third.chunk.source_filename)
    catalog = DocumentAuthorityCatalog([*chunks, third.chunk, third_meta.chunk])
    expanded = expand_comparison_sections(QUESTION, resolve_version_comparison(QUESTION, evidence, catalog), catalog)
    assert third.chunk_id not in {row.chunk_id for row in expanded}


@pytest.mark.parametrize("context", ["This policy supersedes version 1.", "This document replaces version 1.",
                                   "and replaces version 1."])
def test_document_control_context_not_a_material_business_difference(context):
    from app.generation.coverage import comparison_groups
    from app.generation.evidence import extract_evidence_units
    evidence, chunks = versions()
    joined = "The programme supports employees" + (" " if context.startswith("and") else ". ") + context
    evidence = [row.model_copy(update={"chunk": row.chunk.model_copy(update={"text": text, "section_path": ["Purpose"]})})
                for row, text in zip(evidence, (joined, "The programme supports employees."))]
    decision = resolve_version_comparison(QUESTION, evidence, DocumentAuthorityCatalog(chunks))
    units = extract_evidence_units(decision.evidence)
    group = comparison_groups(units)[0]
    assert not difference_bearing(group, {unit.unit_id: unit for unit in units})
    assert difference_bearing(group, {unit.unit_id: unit for unit in units}, include_version_context=True)
