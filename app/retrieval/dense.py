from __future__ import annotations

from collections.abc import Sequence
from typing import Any
from typing import Protocol

import numpy as np

from app.ingestion.documents import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.text import chunk_to_index_text


class EmbeddingModel(Protocol):
    def encode(self, texts: Sequence[str]) -> np.ndarray:
        ...


class SentenceTransformerEmbeddingModel:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self._model = SentenceTransformer(model_name)

    def fits_input_window(self, texts: Sequence[str]) -> bool:
        """Allow grounding to fail closed instead of scoring a truncated claim."""
        tokens = self._model.tokenizer(list(texts), truncation=False, padding=False)["input_ids"]
        return all(len(ids) <= self._model.max_seq_length for ids in tokens)

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.asarray(
            self._model.encode(
                list(texts),
                convert_to_numpy=True,
                normalize_embeddings=False,
                show_progress_bar=False,
            ),
            dtype=np.float32,
        )


class DenseRetriever:
    def __init__(
        self,
        chunks: Sequence[DocumentChunk],
        *,
        embedding_model: EmbeddingModel | None = None,
        normalize: bool = True,
    ) -> None:
        self.chunks = list(chunks)
        self.embedding_model = embedding_model or SentenceTransformerEmbeddingModel()
        self.normalize = normalize
        self.index_backend = "empty"
        self._index: _VectorIndex | None = None

        if not self.chunks:
            return

        texts = [chunk_to_index_text(chunk) for chunk in self.chunks]
        embeddings = self._encode(texts)
        self._index = _build_vector_index(embeddings)
        self.index_backend = self._index.backend_name

    def search(self, query: str, *, top_k: int = 5) -> list[RetrievalResult]:
        if top_k <= 0 or self._index is None or not query.strip():
            return []

        query_embedding = self._encode([query])
        scores, indices = self._index.search(query_embedding[0], min(top_k, len(self.chunks)))
        return [
            RetrievalResult(
                rank=rank,
                chunk_id=self.chunks[index].chunk_id,
                score=float(score),
                chunk=self.chunks[index],
            )
            for rank, (score, index) in enumerate(zip(scores, indices), start=1)
            if index >= 0
        ]

    def _encode(self, texts: Sequence[str]) -> np.ndarray:
        embeddings = np.asarray(self.embedding_model.encode(texts), dtype=np.float32)
        if embeddings.ndim != 2:
            raise ValueError("Embedding model must return a 2D array.")
        if self.normalize:
            embeddings = _l2_normalize(embeddings)
        return embeddings


class _VectorIndex(Protocol):
    backend_name: str

    def search(self, query_embedding: np.ndarray, top_k: int) -> tuple[list[float], list[int]]:
        ...


class _FaissVectorIndex:
    backend_name = "faiss"

    def __init__(self, embeddings: np.ndarray, faiss_module: Any) -> None:
        self._faiss = faiss_module
        self._index = faiss_module.IndexFlatIP(embeddings.shape[1])
        self._index.add(embeddings)

    def search(self, query_embedding: np.ndarray, top_k: int) -> tuple[list[float], list[int]]:
        scores, indices = self._index.search(query_embedding.reshape(1, -1), top_k)
        return scores[0].tolist(), indices[0].tolist()


class _NumpyVectorIndex:
    backend_name = "numpy"

    def __init__(self, embeddings: np.ndarray) -> None:
        self._embeddings = embeddings

    def search(self, query_embedding: np.ndarray, top_k: int) -> tuple[list[float], list[int]]:
        scores = self._embeddings @ query_embedding
        ranked_indices = np.argsort(-scores)[:top_k]
        return scores[ranked_indices].tolist(), ranked_indices.tolist()


def _build_vector_index(embeddings: np.ndarray) -> _VectorIndex:
    try:
        import faiss
    except ModuleNotFoundError:
        return _NumpyVectorIndex(embeddings)
    return _FaissVectorIndex(embeddings, faiss)


def _l2_normalize(embeddings: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return embeddings / norms
