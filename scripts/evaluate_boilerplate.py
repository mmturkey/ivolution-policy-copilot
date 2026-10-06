"""Local synthetic-only A/B experiment; no document loading or generation."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.benchmark import evaluate_retrieval
from app.retrieval import (
    BM25Retriever, CrossEncoderReranker, DenseRetriever, ReciprocalRankFusionRetriever,
    RerankingRetriever, SentenceTransformerEmbeddingModel, SentenceTransformersCrossEncoderModel,
)
from app.retrieval.boilerplate import mark_boilerplate, retrieval_index_chunks
from app.retrieval.candidate_filter import CandidateFilteringRetriever, candidate_filter_counts
from app.retrieval.synthetic_boilerplate import build_footer_experiment


def compare(embedding_model, cross_encoder_model):
    """Compare identical questions/gold labels, with injected shared local models."""
    chunks, cases, noise_ids = build_footer_experiment()
    started = time.perf_counter()
    marked = mark_boilerplate(chunks)
    marking_seconds = time.perf_counter() - started
    variants = {}
    filter_ids = {chunk.chunk_id for chunk in marked if chunk.metadata.get("retrieval_excluded") is True}
    for name, records in (("baseline", chunks), ("pre_index", retrieval_index_chunks(marked)), ("post_retrieval", chunks)):
        started = time.perf_counter()
        bm25 = BM25Retriever(records)
        dense = DenseRetriever(records, embedding_model=embedding_model)
        if name == "post_retrieval":
            bm25 = CandidateFilteringRetriever(bm25, filter_ids, max_candidates=len(chunks))
            dense = CandidateFilteringRetriever(dense, filter_ids, max_candidates=len(chunks))
        fusion = ReciprocalRankFusionRetriever([bm25, dense], retrieval_depth=20, rrf_k=60)
        reranked = RerankingRetriever(fusion, CrossEncoderReranker(cross_encoder_model), candidate_depth=20)
        index_seconds = time.perf_counter() - started
        indexed = records
        indexed_ids = {chunk.chunk_id for chunk in indexed}
        excluded_ids = {chunk.chunk_id for chunk in chunks} - indexed_ids
        reports = {}
        for configuration, retriever in (("bm25", bm25), ("dense", dense), ("rrf", fusion), ("rrf_rerank", reranked)):
            retriever.search(cases[0].question, top_k=10)
            before = candidate_filter_counts(retriever)
            measured = evaluate_retrieval(configuration, retriever, cases, top_ks=(1, 3, 5, 10))
            after = candidate_filter_counts(retriever)
            if any(case["error_type"] for case in measured["cases"]):
                raise RuntimeError("Synthetic retrieval failed.")
            noise_hits = sum(chunk_id in noise_ids for result in measured["cases"] for chunk_id in result["retrieved_chunk_ids"])
            slots = sum(len(result["retrieved_chunk_ids"]) for result in measured["cases"])
            reports[configuration] = {**measured["metrics"], **{key: after[key] - before[key] for key in before}, "noise_results@10": noise_hits,
                                      "noise_fraction@10": noise_hits / slots if slots else 0.0}
        variants[name] = {
            "raw_chunk_count": len(chunks), "indexed_chunk_count": len(indexed),
            "known_noise_indexed": len(indexed_ids & noise_ids),
            "noise_reduction": len(excluded_ids & noise_ids) / len(noise_ids),
            "accidental_substantive_exclusions": len(excluded_ids - noise_ids),
            "marking_seconds": marking_seconds if name != "baseline" else 0.0,
            "index_build_seconds": index_seconds, "retrieval": reports,
        }
    return {"synthetic_cases": len(cases), "variants": variants,
            "limitations": ["Small constructed corpus; not a production quality estimate.",
                            "Single warm query pass; latency varies with hardware and cache order.",
                            "Existing BM25 tokenizer is Latin-only; Arabic recall is limited.",
                            "Dense model is the existing English MiniLM; no multilingual model was added.",
                            "Structural size rules can exclude short uncontextualized substantive text.",
                            "Post-filter refill recomputes deeper ranked prefixes; counters sum per-retriever events."]}


def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        started = time.perf_counter()
        embedding = SentenceTransformerEmbeddingModel()
        cross_encoder = SentenceTransformersCrossEncoderModel()
        model_load_seconds = time.perf_counter() - started
        report = compare(embedding, cross_encoder)
        report["shared_model_load_seconds"] = model_load_seconds
    except Exception as exc:
        print(json.dumps({"status": "failed", "error_type": type(exc).__name__}))
        raise SystemExit(1) from None
    print(json.dumps(report, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
