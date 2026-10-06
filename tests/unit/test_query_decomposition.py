"""Synthetic planning/retrieval contracts. No model loading or Ollama requests."""
from dataclasses import asdict
import json
from pathlib import Path
import sys
import urllib.request

import pytest

from app.evaluation.decomposition import CountedCandidates, compare_decomposition, load_synthetic_cases
from app.evaluation.benchmark import BenchmarkCase, load_document_chunks_jsonl
from app.evaluation.extractive_generation import FixedOrderScorer, ScriptedGenerator
from app.generation.authority import DocumentAuthorityCatalog
from app.generation.evidence import StatementEvidenceSelector
from app.generation.ollama import OllamaConfig
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval import CrossEncoderReranker, RerankingRetriever
from app.retrieval.candidate_filter import CandidateFilteringRetriever
from app.retrieval.decomposition import DecompositionConfig, DecomposingRetriever, merge_query_results
from app.retrieval.models import RetrievalResult
from app.retrieval.query_planning import (
    InvalidQueryPlan, NoOpQueryDecomposer, OllamaQueryDecomposer, QueryPlan,
    ScriptedQueryDecomposer, validate_query_plan, _NoRedirect,
)
from scripts import evaluate_query_decomposition as cli

QUESTION = "What is the travel limit and when is manager approval required?"
SUBQUESTIONS = ["What is the travel limit?", "When is manager approval required for travel?"]
PLAN = QueryPlan(complexity="multi_part", subquestions=SUBQUESTIONS)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("Unexpected network access in a synthetic unit test")
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", denied)


def result(index, text="Employees require manager approval for travel.", *, doc=None):
    record = DocumentChunk(chunk_id=f"syn-{index}", text=text, source_filename=(doc or f"synthetic-{index}") + ".pdf",
        source_path="synthetic://" + (doc or str(index)), page_numbers=[2], section_path=["Synthetic Rules"])
    return RetrievalResult(rank=1, score=0.5, chunk_id=record.chunk_id, chunk=record)


class LookupRetriever:
    def __init__(self, mapping=None, default=()):
        self.mapping, self.default = mapping or {}, list(default)
        self.calls = []

    def search(self, query, *, top_k=5):
        self.calls.append((query, top_k))
        values = self.mapping.get(query, self.default)
        if isinstance(values, Exception):
            raise values
        return list(values[:top_k])


class PlanOutput:
    def __init__(self, value):
        self.value = value
        self.calls = 0

    def decompose(self, question):
        self.calls += 1
        if isinstance(self.value, Exception):
            raise self.value
        return self.value


def wrapper(baseline, plan=PLAN, **kwargs):
    return DecomposingRetriever(baseline, decomposer=PlanOutput(plan), config=DecompositionConfig(enabled=True), **kwargs)


def test_disabled_and_simple_paths_preserve_query_depth_results_and_scores():
    baseline = LookupRetriever(default=[result(1)])
    for enabled, plan in ((False, RuntimeError("must not call")), (True, QueryPlan(complexity="simple", subquestions=[]))):
        decomposer = PlanOutput(plan)
        retriever = DecomposingRetriever(baseline, decomposer=decomposer, config=DecompositionConfig(enabled=enabled))
        assert retriever.search(QUESTION, top_k=7) == baseline.default
        assert baseline.calls[-1] == (QUESTION, 7)
        assert decomposer.calls == int(enabled)
    assert DecompositionConfig().enabled is False


def test_valid_two_part_plan_keeps_original_query_and_deduplicates_chunks():
    first, second = result(1), result(2)
    baseline = LookupRetriever({QUESTION: [first], SUBQUESTIONS[0]: [first, first], SUBQUESTIONS[1]: [second, first]})
    retriever = wrapper(baseline)
    found = retriever.search(QUESTION, top_k=5)
    assert [query for query, _ in baseline.calls] == [QUESTION, *SUBQUESTIONS]
    assert {item.chunk_id for item in found} == {first.chunk_id, second.chunk_id}
    assert retriever.last_diagnostics.duplicate_count == 3
    assert retriever.last_contributions[first.chunk_id]["best_rank"] == 1
    assert len(retriever.last_contributions[first.chunk_id]["contributions"]) == 3
    assert all(item.chunk is first.chunk or item.chunk is second.chunk for item in found)


@pytest.mark.parametrize("output", [
    "invalid SYNTHETIC_SECRET", "{}", '{"complexity":"multi_part","subquestions":[]}',
    '{"complexity":"multi_part","subquestions":[1,2]}',
    json.dumps({"complexity":"multi_part", "subquestions":SUBQUESTIONS, "answer":"SYNTHETIC_SECRET"}),
    QueryPlan(complexity="multi_part", subquestions=[SUBQUESTIONS[0], SUBQUESTIONS[0]]),
    QueryPlan(complexity="multi_part", subquestions=["What is the lunar grant?", SUBQUESTIONS[1]]),
    QueryPlan(complexity="multi_part", subquestions=["The travel limit is 95 credits.", SUBQUESTIONS[1]]),
    QueryPlan(complexity="multi_part", subquestions=["What is the travel limit?", "When is travel approval required?"]),
    QueryPlan(complexity="simple", subquestions=SUBQUESTIONS),
    TimeoutError("SYNTHETIC_SECRET"),
])
def test_unusable_plans_fall_back_without_echo_or_extra_retrieval(output):
    baseline = LookupRetriever(default=[result(1)])
    retriever = wrapper(baseline, output)
    assert retriever.search(QUESTION) == baseline.default
    assert baseline.calls == [(QUESTION, 5)]
    assert retriever.last_diagnostics.fallback_count == 1
    assert "SECRET" not in json.dumps(asdict(retriever.last_diagnostics))


def test_duplicate_subquestions_removed_when_two_distinct_intents_remain():
    duplicate = QueryPlan(complexity="multi_part", subquestions=[*SUBQUESTIONS, SUBQUESTIONS[0]])
    assert validate_query_plan(QUESTION, duplicate).subquestions == SUBQUESTIONS


def test_default_three_and_absolute_four_question_cap():
    parts = ["What is travel approval?", "What is leave approval?", "What is training approval?", "What is equipment approval?"]
    question = "What is travel approval and leave approval and training approval and equipment approval?"
    plan = QueryPlan(complexity="multi_part", subquestions=parts)
    with pytest.raises(InvalidQueryPlan):
        validate_query_plan(question, plan)
    assert len(validate_query_plan(question, plan, max_subquestions=4).subquestions) == 4
    with pytest.raises(ValueError):
        DecompositionConfig(max_subquestions=5)


@pytest.mark.parametrize("new_term", ["2026", "95", "director", "not"])
def test_invented_date_value_actor_and_negation_rejected(new_term):
    plan = QueryPlan(complexity="multi_part", subquestions=[f"What is the {new_term} travel limit?", SUBQUESTIONS[1]])
    with pytest.raises(InvalidQueryPlan):
        validate_query_plan(QUESTION, plan)


def test_original_date_scope_must_survive_every_subquestion():
    question = "As of 2024-06-01 " + QUESTION
    plan = QueryPlan(complexity="multi_part", subquestions=["As of 2024-06-01 " + SUBQUESTIONS[0], SUBQUESTIONS[1]])
    with pytest.raises(InvalidQueryPlan):
        validate_query_plan(question, plan)


def test_current_scope_and_explicit_conditions_cannot_be_dropped():
    for question, parts in [
        ("What is the current travel limit and when is manager approval required?", SUBQUESTIONS),
        ("What is the travel limit after probation and when is manager approval required?", SUBQUESTIONS),
    ]:
        with pytest.raises(InvalidQueryPlan):
            validate_query_plan(question, QueryPlan(complexity="multi_part", subquestions=parts))


def test_balanced_pool_and_deterministic_fusion_cannot_be_monopolized():
    large = [result(index) for index in range(12)]
    other = [result("other-1"), result("other-2")]
    pool, metadata, duplicates = merge_query_results([large, other], max_candidates=4, rrf_k=60)
    assert {item.chunk_id for item in pool} == {item.chunk_id for item in [*large[:2], *other]}
    assert (pool, metadata, duplicates) == merge_query_results([large, other], max_candidates=4, rrf_k=60)
    assert [item.rank for item in pool] == [1, 2, 3, 4]


def test_cross_query_rrf_uses_positions_and_records_contributions():
    first, second = result(1), result(2)
    first.score = 99999
    pool, metadata, duplicates = merge_query_results([[first, second], [second]], max_candidates=4, rrf_k=60)
    assert [item.chunk_id for item in pool] == [second.chunk_id, first.chunk_id]
    assert pool[0].score == pytest.approx(1 / 61 + 1 / 62)
    assert metadata[second.chunk_id]["best_rank"] == 1 and duplicates == 1


def test_reranks_unique_chunks_once_using_original_question_and_preserves_table_metadata():
    table = result("table", "| Item | Rate |\n| Bolt | 18 |")
    table.chunk.metadata["tables"] = [{"headers": ["Item", "Rate"], "rows": [["Bolt", "18"]]}]
    before = table.chunk.model_dump()
    base = LookupRetriever(default=[table])
    calls = []
    class Reranker:
        def rerank(self, query, candidates, *, top_k):
            calls.append((query, [item.chunk_id for item in candidates]))
            return candidates[:top_k]
    found = wrapper(base, candidate_retriever=base, reranker=Reranker()).search(QUESTION)
    assert calls == [(QUESTION, [table.chunk_id])]
    assert found[0].chunk.model_dump() == before


def test_failed_subquery_falls_back_to_full_baseline_path():
    baseline = LookupRetriever(default=[result(1)])
    candidates = LookupRetriever({SUBQUESTIONS[1]: RuntimeError("SYNTHETIC_SECRET")})
    retriever = wrapper(baseline, candidate_retriever=candidates)
    assert retriever.search(QUESTION) == baseline.default
    assert baseline.calls == [(QUESTION, 5)] and retriever.last_diagnostics.fallback_count == 1


def test_existing_boilerplate_refill_protects_all_query_lists_before_reranking():
    noise, valid = result("footer"), result("valid")
    source = LookupRetriever(default=[noise, valid])
    filtered = CandidateFilteringRetriever(source, [noise.chunk_id], max_candidates=2)
    retriever = wrapper(filtered, candidate_retriever=filtered)
    assert [item.chunk_id for item in retriever.search(QUESTION)] == [valid.chunk_id]
    assert noise.chunk_id not in retriever.last_contributions


def test_ollama_schema_one_request_no_retry_with_injected_transport():
    calls = []
    def transport(request, timeout):
        calls.append((json.loads(request.data), timeout))
        return json.dumps({"response": PLAN.model_dump_json()})
    planner = OllamaQueryDecomposer(transport=transport)
    assert planner.decompose(QUESTION) == PLAN
    assert len(calls) == 1 and calls[0][0]["stream"] is False
    assert set(calls[0][0]["format"]["properties"]) == {"complexity", "subquestions"}
    assert calls[0][0]["format"]["additionalProperties"] is False
    assert calls[0][0]["options"]["temperature"] == 0


def test_ollama_timeout_uses_baseline_after_exactly_one_attempt():
    calls = []
    def transport(request, timeout):
        calls.append(1)
        raise TimeoutError("SYNTHETIC_SECRET")
    baseline = LookupRetriever(default=[result(1)])
    retriever = DecomposingRetriever(baseline, decomposer=OllamaQueryDecomposer(transport=transport),
                                     config=DecompositionConfig(enabled=True))
    assert retriever.search(QUESTION) == baseline.default and calls == [1]


@pytest.mark.parametrize("url", ["https://example.com", "http://user:secret@localhost:11434", "http://localhost:11434?secret=1"])
def test_planner_cannot_send_questions_to_external_service(url):
    with pytest.raises(ValueError):
        OllamaQueryDecomposer(OllamaConfig(base_url=url))


def test_local_planner_redirects_are_rejected():
    with pytest.raises(InvalidQueryPlan):
        _NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.com")


def test_synthetic_plans_and_gold_are_valid_and_complete():
    root = Path(__file__).resolve().parents[2]
    cases = load_synthetic_cases(root / "evaluation/examples/decomposition_benchmark.jsonl")
    chunks = load_document_chunks_jsonl(root / "evaluation/examples/decomposition_chunks.jsonl")
    ids = {item.chunk_id for item in chunks}
    assert len(cases) == 16
    assert sum(case.answerable for case in cases) == 14
    for case in cases:
        assert validate_query_plan(case.question, case.plan).complexity == case.plan.complexity
        assert case.relevant_chunk_ids <= ids
        assert all(set(group) <= ids for group in case.intent_gold)


def test_comparison_records_improved_complete_evidence_without_text_leaks():
    first, second, distractor = result(1), result(2), result("noise")
    question = QUESTION.replace("travel", "SYNTHETIC_SECRET_TOPIC")
    plan = QueryPlan(complexity="multi_part", subquestions=[s.replace("travel", "SYNTHETIC_SECRET_TOPIC") for s in SUBQUESTIONS])
    from app.evaluation.decomposition import DecompositionCase
    case = DecompositionCase(id="SYN-SAFE", category="multi_chunk", question=question,
        required_chunk_ids=[first.chunk_id, second.chunk_id], plan=plan, intent_gold=[[first.chunk_id], [second.chunk_id]])
    candidates = CountedCandidates(LookupRetriever({question: [distractor], plan.subquestions[0]: [first], plan.subquestions[1]: [second]}))
    baseline = RerankingRetriever(candidates, CrossEncoderReranker(FixedOrderScorer()))
    report = compare_decomposition([case], [item.chunk for item in [first, second, distractor]], baseline,
        ScriptedQueryDecomposer({question: plan}), config=DecompositionConfig(enabled=True))
    assert report["arms"]["A"]["overall"]["full_evidence@10"] == 0
    assert report["arms"]["B"]["overall"]["full_evidence@10"] == 1
    assert report["arms"]["B"]["returned_duplicate_count"] == 0
    assert report["arms"]["B"]["by_evidence_scope"]["multi_document"]["full_evidence@10"] == 1
    assert report["full_evidence_changes"]["full_evidence@10"] == {"improved_case_count":1, "regressed_case_count":0}
    text = json.dumps(report)
    assert "SECRET" not in text and "Employees require" not in text and ".pdf" not in text and "synthetic://" not in text
    assert set(report["arms"]["B"]["cases"][0]) == {"case_id", "authoritative_candidate_count", *asdict(DecomposingRetriever(baseline).last_diagnostics)}


@pytest.mark.parametrize("historical", [False, True])
def test_authority_resolves_original_time_scope_after_merge_before_extractive_selection(historical):
    root = Path(__file__).resolve().parents[2]
    corpus = load_document_chunks_jsonl(root / "evaluation/examples/decomposition_chunks.jsonl")
    chunks = [item for item in corpus if item.chunk_id.startswith(("syn-old", "syn-new"))]
    evidence = [RetrievalResult(rank=i, score=1, chunk_id=item.chunk_id, chunk=item) for i, item in enumerate(chunks, 1) if "metadata" not in item.chunk_id]
    scope = "as of 2024-06-01" if historical else "current"
    query = f"What {scope} family leave allowance applies and whose approval is required?"
    parts = [f"What {scope} family leave allowance applies?", f"Whose approval is required for {scope} family leave?"]
    retrieved = wrapper(LookupRetriever(default=evidence), QueryPlan(complexity="multi_part", subquestions=parts)).search(query, top_k=10)
    generator = ScriptedGenerator('{"status":"answered","evidence_ids":["E1","E2"]}')
    service = GroundedGenerationService(generator, authority_chunks=chunks,
        evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
    answer = service.answer(query, retrieved)
    prefix = "syn-old" if historical else "syn-new"
    assert answer.status == "answered"
    assert all(c.chunk_id.startswith(prefix) for c in answer.citations)
    assert len(answer.citations) == 2 and all(c.page_numbers for c in answer.citations)
    assert "Version:" not in generator.prompts[0]
    assert service.min_token_overlap == 0.65 and service.neighbor_expander is None


@pytest.mark.parametrize("partial", [False, True])
def test_unsupported_multi_part_scripted_refusal_stays_refused_downstream(partial):
    root = Path(__file__).resolve().parents[2]
    case = next(c for c in load_synthetic_cases(root / "evaluation/examples/decomposition_benchmark.jsonl") if c.id == ("SYN-D09" if partial else "SYN-D10"))
    evidence = [result("leave", "Permanent employees receive 24 days of annual leave each year.")]
    for enabled in (False, True):
        retriever = DecomposingRetriever(LookupRetriever(default=evidence), decomposer=ScriptedQueryDecomposer({case.question:case.plan}), config=DecompositionConfig(enabled=enabled))
        generator = ScriptedGenerator('{"status":"refused","evidence_ids":[]}')
        service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
        answer = service.answer(case.question, retriever.search(case.question))
        assert answer.status == "refused" and not answer.citations and answer.answer is None
        assert len(generator.prompts) == 1


def test_cli_is_opt_in_and_rejects_neighbor_flag():
    assert cli.parse_args(["--synthetic"]).planner == "disabled"
    with pytest.raises(ValueError, match="^invalid_arguments$"):
        cli.parse_args(["--synthetic", "--neighbor-expansion"])


def test_conflicting_authority_after_merge_stops_before_generator():
    first = result("first", "Document: Synthetic Travel\nVersion: 2\nEffective: 2024-01-01\nTravel requires approval.")
    second = result("second", "Document: Synthetic Travel\nVersion: 1\nEffective: 2025-01-01\nTravel requires approval.")
    retrieved = wrapper(LookupRetriever(default=[first, second])).search(QUESTION)
    generator = ScriptedGenerator('{"status":"answered","evidence_ids":["E1"]}')
    service = GroundedGenerationService(generator, authority_chunks=[first.chunk, second.chunk],
        evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
    answer = service.answer(QUESTION, retrieved)
    assert answer.status == "conflict" and generator.prompts == []


def test_invalid_extractive_selection_of_wrong_identifier_is_still_vetoed():
    question = "What are torque and inspection interval for VX-9?"
    plan = QueryPlan(complexity="multi_part", subquestions=["What torque for VX-9?", "What inspection interval for VX-9?"])
    for enabled in (False, True):
        retriever = DecomposingRetriever(LookupRetriever(default=[result("wrong", "VX-8 requires 18 Nm torque.")]),
            decomposer=ScriptedQueryDecomposer({question: plan}), config=DecompositionConfig(enabled=enabled))
        service = GroundedGenerationService(ScriptedGenerator('{"status":"answered","evidence_ids":["E1"]}'),
            evidence_selector=StatementEvidenceSelector(FixedOrderScorer()))
        answer = service.answer(question, retriever.search(question))
        assert answer.status == "refused" and answer.reason == "irrelevant_evidence_selection"


def test_synthetic_cli_cannot_be_redirected_to_private_inputs():
    with pytest.raises(ValueError, match="^invalid_synthetic_inputs$"):
        cli.run(cli.parse_args(["--synthetic", "--benchmark", "SYNTHETIC_SECRET_PATH"]))


def test_private_scripted_plans_are_not_inferred_from_benchmark_labels():
    with pytest.raises(ValueError, match="^invalid_private_inputs$"):
        cli.run(cli.parse_args(["--chunks-file", "SYNTHETIC_SECRET_PATH", "--benchmark", "SYNTHETIC_SECRET_PATH", "--planner", "scripted"]))


def test_cli_errors_do_not_leak_content(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["evaluate_query_decomposition.py", "--synthetic"])
    def fail(args):
        raise ValueError("SYNTHETIC_SECRET_PATH_QUESTION_ANSWER_CONTEXT")
    monkeypatch.setattr(cli, "run", fail)
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == "" and json.loads(captured.err) == {"error_count": 1}
