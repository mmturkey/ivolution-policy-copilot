"""Deterministic question-support decisions with synthetic relative encoder scores."""
from dataclasses import replace
from types import SimpleNamespace

import pytest

from app.evaluation.extractive_generation import synthetic_evidence
from app.generation.answerability import (
    CONTENT_FREE_RESPONSES, _context, _without_absent_subject, selection_answers_question,
)
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.ollama import GenerationError


class Scores:
    def __init__(self, score=lambda q, text: 4):
        self.score, self.calls = score, []

    def predict(self, pairs):
        self.calls.append(list(pairs))
        return [0 if text in CONTENT_FREE_RESPONSES else self.score(q, text) for q, text in pairs]


def units(*texts):
    return extract_evidence_units(synthetic_evidence(*texts))


def test_evidence_exists_but_empty_or_tied_support_refuses():
    assert not selection_answers_question("Any question?", [], Scores())
    assert not selection_answers_question("Any question?", units("Available information."), Scores(lambda *a: 0))


def test_scores_have_no_absolute_cutoff_and_no_rank_one_requirement():
    selected = units("Employees receive annual leave.")
    for shift in (-100000, 0, 100000):
        class Shifted:
            def predict(self, pairs):
                return [shift if text in CONTENT_FREE_RESPONSES else shift + 1 for _, text in pairs]
        assert selection_answers_question("Annual leave?", selected, Shifted())


def test_unselected_available_evidence_cannot_rescue_wrong_selection():
    scorer = Scores(lambda q, text: 5 if "Correct answer" in text else -5)
    selector = StatementEvidenceSelector(scorer)
    pack = selector.select("Question?", synthetic_evidence("Unrelated text.", "Correct answer text."))
    wrong = next(unit for unit in pack.units if "Unrelated" in unit.text)
    assert not selector.selection_answers_question("Question?", [wrong], pack)
    assert not selector.selection_answers_question("Question?", [replace(wrong, text="Forged answer.")], pack)


def test_completed_complementary_context_can_support_without_individual_thresholds():
    selected = units("Submit an application.", "Include a signed form.")
    for unit in selected:
        unit.chunk.source_path = "single-synthetic.pdf"
    scorer = Scores(lambda q, text: 6 if "Submit" in text and "signed" in text else -1)
    assert selection_answers_question("Application steps?", selected, scorer)
    assert len(scorer.calls) == 1


def test_joint_context_never_merges_comparison_scopes():
    selected = units("Current rule.", "Historical rule.")
    for index, unit in enumerate(selected):
        unit.chunk.source_path = "single-synthetic.pdf"
        unit.chunk.metadata["comparison_scope"] = str(index)
    scorer = Scores(lambda q, text: 6 if "Current" in text and "Historical" in text else -1)
    assert not selection_answers_question("Compare the rules.", selected, scorer)


def test_every_question_component_needs_support():
    scorer = Scores(lambda q, text: 4 if "Who" in q else -1)
    assert not selection_answers_question("Who approves requests and when are requests due?",
                                          units("Managers approve requests."), scorer)


def test_text_only_view_preserves_low_overlap_paraphrase_when_headings_dilute_scores():
    scorer = Scores(lambda q, text: (-1 if "proof" in q else -3)
                    if "synthetic_1.pdf" in text else 3)
    assert selection_answers_question("Where should staff send proof of expenditure?",
                                      units("Submit expense receipts to finance."), scorer)


@pytest.mark.parametrize("facet", ["requirements", "eligibility", "classification", "deadline", "payment"])
def test_request_facets_are_not_part_of_an_absent_compound_subject(facet):
    selected = units("Water plants at the interval listed in the planting chart.")
    question = f"What irrigation {facet} apply?"
    assert _without_absent_subject(question, selected, _context(selected)) is None


def test_absent_topic_still_masks_but_preserves_requested_facets():
    selected = units("Water plants at the interval listed in the planting chart.")
    question = "What orbital navigation eligibility requirements apply?"
    masked = _without_absent_subject(question, selected, _context(selected))
    assert masked is not None and "orbital" not in masked and "navigation" not in masked
    assert "eligibility requirements" in masked


def test_terse_table_pointer_does_not_need_to_repeat_generic_request_facets():
    selected = units("- Water plants at the interval listed in the planting chart.")
    assert selected[0].kind == "list" and selected[0].table is None
    question = "What irrigation requirements apply at each planting tier?"
    # The full text is responsive, while its headings dilute the encoder score.
    scorer = Scores(lambda q, text: -2 if "synthetic_1.pdf" in text else 4)
    assert _without_absent_subject(question, selected, _context(selected)) is None
    assert selection_answers_question(question, selected, scorer)


def test_absent_subject_contrast_refuses_lexical_trap_but_allows_shortening_gain():
    selected = units("The policy permits annual leave requests.")
    question = "How do annual leave requests handle orbital navigation?"
    masked = _without_absent_subject(question, selected, _context(selected))
    assert masked is not None and "orbital" not in masked
    assert not selection_answers_question(question, selected, Scores(lambda q, text: 8 if q == masked.rstrip(" ?") else 2))
    # Merely improving a shortened question is not a veto: actual support can
    # exceed that gain. This preserves broad concept/condition paraphrases.
    assert selection_answers_question(question, selected, Scores(lambda q, text: 5 if q == masked.rstrip(" ?") else 4))


def test_absence_of_a_single_word_is_not_a_lexical_veto():
    selected = units("Employees receive annual leave.")
    assert _without_absent_subject("What annual leave allowance?", selected, _context(selected)) is None


def test_matching_structural_anchor_disables_absent_subject_counterfactual():
    selected = units("Stable labels identify each release.")
    selected[0].chunk.source_filename = "Release Naming Policy.pdf"
    selected[0].chunk.section_path = ["Release naming"]
    assert _without_absent_subject("What release naming convention is available?",
                                  selected, _context(selected)) is None


@pytest.mark.parametrize("failure", ["exception", "nan", "short", "invalid"])
def test_encoder_failures_are_operational_not_semantic_refusals(failure):
    class Failed:
        def predict(self, pairs):
            if failure == "exception":
                raise RuntimeError("SYNTHETIC_DETAIL")
            return {"nan": [float("nan")] * len(pairs), "short": [], "invalid": [None] * len(pairs)}[failure]
    with pytest.raises(GenerationError, match="generation_failed"):
        selection_answers_question("Annual leave?", units("Employees receive annual leave."), Failed())


def test_oversized_joint_context_uses_complete_smaller_windows_without_truncation():
    selected = units("Employees receive leave.", "Employees submit requests.")
    for unit in selected:
        unit.chunk.source_path = "single-synthetic.pdf"
    scorer = Scores()
    def tokenize(first, second, **kwargs):
        assert kwargs["truncation"] is False
        return {"input_ids": [[0] * (100 if "receive" in second[0] and "submit" in second[0] else 10)]}
    scorer._model = SimpleNamespace(tokenizer=tokenize, max_length=20)
    assert selection_answers_question("Annual leave?", selected, scorer)
    assert not any("receive" in text and "submit" in text for _, text in scorer.calls[0])


def test_context_only_contains_selected_statements_and_structural_metadata():
    selected = units("The selected statement. An unselected statement.")[:1]
    selected[0].chunk.metadata["document_metadata"] = {"title": "Synthetic title"}
    context = _context(selected)
    assert "Synthetic title" in context and "The selected statement." in context
    assert "An unselected statement." not in context
