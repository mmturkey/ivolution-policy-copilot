"""Synthetic public-service coverage tests; no OCR, model downloads or Ollama."""
from dataclasses import dataclass
import json
from types import SimpleNamespace

import pytest

from app.config import Settings
from app.evaluation import BenchmarkCase
from app.generation.evidence import selector_for_retriever
from app.generation.answerability import CONTENT_FREE_RESPONSES
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk, IngestedDocument
from app.retrieval.models import RetrievalResult
from app.services.rag_service import RagService, RetrievalState
from scripts.diagnose_generation import ObservedSelector, diagnose_cases


def chunk(identifier, text, section, filename="synthetic-programme.pdf", **metadata):
    return DocumentChunk(chunk_id=identifier, text=text, source_filename=filename,
                         source_path=filename, section_path=["Programme", section],
                         page_numbers=[2], metadata=metadata)


@dataclass
class Scenario:
    question: str
    chunks: list
    retrieved: list
    scores: dict
    choice: str
    required: int
    expected: set


def scenario(name):
    if name == "broad":
        chunks = [chunk("primary-a", "Employees receive Benefit A assistance.", "Benefit A", chunk_index=1),
                  chunk("cap-a", "Benefit A is available only once per year.", "Benefit A", chunk_index=2),
                  chunk("primary-b", "Employees receive Benefit B assistance.", "Benefit B"),
                  chunk("primary-c", "Employees receive Benefit C assistance.", "Benefit C"),
                  chunk("followup", "Employees submit a return request online.", "Benefit return process"),
                  chunk("interaction", "Managers coordinate benefit policy interactions.", "Benefit interactions")]
        return Scenario("What benefits are available?", chunks, chunks,
                        {"only once": 30, "Benefit B assistance": 20, "Benefit C assistance": 19,
                         "Benefit A assistance": 18}, "Benefit B assistance", 3,
                        {"primary-a", "primary-b", "primary-c"})
    if name == "classification":
        rows = [{"Severity": label, "Definition": meaning} for label, meaning in (
            ("Critical", "All services unavailable"), ("Major", "Core features unavailable"),
            ("Minor", "A workaround exists"), ("Informational", "No service impact"))]
        chunks = [chunk("classification", "", "Classification", tables=[{
            "headers": list(rows[0]), "row_records": rows, "self_ref": "#/tables/0"}])]
        return Scenario("What determines severity classification?", chunks, chunks, {}, "Critical", 4, {"classification"})
    if name == "eligibility":
        chunks = [chunk("intro", "Only confirmed users may submit applications.", "How it works"),
                  chunk("training", "Users must complete safety training.", "Conditions"),
                  chunk("approval", "Users require written approval.", "Conditions"),
                  chunk("tenure", "Users require 6 months of service.", "Conditions"),
                  chunk("certificate", "Users must hold a valid certificate.", "Conditions"),
                  chunk("duplicate", "Users may submit applications only if they are confirmed.",
                        "Eligibility", "synthetic-companion.pdf")]
        return Scenario("Who qualifies to submit applications?", chunks, chunks,
                        {"only if": 30, "safety": 25, "written": 24, "months": 23,
                         "valid certificate": 22, "Only confirmed": 21}, "safety", 5,
                        {"intro", "training", "approval", "tenure", "certificate"})
    chunks, retrieved = [], []
    for role, filename, version, date in (("current", "synthetic-policy.pdf", 2, "2025-01-01"),
                                          ("old", "synthetic-policy_superseded.pdf", 1, "2023-01-01")):
        chunks.append(chunk(f"{role}-metadata", f"Document: Example Policy\nVersion: {version}\nEffective: {date}\nOwner: Operations", "Control", filename))
        for section, current, old in (
            ("Purpose", "The programme supports employees. This policy supersedes version 1.", "The programme supports employees."),
            ("Entitlement", "Employees receive 24 leave days.", "Employees receive 18 leave days."),
            ("Request process", "Employees submit requests online.", "Employees submit requests on paper."),
            ("Carry-over", "Employees carry over 5 leave days.", "Employees carry over 2 leave days."),
        ):
            source = chunk(f"{role}-{section}", current if role == "current" else old, section, filename)
            chunks.append(source)
            retrieved.append(source)
    return Scenario("How does the current policy differ from the previous version?", chunks, retrieved,
                    {"supports": 30, "receive": 20, "submit": 19, "carry over": 18}, "24 leave", 3,
                    {source.chunk_id for source in retrieved if "Purpose" not in source.chunk_id})


class Scores:
    def __init__(self, scores):
        self.scores, self.calls = scores, 0

    def predict(self, pairs):
        self.calls += 1
        return [0 if text in CONTENT_FREE_RESPONSES else
                next((score for phrase, score in self.scores.items() if phrase in text), 10)
                for _, text in pairs]


class Model:
    def __init__(self, choice, *, refused=False):
        self.choice, self.refused, self.prompts = choice, refused, []

    def generate(self, prompt):
        self.prompts.append(prompt)
        rows = json.loads(prompt.split("EVIDENCE_JSON\n", 1)[1])
        selected = next(row["evidence_id"] for row in rows if self.choice in row["text"])
        return json.dumps(dict(status="refused" if self.refused else "answered",
                               evidence_ids=[] if self.refused else [selected]))


class Retriever:
    def __init__(self, sources):
        self.results = [RetrievalResult(rank=index, score=1, chunk_id=source.chunk_id, chunk=source)
                        for index, source in enumerate(sources, 1)]
        self.calls = []

    def search(self, question, *, top_k):
        self.calls.append(top_k)
        return self.results[:top_k]


def runtime(tmp_path, monkeypatch, data, *, refused=False):
    model, scores, retriever = Model(data.choice, refused=refused), Scores(data.scores), Retriever(data.retrieved)
    selector = selector_for_retriever(SimpleNamespace(reranker=SimpleNamespace(scoring_model=scores), retriever=retriever))
    captured = SimpleNamespace(pack=None)
    original = selector.select
    def observe(*args, **kwargs):
        captured.pack = original(*args, **kwargs)
        return captured.pack
    monkeypatch.setattr(selector, "select", observe)
    generation = GroundedGenerationService(model)
    settings = Settings(api_key="synthetic-test-key", ollama_base_url="http://127.0.0.1:11434",
        ollama_model="unused-fake", source_dir=tmp_path, index_dir=tmp_path / "indexes", model_artifacts_dir=tmp_path / "models")
    (tmp_path / "synthetic.pdf").write_bytes(b"synthetic fixture; the injected ingestion runner supplies chunks")
    service = RagService(settings,
        ingestion_runner=lambda _: [IngestedDocument(source_filename="synthetic.pdf", source_path="synthetic.pdf",
                                                     chunk_count=len(data.chunks), chunks=data.chunks)],
        index_builder=lambda _: RetrievalState(retriever, len(data.chunks), evidence_selector=selector),
        generation_service=generation)
    service.ingest(["synthetic.pdf"])
    return service, model, scores, retriever, captured, generation, selector


def prompt_rows(model):
    prompt = model.prompts[0]
    evidence = json.loads(prompt.split("EVIDENCE_JSON\n", 1)[1])
    groups = json.loads(prompt.split("COVERAGE_REQUIREMENTS_JSON\n", 1)[1].split("\nEVIDENCE_JSON", 1)[0])
    return evidence, groups


def test_benchmark_citation_validity_observes_production_expansion(tmp_path, monkeypatch):
    from app.evaluation import evaluate_pipeline, evaluate_retrieval
    from app.evaluation import benchmark

    comparison_checks = []
    original_comparison_check = benchmark.comparison_answer_is_supported
    def check_comparison(question, answer, evidence, catalog):
        assert answer.reason == "version_comparison"
        assert list(evidence) == retriever.results
        assert catalog is generation.authority_catalog
        comparison_checks.append(True)
        return original_comparison_check(question, answer, evidence, catalog)
    monkeypatch.setattr(benchmark, "comparison_answer_is_supported", check_comparison)

    data = scenario("comparison")
    data.retrieved = [source for source in data.retrieved if source.section_path[-1] != "Request process"]
    _, model, _, retriever, captured, _, selector = runtime(tmp_path, monkeypatch, data)
    generation = GroundedGenerationService(model, authority_chunks=data.chunks, evidence_selector=selector)
    case = BenchmarkCase(id="synthetic-expanded", category="factual", question=data.question,
                         required_chunk_ids=sorted(data.expected))
    retrieval_before = evaluate_retrieval("synthetic", retriever, [case], top_ks=(1, 3, 12))
    report = evaluate_pipeline("synthetic", retriever, generation, [case], top_k=12).report
    [record] = report["cases"]
    assert record["actual_status"] == "answered"
    assert set(record["citation_chunk_ids"]) - set(record["retrieved_chunk_ids"])
    assert all(record["citation_checks"])
    assert record["grounded"] is True
    assert comparison_checks == [True]
    assert report["metrics"]["groundedness"] == 1
    assert report["metrics"]["citation_validity"] == 1
    assert record["final_selected_unit_ids"]
    assert set(record["final_evidence_chunk_ids"]) == {item.chunk_id for item in captured.pack.evidence}
    assert record["final_evidence_provenance_source"] == "generation_diagnostics"
    retrieval_after = evaluate_retrieval("synthetic", retriever, [case], top_ks=(1, 3, 12))
    before = {key: value for key, value in retrieval_before["metrics"].items() if "latency" not in key}
    after = {key: value for key, value in retrieval_after["metrics"].items() if "latency" not in key}
    assert before == after


@pytest.mark.parametrize("choice", ["Only confirmed", "safety training"])
def test_benchmark_ordinary_grounding_uses_expanded_neighbors_and_completed_coverage(choice):
    from app.evaluation import evaluate_pipeline, evaluate_retrieval
    from app.retrieval.neighbors import ContextualNeighborExpander, NeighborExpansionConfig

    sources = [
        chunk("intro", "Only confirmed users may submit applications.", "Eligibility", chunk_index=1),
        chunk("training", "Users must complete safety training.", "Eligibility", chunk_index=2),
        chunk("approval", "Users require written approval.", "Eligibility", chunk_index=3),
    ]
    retriever = Retriever(sources[:1])
    model = Model(choice)
    scores = Scores({"Only confirmed": 21, "safety": 25, "written": 24})
    selector = selector_for_retriever(SimpleNamespace(reranker=SimpleNamespace(scoring_model=scores), retriever=retriever))
    generation = GroundedGenerationService(
        model, authority_chunks=sources, evidence_selector=selector,
        neighbor_expander=ContextualNeighborExpander(sources, config=NeighborExpansionConfig(enabled=True)),
    )
    case = BenchmarkCase(id="synthetic-ordinary-expansion", category="factual",
                         question="Who qualifies to submit applications?",
                         required_chunk_ids=["training", "approval"])
    retrieval_before = evaluate_retrieval("synthetic", retriever, [case], top_ks=(1, 3, 5))
    evaluation = evaluate_pipeline("synthetic", retriever, generation, [case], top_k=5)
    [record] = evaluation.report["cases"]
    assert record["actual_status"] == "answered"
    assert record["grounded"] is True and record["citations_valid"] is True
    assert set(record["citation_chunk_ids"]) == {"intro", "training", "approval"}
    assert set(record["final_selected_unit_ids"]) == {"intro:s1", "training:s1", "approval:s1"}
    assert set(record["final_evidence_chunk_ids"]) == {"intro", "training", "approval"}
    assert record["final_evidence_provenance_source"] == "generation_diagnostics"
    assert record["retrieved_chunk_ids"] == ["intro"]
    assert record["failure_type"] == "retrieval_miss"
    assert len(model.prompts) == 1
    rows, _ = prompt_rows(model)
    selected_row = next(row for row in rows if choice in row["text"])
    assert selected_row["text"] in evaluation.ragas_records[0].response
    # The fake model returns one ID; deterministic completion adds the other claims.
    assert len(record["final_selected_unit_ids"]) > 1
    assert [result.chunk_id for result in evaluation.ragas_records[0].retrieval_results] == ["intro"]
    retrieval_after = evaluate_retrieval("synthetic", retriever, [case], top_ks=(1, 3, 5))
    before = {key: value for key, value in retrieval_before["metrics"].items() if "latency" not in key}
    after = {key: value for key, value in retrieval_after["metrics"].items() if "latency" not in key}
    assert before == after
    for key in ("hit@1", "hit@3", "hit@5", "full_evidence@1", "full_evidence@3", "full_evidence@5", "mrr"):
        assert after[key] == 0
    assert retrieval_after["cases"][0]["failure_type"] == "retrieval_miss"
    assert retrieval_after["cases"][0]["retrieved_chunk_ids"] == ["intro"]


@pytest.mark.parametrize("name", ["broad", "classification", "eligibility", "comparison"])
def test_public_service_carries_planned_coverage_through_prompt_and_final_answer(tmp_path, monkeypatch, name):
    data = scenario(name)
    service, model, scores, retriever, captured, generation, _ = runtime(tmp_path, monkeypatch, data)
    answer = service.query(data.question)
    pack = captured.pack
    evidence, mapped = prompt_rows(model)
    ids = {unit.unit_id: row["evidence_id"] for unit, row in zip(pack.units, evidence)}
    planned = {group.group_id: group for group in pack.candidate_coverage_groups}
    assert pack.candidate_coverage_groups is pack.coverage_plan.groups
    for group in pack.coverage_groups:
        assert group.decision is planned[group.group_id].decision
    assert sum(group.required for group in planned.values()) == data.required
    assert sum(group.required for group in pack.coverage_groups) == data.required
    assert sum(group["required"] for group in mapped) == data.required
    for group in mapped:
        original = planned[group["group_id"]]
        assert group["required"] == original.required
        if original.required:
            assert group["evidence_ids"] == [ids[key] for key in original.reserved_unit_ids]
    assert answer.status == "answered" and {citation.chunk_id for citation in answer.citations} == data.expected
    assert scores.calls == 2 and len(model.prompts) == 1 and retriever.calls == [12]
    assert generation.min_token_overlap == .65 and service.settings.evidence_max_statements == 6
    assert len(pack.units) <= 6
    if name == "broad":
        assert "only once" not in answer.answer
    elif name == "classification":
        assert all(word in answer.answer for word in ("Critical", "Major", "Minor", "Informational"))
    elif name == "eligibility":
        duplicate = [group for group in planned.values() if "duplicate:s1" in group.unit_ids]
        assert duplicate and not any(group.required for group in duplicate)
    else:
        purpose = [group for group in planned.values() if any("Purpose" in key for key in group.unit_ids)]
        assert purpose and not any(group.required or group.reserved_unit_ids for group in purpose)
        assert len(pack.units) == 6 and all(group.all_members for group in pack.coverage_groups if group.required)


def test_augmentation_uses_primary_when_model_selects_another_section(tmp_path, monkeypatch):
    data = scenario("broad")
    service, _, _, _, _, _, _ = runtime(tmp_path, monkeypatch, data)
    answer = service.query(data.question)
    assert answer.status == "answered"
    assert {citation.chunk_id for citation in answer.citations} == data.expected
    assert "only once" not in answer.answer


@pytest.mark.parametrize("name", ["broad", "classification", "eligibility", "comparison"])
def test_required_coverage_never_overrides_model_refusal(tmp_path, monkeypatch, name):
    data = scenario(name)
    service, model, _, _, _, _, _ = runtime(tmp_path, monkeypatch, data, refused=True)
    answer = service.query(data.question)
    assert answer.status == "refused" and not answer.citations and len(model.prompts) == 1


@pytest.mark.parametrize("name,count", [("broad", 3), ("eligibility", 5), ("comparison", 6)])
def test_diagnostic_reports_service_completed_claims_not_temporary_model_subset(tmp_path, monkeypatch, name, count):
    data = scenario(name)
    _, model, _, retriever, _, _, selector = runtime(tmp_path, monkeypatch, data)
    case = BenchmarkCase(id="synthetic-runtime", category="factual", question=data.question,
                         required_chunk_ids=sorted(data.expected))
    [record] = diagnose_cases([case], data.chunks, retriever, generator=model, evidence_selector=selector, top_k=12)
    assert record["actual_status"] == "answered"
    assert record["claim_count"] == count and record["unsupported_claim_count"] == 0
    assert set(record["cited_chunk_ids"]) == data.expected
    payload = json.dumps(record)
    assert data.question not in payload and all(source.text not in payload for source in data.chunks if source.text)


@pytest.mark.parametrize("name", ["broad", "classification", "eligibility", "comparison"])
def test_same_plan_instance_reaches_prompt_selection_and_completion(tmp_path, monkeypatch, name):
    from app.generation import evidence, prompting, service as generation_service

    seen = {}
    planner = evidence.plan_candidate_coverage
    def plan(*args, **kwargs):
        seen["plan"] = planner(*args, **kwargs)
        return seen["plan"]
    monkeypatch.setattr(evidence, "plan_candidate_coverage", plan)
    for function_name in ("build_extractive_prompt", "select_evidence_ids"):
        original = getattr(generation_service, function_name)
        def observe(*args, _original=original, _name=function_name, **kwargs):
            assert kwargs["coverage_plan"] is seen["plan"]
            seen[_name] = True
            return _original(*args, **kwargs)
        monkeypatch.setattr(generation_service, function_name, observe)
    completion = generation_service.complete_selection
    def complete(selected, pack, **kwargs):
        assert pack.coverage_plan is seen["plan"]
        seen["completion"] = True
        return completion(selected, pack, **kwargs)
    monkeypatch.setattr(generation_service, "complete_selection", complete)
    def no_replanning(*args, **kwargs):
        pytest.fail("The production prompt must not derive new coverage decisions.")
    monkeypatch.setattr(prompting, "derive_coverage_groups", no_replanning)
    data = scenario(name)
    service, _, _, _, captured, _, _ = runtime(tmp_path, monkeypatch, data)
    assert service.query(data.question).status == "answered"
    assert captured.pack.coverage_plan is seen["plan"]
    assert all(seen[key] for key in ("build_extractive_prompt", "select_evidence_ids", "completion"))


def test_model_selected_caveat_does_not_satisfy_planned_primary(tmp_path, monkeypatch):
    data = scenario("broad")
    data.choice = "only once"
    service, _, _, _, _, _, _ = runtime(tmp_path, monkeypatch, data)
    answer = service.query(data.question)
    assert answer.status == "answered"
    assert {citation.chunk_id for citation in answer.citations} == data.expected | {"cap-a"}


def test_diagnostic_refusal_does_not_report_temporary_claims(tmp_path, monkeypatch):
    data = scenario("broad")
    _, model, _, retriever, _, _, selector = runtime(tmp_path, monkeypatch, data, refused=True)
    case = BenchmarkCase(id="synthetic-refusal", category="factual", question=data.question,
                         required_chunk_ids=sorted(data.expected))
    [record] = diagnose_cases([case], data.chunks, retriever, generator=model, evidence_selector=selector, top_k=12)
    assert record["actual_status"] == "refused"
    assert record["claim_count"] == 0 and record["cited_chunk_ids"] == []
    assert record["generations"][0]["claims"] == []


def test_diagnostic_selector_preserves_exclusions(tmp_path, monkeypatch):
    _, _, _, _, _, _, selector = runtime(tmp_path, monkeypatch, scenario("broad"))
    assert ObservedSelector(selector).excluded_chunk_ids is selector.excluded_chunk_ids


@pytest.mark.parametrize("question", [
    "What determines the incident classification level?",
    "What defines the incident classification level?",
    "How is the incident level classified?",
])
@pytest.mark.parametrize("other_label", ["Incident", "Archive"])
def test_classification_overview_requires_only_relevant_table_without_broad_flag(
        tmp_path, monkeypatch, question, other_label):
    data = scenario("classification")
    data.question = question
    source = data.chunks[0]
    source.metadata["tables"][0]["headers"] = ["Severity", "Definition"]
    # A second table in the SAME source must not be required by document identity.
    source.metadata["tables"].append({"self_ref": "#/tables/1", "headers": ["Storage tier", "Definition"],
        "row_records": [{"Storage tier": other_label, "Definition": "Cold storage"},
                        {"Storage tier": "Backup", "Definition": "Secondary storage"}]})
    data.scores = {"Storage tier": 5, "Severity": 20}
    service, model, _, _, captured, _, _ = runtime(tmp_path, monkeypatch, data)
    answer = service.query(question)
    pack = captured.pack
    assert not pack.coverage_plan.intent.broad
    assert "classification" in pack.coverage_plan.intent.facets
    rows = [group for group in pack.coverage_plan.groups if group.kind == "classification_row"]
    relevant = [group for group in rows if any(":t1:" in key for key in group.unit_ids)]
    unrelated = [group for group in rows if any(":t2:" in key for key in group.unit_ids)]
    assert len(relevant) == 4 and all(group.required for group in relevant)
    assert not any(group.required for group in unrelated)
    _, mapped = prompt_rows(model)
    assert sum(group["required"] for group in mapped) == 4
    assert answer.status == "answered"
    assert all(label in answer.answer for label in ("Critical", "Major", "Minor", "Informational"))
    assert "Cold storage" not in answer.answer and "Secondary storage" not in answer.answer
    assert len(pack.units) <= 6


@pytest.mark.parametrize("action,gerund", [
    ("apply for access", "applying for access"),
    ("participate in training", "participating in training"),
])
def test_dominant_qualification_prerequisite_survives_action_grammar(tmp_path, monkeypatch, action, gerund):
    data = scenario("eligibility")
    data.question = f"Who qualifies to {action}?"
    data.chunks[0].text = f"Only confirmed users may {action}."
    data.chunks[-1].text = f"Users require confirmation before {gerund}."
    data.scores = {"require confirmation": 30, "safety": 25, "written": 24,
                   "months": 23, "valid certificate": 22, "Only confirmed": 21}
    service, model, _, _, captured, _, _ = runtime(tmp_path, monkeypatch, data)
    answer = service.query(data.question)
    pack = captured.pack
    required = [group for group in pack.coverage_plan.groups if group.required]
    assert {key for group in required for key in group.reserved_unit_ids} == {
        "intro:s1", "training:s1", "approval:s1", "tenure:s1", "certificate:s1"}
    duplicate = [group for group in pack.coverage_plan.groups if "duplicate:s1" in group.unit_ids]
    assert duplicate and all(not group.required for group in duplicate)
    assert sum(group["required"] for group in prompt_rows(model)[1]) == 5
    assert answer.status == "answered" and {citation.chunk_id for citation in answer.citations} == data.expected
    assert data.chunks[0].text in answer.answer and len(pack.units) <= 6


@pytest.mark.parametrize("control", [
    " (replaces version 1 / superseded)",
    " (Version 2; effective date 2025-01-01; document ID SYN-202; owner Operations)",
    " - replaces version 1",
])
def test_control_annotation_does_not_take_material_comparison_slot(tmp_path, monkeypatch, control):
    data = scenario("comparison")
    current = next(source for source in data.chunks if source.chunk_id == "current-Purpose")
    current.text = "The programme provides employee support" + control + "."
    next(source for source in data.chunks if source.chunk_id == "old-Purpose").text = "The programme provides employee support."
    data.scores = {"provides employee": 30, "receive": 20, "submit": 19, "carry over": 18}
    originals = [source.model_dump() for source in data.chunks]
    service, model, _, _, captured, _, _ = runtime(tmp_path, monkeypatch, data)
    answer = service.query(data.question)
    pack = captured.pack
    purpose = [group for group in pack.coverage_plan.groups if any("Purpose" in key for key in group.unit_ids)]
    assert purpose and all(not group.required and group.reason == "equivalent_or_unvalidated_comparison_facet" for group in purpose)
    required = [group for group in pack.coverage_plan.groups if group.required]
    assert len(required) == 3 and all(group.kind == "comparison_pair" for group in required)
    assert {unit.chunk.section_path[-1] for unit in pack.units} == {"Entitlement", "Request process", "Carry-over"}
    assert len(pack.units) == 6 and sum(row["required"] for row in prompt_rows(model)[1]) == 3
    assert answer.status == "answered" and {citation.chunk_id for citation in answer.citations} == data.expected
    assert [source.model_dump() for source in data.chunks] == originals


def test_named_row_does_not_activate_unrelated_table_overview(tmp_path, monkeypatch):
    data = scenario("classification")
    data.question = "Define the Critical category."
    data.chunks[0].metadata["tables"].append({"self_ref": "#/tables/1", "headers": ["Storage tier", "Definition"],
        "row_records": [{"Storage tier": "Archive", "Definition": "Cold storage"},
                        {"Storage tier": "Backup", "Definition": "Secondary storage"}]})
    data.scores = {"Storage tier": 5, "Severity": 20}
    service, _, _, _, captured, _, _ = runtime(tmp_path, monkeypatch, data)
    answer = service.query(data.question)
    assert not any(group.required for group in captured.pack.coverage_plan.groups)
    assert answer.status == "answered" and "Critical" in answer.answer
    assert all(label not in answer.answer for label in ("Major", "Minor", "Informational", "Cold storage"))


@pytest.mark.parametrize("condition", [
    "applications close on 2025-06-01", "only for confirmed users",
    "Version 2; employees receive 10% assistance",
    "effective date 2025-01-01; applications close after 30 days",
    "Version 2 provides 20 days of assistance", "Version 2: 20 days of assistance",
])
def test_business_annotation_remains_a_material_difference(tmp_path, monkeypatch, condition):
    data = scenario("comparison")
    current = next(source for source in data.chunks if source.chunk_id == "current-Purpose")
    current.text = f"The programme provides employee support ({condition})."
    next(source for source in data.chunks if source.chunk_id == "old-Purpose").text = "The programme provides employee support."
    data.scores = {"provides employee": 30, "receive": 20, "submit": 19, "carry over": 18}
    service, _, _, _, captured, _, _ = runtime(tmp_path, monkeypatch, data)
    service.query(data.question)
    purpose = [group for group in captured.pack.coverage_plan.groups if any("Purpose" in key for key in group.unit_ids)]
    assert len(purpose) == 1 and purpose[0].required and purpose[0].reason == "broad_supported_difference"
    assert any(unit.text == current.text for unit in captured.pack.units)
