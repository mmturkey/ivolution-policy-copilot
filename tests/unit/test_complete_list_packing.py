"""Source-list boundaries and bounded packing, independent of any policy corpus."""
import pytest

from app.evaluation.extractive_generation import synthetic_evidence
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units


class ListScorer:
    def predict(self, pairs):
        return [8 if "Bolts" in text else 7 for _, text in pairs]


@pytest.mark.parametrize("question", ["List all kit contents.", "What are all available options?"])
def test_open_set_packing_keeps_complete_short_list_under_one_slot(question):
    source = synthetic_evidence("Contents:\n- Bolts.\n- Washers.\n- Brackets.")
    pack = StatementEvidenceSelector(ListScorer(), max_statements=1).select(question, source)
    assert len(pack.units) == 1
    assert all(item in pack.units[0].text for item in ("Bolts", "Washers", "Brackets"))
    assert pack.units[0].chunk.chunk_id == source[0].chunk_id
    assert source[0].chunk.text == "Contents:\n- Bolts.\n- Washers.\n- Brackets."


def test_scalar_query_retains_individual_item_selection():
    source = synthetic_evidence("- Bolts need 4 Nm.\n- Washers need 2 Nm.")
    pack = StatementEvidenceSelector(ListScorer(), max_statements=1).select("How much torque do bolts need?", source)
    assert len(pack.units) == 1 and "Washers" not in pack.units[0].text


@pytest.mark.parametrize("question", [
    "What assembly requirements apply at each product tier?",
    "List all differences between the old and current inventory policy.",
])
def test_broad_lookup_and_version_comparison_keep_individual_rules(question):
    source = synthetic_evidence("- Bolts must be inspected.\n- Washers must be replaced.")
    pack = StatementEvidenceSelector(ListScorer(), max_statements=1).select(question, source)
    assert len(pack.units) == 1 and "Washers" not in pack.units[0].text


@pytest.mark.parametrize("boundary", ["\n\n", "\n# Other items\n", "\nOther items:\n", "\nA separate rule.\n"])
def test_list_grouping_never_crosses_explicit_source_boundary(boundary):
    units = extract_evidence_units(synthetic_evidence("- Bolts." + boundary + "- Washers."), group_lists=True)
    assert not any("Bolts" in unit.text and "Washers" in unit.text for unit in units)


def test_list_grouping_never_merges_documents():
    units = extract_evidence_units(synthetic_evidence("- Bolts.", "- Washers."), group_lists=True)
    assert len(units) == 2 and units[0].chunk.chunk_id != units[1].chunk.chunk_id


def test_structured_table_between_bullets_is_a_list_boundary():
    source = synthetic_evidence("- Bolts.\n| Part | Cost |\n- Washers.")
    source[0].chunk.metadata['tables'] = [{'headers': ['Part', 'Cost'], 'rows': [['Gear', '1']]}]
    units = extract_evidence_units(source, group_lists=True)
    assert not any("Bolts" in unit.text and "Washers" in unit.text for unit in units)


def test_oversized_list_is_excluded_whole_instead_of_truncated():
    source = synthetic_evidence("- Bolts.\n- " + "W" * 80)
    pack = StatementEvidenceSelector(ListScorer(), max_statement_chars=40).select("List all contents.", source)
    assert not pack.units and pack.excluded_count == 1


def test_attached_conditions_are_preserved_inside_list_member():
    units = extract_evidence_units(synthetic_evidence("- Bolts. Only approved sizes may be used.\n- Washers."), group_lists=True)
    assert len(units) == 1 and "Only approved sizes" in units[0].text and "Washers" in units[0].text
