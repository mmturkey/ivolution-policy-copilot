"""Local cosine relevance adapter; this is not an entailment classifier."""
from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

import numpy as np

from app.retrieval.dense import EmbeddingModel


class SemanticSupportScorer(Protocol):
    def score(self, claim: str, statements: Sequence[str]) -> Sequence[float]:
        ...


class EmbeddingSemanticScorer:
    """Reuse the retrieval encoder without loading another model or making requests."""

    def __init__(self, embedding_model: EmbeddingModel) -> None:
        self.embedding_model = embedding_model

    def score(self, claim: str, statements: Sequence[str]) -> list[float]:
        if not statements:
            return []
        texts = [claim, *statements]
        fits = getattr(self.embedding_model, "fits_input_window", None)
        if fits is not None and not fits(texts):
            raise ValueError("Semantic input exceeds local encoder window.")
        vectors = np.asarray(self.embedding_model.encode(texts), dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[0] != len(statements) + 1 or not np.isfinite(vectors).all():
            raise ValueError("Invalid semantic vectors.")
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        vectors = vectors / np.maximum(norms, 1e-12)
        return np.clip(vectors[1:] @ vectors[0], -1, 1).tolist()
