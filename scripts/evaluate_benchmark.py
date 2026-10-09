from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation import (
    LocalRagasConfig,
    LocalRagasEvaluator,
    benchmark_composition,
    evaluate_pipeline,
    evaluate_records,
    evaluate_retrieval,
    load_benchmark_jsonl,
    load_document_chunks_jsonl,
    warm_up_pipeline,
    write_private_results,
    write_sanitized_markdown,
)
from app.generation import GroundedGenerationService, OllamaConfig, OllamaGenerator
from app.generation.semantic import EmbeddingSemanticScorer
from app.generation.evidence import StatementEvidenceSelector, selector_for_retriever
from app.generation.synthetic import build_generation_corpus
from app.ingestion import build_docling_pdf_converter, build_hybrid_chunker, ingest_pdfs
from app.retrieval import (
    BM25Retriever,
    CrossEncoderReranker,
    DenseRetriever,
    ReciprocalRankFusionRetriever,
    RerankingRetriever,
    SentenceTransformerEmbeddingModel,
    SentenceTransformersCrossEncoderModel,
)
from app.retrieval.boilerplate import mark_boilerplate, retrieval_index_chunks
from app.evaluation.manual_boilerplate import ReviewError, apply_review, load_review, review_counts
from app.retrieval.candidate_filter import CandidateFilteringRetriever, candidate_filter_counts
from app.retrieval.neighbors import add_neighbor_arguments, neighbor_expander_from_args
from app.generation.authority import DocumentAuthorityCatalog
from app.evaluation.neighbors import diagnose_neighbor_cases


CONFIGURATIONS = ("bm25", "dense", "rrf", "rrf_rerank")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate local RAG retrieval and generation without printing benchmark content."
    )
    parser.add_argument(
        "--benchmark",
        type=Path,
        default=PROJECT_ROOT / "evaluation" / "examples" / "synthetic_benchmark.jsonl",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--synthetic", action="store_true", help="Use the committed synthetic chunk corpus.")
    source.add_argument("--source-dir", type=Path, help="Locally ingest every PDF under this directory.")
    source.add_argument(
        "--chunks-file",
        type=Path,
        help="Load pre-ingested DocumentChunk JSONL without running Docling or OCR.",
    )
    parser.add_argument(
        "--mode",
        choices=("retrieval", "full", "both"),
        default="retrieval",
        help="Run retrieval comparison, the full pipeline, or both.",
    )
    parser.add_argument(
        "--skip-generation",
        action="store_true",
        help="Force retrieval-only mode even if another mode was supplied.",
    )
    parser.add_argument(
        "--retrieval-config",
        action="append",
        choices=CONFIGURATIONS,
        help="Configuration to compare; repeat the flag. Defaults to all four.",
    )
    parser.add_argument(
        "--pipeline-config",
        choices=CONFIGURATIONS,
        default="rrf_rerank",
        help="Retriever used for the measured full pipeline.",
    )
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--generation-depth", type=int, default=12)
    parser.add_argument("--evidence-statements", type=int, default=6)
    parser.add_argument("--generation-mode", choices=("extractive", "freeform"), default="extractive",
                        help="ID-only extraction (default), or experimental free-form generation.")
    parser.add_argument("--retrieval-depth", type=int, default=20)
    parser.add_argument("--rrf-k", type=int, default=60)
    filtering = parser.add_mutually_exclusive_group()
    filtering.add_argument("--filter-boilerplate", action="store_true",
                        help="Opt-in footer candidate filtering with refill; keep the indexed corpus intact by default.")
    filtering.add_argument("--manual-boilerplate-review", type=Path,
                           help="Retrieval-only evaluation using complete local REMOVE/KEEP decisions.")
    parser.add_argument("--boilerplate-filter-stage", choices=("post-retrieval", "pre-index"),
                        default="post-retrieval", help="Filter candidates by default; pre-index is comparison-only.")
    parser.add_argument("--dense-model", default="sentence-transformers/all-MiniLM-L6-v2")
    parser.add_argument("--semantic-threshold", type=float, default=None,
                        help="Opt-in local cosine grounding cutoff in (0, 1]; not entailment.")
    parser.add_argument("--cross-encoder-model", default="cross-encoder/ms-marco-MiniLM-L-6-v2")
    parser.add_argument("--ollama-model", default=None)
    parser.add_argument("--ollama-base-url", default=None)
    parser.add_argument("--run-ragas", action="store_true")
    parser.add_argument("--ragas-limit", type=int, default=5)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "evaluation" / "results",
        help="Ignored directory for detailed local JSON results.",
    )
    parser.add_argument(
        "--sanitized-report",
        type=Path,
        help="Explicitly write aggregate-only Markdown, for example docs/EVALUATION_RESULTS.md.",
    )
    add_neighbor_arguments(parser)
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    try:
        summary = run(args)
    except ReviewError as exc:
        print(json.dumps({"status": "failed", "reason": exc.reason, **exc.counts}), file=sys.stderr)
        raise SystemExit(1) from None
    except Exception as exc:
        print(
            json.dumps(
                {"status": "failed", "error_type": exc.__class__.__name__},
                ensure_ascii=True,
            ),
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    print(json.dumps(summary, indent=2, ensure_ascii=True))
    if summary["status"] != "completed":
        raise SystemExit(1)


def run(args: argparse.Namespace) -> dict:
    if args.top_k < 5:
        raise ValueError("top-k must be at least 5 so Hit@1/3/5 remain comparable.")
    if args.retrieval_depth < max(args.top_k, 10):
        raise ValueError("retrieval-depth must cover top-k and the top-10 evaluation.")
    if args.generation_depth <= 0 or args.generation_depth > args.retrieval_depth or not 1 <= args.evidence_statements <= 8:
        raise ValueError("Invalid generation evidence limits.")
    if args.ragas_limit <= 0:
        raise ValueError("ragas-limit must be positive.")

    mode = "retrieval" if args.skip_generation else args.mode
    manual_counts = {}
    if args.manual_boilerplate_review and (mode != "retrieval" or not args.chunks_file):
        raise ValueError("Manual review requires retrieval-only mode and pre-ingested chunks.")
    review = load_review(args.manual_boilerplate_review) if args.manual_boilerplate_review else None
    chunks = _load_chunks(args)
    if review is not None:
        index_chunks = apply_review(chunks, review)
        manual_counts = review_counts(review)
    else:
        index_chunks = mark_boilerplate(chunks) if args.filter_boilerplate else chunks
    excluded_ids = {chunk.chunk_id for chunk in index_chunks if chunk.metadata.get("retrieval_excluded") is True}
    filtering_enabled = args.filter_boilerplate or review is not None
    post_filter = filtering_enabled and args.boilerplate_filter_stage == "post-retrieval"
    neighbor_expander = neighbor_expander_from_args(index_chunks, args, excluded_chunk_ids=excluded_ids)
    index_chunks = chunks if not filtering_enabled or post_filter else retrieval_index_chunks(index_chunks)
    cases = load_benchmark_jsonl(args.benchmark)
    requested = list(dict.fromkeys(args.retrieval_config or CONFIGURATIONS))
    needed = set(requested)
    if mode in {"full", "both"}:
        needed.add(args.pipeline_config)

    build_started = time.perf_counter()
    threshold = getattr(args, "semantic_threshold", None)
    if threshold is not None and not 0 < threshold <= 1:
        raise ValueError("Invalid semantic threshold.")
    if args.generation_mode == "extractive":
        threshold = None
    embedding_model = SentenceTransformerEmbeddingModel(args.dense_model) if threshold is not None and mode in {"full", "both"} else None
    retrievers = _build_retrievers(index_chunks, needed, args, embedding_model=embedding_model,
                                   excluded_chunk_ids=excluded_ids if post_filter else None)
    index_build_seconds = round(time.perf_counter() - build_started, 4)

    payload: dict = {
        "schema_version": 1,
        "benchmark": benchmark_composition(cases),
        "index_build_seconds": index_build_seconds,
        "retrieval": [],
        "pipeline": None,
        "ragas": None,
        "neighbor_expansion": None,
    }

    if mode in {"retrieval", "both"}:
        for name in requested:
            before = candidate_filter_counts(retrievers[name])
            result = evaluate_retrieval(name, retrievers[name], cases, top_ks=(1, 3, 5, 10))
            after = candidate_filter_counts(retrievers[name])
            result["candidate_filtering"] = {key: after[key] - before[key] for key in before}
            payload["retrieval"].append(result)
        if neighbor_expander is not None:
            payload["neighbor_expansion"] = {
                name: diagnose_neighbor_cases(cases, retrievers[name], DocumentAuthorityCatalog(chunks),
                                              neighbor_expander, top_k=max(args.top_k, args.generation_depth))
                for name in requested
            }

    if mode in {"full", "both"}:
        pipeline_retriever = retrievers[args.pipeline_config]
        selector = _build_evidence_selector(retrievers.get("rrf_rerank", pipeline_retriever), args)
        service = GroundedGenerationService(
            _build_ollama_generator(args), authority_chunks=chunks,
            semantic_scorer=EmbeddingSemanticScorer(embedding_model) if embedding_model is not None else None,
            min_semantic_score=threshold,
            evidence_selector=selector,
            generation_mode=args.generation_mode,
            neighbor_expander=neighbor_expander,
        )
        generation_depth = max(args.top_k, args.generation_depth)
        warm_up_pipeline(pipeline_retriever, service, cases, top_k=generation_depth)
        pipeline = evaluate_pipeline(
            args.pipeline_config,
            pipeline_retriever,
            service,
            cases,
            top_k=generation_depth,
        )
        payload["pipeline"] = pipeline.report
        if args.run_ragas:
            records = [
                record
                for record in pipeline.ragas_records
                if record.status == "answered" and record.reference_answer
            ][: args.ragas_limit]
            ragas_config = LocalRagasConfig(
                base_url=_ollama_config(args).base_url,
                model=_ollama_config(args).model,
                timeout_seconds=300,
            )
            raw_ragas = asyncio.run(evaluate_records(records, LocalRagasEvaluator(ragas_config)))
            payload["ragas"] = {
                "metrics": raw_ragas["metrics"],
                "num_records": raw_ragas["num_records"],
                "num_evaluated": raw_ragas["num_evaluated"],
                "num_excluded": raw_ragas["num_excluded"],
                "average_latency_seconds": raw_ragas["average_latency_seconds"],
            }

    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    output_path = args.output_dir / f"benchmark-{timestamp}.json"
    write_private_results(payload, output_path, project_root=PROJECT_ROOT)
    if args.sanitized_report:
        write_sanitized_markdown(payload, args.sanitized_report)

    measured_reports = payload["retrieval"] + ([payload["pipeline"]] if payload["pipeline"] else [])
    return {
        "status": "incomplete" if any(report["status"] == "incomplete" for report in measured_reports) else "completed",
        "infrastructure_errors": sum(report["infrastructure_errors"] for report in measured_reports),
        "indexing": {
            "boilerplate_filter_enabled": args.filter_boilerplate,
            "manual_review_enabled": args.manual_boilerplate_review is not None,
            "filter_stage": args.boilerplate_filter_stage if filtering_enabled else "none",
            "boilerplate_chunk_count": len(excluded_ids) if filtering_enabled else 0,
            **manual_counts,
            "raw_chunk_count": len(chunks),
            "indexed_chunk_count": len(index_chunks),
            "excluded_chunk_count": len(chunks) - len(index_chunks),
        },
        "benchmark_cases": payload["benchmark"]["total_questions"],
        "answerable_cases": payload["benchmark"]["answerable"],
        "retrieval_metrics": {
            result["configuration"]: result["metrics"] for result in payload["retrieval"]
        },
        "pipeline_metrics": payload["pipeline"]["metrics"] if payload["pipeline"] else None,
        "neighbor_expansion": payload["neighbor_expansion"],
        "candidate_filter_metrics": {result["configuration"]: result["candidate_filtering"] for result in payload["retrieval"]},
        "ragas_metrics": payload["ragas"]["metrics"] if payload["ragas"] else None,
        "detailed_results_saved": True,
        "sanitized_report_written": bool(args.sanitized_report),
    }


def _load_chunks(args: argparse.Namespace):
    if args.chunks_file:
        return load_document_chunks_jsonl(args.chunks_file)
    if not args.source_dir:
        return build_generation_corpus()

    source_dir = args.source_dir.expanduser().resolve()
    if not source_dir.is_dir():
        raise ValueError("The source directory is not a readable local directory.")
    pdfs = sorted(source_dir.rglob("*.pdf"))
    if not pdfs:
        raise ValueError("The source directory contains no PDF files.")
    model_dir = PROJECT_ROOT / "models"
    converter = build_docling_pdf_converter(
        ocr_backend="rapidocr",
        artifacts_path=model_dir if model_dir.is_dir() else None,
    )
    documents = ingest_pdfs(pdfs, converter=converter, chunker=build_hybrid_chunker())
    return [chunk for document in documents for chunk in document.chunks]


def _build_retrievers(chunks, needed: set[str], args: argparse.Namespace, *, embedding_model=None, excluded_chunk_ids=None) -> dict[str, object]:
    retrievers: dict[str, object] = {}
    bm25 = BM25Retriever(chunks)
    if excluded_chunk_ids is not None:
        bm25 = CandidateFilteringRetriever(bm25, excluded_chunk_ids, max_candidates=len(chunks))
    retrievers["bm25"] = bm25
    if needed == {"bm25"}:
        return retrievers

    dense = DenseRetriever(
        chunks,
        embedding_model=embedding_model or SentenceTransformerEmbeddingModel(args.dense_model),
    )
    if excluded_chunk_ids is not None:
        dense = CandidateFilteringRetriever(dense, excluded_chunk_ids, max_candidates=len(chunks))
    retrievers["dense"] = dense
    rrf = ReciprocalRankFusionRetriever(
        [bm25, dense],
        retrieval_depth=args.retrieval_depth,
        rrf_k=args.rrf_k,
    )
    retrievers["rrf"] = rrf
    if "rrf_rerank" in needed:
        reranker = CrossEncoderReranker(
            SentenceTransformersCrossEncoderModel(args.cross_encoder_model)
        )
        retrievers["rrf_rerank"] = RerankingRetriever(
            rrf,
            reranker,
            candidate_depth=args.retrieval_depth,
        )
    return {name: retrievers[name] for name in needed}


def _build_ollama_generator(args: argparse.Namespace) -> OllamaGenerator:
    return OllamaGenerator(_ollama_config(args), generation_mode=args.generation_mode)


def _build_evidence_selector(retriever, args):
    if hasattr(retriever, "reranker"):
        return selector_for_retriever(retriever, max_statements=args.evidence_statements)
    # A non-reranked baseline owns no cross-encoder; create its single selector model.
    return StatementEvidenceSelector(SentenceTransformersCrossEncoderModel(args.cross_encoder_model),
                                     max_statements=args.evidence_statements)


def _ollama_config(args: argparse.Namespace) -> OllamaConfig:
    config = OllamaConfig.from_env()
    return OllamaConfig(
        base_url=(args.ollama_base_url or config.base_url).rstrip("/"),
        model=args.ollama_model or config.model,
        timeout_seconds=config.timeout_seconds,
    )


if __name__ == "__main__":
    main()
