import argparse
import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation import (
    METRIC_NAMES,
    LocalRagasConfig,
    LocalRagasEvaluator,
    RagasEvaluationRecord,
    evaluate_records,
)
from app.generation.grounding import answer_is_supported
from app.generation.synthetic import build_generation_corpus
from app.retrieval import (
    BM25Retriever,
    CrossEncoderReranker,
    DenseRetriever,
    ReciprocalRankFusionRetriever,
    RerankingRetriever,
)


SYNTHETIC_CASES = (
    {
        "case_id": "supported_hr",
        "question": "How many annual leave days are granted by the 2025 leave policy?",
        "response": "Employees receive 24 annual leave days under the 2025 policy.",
        "reference": "The 2025 leave policy grants 24 annual leave days.",
        "status": "answered",
    },
    {
        "case_id": "table_derived",
        "question": "What torque is listed for tag VX-9?",
        "response": "The listed torque for VX-9 is 18 Nm.",
        "reference": "VX-9 has a listed torque of 18 Nm.",
        "status": "answered",
    },
    {
        "case_id": "paraphrased_carryover",
        "question": "Under the 2025 rules, can workers roll unused vacation into the following year?",
        "response": "Yes. Workers may carry over up to 5 unused leave days.",
        "reference": "The 2025 policy permits carrying over up to 5 unused leave days.",
        "status": "answered",
    },
    {
        "case_id": "versioned_policy",
        "question": "What was the meal reimbursement cap in the 2024 travel policy?",
        "response": "The 2024 meal reimbursement cap was 45 USD per day.",
        "reference": "The 2024 travel policy reimburses meals up to 45 USD per day.",
        "status": "answered",
    },
    {
        "case_id": "refusal_out_of_corpus",
        "question": "What is the dental insurance copay?",
        "response": None,
        "reference": None,
        "status": "refused",
    },
    {
        "case_id": "unresolved_conflict",
        "question": "What is the equipment purchase limit?",
        "response": "The supplied evidence contains unresolved conflicting policy values.",
        "reference": None,
        "status": "conflict",
    },
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local Ragas evaluation on synthetic records only.")
    parser.add_argument("--top-k", type=int, default=3, help="Retrieved contexts evaluated per question.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.top_k <= 0:
        raise SystemExit("--top-k must be positive")

    config = LocalRagasConfig()
    _print_configuration(config)
    records = _build_records(args.top_k)
    report = asyncio.run(evaluate_records(records, LocalRagasEvaluator(config)))
    _print_report(report)


def _build_records(top_k: int) -> list[RagasEvaluationRecord]:
    corpus = build_generation_corpus()
    bm25 = BM25Retriever(corpus)
    dense = DenseRetriever(corpus)
    fused = ReciprocalRankFusionRetriever([bm25, dense], retrieval_depth=20, rrf_k=60)
    retriever = RerankingRetriever(fused, CrossEncoderReranker(), candidate_depth=20)

    records = []
    for case in SYNTHETIC_CASES:
        evidence = tuple(retriever.search(case["question"], top_k=top_k))
        response = case["response"]
        deterministic_grounded = None
        if case["status"] == "answered" and response:
            chunk_ids = [result.chunk_id for result in evidence]
            deterministic_grounded = answer_is_supported(response, chunk_ids, evidence)

        records.append(
            RagasEvaluationRecord(
                case_id=case["case_id"],
                question=case["question"],
                response=response,
                reference_answer=case["reference"],
                retrieval_results=evidence,
                status=case["status"],
                deterministic_grounded=deterministic_grounded,
            )
        )
    return records


def _print_configuration(config: LocalRagasConfig) -> None:
    summary = config.safe_summary()
    print("Local evaluator configuration")
    print(f"  provider: {summary['provider']}")
    print(f"  base URL: {summary['base_url']}")
    print(f"  model: {summary['model']}")
    print("  telemetry: disabled")


def _print_report(report: dict) -> None:
    print("\nMetric                 Score")
    for name in METRIC_NAMES:
        score = report["metrics"][name]
        label = name.replace("_", " ").title()
        print(f"{label:<22} {_format_score(score)}")

    print("\nPer-question results")
    for case in report["cases"]:
        if not case["included"]:
            print(f"  {case['case_id']}: excluded ({case['exclusion_reason']})")
            continue
        scores = ", ".join(
            f"{name}={_format_score(case['scores'].get(name))}"
            for name in METRIC_NAMES
        )
        errors = "; ".join(f"{name}: {error}" for name, error in case["errors"].items())
        disagreement = case["faithfulness_disagreement"]
        print(
            f"  {case['case_id']}: {scores}; deterministic_grounded="
            f"{case['deterministic_grounded']}; faithfulness_disagreement={disagreement}"
        )
        if errors:
            print(f"    evaluator errors: {errors}")

    print(f"\nAverage evaluation latency: {report['average_latency_seconds']:.4f} seconds/question")


def _format_score(score: float | None) -> str:
    return "N/A" if score is None else f"{score:.4f}"


if __name__ == "__main__":
    main()
