"""Veto-only production behavior; no model loading or private inputs."""
from dataclasses import replace

import pytest

from app.evaluation.extractive_generation import FixedOrderScorer, ScriptedGenerator, synthetic_evidence
from app.evaluation.question_relevance import legacy_anchor_guard
from app.evaluation.relevance_baseline import lead_rank_guard
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.extractive import construct_extractive_answer
from app.generation.grounding import GenerationValidationError, assess_grounding
from app.generation.relevance import selection_is_relevant
from app.generation.service import GenerationDiagnostics, GroundedGenerationService


def answer(question, items, raw='{"status":"answered","evidence_ids":["E1"]}'):
    class RankingAndSupportCalls(FixedOrderScorer):
        calls = 0
        def predict(self, pairs):
            self.calls += 1
            assert self.calls <= 2, "Only ranking and one question-support batch are allowed."
            return super().predict(pairs)
    model = RankingAndSupportCalls()
    generator = ScriptedGenerator(raw)
    service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(model))
    trace = GenerationDiagnostics()
    result = service.answer(question, items, diagnostics=trace)
    assert len(generator.prompts) <= 1 and trace.generation_calls <= 1
    assert service.min_token_overlap == .65 and service.min_semantic_score is None
    return result, trace


def test_correct_rank_two_evidence_passes_without_rank_one_requirement():
    items = synthetic_evidence("Employees receive 24 days of annual leave.",
                               "Employees receive 24 days of annual leave each year.")
    result, trace = answer("What annual leave do employees receive?", items,
                           '{"status":"answered","evidence_ids":["E2"]}')
    assert result.status == "answered" and result.answer == items[1].chunk.text
    assert result.citations[0].chunk_id == items[1].chunk_id
    assert trace.generation_calls == 1
    units = extract_evidence_units(items)
    assert not lead_rank_guard("What annual leave?", [units[1]], units, FixedOrderScorer())
    assert selection_is_relevant("What annual leave?", [units[1]], units)


def test_complementary_evidence_need_not_repeat_question_identifier():
    items = synthetic_evidence("Bolt M8 is tightened to 18 Nm.",
                               "Use a calibrated torque wrench for installation.")
    result, _ = answer("How is bolt M8 installed?", items,
                        '{"status":"answered","evidence_ids":["E2","E1"]}')
    assert result.status == "answered"
    assert result.answer == "\n".join(i.chunk.text for i in items)
    assert result.statement_chunk_ids == [i.chunk_id for i in items]


def test_low_overlap_paraphrase_is_not_a_veto():
    question = "Where should staff send proof of expenditure?"
    items = synthetic_evidence("Submit expense receipts to finance.")
    assert not legacy_anchor_guard(question, extract_evidence_units(items))
    result, _ = answer(question, items)
    assert result.status == "answered" and result.answer == items[0].chunk.text


def test_table_header_and_original_citation_are_retained():
    items = synthetic_evidence("| Bolt | Torque |\n| --- | --- |\n| M8 | 18 Nm |")
    items[0].chunk.metadata["tables"] = [{"headers": ["Bolt", "Torque"], "rows": [["M8", "18 Nm"]]}]
    result, _ = answer("What torque does bolt M8 require?", items)
    assert result.status == "answered" and result.answer == "Table row: Bolt = M8; Torque = 18 Nm"
    assert result.citations[0].page_numbers == [1]


@pytest.mark.parametrize(("question", "text"), [
    ("Can contractors work remotely?", "Employees may work remotely with manager approval."),
    ("What torque does bolt M10 require?", "Bolt M8 requires 18 Nm of torque."),
    ("Can employees work remotely without approval?", "Employees can work remotely with approval."),
    ("What reimbursement applies to personal travel?", "Business travel is reimbursed."),
    ("Which activities are forbidden for trainees?", "Trainees are permitted to operate cranes."),
])
def test_explicit_incompatibilities_still_veto_grounded_text(question, text):
    items = synthetic_evidence(text)
    assert assess_grounding(text, [items[0].chunk_id], items).supported
    result, _ = answer(question, items)
    assert result.status == "refused" and result.reason == "irrelevant_evidence_selection"


def test_negative_answer_to_yes_no_question_is_not_opposite_rule_mismatch():
    result, _ = answer("Can employees work remotely without approval?",
                       synthetic_evidence("Employees cannot work remotely without approval."))
    assert result.status == "answered"


def test_concrete_topic_mismatch_rejects_former_known_false_positive():
    items = synthetic_evidence("The cafeteria serves lunch at noon.")
    question = "What dental insurance is available?"
    units = extract_evidence_units(items)
    assert not selection_is_relevant(question, units, units)
    result, _ = answer(question, items)
    assert result.status == "refused" and result.reason == "topic_anchor_mismatch"


def test_explicit_model_refusal_is_never_overridden():
    result, trace = answer("What dental insurance is available?",
        synthetic_evidence("The cafeteria serves lunch at noon."),
        '{"status":"refused","evidence_ids":[]}')
    assert result.status == "refused" and result.answer is None and trace.generation_calls == 1


def test_invalid_id_still_fails_closed():
    result, _ = answer("Leave?", synthetic_evidence("Employees receive leave."),
                       '{"status":"answered","evidence_ids":["E8"]}')
    assert result.status == "refused" and result.reason == "invalid_evidence_selection"


def test_units_outside_authoritative_pack_and_impossible_mapping_are_rejected():
    items = synthetic_evidence("Employees receive leave.", "Employees receive travel reimbursement.")
    units = extract_evidence_units(items)
    assert not selection_is_relevant("Leave?", [units[1]], [units[0]])
    assert not selection_is_relevant("Leave?", [replace(units[0], text="Forged source statement.")], units)
    with pytest.raises(GenerationValidationError, match="invalid_evidence_selection"):
        construct_extractive_answer([units[1]], items[:1])


@pytest.mark.parametrize("value", [-100000.0, 0.0, 100000.0])
def test_pack_rank_scores_never_become_post_selection_acceptance_thresholds(value):
    class ConstantScores:
        def predict(self, pairs):
            return [value] * len(pairs)
    selector = StatementEvidenceSelector(ConstantScores())
    pack = selector.select("Leave?", synthetic_evidence("Employees receive leave."))
    assert selector.selection_is_relevant("Leave?", pack.units, pack)
