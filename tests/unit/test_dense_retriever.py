import numpy as np

from app.retrieval.dense import DenseRetriever
from app.retrieval.synthetic import build_synthetic_corpus


class KeywordEmbeddingModel:
    dimensions = ["leave", "travel", "vx-9", "safety", "motor", "dental"]

    def encode(self, texts):
        rows = []
        for text in texts:
            lowered = text.lower()
            rows.append([1.0 if dimension in lowered else 0.0 for dimension in self.dimensions])
        return np.asarray(rows, dtype=np.float32)


def test_dense_retrieves_known_chunk_and_preserves_mapping():
    retriever = DenseRetriever(build_synthetic_corpus(), embedding_model=KeywordEmbeddingModel())

    [result, *_] = retriever.search("unused vacation leave", top_k=3)

    assert result.chunk_id in {"hr-leave-2024-0001", "hr-leave-2025-0001"}
    assert result.chunk.chunk_id == result.chunk_id
    assert result.chunk.section_path[0] == "Human Resources"
    assert retriever.index_backend in {"faiss", "numpy"}


def test_dense_retrieves_table_chunk_with_stable_chunk_id():
    retriever = DenseRetriever(build_synthetic_corpus(), embedding_model=KeywordEmbeddingModel())

    [result, *_] = retriever.search("valve vx-9", top_k=2)

    assert result.chunk_id == "equipment-table-0001"
    assert result.chunk.metadata["tables"][0]["headers"] == ["Tag", "Component", "Inspection Interval", "Torque"]


def test_dense_handles_empty_corpus_and_empty_query():
    assert DenseRetriever([], embedding_model=KeywordEmbeddingModel()).search("leave") == []
    assert DenseRetriever(build_synthetic_corpus(), embedding_model=KeywordEmbeddingModel()).search("  ") == []
