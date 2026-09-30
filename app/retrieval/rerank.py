from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import numpy as np

from app.retrieval.models import RetrievalResult
from app.retrieval.text import chunk_to_index_text


class PairScoringModel(Protocol):
    def predict(self, pairs: Sequence[tuple[str, str]]) -> Sequence[float]:
        ...


class SentenceTransformersCrossEncoderModel:
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2") -> None:
        from sentence_transformers import CrossEncoder

        self.model_name = model_name
        self._model = CrossEncoder(model_name)

    def predict(self, pairs: Sequence[tuple[str, str]]) -> Sequence[float]:
        return self._model.predict(list(pairs), show_progress_bar=False)


class CrossEncoderReranker:
    def __init__(self, scoring_model: PairScoringModel | None = None) -> None:
        self.scoring_model = scoring_model or SentenceTransformersCrossEncoderModel()

    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievalResult],
        *,
        top_k: int = 5,
    ) -> list[RetrievalResult]:
        if top_k <= 0 or not query.strip() or not candidates:
            return []

        pairs = [(query, chunk_to_index_text(candidate.chunk)) for candidate in candidates]
        scores = [float(score) for score in np.asarray(self.scoring_model.predict(pairs)).reshape(-1)]
        scored_candidates = list(zip(candidates, scores))
        scored_candidates.sort(key=lambda item: (-item[1], item[0].rank, item[0].chunk_id))

        return [
            RetrievalResult(
                rank=rank,
                chunk_id=candidate.chunk_id,
                score=score,
                chunk=candidate.chunk,
            )
            for rank, (candidate, score) in enumerate(scored_candidates[:top_k], start=1)
        ]


class RerankingRetriever:
    def __init__(
        self,
        retriever: object,
        reranker: CrossEncoderReranker | None = None,
        *,
        candidate_depth: int = 20,
    ) -> None:
        self.retriever = retriever
        self.reranker = reranker or CrossEncoderReranker()
        self.candidate_depth = candidate_depth

    def search(self, query: str, *, top_k: int = 5) -> list[RetrievalResult]:
        if top_k <= 0 or self.candidate_depth <= 0 or not query.strip():
            return []

        candidates = self.retriever.search(query, top_k=max(top_k, self.candidate_depth))
        return self.reranker.rerank(query, candidates, top_k=top_k)
