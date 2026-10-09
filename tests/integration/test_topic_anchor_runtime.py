"""Synthetic topic safety via RagService.query(), never private inputs or Ollama."""
import pytest

from app.generation.grounding import assess_grounding
from app.generation.service import GenerationDiagnostics
from app.retrieval.models import RetrievalResult
from test_generation_runtime import Scenario, chunk, runtime, scenario


NEGATIVES = [
    ("Which vehicle benefits are provided to staff?", "Employees receive standard benefits.", "Employee Policy.pdf"),
    ("Describe the accommodation subsidy available to employees.", "Employees receive a home-office subsidy.", "Remote Setup Policy.pdf"),
    ("Are companion animals allowed at the workplace?", "Employees attend the office on Mondays.", "Office Attendance.pdf"),
    ("Does the company offer fitness reimbursement?", "Employees receive 24 days of paid leave.", "Leave Policy.pdf"),
    ("What equity-grant package is available?", "Employees may work remotely two days per week.", "Remote Work Policy.pdf"),
    ("What parking allowance is available?", "Employees receive a meal allowance.", "Meal Allowance.pdf"),
    ("Who is eligible for optical insurance coverage?", "Employees receive travel insurance coverage.", "Travel Insurance.pdf"),
]


def observed_query(tmp_path, monkeypatch, data, *, refused=False):
    service, model, scorer, retriever, captured, generation, _ = runtime(tmp_path, monkeypatch, data, refused=refused)
    trace = GenerationDiagnostics()
    original = generation.answer
    def answer(*args, **kwargs):
        return original(*args, **kwargs, diagnostics=trace)
    monkeypatch.setattr(generation, "answer", answer)
    result = service.query(data.question)
    assert generation.min_token_overlap == .65 and service.settings.evidence_max_statements == 6
    assert not service.settings.neighbor_expansion_enabled
    assert len(model.prompts) == 1 and retriever.calls == [12]
    assert scorer.calls == (2 if trace.final_grounding_reason in {
        "supported", "insufficient_question_support"} else 1)
    return result, captured.pack, trace


@pytest.mark.parametrize("question,text,filename", NEGATIVES)
def test_grounded_wrong_topic_is_vetoed_before_augmentation(tmp_path, monkeypatch, question, text, filename):
    from app.generation import service as service_module
    def unexpected_completion(*args, **kwargs):
        pytest.fail("A topic mismatch must stop before completeness augmentation.")
    monkeypatch.setattr(service_module, "complete_selection", unexpected_completion)
    sources = [chunk("selected", text, "Benefits", filename),
               chunk("condition", "Employees must have manager approval.", "Conditions", filename),
               chunk("payment", "Employees receive payment monthly.", "Payments", filename)]
    evidence = [RetrievalResult(rank=1, score=1, chunk_id=sources[0].chunk_id, chunk=sources[0])]
    assert assess_grounding(text, ["selected"], evidence).supported
    data = Scenario(question, sources, sources, {text: 30}, text, 0, set())
    answer, pack, trace = observed_query(tmp_path, monkeypatch, data)
    assert answer.status == "refused" and answer.answer is None and not answer.citations
    assert trace.final_grounding_reason == "topic_anchor_mismatch"
    assert not trace.final_selected_unit_ids
    assert pack.units and not any(group.required for group in pack.coverage_plan.groups)
    assert not any(group.required for group in pack.coverage_groups)


@pytest.mark.parametrize("kind", ["umbrella", "classification", "referral", "comparison"])
def test_matching_document_context_preserves_supported_answers(tmp_path, monkeypatch, kind):
    if kind == "umbrella":
        sources = [chunk(f"leave-{i}", text, section, "Parental_Leave_Policy.pdf") for i, (section, text) in enumerate([
            ("Maternity", "Employees receive maternity leave."),
            ("Paternity", "Employees receive paternity leave."),
            ("Adoption", "Employees receive adoption leave."),
        ])]
        data = Scenario("What parental leave benefits are available?", sources, sources, {}, "maternity", 0, set())
    elif kind == "referral":
        sources = [chunk("reward", "Employees receive a reward after successful placement.", "Payment", "Employee_Referral_Bonus_Programme.pdf")]
        data = Scenario("What referral bonus is available?", sources, sources, {}, "reward", 0, set())
    else:
        data = scenario(kind)
        title = "Incident Response and Severity Matrix" if kind == "classification" else "Annual Leave Policy"
        for source in data.chunks:
            source.metadata["document_title"] = title
        data.question = "What determines incident severity?" if kind == "classification" else "Compare current and previous annual leave policies."
    answer, pack, trace = observed_query(tmp_path, monkeypatch, data)
    assert answer.status == "answered" and answer.citations
    assert trace.final_grounding_reason == "supported" and trace.final_selected_unit_ids
    assert len(pack.units) <= 6


@pytest.mark.parametrize("question,text,filename", [
    ("What is the policy for bringing bicycles into the building?",
     "Bicycles may be brought into the building.", "Building Access.pdf"),
    ("Does the organisation reimburse employees' professional memberships?",
     "Professional memberships are reimbursed annually.", "Professional Development.pdf"),
    ("What is the policy for providing contractors with mobile devices?",
     "Contractors are provided with mobile devices.", "Equipment Provision.pdf"),
    ("What vision insurance benefit does the organisation provide?",
     "The organisation provides a vision insurance benefit.", "Insurance Programme.pdf"),
])
def test_new_object_grammar_uses_canonical_runtime_path(tmp_path, monkeypatch, question, text, filename):
    source = chunk("topic", text, "Rules", filename)
    data = Scenario(question, [source], [source], {}, text, 0, set())
    answer, _, trace = observed_query(tmp_path, monkeypatch, data)
    assert answer.status == "answered" and trace.final_grounding_reason == "supported"


@pytest.mark.parametrize("question,text,section,filename", [
    ("What release naming convention is available?", "Stable labels identify each release.",
     "Release naming", "Release Naming Policy.pdf"),
    ("What versioning scheme is available?", "Services use stable identifiers.",
     "Versioning", "Service Versioning Policy.pdf"),
])
def test_structural_topic_fallback_uses_canonical_runtime_path(
        tmp_path, monkeypatch, question, text, section, filename):
    source = chunk("structural-topic", text, section, filename)
    data = Scenario(question, [source], [source], {}, text, 0, set())
    answer, _, trace = observed_query(tmp_path, monkeypatch, data)
    assert answer.status == "answered" and trace.final_grounding_reason == "supported"


def test_matching_unselected_source_cannot_rescue_wrong_topic_selection(tmp_path, monkeypatch):
    sources = [chunk("wrong", "Employees receive meal vouchers.", "Benefits", "Meal Policy.pdf"),
               chunk("right", "Employees receive a parking permit.", "Parking", "Parking Policy.pdf")]
    data = Scenario("What parking benefits are available?", sources, sources, {"meal vouchers": 30}, "meal vouchers", 0, set())
    answer, _, trace = observed_query(tmp_path, monkeypatch, data)
    assert answer.status == "refused" and trace.final_grounding_reason == "topic_anchor_mismatch"
    assert not trace.final_selected_unit_ids


def test_model_refusal_is_not_replaced_by_topic_refusal_or_completion(tmp_path, monkeypatch):
    source = chunk("leave", "Employees receive annual leave.", "Leave", "Annual Leave Policy.pdf")
    data = Scenario("What dental insurance is available?", [source], [source], {}, "annual leave", 0, set())
    answer, _, trace = observed_query(tmp_path, monkeypatch, data, refused=True)
    assert answer.status == "refused" and trace.final_grounding_reason == "model_refused"


def test_generic_question_does_not_trigger_topic_veto(tmp_path, monkeypatch):
    answer, _, trace = observed_query(tmp_path, monkeypatch, scenario("broad"))
    assert answer.status == "answered" and trace.final_grounding_reason == "supported"


def test_unrelated_source_cannot_create_required_coverage(tmp_path, monkeypatch):
    sources = [chunk("right", "Employees receive a parking permit.", "Parking", "Parking Policy.pdf"),
               chunk("unrelated-a", "Employees receive meal vouchers.", "Benefit A", "Meal Benefits.pdf"),
               chunk("unrelated-b", "Employees receive lunch assistance.", "Benefit B", "Meal Benefits.pdf"),
               chunk("unrelated-c", "Employees must have manager approval.", "Eligibility", "Meal Benefits.pdf")]
    data = Scenario("What parking benefits are available?", sources, sources, {"meal": 30, "lunch": 29}, "parking permit", 0, set())
    answer, pack, _ = observed_query(tmp_path, monkeypatch, data)
    assert answer.status == "answered" and {c.chunk_id for c in answer.citations} == {"right"}
    assert not any(group.required for group in pack.coverage_plan.groups if any("unrelated" in key for key in group.unit_ids))


def test_ambiguous_alternative_topics_abstain_without_overriding_selection(tmp_path, monkeypatch):
    source = chunk("parking", "Employees receive a parking permit.", "Parking", "Parking Policy.pdf")
    data = Scenario("What parking or housing allowance is provided?", [source], [source], {}, "parking permit", 0, set())
    answer, _, trace = observed_query(tmp_path, monkeypatch, data)
    assert answer.status == "answered" and trace.final_grounding_reason == "supported"
