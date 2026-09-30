from __future__ import annotations

from collections.abc import Callable, Sequence

from rank_bm25 import BM25Okapi

from app.ingestion.documents import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.text import chunk_to_index_text, tokenize


class BM25Retriever:
    def __init__(
        self,
        chunks: Sequence[DocumentChunk],
        *,
        tokenizer: Callable[[str], list[str]] = tokenize,
    ) -> None:
        self.chunks = list(chunks)
        self._tokenizer = tokenizer
        self._corpus_tokens = [tokenizer(chunk_to_index_text(chunk)) for chunk in self.chunks]
        self._index = BM25Okapi(self._corpus_tokens) if any(self._corpus_tokens) else None

    def search(self, query: str, *, top_k: int = 5) -> list[RetrievalResult]:
        if top_k <= 0 or self._index is None:
            return []

        query_tokens = self._tokenizer(query)
        if not query_tokens:
            return []

        scores = self._index.get_scores(query_tokens)
        ranked_indices = sorted(
            range(len(self.chunks)),
            key=lambda index: (-float(scores[index]), self.chunks[index].chunk_id),
        )[:top_k]

        return [
            RetrievalResult(
                rank=rank,
                chunk_id=self.chunks[index].chunk_id,
                score=float(scores[index]),
                chunk=self.chunks[index],
            )
            for rank, index in enumerate(ranked_indices, start=1)
        ]
