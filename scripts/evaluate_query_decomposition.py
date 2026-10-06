"""Opt-in bounded planning experiment. Console output is metadata only."""
import argparse
import json
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.benchmark import load_benchmark_jsonl, load_document_chunks_jsonl
from app.evaluation.decomposition import build_experiment_retriever, compare_decomposition, load_synthetic_cases
from app.evaluation.manual_boilerplate import apply_review, load_review
from app.generation.ollama import OllamaConfig
from app.retrieval.boilerplate import mark_boilerplate
from app.retrieval.decomposition import DecompositionConfig
from app.retrieval.query_planning import NoOpQueryDecomposer, OllamaQueryDecomposer, ScriptedQueryDecomposer


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("invalid_arguments")


def parse_args(argv=None):
    parser = SafeParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--synthetic", action="store_true")
    source.add_argument("--chunks-file", type=Path)
    parser.add_argument("--benchmark", type=Path)
    parser.add_argument("--planner", choices=("disabled", "scripted", "ollama"), default="disabled")
    parser.add_argument("--max-subquestions", type=int, default=3)
    parser.add_argument("--retrieval-depth", type=int, default=20)
    parser.add_argument("--max-candidates", type=int, default=40)
    parser.add_argument("--rrf-k", type=int, default=60)
    parser.add_argument("--case-id", action="append")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--metadata-only", action="store_true", help="All output is always metadata only.")
    parser.add_argument("--aggregate-only", action="store_true")
    filtering = parser.add_mutually_exclusive_group()
    filtering.add_argument("--filter-boilerplate", action="store_true")
    filtering.add_argument("--manual-boilerplate-review", type=Path)
    parser.add_argument("--ollama-model", default="llama3:8b-instruct-q4_K_M")
    parser.add_argument("--ollama-base-url", default="http://localhost:11434")
    parser.add_argument("--ollama-timeout", type=float, default=float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "300")))
    return parser.parse_args(argv)


def run(args):
    config = DecompositionConfig(enabled=args.planner != "disabled", max_subquestions=args.max_subquestions,
        retrieval_depth=args.retrieval_depth, max_candidates=args.max_candidates, rrf_k=args.rrf_k)
    if args.synthetic:
        if args.benchmark or args.manual_boilerplate_review:
            raise ValueError("invalid_synthetic_inputs")
        cases = load_synthetic_cases(PROJECT_ROOT / "evaluation/examples/decomposition_benchmark.jsonl")
        chunks = load_document_chunks_jsonl(PROJECT_ROOT / "evaluation/examples/decomposition_chunks.jsonl")
    else:
        if not args.benchmark or args.planner == "scripted":
            raise ValueError("invalid_private_inputs")
        cases = load_benchmark_jsonl(args.benchmark)
        chunks = load_document_chunks_jsonl(args.chunks_file)
    if args.case_id:
        requested = set(args.case_id)
        if not requested <= {case.id for case in cases}:
            raise ValueError("unknown_case_selection")
        cases = [case for case in cases if case.id in requested]
    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("invalid_case_limit")
        cases = cases[:args.limit]
    if args.planner == "ollama":
        planner = OllamaQueryDecomposer(OllamaConfig(base_url=args.ollama_base_url, model=args.ollama_model,
            timeout_seconds=args.ollama_timeout), max_subquestions=args.max_subquestions)
    elif args.planner == "scripted":
        planner = ScriptedQueryDecomposer({case.question: case.plan for case in cases})
    else:
        planner = NoOpQueryDecomposer()
    marked = apply_review(chunks, load_review(args.manual_boilerplate_review)) if args.manual_boilerplate_review else (
        mark_boilerplate(chunks) if args.filter_boilerplate else chunks)
    excluded = {chunk.chunk_id for chunk in marked if chunk.metadata.get("retrieval_excluded") is True}
    baseline = build_experiment_retriever(chunks, excluded_chunk_ids=excluded, retrieval_depth=config.retrieval_depth,
        rrf_k=config.rrf_k, model_cache=PROJECT_ROOT / "models/multilingual-cache")
    baseline.search("Synthetic retrieval warmup", top_k=10)
    report = compare_decomposition(cases, chunks, baseline, planner, config=config)
    if args.aggregate_only:
        for arm in report["arms"].values():
            arm.pop("cases")
    return report


def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        print(json.dumps(run(parse_args()), indent=2, ensure_ascii=True))
    except Exception:
        print(json.dumps({"error_count": 1}), file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
