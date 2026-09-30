from app.retrieval.bm25 import BM25Retriever
from app.retrieval.synthetic import build_synthetic_corpus


def test_bm25_retrieves_known_relevant_chunk_and_metadata():
    retriever = BM25Retriever(build_synthetic_corpus())

    [result, *_] = retriever.search("2025 annual leave days", top_k=3)

    assert result.chunk_id == "hr-leave-2025-0001"
    assert result.chunk.source_filename == "hr_leave_policy_2025.pdf"
    assert result.chunk.page_numbers == [2]
    assert result.rank == 1
    assert result.score >= 0


def test_bm25_retrieves_table_chunk_from_row_and_heading_terms():
    retriever = BM25Retriever(build_synthetic_corpus())

    [result, *_] = retriever.search("VX-9 quarterly inspection interval", top_k=3)

    assert result.chunk_id == "equipment-table-0001"
    assert result.chunk.content_type == "table"
    assert result.chunk.metadata["tables"][0]["row_records"][1]["Tag"] == "VX-9"


def test_bm25_handles_empty_corpus_and_empty_query():
    assert BM25Retriever([]).search("annual leave") == []
    assert BM25Retriever(build_synthetic_corpus()).search("   ") == []
