from app.retrieval.bm25 import BM25Retriever
from app.retrieval.evaluation import evaluate_retriever, hit_at_k
from app.retrieval.synthetic import build_synthetic_corpus, build_synthetic_questions


def test_hit_at_k_uses_expected_relevant_chunk_ids():
    retriever = BM25Retriever(build_synthetic_corpus())
    results = retriever.search("2024 travel meal reimbursement", top_k=3)

    assert hit_at_k(results, ["travel-2024-0001"], 1)


def test_evaluation_is_repeatable_and_separates_unanswerable_questions():
    retriever = BM25Retriever(build_synthetic_corpus())
    questions = build_synthetic_questions()

    first = evaluate_retriever("bm25", retriever, questions)
    second = evaluate_retriever("bm25", retriever, questions)

    assert first == second
    assert first["num_questions"] == 9
    assert first["num_answerable"] == 8
    unavailable = next(result for result in first["questions"] if result["question_id"] == "q_unavailable_dental")
    assert unavailable["answerable"] is False
    assert unavailable["hits"] == {}
