from app.retrieval.models import RetrievalResult
from app.retrieval.rerank import CrossEncoderReranker, RerankingRetriever
from app.retrieval.synthetic import build_synthetic_corpus


CHUNKS = {chunk.chunk_id: chunk for chunk in build_synthetic_corpus()}


class StaticRetriever:
    def search(self, query: str, *, top_k: int = 5):
        chunk_ids = ["hr-leave-2024-0001", "hr-leave-2025-0001", "equipment-table-0001"]
        return [_result(chunk_id, rank) for rank, chunk_id in enumerate(chunk_ids[:top_k], start=1)]


class FakePairScorer:
    def predict(self, pairs):
        scores = []
        for _query, text in pairs:
            if "2025 leave policy" in text:
                scores.append(3.0)
            elif "Equipment Inspection Table" in text:
                scores.append(2.0)
            else:
                scores.append(1.0)
        return scores


def test_cross_encoder_reranker_orders_by_pair_scores_and_preserves_metadata():
    candidates = StaticRetriever().search("leave", top_k=3)
    reranker = CrossEncoderReranker(FakePairScorer())

    results = reranker.rerank("leave", candidates, top_k=2)

    assert [result.chunk_id for result in results] == ["hr-leave-2025-0001", "equipment-table-0001"]
    assert results[0].score == 3.0
    assert results[0].chunk.page_numbers == [2]
    assert results[1].chunk.metadata["tables"][0]["headers"][0] == "Tag"


def test_reranking_retriever_handles_empty_inputs():
    retriever = RerankingRetriever(StaticRetriever(), CrossEncoderReranker(FakePairScorer()))

    assert retriever.search("", top_k=5) == []
    assert retriever.search("leave", top_k=0) == []


def test_reranker_ties_keep_original_candidate_order_then_chunk_id():
    class TieScorer:
        def predict(self, pairs):
            return [1.0 for _pair in pairs]

    candidates = StaticRetriever().search("leave", top_k=3)
    reranker = CrossEncoderReranker(TieScorer())

    results = reranker.rerank("leave", candidates, top_k=3)

    assert [result.chunk_id for result in results] == [
        "hr-leave-2024-0001",
        "hr-leave-2025-0001",
        "equipment-table-0001",
    ]


def _result(chunk_id: str, rank: int) -> RetrievalResult:
    return RetrievalResult(rank=rank, chunk_id=chunk_id, score=100.0 - rank, chunk=CHUNKS[chunk_id])
