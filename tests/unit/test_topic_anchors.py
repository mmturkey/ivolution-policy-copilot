"""Deterministic topic cues and normalization; no model or private corpus."""
import pytest

from app.generation.evidence import EvidenceUnit
from app.generation.relevance import (
    requested_topic_anchors, selection_is_relevant, topic_alignment, topic_alignment_diagnostic,
)
from app.ingestion import DocumentChunk


@pytest.mark.parametrize("question,expected", [
    ("Which calibration benefits are provided?", (("calibration",),)),
    ("What telemetry package is available?", (("telemetry",),)),
    ("Are optical sensors allowed?", (("optical", "sensor"),)),
    ("Describe the stock-option package available.", (("stock", "option"),)),
    ("Do employees receive company cars?", (("car",),)),
    ("Who is eligible for optical insurance coverage?", (("optical", "insurance"),)),
])
def test_requested_topic_phrases(question, expected):
    assert requested_topic_anchors(question) == expected


@pytest.mark.parametrize("question,expected", [
    ("What is the policy for bringing bicycles into the building?", (("bicycle",),)),
    ("Does the organisation reimburse employees' professional memberships?",
     (("professional", "membership"),)),
    ("Does the organisation pay for staff meal subscriptions?", (("meal", "subscription"),)),
    ("What is the policy for providing contractors with mobile devices?", (("mobile", "device"),)),
    ("What vision insurance benefit does the organisation provide?", (("vision", "insurance"),)),
])
def test_generic_object_grammar_extracts_concrete_topics(question, expected):
    assert requested_topic_anchors(question) == expected


@pytest.mark.parametrize("question", [
    "What benefits are available?", "Describe the company policy.",
    "Where should staff send proof of expenditure?", "Can employees take leave?",
    "Compare current and previous policy versions.", "List the conditions.",
    "What parking or housing allowance is provided?", "How many annual leave days can staff take?",
    "SYNTHETICSECRETQUESTION annual leave?", "What conditions are available?",
    "What coverage is provided?", "Which version is available?",
    "What many company employee benefits are available?", "What policy is available?",
    "What annual vacation do staff obtain?", "Which activities are forbidden for trainees?",
    "What is the policy for providing contractors with benefits?",
    "Does the organisation reimburse employees' allowance?",
    "Does the organisation pay for staff coverage?",
    "What benefit does the organisation provide?",
])
def test_unreliable_or_generic_topics_abstain(question):
    assert requested_topic_anchors(question) == ()
    assert topic_alignment(question, [unit()]) is None


def unit(text="Employees receive assistance.", filename="General Policy.pdf", sections=(), metadata=None):
    source = DocumentChunk(chunk_id="synthetic", text=text, source_filename=filename,
                           source_path="unused/parking/private-location.pdf", page_numbers=[1],
                           section_path=list(sections), metadata=metadata or {})
    return EvidenceUnit("synthetic:s1", text, source)


@pytest.mark.parametrize("source", [
    unit(text="Employees receive stock options."),
    unit(sections=["STOCK-OPTION Benefits"]),
    unit(filename="Stock_Options_Policy.pdf"),
    unit(metadata={"document_title": "Stock Option Programme"}),
    unit(metadata={"document_metadata": {"document_name": "Stock Option Programme"}}),
])
def test_topic_context_normalizes_case_plural_and_separators(source):
    assert topic_alignment("What stock-option package is available?", [source]) is True


def test_generic_coverage_and_directory_names_are_not_topic_matches():
    source = unit(text="Employees receive an allowance and insurance coverage.")
    assert topic_alignment("What parking allowance is provided?", [source]) is False
    assert topic_alignment("What dental insurance is available?", [source]) is False


def test_compound_topic_needs_all_distinctive_words():
    assert topic_alignment("What stock-option package is available?",
                           [unit(text="Employees have flexible options.")]) is False


def test_topic_match_never_overrides_existing_actor_veto():
    source = unit(text="Employees receive a company car.")
    question = "Do contractors receive company cars?"
    assert topic_alignment(question, [source]) is True
    assert not selection_is_relevant(question, [source], [source])


def test_structural_partial_match_uses_two_anchor_tokens():
    source = unit(filename="Release Naming Policy.pdf", sections=["Release naming"])
    question = "What release naming convention is available?"
    diagnostic = topic_alignment_diagnostic(question, [source])
    assert diagnostic.result is True
    assert diagnostic.reason == "structural partial anchor match"
    assert diagnostic.matched_tokens == ("release", "naming")


def test_two_token_anchor_requires_same_token_in_title_and_section():
    source = unit(filename="Service Versioning Policy.pdf", sections=["Versioning"])
    diagnostic = topic_alignment_diagnostic("What versioning scheme is available?", [source])
    assert diagnostic.result is True
    assert diagnostic.reason == "structural partial anchor match"
    assert diagnostic.matched_tokens == ("versioning",)


@pytest.mark.parametrize("question,source", [
    ("What medical insurance is available?",
     unit(filename="Business Travel Policy.pdf", sections=["Travel insurance"])),
    ("What office equipment allowance is available?",
     unit(filename="Remote Work Policy.pdf", sections=["Equipment allowance"])),
    ("What parking allowance is available?",
     unit(text="Employees receive an allowance.", sections=["Allowances"])),
])
def test_structural_fallback_rejects_weak_or_single_token_matches(question, source):
    diagnostic = topic_alignment_diagnostic(question, [source])
    assert diagnostic.result is False
    assert diagnostic.reason == "topic anchor absent from evidence context"
    assert diagnostic.matched_tokens == ()


def test_exact_match_remains_preferred_over_structural_fallback():
    source = unit(text="The release naming convention uses stable labels.",
                  filename="General Policy.pdf", sections=["Standards"])
    diagnostic = topic_alignment_diagnostic("What release naming convention is available?", [source])
    assert diagnostic.result is True
    assert diagnostic.reason == "exact anchor match"
    assert diagnostic.matched_tokens == ("release", "naming", "convention")
