"""Opt-in offline multilingual retrieval only; no PDF ingestion or generation."""
import argparse
import gc
import json
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.benchmark import load_benchmark_jsonl, load_document_chunks_jsonl
from app.evaluation.manual_boilerplate import load_review, apply_review
from app.evaluation.multilingual import evaluate_multilingual_configuration
from app.retrieval.boilerplate import mark_boilerplate
from app.retrieval.multilingual import CONFIGURATIONS, ExperimentError


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise ExperimentError("invalid_arguments")


def parse_args(argv=None):
    parser = SafeParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--synthetic", action="store_true")
    source.add_argument("--chunks-file", type=Path)
    parser.add_argument("--benchmark", type=Path)
    parser.add_argument("--configuration", choices=tuple(CONFIGURATIONS), action="append")
    parser.add_argument("--normalization", choices=("off", "on", "both"), default="both")
    filtering = parser.add_mutually_exclusive_group()
    filtering.add_argument("--filter-boilerplate", action="store_true")
    filtering.add_argument("--manual-boilerplate-review", type=Path)
    parser.add_argument("--retrieval-depth", type=int, default=20)
    parser.add_argument("--rrf-k", type=int, default=60)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--multilingual-cache", type=Path, default=PROJECT_ROOT / "models" / "multilingual-cache")
    parser.add_argument("--aggregate-only", action="store_true")
    return parser.parse_args(argv)


def run(args):
    if not args.synthetic and not args.benchmark:
        raise ExperimentError("benchmark_required")
    if args.synthetic and args.manual_boilerplate_review:
        raise ExperimentError("synthetic_run_cannot_use_private_review")
    benchmark = args.benchmark or PROJECT_ROOT / "evaluation/examples/multilingual_benchmark.jsonl"
    chunks_file = PROJECT_ROOT / "evaluation/examples/multilingual_chunks.jsonl" if args.synthetic else args.chunks_file
    chunks = load_document_chunks_jsonl(chunks_file)
    cases = load_benchmark_jsonl(benchmark)
    if args.manual_boilerplate_review:
        marked = apply_review(chunks, load_review(args.manual_boilerplate_review))
    else:
        marked = mark_boilerplate(chunks) if args.filter_boilerplate else chunks
    excluded = {chunk.chunk_id for chunk in marked if chunk.metadata.get("retrieval_excluded") is True}
    normalizations = (False, True) if args.normalization == "both" else (args.normalization == "on",)
    reports = []
    for configuration in dict.fromkeys(args.configuration or CONFIGURATIONS):
        try:
            values = evaluate_multilingual_configuration(chunks, cases, configuration,
                multilingual_cache=args.multilingual_cache, normalizations=normalizations,
                retrieval_depth=args.retrieval_depth, rrf_k=args.rrf_k,
                excluded_chunk_ids=excluded, batch_size=args.batch_size, device=args.device)
            if args.aggregate_only:
                values = [{key: value for key, value in report.items() if key != "cases"} for report in values]
            reports.extend(values)
        except ExperimentError as exc:
            reports.append({"configuration": configuration, "status": "unavailable", "reason": str(exc)})
        finally:
            # Do not retain four large models at once on a local machine.
            gc.collect()
    return {"status": "partial" if any(report["status"] != "completed" for report in reports) else "completed",
            "neighbor_expansion_enabled": False, "generation_calls": 0, "results": reports}


def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        args = parse_args()
        report = run(args)
        print(json.dumps(report, indent=2, ensure_ascii=True))
        if report["status"] != "completed":
            raise SystemExit(2)
    except ExperimentError as exc:
        print(json.dumps({"status": "failed", "reason": str(exc)}), file=sys.stderr)
        raise SystemExit(2) from None
    except Exception:
        print(json.dumps({"status": "failed", "reason": "experiment_failed"}), file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
