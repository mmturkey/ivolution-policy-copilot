"""Safe retrieval metrics, local inference only; no document-derived text output."""
from collections import defaultdict
import time

import numpy as np

from app.evaluation.benchmark import evaluate_retrieval
from app.retrieval import BM25Retriever, DenseRetriever, ReciprocalRankFusionRetriever, RerankingRetriever, CrossEncoderReranker
from app.retrieval.candidate_filter import CandidateFilteringRetriever
from app.retrieval.multilingual import (
    CONFIGURATIONS, ExperimentError, MeasuredEmbeddingModel, MeasuredRerankerModel,
    detect_query_language, primary_language, normalize_arabic_query, model_tensor_bytes, load_offline_model,
)


def _rss_bytes():
    try:
        import psutil
        return psutil.Process().memory_info().rss
    except (ImportError, OSError):
        return None


def _metrics(rows):
    applicable = [row for row in rows if row["answerable"]]
    required = [row for row in applicable if row["full_evidence"]]
    def average(values):
        return float(np.mean(values)) if values else None
    return {**{f"hit@{k}": average([row["hits"][f"hit@{k}"] for row in applicable]) for k in (1, 3, 5, 10)},
            **{f"full_evidence@{k}": average([row["full_evidence"][f"full_evidence@{k}"] for row in required]) for k in (5, 10)},
            "mrr@10": average([row["reciprocal_rank_deep"] for row in applicable]),
            "case_count": len(rows), "answerable_denominator": len(applicable), "full_evidence_denominator": len(required)}


def _latency(rows):
    return {"mean_query_embedding_ms": float(np.mean([row["embedding_ms"] for row in rows])),
            "mean_reranking_ms": float(np.mean([row["reranking_ms"] for row in rows])),
            "mean_total_retrieval_ms": float(np.mean([row["total_ms"] for row in rows])),
            "p95_total_retrieval_ms": float(np.percentile([row["total_ms"] for row in rows], 95))}


def evaluate_multilingual_configuration(chunks, cases, configuration, *, multilingual_cache,
                                      normalizations=(False, True), retrieval_depth=20, rrf_k=60,
                                      excluded_chunk_ids=(), batch_size=4, device="cpu", loader=load_offline_model):
    if configuration not in CONFIGURATIONS or retrieval_depth < 10 or rrf_k <= 0 or batch_size <= 0 or not cases:
        raise ExperimentError("invalid_experiment_configuration")
    profile = CONFIGURATIONS[configuration]
    load_started = time.perf_counter()
    dense_model = loader(profile.dense_model, kind="dense", multilingual_cache=multilingual_cache, device=device)
    scoring_model = loader(profile.reranker_model, kind="reranker", multilingual_cache=multilingual_cache, device=device)
    load_seconds = time.perf_counter() - load_started
    embedding = MeasuredEmbeddingModel(dense_model, batch_size=batch_size)
    scoring = MeasuredRerankerModel(scoring_model, batch_size=batch_size)
    build_started = time.perf_counter()
    bm25 = BM25Retriever(chunks)
    dense = DenseRetriever(chunks, embedding_model=embedding)
    index_seconds = time.perf_counter() - build_started
    index_embedding_seconds = embedding.seconds
    if excluded_chunk_ids:
        bm25 = CandidateFilteringRetriever(bm25, excluded_chunk_ids, max_candidates=len(chunks))
        dense = CandidateFilteringRetriever(dense, excluded_chunk_ids, max_candidates=len(chunks))
    fused = ReciprocalRankFusionRetriever([bm25, dense], retrieval_depth=retrieval_depth, rrf_k=rrf_k)
    retriever = RerankingRetriever(fused, CrossEncoderReranker(scoring), candidate_depth=retrieval_depth)
    by_id = {chunk.chunk_id: chunk for chunk in chunks}
    directions = {}
    for case in cases:
        languages = {primary_language(by_id[key].text) for key in case.relevant_chunk_ids if key in by_id}
        evidence_language = next(iter(languages)) if len(languages) == 1 else "mixed" if languages else "unknown"
        directions[case.id] = f"{primary_language(case.question)}_to_{evidence_language}"
    reports = []
    for normalized in normalizations:
        timings = []
        sampled_rss = [_rss_bytes()]
        class ObservedRetriever:
            def search(self, query, *, top_k):
                started = time.perf_counter()
                before_embedding, before_scoring = embedding.seconds, scoring.seconds
                values = retriever.search(normalize_arabic_query(query) if normalized else query, top_k=top_k)
                timings.append({"embedding_ms": (embedding.seconds - before_embedding) * 1000,
                                "reranking_ms": (scoring.seconds - before_scoring) * 1000,
                                "total_ms": (time.perf_counter() - started) * 1000})
                sampled_rss.append(_rss_bytes())
                return values
        # Fixed synthetic warmup, never printed; omitted from reported measurements.
        retriever.search("Synthetic local retrieval warmup", top_k=10)
        observed = ObservedRetriever()
        result = evaluate_retrieval(configuration, observed, cases, top_ks=(1, 3, 5, 10))
        if any(row["error_type"] for row in result["cases"]):
            raise ExperimentError("retrieval_failed")
        groups = defaultdict(list)
        for row in result["cases"]:
            groups[directions[row["case_id"]]].append(row)
        safe_rows = [{"case_id": case.id, "detected_query_language": detect_query_language(case.question),
                      "chunk_ids": row["retrieved_chunk_ids"], "hits": row["hits"],
                      "full_evidence": row["full_evidence"], "mrr@10": row["reciprocal_rank_deep"]}
                     for case, row in zip(cases, result["cases"], strict=True)]
        reports.append({"configuration": configuration, "normalization": "on" if normalized else "off",
                        "status": "completed", "overall": _metrics(result["cases"]),
                        "by_direction": {direction: _metrics(rows) for direction, rows in sorted(groups.items())},
                        "latency": _latency(timings), "index_build_seconds": index_seconds,
                        "index_embedding_seconds": index_embedding_seconds, "model_load_seconds": load_seconds,
                        "memory": {"dense_tensor_bytes": model_tensor_bytes(dense_model),
                                   "reranker_tensor_bytes": model_tensor_bytes(scoring_model),
                                   "sampled_peak_process_rss_bytes": max((value for value in sampled_rss if value is not None), default=None)},
                        "raw_chunk_count": len(chunks), "indexed_chunk_count": len(chunks),
                        "excluded_candidate_count": len(excluded_chunk_ids), "retrieval_depth": retrieval_depth,
                        "rrf_k": rrf_k, "neighbor_expansion_enabled": False, "generation_calls": 0,
                        "cases": safe_rows})
    return reports
