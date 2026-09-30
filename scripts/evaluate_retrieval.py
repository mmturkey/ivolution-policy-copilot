import argparse
import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.retrieval import (
    BM25Retriever,
    CrossEncoderReranker,
    DenseRetriever,
    ReciprocalRankFusionRetriever,
    RerankingRetriever,
    evaluate_retriever,
)
from app.retrieval.synthetic import build_synthetic_corpus, build_synthetic_questions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate retrieval on a synthetic corpus only.")
    parser.add_argument(
        "--dense-model",
        default="sentence-transformers/all-MiniLM-L6-v2",
        help="Local sentence-transformers model name or local path.",
    )
    parser.add_argument(
        "--cross-encoder-model",
        default="cross-encoder/ms-marco-MiniLM-L-6-v2",
        help="Local sentence-transformers CrossEncoder model name or local path.",
    )
    parser.add_argument("--skip-dense", action="store_true", help="Run BM25 only.")
    parser.add_argument("--skip-rerank", action="store_true", help="Skip local cross-encoder reranking.")
    parser.add_argument("--top-k", type=int, default=5, help="Maximum candidates to inspect.")
    parser.add_argument("--retrieval-depth", type=int, default=20, help="Depth requested from BM25 and dense before fusion.")
    parser.add_argument("--rrf-k", type=int, default=60, help="RRF smoothing constant.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    corpus = build_synthetic_corpus()
    questions = build_synthetic_questions()

    report = {
        "corpus_chunks": len(corpus),
        "questions": len(questions),
        "answerable_questions": sum(1 for question in questions if question.answerable),
        "results": [],
    }

    bm25_start = time.perf_counter()
    bm25 = BM25Retriever(corpus)
    bm25_report = evaluate_retriever("bm25", bm25, questions, top_ks=(1, 3, args.top_k))
    bm25_report["elapsed_seconds"] = round(time.perf_counter() - bm25_start, 4)
    report["results"].append(bm25_report)

    if not args.skip_dense:
        dense_start = time.perf_counter()
        dense = DenseRetriever(corpus)
        dense_report = evaluate_retriever(
            f"dense:{args.dense_model}",
            dense,
            questions,
            top_ks=(1, 3, args.top_k),
        )
        dense_report["elapsed_seconds"] = round(time.perf_counter() - dense_start, 4)
        dense_report["index_backend"] = dense.index_backend
        report["results"].append(dense_report)

        rrf_start = time.perf_counter()
        rrf = ReciprocalRankFusionRetriever(
            [bm25, dense],
            retrieval_depth=args.retrieval_depth,
            rrf_k=args.rrf_k,
        )
        rrf_report = evaluate_retriever("bm25+dense+rrf", rrf, questions, top_ks=(1, 3, args.top_k))
        rrf_report["elapsed_seconds"] = round(time.perf_counter() - rrf_start, 4)
        rrf_report["retrieval_depth"] = args.retrieval_depth
        rrf_report["rrf_k"] = args.rrf_k
        report["results"].append(rrf_report)

        if not args.skip_rerank:
            rerank_start = time.perf_counter()
            reranking_retriever = RerankingRetriever(
                rrf,
                CrossEncoderReranker(),
                candidate_depth=args.retrieval_depth,
            )
            rerank_report = evaluate_retriever(
                f"bm25+dense+rrf+cross_encoder:{args.cross_encoder_model}",
                reranking_retriever,
                questions,
                top_ks=(1, 3, args.top_k),
            )
            rerank_report["elapsed_seconds"] = round(time.perf_counter() - rerank_start, 4)
            rerank_report["candidate_depth"] = args.retrieval_depth
            rerank_report["cross_encoder_scores_are_probabilities"] = False
            report["results"].append(rerank_report)

    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
