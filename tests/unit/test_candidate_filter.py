import numpy as np
import pytest

from app.generation.evidence import StatementEvidenceSelector
from app.ingestion.documents import DocumentChunk
from app.retrieval import BM25Retriever, DenseRetriever, ReciprocalRankFusionRetriever, CrossEncoderReranker, RerankingRetriever
from app.retrieval.candidate_filter import CandidateFilteringRetriever, candidate_filter_counts
from app.retrieval.models import RetrievalResult
from scripts import evaluate_benchmark as cli


def result(chunk_id, rank):
    chunk = DocumentChunk(chunk_id=chunk_id, text=f"Synthetic leave fact {chunk_id}.",
                          source_filename="synthetic.pdf", source_path="synthetic://policy",
                          section_path=["Leave"], page_numbers=[1])
    return RetrievalResult(rank=rank, chunk_id=chunk_id, score=float(100 - rank), chunk=chunk)


class PrefixRetriever:
    def __init__(self, ids):
        self.results = [result(chunk_id, rank) for rank, chunk_id in enumerate(ids, 1)]
        self.calls = []

    def search(self, query, *, top_k=5):
        self.calls.append(top_k)
        return self.results[:top_k]


@pytest.mark.parametrize("ids,excluded,target,expected,removed,refilled", [
    (["noise", "a", "b"], {"noise"}, 2, ["a", "b"], 1, 1),
    (["noise", "noise2", "a", "b", "c"], {"noise", "noise2"}, 3, ["a", "b", "c"], 2, 2),
    (["a", "a", "noise", "b", "b", "c"], {"noise"}, 3, ["a", "b", "c"], 1, 2),
    (["noise", "a", "noise2"], {"noise", "noise2"}, 5, ["a"], 2, 0),
    (["noise", "noise"], {"noise"}, 2, [], 1, 0),
    (["a", "b"], set(), 2, ["a", "b"], 0, 0),
])
def test_filter_refill_deduplication_and_exhaustion(ids, excluded, target, expected, removed, refilled):
    base = PrefixRetriever(ids)
    filtered = CandidateFilteringRetriever(base, excluded, max_candidates=len(ids))
    results = filtered.search("leave", top_k=target)
    assert [item.chunk_id for item in results] == expected
    assert [item.rank for item in results] == list(range(1, len(results) + 1))
    assert filtered.last_stats["boilerplate_candidates_removed"] == removed
    assert filtered.last_stats["candidates_refilled"] == refilled
    assert base.results[0].rank == 1
    assert all(item.score == next(original.score for original in base.results if original.chunk_id == item.chunk_id) for item in results)


def test_no_filter_does_not_fetch_deeper():
    base = PrefixRetriever(["a", "b", "c"])
    filtered = CandidateFilteringRetriever(base, set(), max_candidates=3)
    filtered.search("leave", top_k=2)
    assert base.calls == [2]


def test_empty_queries_limits_and_counter_reset():
    base = PrefixRetriever(["a"])
    filtered = CandidateFilteringRetriever(base, set(), max_candidates=1)
    assert filtered.search(" ") == filtered.search("leave", top_k=0) == []
    assert base.calls == []
    assert CandidateFilteringRetriever(base, set(), max_candidates=0).search("leave") == []
    with pytest.raises(ValueError):
        CandidateFilteringRetriever(base, set(), max_candidates=-1)


class Embedding:
    def __init__(self):
        self.calls = []

    def encode(self, texts):
        self.calls.append(list(texts))
        return np.asarray([[1.0, float("noise" in text)] for text in texts], dtype=np.float32)


def test_raw_indexes_and_bm25_statistics_unchanged_even_with_flags():
    chunks = [result(chunk_id, rank).chunk for rank, chunk_id in enumerate(["noise", "a", "b"], 1)]
    chunks[0].metadata["retrieval_excluded"] = True
    baseline, indexed = BM25Retriever(chunks), BM25Retriever(chunks)
    model = Embedding()
    dense = DenseRetriever(chunks, embedding_model=model)
    assert len(baseline.chunks) == len(indexed.chunks) == len(dense.chunks) == 3
    assert len(model.calls[0]) == 3
    filtered = CandidateFilteringRetriever(indexed, {"noise"}, max_candidates=3)
    filtered.search("leave", top_k=2)
    assert indexed._index.idf == baseline._index.idf
    assert indexed._index.doc_freqs == baseline._index.doc_freqs
    assert indexed._index.doc_len == baseline._index.doc_len
    assert np.array_equal(indexed._index.get_scores(["leave"]), baseline._index.get_scores(["leave"]))
    assert [chunk.chunk_id for chunk in indexed.chunks] == [chunk.chunk_id for chunk in chunks]


def test_no_boilerplate_reaches_reranker_or_selected_evidence_pack():
    class SafeScorer:
        def predict(self, pairs):
            assert all("noise" not in text for _, text in pairs)
            return [1.0] * len(pairs)

    filtered = CandidateFilteringRetriever(PrefixRetriever(["noise", "a", "b"]), {"noise"}, max_candidates=3)
    fusion = ReciprocalRankFusionRetriever([filtered], retrieval_depth=2)
    scored = RerankingRetriever(fusion, CrossEncoderReranker(SafeScorer()), candidate_depth=2)
    evidence = scored.search("leave", top_k=2)
    assert {item.chunk_id for item in evidence} == {"a", "b"}
    pack = StatementEvidenceSelector(SafeScorer(), max_statements=2).select("leave", evidence)
    assert pack.evidence
    assert all(item.chunk_id != "noise" for item in pack.evidence)
    assert all("noise" not in item.chunk.text for item in pack.evidence)
    assert candidate_filter_counts(scored)["boilerplate_candidates_removed"] == 1


def test_builder_wraps_both_raw_indexes_before_fusion():
    chunks = [result(chunk_id, rank).chunk for rank, chunk_id in enumerate(["noise", "a", "b"], 1)]
    args = cli.parse_args(["--retrieval-depth", "2"])
    retrievers = cli._build_retrievers(chunks, {"bm25", "dense", "rrf"}, args,
                                      embedding_model=Embedding(), excluded_chunk_ids={"noise"})
    for name in ("bm25", "dense"):
        assert isinstance(retrievers[name], CandidateFilteringRetriever)
        assert len(retrievers[name].retriever.chunks) == 3
        assert all(item.chunk_id != "noise" for item in retrievers[name].search("leave", top_k=2))
    assert all(item.chunk_id != "noise" for item in retrievers["rrf"].search("leave", top_k=2))
