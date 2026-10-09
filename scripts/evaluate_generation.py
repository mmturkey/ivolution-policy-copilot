import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.generation.evaluation import evaluate_generation_service
from app.generation.ollama import OllamaConfig, OllamaGenerator
from app.generation.service import GroundedGenerationService
from app.generation.synthetic import build_generation_corpus, build_generation_evaluation_cases
from app.retrieval.models import RetrievalResult


class SyntheticExpectedGenerator:
    def generate(self, prompt: str) -> str:
        if "dental insurance" in prompt:
            return _payload("refused", None, [], "insufficient_evidence")
        if "VX-9" in prompt:
            return _payload("answered", "VX-9 has a torque of 18 Nm.", ["equipment-table-0001"], "supported")
        if "current leave policy" in prompt:
            return _payload(
                "answered",
                "The current policy grants 24 annual leave days.",
                ["leave-2026-superseding-0001"],
                "supported",
            )
        if "2025 leave policy" in prompt:
            return _payload(
                "answered",
                "Employees receive 24 annual leave days.",
                ["hr-leave-2025-0001"],
                "supported",
            )
        return _payload("refused", None, [], "insufficient_evidence")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate grounded generation on synthetic evidence only.")
    parser.add_argument("--use-ollama", action="store_true", help="Use the local Ollama HTTP API instead of the fake generator.")
    parser.add_argument("--model", default=None, help="Ollama model override.")
    parser.add_argument("--base-url", default=None, help="Ollama base URL override.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    generator = _build_generator(args)
    # Legacy scripted baseline; the production benchmark defaults to extractive.
    service = GroundedGenerationService(generator, generation_mode="freeform")
    cases = build_generation_evaluation_cases()
    corpus = {chunk.chunk_id: chunk for chunk in build_generation_corpus()}
    evidence_by_case = {
        case.case_id: [
            RetrievalResult(rank=index + 1, chunk_id=chunk_id, score=1.0, chunk=corpus[chunk_id])
            for index, chunk_id in enumerate(case.evidence_chunk_ids)
        ]
        for case in cases
    }

    report = evaluate_generation_service(service, cases, evidence_by_case)
    report["generator"] = "ollama" if args.use_ollama else "synthetic_expected"
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["status"] != "completed":
        raise SystemExit(1)


def _build_generator(args: argparse.Namespace):
    if not args.use_ollama:
        return SyntheticExpectedGenerator()

    config = OllamaConfig.from_env()
    if args.model:
        config = OllamaConfig(base_url=config.base_url, model=args.model, timeout_seconds=config.timeout_seconds)
    if args.base_url:
        config = OllamaConfig(base_url=args.base_url.rstrip("/"), model=config.model, timeout_seconds=config.timeout_seconds)
    return OllamaGenerator(config, generation_mode="freeform")


def _payload(status: str, answer: str | None, citation_chunk_ids: list[str], reason: str) -> str:
    return json.dumps(
        {
            "status": status,
            "answer": answer,
            "citation_chunk_ids": citation_chunk_ids,
            "reason": reason,
        }
    )


if __name__ == "__main__":
    main()
