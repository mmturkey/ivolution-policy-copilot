"""Opt-in candidate filtering/refill without changing either indexed corpus."""

from collections.abc import Iterable

from app.retrieval.models import RetrievalResult


class CandidateFilteringRetriever:
    def __init__(self, retriever, excluded_chunk_ids: Iterable[str], *, max_candidates: int):
        if max_candidates < 0:
            raise ValueError("Candidate limit cannot be negative.")
        self.retriever = retriever
        self.excluded_chunk_ids = frozenset(excluded_chunk_ids)
        self.max_candidates = max_candidates
        self.total_stats = dict(boilerplate_candidates_removed=0, candidates_refilled=0, refill_requests=0)
        self.last_stats = dict(self.total_stats)

    def search(self, query: str, *, top_k: int = 5) -> list[RetrievalResult]:
        self.last_stats = dict.fromkeys(self.total_stats, 0)
        if top_k <= 0 or not query.strip() or self.max_candidates == 0:
            return []
        depth = min(top_k, self.max_candidates)
        accepted, seen, removed = [], set(), set()
        initial_valid_count = None
        while True:
            results = self.retriever.search(query, top_k=depth)
            for result in results:
                if result.chunk_id in seen:
                    continue
                seen.add(result.chunk_id)
                if result.chunk_id in self.excluded_chunk_ids or result.chunk.chunk_id in self.excluded_chunk_ids:
                    removed.add(result.chunk_id)
                    continue
                accepted.append(result)
                if len(accepted) == top_k:
                    break
            if initial_valid_count is None:
                initial_valid_count = len(accepted)
            if len(accepted) >= top_k or depth == self.max_candidates or len(results) < depth:
                break
            depth = min(self.max_candidates, max(depth + 1, depth * 2))
            self.last_stats["refill_requests"] += 1
        self.last_stats["boilerplate_candidates_removed"] = len(removed)
        self.last_stats["candidates_refilled"] = len(accepted) - initial_valid_count
        for name, count in self.last_stats.items():
            self.total_stats[name] += count
        return [result.model_copy(update={"rank": rank}) for rank, result in enumerate(accepted, 1)]


def candidate_filter_counts(retriever) -> dict[str, int]:
    """Aggregate counters once per wrapper, including wrappers beneath RRF/reranking."""
    totals = dict(boilerplate_candidates_removed=0, candidates_refilled=0, refill_requests=0)
    visited = set()

    def visit(node):
        if id(node) in visited:
            return
        visited.add(id(node))
        if isinstance(node, CandidateFilteringRetriever):
            for name in totals:
                totals[name] += node.total_stats[name]
        else:
            for child in getattr(node, "retrievers", []):
                visit(child)
            child = getattr(node, "retriever", None)
            if child is not None:
                visit(child)

    visit(retriever)
    return totals
