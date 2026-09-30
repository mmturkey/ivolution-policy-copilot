from __future__ import annotations

from collections.abc import Sequence

from app.retrieval.models import RetrievalResult


def reciprocal_rank_fusion(
    ranked_lists: Sequence[Sequence[RetrievalResult]],
    *,
    top_k: int = 5,
    rrf_k: int = 60,
) -> list[RetrievalResult]:
    if top_k <= 0:
        return []

    fused: dict[str, dict[str, object]] = {}
    for list_index, results in enumerate(ranked_lists):
        for zero_based_rank, result in enumerate(results):
            rank_position = zero_based_rank + 1
            contribution = 1.0 / (rrf_k + rank_position)
            record = fused.setdefault(
                result.chunk_id,
                {
                    "chunk_id": result.chunk_id,
                    "score": 0.0,
                    "best_rank": rank_position,
                    "first_list_index": list_index,
                    "chunk": result.chunk,
                },
            )
            record["score"] = float(record["score"]) + contribution
            record["best_rank"] = min(int(record["best_rank"]), rank_position)
            record["first_list_index"] = min(int(record["first_list_index"]), list_index)

    ranked_records = sorted(
        fused.values(),
        key=lambda record: (
            -float(record["score"]),
            int(record["best_rank"]),
            int(record["first_list_index"]),
            str(record["chunk_id"]),
        ),
    )

    return [
        RetrievalResult(
            rank=rank,
            chunk_id=str(record["chunk_id"]),
            score=float(record["score"]),
            chunk=record["chunk"],
        )
        for rank, record in enumerate(ranked_records[:top_k], start=1)
    ]


class ReciprocalRankFusionRetriever:
    def __init__(
        self,
        retrievers: Sequence[object],
        *,
        retrieval_depth: int = 20,
        rrf_k: int = 60,
    ) -> None:
        self.retrievers = list(retrievers)
        self.retrieval_depth = retrieval_depth
        self.rrf_k = rrf_k

    def search(self, query: str, *, top_k: int = 5) -> list[RetrievalResult]:
        if top_k <= 0 or self.retrieval_depth <= 0 or not query.strip():
            return []

        ranked_lists = [
            retriever.search(query, top_k=self.retrieval_depth)
            for retriever in self.retrievers
            if hasattr(retriever, "search")
        ]
        return reciprocal_rank_fusion(ranked_lists, top_k=top_k, rrf_k=self.rrf_k)
