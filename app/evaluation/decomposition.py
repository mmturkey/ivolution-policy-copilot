"""Synthetic and user-run metadata-only retrieval comparisons."""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from statistics import mean

from pydantic import Field

from app.evaluation.benchmark import BenchmarkCase, evaluate_retrieval
from app.evaluation.multilingual import _metrics
from app.generation.authority import DocumentAuthorityCatalog
from app.retrieval import BM25Retriever, DenseRetriever, CrossEncoderReranker, ReciprocalRankFusionRetriever, RerankingRetriever
from app.retrieval.candidate_filter import CandidateFilteringRetriever
from app.retrieval.decomposition import DecompositionConfig, DecomposingRetriever
from app.retrieval.multilingual import CURRENT_DENSE, CURRENT_RERANKER, MeasuredEmbeddingModel, MeasuredRerankerModel, load_offline_model
from app.retrieval.query_planning import QueryPlan


class DecompositionCase(BenchmarkCase):
    plan: QueryPlan
    intent_gold: list[list[str]] = Field(default_factory=list)


def load_synthetic_cases(path: Path) -> list[DecompositionCase]:
    return [DecompositionCase.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class CountedCandidates:
    def __init__(self, retriever):
        self.retriever = retriever
        self.last_count = 0
        self.last_ids = []

    def search(self, query, *, top_k=5):
        results = self.retriever.search(query, top_k=top_k)
        self.last_count = len(results)
        self.last_ids = [item.chunk_id for item in results]
        return results


def build_experiment_retriever(chunks, *, excluded_chunk_ids=(), retrieval_depth=20, rrf_k=60,
                              model_cache=Path("models/multilingual-cache"), loader=load_offline_model):
    """Reuse the existing baseline stack and one pair of local MiniLM instances."""
    dense_model = loader(CURRENT_DENSE, kind="dense", multilingual_cache=model_cache)
    scoring_model = loader(CURRENT_RERANKER, kind="reranker", multilingual_cache=model_cache)
    bm25, dense = BM25Retriever(chunks), DenseRetriever(chunks, embedding_model=MeasuredEmbeddingModel(dense_model))
    if excluded_chunk_ids:
        bm25 = CandidateFilteringRetriever(bm25, excluded_chunk_ids, max_candidates=len(chunks))
        dense = CandidateFilteringRetriever(dense, excluded_chunk_ids, max_candidates=len(chunks))
    fused = ReciprocalRankFusionRetriever([bm25, dense], retrieval_depth=retrieval_depth, rrf_k=rrf_k)
    return RerankingRetriever(CountedCandidates(fused), CrossEncoderReranker(MeasuredRerankerModel(scoring_model)),
                             candidate_depth=retrieval_depth)


def _coverage(cases, rows):
    intents, complete = [], []
    for case, row in zip(cases, rows, strict=True):
        groups = getattr(case, "intent_gold", [])
        present = set(row["retrieved_chunk_ids"])
        known = [group for group in groups if group]
        intents.extend(bool(present & set(group)) for group in known)
        if case.answerable and len(groups) > 1:
            complete.append(all(group and bool(present & set(group)) for group in groups))
    return {"subquestion_evidence_coverage@10": mean(intents) if intents else None,
            "complete_multi_part_evidence_coverage@10": mean(complete) if complete else None,
            "annotated_answerable_intent_count": len(intents), "multi_part_coverage_denominator": len(complete)}


def compare_decomposition(cases, chunks, baseline, decomposer, *, config: DecompositionConfig):
    """Exactly one planned search per B case; no questions/plans/text in output."""
    if not cases:
        raise ValueError("no_selected_cases")
    catalog = DocumentAuthorityCatalog(chunks)
    outcomes, traces, authoritative_counts = {}, {}, {}
    for arm, enabled in (("A", False), ("B", config.enabled)):
        wrapper = DecomposingRetriever(baseline, decomposer=decomposer,
            config=DecompositionConfig(**{**asdict(config), "enabled": enabled}),
            candidate_retriever=baseline.retriever, reranker=baseline.reranker)
        captured, authority_counts = [], []
        class Observed:
            def search(self, question, *, top_k):
                results = wrapper.search(question, top_k=top_k)
                captured.append(asdict(wrapper.last_diagnostics))
                # Resolve using the ORIGINAL question and full corpus catalogue.
                resolution = catalog.resolve(question, results)
                authority_counts.append(len(resolution.evidence) if resolution.status != "conflict" else 0)
                return results
        outcome = evaluate_retrieval(arm, Observed(), cases, top_ks=(1, 3, 5, 10))
        if any(row["error_type"] for row in outcome["cases"]):
            raise ValueError("retrieval_comparison_failed")
        outcomes[arm], traces[arm], authoritative_counts[arm] = outcome, captured, authority_counts

    groups = [getattr(case, "plan", None).complexity if getattr(case, "plan", None) is not None
              else trace["complexity"] for case, trace in zip(cases, traces["B"], strict=True)]
    by_id = {chunk.chunk_id: chunk for chunk in chunks}
    scopes = []
    for case in cases:
        sources = {by_id[key].source_path or by_id[key].source_filename
                   for key in case.required_chunk_ids if key in by_id}
        scopes.append("unanswerable" if not case.answerable else "multi_document" if len(sources) > 1 else "single_document")
    reports = {}
    for arm in ("A", "B"):
        rows, timings = outcomes[arm]["cases"], traces[arm]
        reports[arm] = {"overall": {**_metrics(rows), **_coverage(cases, rows)},
            "by_complexity": {group: {**_metrics([row for row, kind in zip(rows, groups) if kind == group]),
                **_coverage([case for case, kind in zip(cases, groups) if kind == group],
                            [row for row, kind in zip(rows, groups) if kind == group])}
                for group in sorted(set(groups))},
            "by_evidence_scope": {scope: _metrics([row for row, kind in zip(rows, scopes) if kind == scope])
                                  for scope in sorted(set(scopes))},
            "mean_planning_ms": 1000 * mean(item["planning_seconds"] for item in timings),
            "mean_retrieval_ms": 1000 * mean(item["retrieval_seconds"] for item in timings),
            "mean_total_ms": 1000 * mean(item["total_seconds"] for item in timings),
            "mean_candidate_count": mean(item["candidate_count"] for item in timings),
            "max_candidate_count": max(item["candidate_count"] for item in timings),
            "duplicate_occurrences_removed": sum(item["duplicate_count"] for item in timings),
            "returned_duplicate_count": sum(len(row["retrieved_chunk_ids"]) - len(set(row["retrieved_chunk_ids"])) for row in rows),
            "planning_fallback_count": sum(item["fallback_count"] for item in timings),
            "cases": [{"case_id": case.id, **trace, "authoritative_candidate_count": authority_count}
                      for case, trace, authority_count in zip(cases, timings, authoritative_counts[arm], strict=True)]}
    simple = [index for index, group in enumerate(groups) if group == "simple"]
    changed = {}
    for metric in ("full_evidence@5", "full_evidence@10"):
        pairs = [(a["full_evidence"][metric], b["full_evidence"][metric])
                 for a, b in zip(outcomes["A"]["cases"], outcomes["B"]["cases"], strict=True) if a["full_evidence"]]
        changed[metric] = {"improved_case_count": sum(not a and b for a, b in pairs),
                           "regressed_case_count": sum(a and not b for a, b in pairs)}
    return {"case_count": len(cases), "answer_generation_calls": 0, "neighbor_expansion_count": 0,
            "simple_case_count": len(simple),
            "simple_unchanged_count": sum(outcomes["A"]["cases"][i]["retrieved_chunk_ids"] == outcomes["B"]["cases"][i]["retrieved_chunk_ids"] for i in simple),
            "mean_added_latency_ms": reports["B"]["mean_total_ms"] - reports["A"]["mean_total_ms"],
            "full_evidence_changes": changed,
            "arms": reports}
