from app.retrieval.fusion import ReciprocalRankFusionRetriever, reciprocal_rank_fusion
from app.retrieval.models import RetrievalResult
from app.retrieval.synthetic import build_synthetic_corpus


CHUNKS = {chunk.chunk_id: chunk for chunk in build_synthetic_corpus()}


class StaticRetriever:
    def __init__(self, chunk_ids):
        self.chunk_ids = chunk_ids

    def search(self, query: str, *, top_k: int = 5):
        return [_result(chunk_id, rank) for rank, chunk_id in enumerate(self.chunk_ids[:top_k], start=1)]


def test_rrf_combines_rank_positions_and_deduplicates():
    results = reciprocal_rank_fusion(
        [
            [_result("hr-leave-2025-0001", 1), _result("travel-2025-0001", 2)],
            [_result("travel-2025-0001", 1), _result("hr-leave-2025-0001", 2)],
        ],
        top_k=2,
        rrf_k=60,
    )

    assert [result.chunk_id for result in results] == ["hr-leave-2025-0001", "travel-2025-0001"]
    assert len({result.chunk_id for result in results}) == 2
    assert results[0].score == results[1].score
    assert results[0].chunk.source_filename == "hr_leave_policy_2025.pdf"


def test_rrf_handles_candidates_from_only_one_retriever():
    results = reciprocal_rank_fusion(
        [
            [_result("hr-leave-2025-0001", 1)],
            [_result("equipment-table-0001", 1)],
        ],
        top_k=5,
        rrf_k=10,
    )

    assert [result.chunk_id for result in results] == ["hr-leave-2025-0001", "equipment-table-0001"]


def test_rrf_tie_breaking_is_deterministic_by_best_rank_list_then_chunk_id():
    results = reciprocal_rank_fusion(
        [
            [_result("travel-2025-0001", 1)],
            [_result("hr-leave-2025-0001", 1)],
        ],
        top_k=2,
        rrf_k=60,
    )

    assert [result.chunk_id for result in results] == ["travel-2025-0001", "hr-leave-2025-0001"]


def test_rrf_retriever_empty_results_and_query():
    retriever = ReciprocalRankFusionRetriever([StaticRetriever(["hr-leave-2025-0001"])])

    assert retriever.search("", top_k=5) == []
    assert retriever.search("leave", top_k=0) == []
    assert ReciprocalRankFusionRetriever([]).search("leave", top_k=5) == []


def _result(chunk_id: str, rank: int) -> RetrievalResult:
    return RetrievalResult(rank=rank, chunk_id=chunk_id, score=100.0 - rank, chunk=CHUNKS[chunk_id])
