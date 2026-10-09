"""Historical A/B guard regressions and shared integration checks; synthetic only."""
import pytest

from app.evaluation.extractive_generation import ScriptedGenerator, synthetic_evidence
from app.evaluation.question_relevance import legacy_anchor_guard, relevance_metrics, synthetic_relevance_cases
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.grounding import assess_grounding
from app.evaluation.relevance_baseline import ABSTENTION_COMPARATOR, question_components, lead_rank_guard
from app.generation.service import GenerationDiagnostics, GroundedGenerationService


class Scores:
    def __init__(self, rule, *, offset=0, scale=1):
        self.rule, self.offset, self.scale = rule, offset, scale
        self.calls = []

    def predict(self, pairs):
        self.calls.append(list(pairs))
        return [self.offset + self.scale * self.rule(q, text) for q, text in pairs]


def leading_model():
    return Scores(lambda q, text: -20 if text == ABSTENTION_COMPARATOR else -5)


@pytest.mark.parametrize(("question", "statement"), [
    ("What annual leave do employees receive?", "Employees receive annual leave."),
    ("Where should staff send proof of expenditure?", "Submit expense receipts to finance."),
    ("How is a lost access badge replaced?", "Report missing security passes to Facilities for a replacement."),
    ("May personnel perform their duties from home with supervisory consent?", "Staff can work remotely with manager approval."),
])
def test_highly_ranked_paraphrases_do_not_need_shared_lexical_anchors(question, statement):
    units = extract_evidence_units(synthetic_evidence(statement))
    assert lead_rank_guard(question, units, units, leading_model())
    if "annual leave" not in question:
        assert not legacy_anchor_guard(question, units)


@pytest.mark.parametrize(("question", "statement"), [
    ("Can contractors work remotely?", "Employees may work remotely with manager approval."),
    ("What training is required for visitors?", "Employees must complete annual safety training."),
    ("Can employees work remotely without manager approval?", "Employees can work remotely with manager approval."),
    ("What reimbursement applies to personal travel?", "Business travel is reimbursed."),
    ("Which workshop activities are prohibited for trainees?", "Trainees are permitted to operate cranes."),
    ("What torque does bolt M10 require?", "Bolt M8 requires 18 Nm of torque."),
])
def test_explicit_mismatch_vetoes_even_a_leading_unit(question, statement):
    units = extract_evidence_units(synthetic_evidence(statement))
    assert not lead_rank_guard(question, units, units, leading_model())


def test_yes_no_question_can_legitimately_be_answered_by_a_negative_rule():
    units = extract_evidence_units(synthetic_evidence("Employees cannot work remotely without manager approval."))
    assert lead_rank_guard("Can employees work remotely without manager approval?", units, units, leading_model())


def test_supported_wrong_rule_is_rejected_when_another_unit_is_more_responsive():
    items = synthetic_evidence("Employees may carry over five unused leave days.", "Employees receive 24 annual leave days.")
    units = extract_evidence_units(items)
    model = Scores(lambda q, text: 8 if "carry over" in text else -10 if text == ABSTENTION_COMPARATOR else 2)
    question = "How much unused leave can employees carry over?"
    assert assess_grounding(units[1].text, [units[1].chunk.chunk_id], items).supported
    assert legacy_anchor_guard(question, [units[1]])
    assert not lead_rank_guard(question, [units[1]], units, model)
    assert lead_rank_guard(question, [units[0]], units, model)


def test_unrelated_only_pool_must_outrank_abstention_not_just_other_bad_evidence():
    units = extract_evidence_units(synthetic_evidence("The cafeteria serves lunch at noon."))
    model = Scores(lambda q, text: -10 if text == ABSTENTION_COMPARATOR else -11)
    assert not lead_rank_guard("What dental insurance is provided?", units, units, model)


def test_abstention_tie_fails_closed():
    units = extract_evidence_units(synthetic_evidence("Employees receive leave."))
    assert not lead_rank_guard("Leave?", units, units, Scores(lambda q, text: 5))


def test_multi_evidence_requires_every_chosen_unit_to_lead_some_requested_component():
    units = extract_evidence_units(synthetic_evidence("Finance reviews expense requests.",
        "Managers approve travel requests.", "Travel request templates are blue."))
    def score(q, text):
        if text == ABSTENTION_COMPARATOR:
            return -20
        return 8 if ("reviews" in q and "Finance reviews" in text or "approves" in q and "Managers approve" in text) else 0
    model = Scores(score)
    question = "Who reviews expense requests and who approves travel requests?"
    assert len(question_components(question)) == 2
    assert lead_rank_guard(question, units[:2], units, model)
    assert not lead_rank_guard(question, [units[0], units[2]], units, model)


def test_table_headers_are_present_in_relevance_pairs():
    items = synthetic_evidence("| Bolt | Torque |\n| --- | --- |\n| M8 | 18 Nm |")
    items[0].chunk.metadata["tables"] = [{"headers": ["Bolt", "Torque"], "rows": [["M8", "18 Nm"]]}]
    units = extract_evidence_units(items)
    model = leading_model()
    assert lead_rank_guard("What torque does bolt M8 require?", units, units, model)
    assert "Bolt = M8; Torque = 18 Nm" in model.calls[0][0][1]


@pytest.mark.parametrize(("offset", "scale"), [(0, 1), (-100000, 0.001), (100000, 100)])
def test_no_absolute_score_threshold_and_no_claim_entailment(offset, scale):
    items = synthetic_evidence("Employees receive 24 annual leave days.")
    units = extract_evidence_units(items)
    model = Scores(lambda q, text: -20 if text == ABSTENTION_COMPARATOR else -5, offset=offset, scale=scale)
    assert lead_rank_guard("What annual leave is available?", units, units, model)
    assert not assess_grounding("Employees receive 25 annual leave days.", [items[0].chunk_id], items).supported


@pytest.mark.parametrize("bad_scores", [[float("nan"), 1], [float("inf"), 1], [1]])
def test_invalid_comparison_results_raise_sanitized_error(bad_scores):
    class Broken:
        def predict(self, pairs):
            return bad_scores
    units = extract_evidence_units(synthetic_evidence("Employees receive leave."))
    with pytest.raises(ValueError, match="Invalid relevance comparison scores"):
        lead_rank_guard("Leave?", units, units, Broken())


def test_comparative_inference_never_silently_truncates_a_pair():
    class Encoder:
        max_length = 4
        def tokenizer(self, questions, statements, **kwargs):
            assert kwargs["truncation"] is False
            return {"input_ids": [[0] * 5 for _ in questions]}
    model = leading_model()
    model._model = Encoder()
    units = extract_evidence_units(synthetic_evidence("Employees receive leave."))
    with pytest.raises(ValueError, match="exceeds model context"):
        lead_rank_guard("Leave?", units, units, model)
    assert not model.calls


def test_service_reuses_scorer_without_exposing_comparator_as_evidence():
    from app.generation.answerability import CONTENT_FREE_RESPONSES
    items = synthetic_evidence("Submit expense receipts to finance.")
    model = Scores(lambda q, text: -20 if text in CONTENT_FREE_RESPONSES else -5)
    selector = StatementEvidenceSelector(model)
    generator = ScriptedGenerator('{"status":"answered","evidence_ids":["E1"]}')
    service = GroundedGenerationService(generator, evidence_selector=selector)
    trace = GenerationDiagnostics()
    result = service.answer("Where should staff send proof of expenditure?", items, diagnostics=trace)
    assert result.status == "answered" and result.answer == items[0].chunk.text
    assert len(model.calls) == 2 and selector.scoring_model is model
    assert len(generator.prompts) == trace.generation_calls == 1
    assert ABSTENTION_COMPARATOR not in generator.prompts[0] + result.model_dump_json()
    assert result.citations[0].chunk_id == items[0].chunk_id
    assert service.min_token_overlap == .65 and service.min_semantic_score is None


def test_model_refusal_does_not_trigger_relevance_inference_or_fallback():
    model = leading_model()
    generator = ScriptedGenerator('{"status":"refused","evidence_ids":[]}')
    service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(model))
    answer = service.answer("Leave?", synthetic_evidence("Employees receive leave."))
    assert answer.status == "refused" and answer.answer is None
    assert len(generator.prompts) == len(model.calls) == 1


def test_synthetic_labels_and_metrics_are_deterministic():
    cases = synthetic_relevance_cases()
    assert len(cases) == 29 and sum(case.relevant for case in cases) == 16
    assert cases == synthetic_relevance_cases()
    assert relevance_metrics([True, True, False, False], [True, False, True, False]) == dict(
        precision=.5, recall=.5, true_positives=1, false_positives=1, false_negatives=1, true_negatives=1)
