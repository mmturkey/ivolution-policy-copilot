"""Opt-in retrieval wrapper. Authority and answer validation remain downstream."""
from __future__ import annotations

from dataclasses import dataclass, field
import time

from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.models import RetrievalResult
from app.retrieval.query_planning import NoOpQueryDecomposer, QueryDecomposer, validate_query_plan


@dataclass(frozen=True)
class DecompositionConfig:
    enabled: bool = False
    max_subquestions: int = 3
    retrieval_depth: int = 20
    max_candidates: int = 40
    rrf_k: int = 60

    def __post_init__(self):
        if (not 2 <= self.max_subquestions <= 4 or not 1 <= self.retrieval_depth <= 100
                or not self.max_subquestions + 1 <= self.max_candidates <= 100 or self.rrf_k <= 0):
            raise ValueError("invalid_decomposition_configuration")


@dataclass
class DecompositionDiagnostics:
    complexity: str = "simple"
    subquestion_count: int = 0
    planning_calls: int = 0
    fallback_count: int = 0
    retrieval_list_counts: list[int] = field(default_factory=list)
    merged_chunk_ids: list[str] = field(default_factory=list)
    candidate_count: int = 0
    duplicate_count: int = 0
    planning_seconds: float = 0.0
    retrieval_seconds: float = 0.0
    total_seconds: float = 0.0


def merge_query_results(ranked_lists, *, max_candidates: int, rrf_k: int):
    """Deduplicate per list, reserve balanced list coverage, then retain RRF order."""
    unique_lists, contributions = [], {}
    raw_count = sum(len(values) for values in ranked_lists)
    for query_index, values in enumerate(ranked_lists):
        unique = {}
        for result in values:
            unique.setdefault(result.chunk_id, result)
        values = list(unique.values())
        unique_lists.append(values)
        for rank, result in enumerate(values, 1):
            contributions.setdefault(result.chunk_id, []).append({
                "query_index": query_index, "rank": rank, "rrf_contribution": 1 / (rrf_k + rank)})
    fused = reciprocal_rank_fusion(unique_lists, top_k=len(contributions), rrf_k=rrf_k)
    # Round-robin selection prevents a long query list consuming the entire cap.
    chosen, positions = set(), [0] * len(unique_lists)
    while len(chosen) < min(max_candidates, len(fused)):
        progressed = False
        for index, values in enumerate(unique_lists):
            while positions[index] < len(values) and values[positions[index]].chunk_id in chosen:
                positions[index] += 1
            if positions[index] < len(values):
                chosen.add(values[positions[index]].chunk_id)
                positions[index] += 1
                progressed = True
                if len(chosen) == max_candidates:
                    break
        if not progressed:
            break
    candidates = [item.model_copy(update={"rank": rank}) for rank, item in enumerate(
        (item for item in fused if item.chunk_id in chosen), 1)]
    metadata = {key: {"best_rank": min(row["rank"] for row in rows), "contributions": rows}
                for key, rows in contributions.items() if key in chosen}
    return candidates, metadata, raw_count - len(contributions)


class DecomposingRetriever:
    def __init__(self, baseline, *, decomposer: QueryDecomposer | None = None,
                 config: DecompositionConfig | None = None, candidate_retriever=None, reranker=None):
        self.baseline = baseline
        self.config = config or DecompositionConfig()
        self.decomposer = decomposer or NoOpQueryDecomposer()
        self.candidate_retriever = candidate_retriever if candidate_retriever is not None else baseline
        self.reranker = reranker
        self.last_diagnostics = DecompositionDiagnostics()
        self.last_contributions = {}

    def search(self, query: str, *, top_k: int = 5) -> list[RetrievalResult]:
        started = time.perf_counter()
        trace = self.last_diagnostics = DecompositionDiagnostics()
        self.last_contributions = {}

        def baseline_path():
            before = time.perf_counter()
            result = self.baseline.search(query, top_k=top_k)
            trace.retrieval_seconds += time.perf_counter() - before
            trace.retrieval_list_counts = [len(result)]
            observed = getattr(self.baseline, "retriever", None)
            trace.merged_chunk_ids = list(getattr(observed, "last_ids", [item.chunk_id for item in result]))
            trace.candidate_count = getattr(observed, "last_count", len(result))
            trace.total_seconds = time.perf_counter() - started
            return result

        if not self.config.enabled or not query.strip() or top_k <= 0:
            return baseline_path()
        before = time.perf_counter()
        try:
            trace.planning_calls = 1
            plan = validate_query_plan(query, self.decomposer.decompose(query), max_subquestions=self.config.max_subquestions)
        except Exception:
            trace.fallback_count = 1
            plan = None
        finally:
            trace.planning_seconds = time.perf_counter() - before
        if plan is None or plan.complexity == "simple":
            return baseline_path()
        trace.complexity, trace.subquestion_count = plan.complexity, len(plan.subquestions)
        before = time.perf_counter()
        try:
            depth = min(self.config.max_candidates, max(self.config.retrieval_depth, top_k))
            lists = [self.candidate_retriever.search(question, top_k=depth)
                     for question in [query, *plan.subquestions]]
            trace.retrieval_list_counts = [len(values) for values in lists]
            pool, metadata, trace.duplicate_count = merge_query_results(
                lists, max_candidates=self.config.max_candidates, rrf_k=self.config.rrf_k)
            trace.candidate_count = len(pool)
            trace.merged_chunk_ids = [item.chunk_id for item in pool]
            self.last_contributions = metadata
            results = self.reranker.rerank(query, pool, top_k=top_k) if self.reranker is not None else pool[:top_k]
        except Exception:
            trace.fallback_count = 1
            trace.complexity, trace.subquestion_count = "simple", 0
            self.last_contributions = {}
            trace.retrieval_seconds = time.perf_counter() - before
            return baseline_path()
        trace.retrieval_seconds = time.perf_counter() - before
        trace.total_seconds = time.perf_counter() - started
        return results
