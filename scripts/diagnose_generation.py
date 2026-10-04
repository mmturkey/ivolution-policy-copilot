"""User-run local diagnostics. Never emit questions, answers, values, or contexts."""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation import load_benchmark_jsonl, load_document_chunks_jsonl
from app.generation.grounding import GenerationValidationError, assess_grounding, diagnose_claim_grounding, parse_model_generation
from app.generation.service import GenerationDiagnostics, GroundedGenerationService
from app.generation.semantic import EmbeddingSemanticScorer
from app.retrieval.dense import SentenceTransformerEmbeddingModel
from scripts.evaluate_benchmark import _build_ollama_generator, _build_retrievers


class ObservedGenerator:
    def __init__(self, generator):
        self.generator = generator
        self.outputs = []
        self.calls = 0

    def generate(self, prompt):
        self.calls += 1
        raw = self.generator.generate(prompt)
        try:
            self.outputs.append(parse_model_generation(raw))
        except GenerationValidationError:
            pass
        return raw


def select_cases(cases, case_ids=None):
    if not case_ids:
        return list(cases)
    requested = set(case_ids)
    if not requested <= {case.id for case in cases}:
        raise ValueError("Requested case IDs were not found.")
    return [case for case in cases if case.id in requested]


def diagnose_cases(cases, chunks, retriever, *, generator=None, top_k=5, case_ids=None, semantic_scorer=None, min_semantic_score=None):
    cases = select_cases(cases, case_ids)
    observer = ObservedGenerator(generator) if generator else None
    service = GroundedGenerationService(observer, authority_chunks=chunks, semantic_scorer=semantic_scorer, min_semantic_score=min_semantic_score)
    for case in cases:
        started = time.perf_counter()
        evidence = retriever.search(case.question, top_k=top_k)
        authority = service.authority_catalog.resolve(case.question, evidence)
        record = {
            "case_id": case.id,
            "authority_status": authority.status,
            "authority_reason": authority.reason,
            "retrieved_count": len(evidence),
            "selected_chunk_ids": [result.chunk_id for result in authority.evidence],
            "conflict_chunk_ids": list(authority.conflict_ids),
        }
        if observer:
            observer.outputs.clear()
            observer.calls = 0
            trace = GenerationDiagnostics()
            answer = service.answer(case.question, evidence, diagnostics=trace)
            first = observer.outputs[0] if observer.outputs else None
            assessment = assess_grounding(
                first.answer or "", first.citation_chunk_ids, authority.evidence,
                min_token_overlap=service.min_token_overlap,
                semantic_scorer=semantic_scorer, min_semantic_score=min_semantic_score,
            ) if first and first.status == "answered" else None
            record.update({
                "lexical_threshold": service.min_token_overlap,
                "semantic_threshold": min_semantic_score,
                "expected_status": case.expected_status,
                "actual_status": answer.status,
                "status_correct": answer.status == case.expected_status,
                "grounding_reason": assessment.reason if assessment else "not_applicable",
                "claim_count": len(assessment.claims) if assessment else 0,
                "unsupported_claim_count": sum(not claim.supported for claim in assessment.claims) if assessment else 0,
                "repair_eligible": trace.repair_attempted,
                **asdict(trace),
                "cited_chunk_ids": [citation.chunk_id for citation in answer.citations],
            })
            record["generations"] = []
            for generation_index, generation in enumerate(observer.outputs, 1):
                generation_assessment = assess_grounding(
                    generation.answer or "", generation.citation_chunk_ids, authority.evidence,
                    min_token_overlap=service.min_token_overlap,
                    semantic_scorer=semantic_scorer, min_semantic_score=min_semantic_score,
                ) if generation.status == "answered" else None
                claims = diagnose_claim_grounding(
                    generation.answer or "", generation.citation_chunk_ids, authority.evidence,
                    min_token_overlap=service.min_token_overlap,
                    semantic_scorer=semantic_scorer, min_semantic_score=min_semantic_score,
                ) if generation.status == "answered" else ()
                repair_eligible = generation_index == 1 and trace.repair_attempted
                record["generations"].append({
                    "generation_index": generation_index,
                    "status": generation.status,
                    "grounding_reason": generation_assessment.reason if generation_assessment else "not_applicable",
                    "repair_eligible": repair_eligible,
                    "claims": [dict(asdict(claim), repair_eligible=repair_eligible, case_id=case.id, generation_calls=trace.generation_calls) for claim in claims],
                })
            if record["generations"]:
                initial_claims = record["generations"][0]["claims"]
                record["claim_count"] = len(initial_claims)
                record["unsupported_claim_count"] = sum(not claim["citation_support"] for claim in initial_claims)
        record["seconds"] = round(time.perf_counter() - started, 4)
        yield record


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--chunks-file", type=Path, required=True)
    parser.add_argument("--case-id", action="append", help="Diagnose only this case ID; repeat to select more cases.")
    parser.add_argument("--check", choices=("authority", "generation"), default="authority")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--retrieval-config", choices=("bm25", "dense", "rrf", "rrf_rerank"), default="rrf_rerank")
    parser.add_argument("--retrieval-depth", type=int, default=20)
    parser.add_argument("--rrf-k", type=int, default=60)
    parser.add_argument("--dense-model", default="sentence-transformers/all-MiniLM-L6-v2")
    parser.add_argument("--semantic-threshold", type=float, default=None,
                        help="Opt-in local cosine support threshold, not entailment.")
    parser.add_argument("--cross-encoder-model", default="cross-encoder/ms-marco-MiniLM-L-6-v2")
    parser.add_argument("--ollama-model", default=None)
    parser.add_argument("--ollama-base-url", default=None)
    return parser.parse_args(argv)


def main():
    args = parse_args()
    try:
        if args.top_k <= 0 or args.retrieval_depth < args.top_k:
            raise ValueError("Invalid retrieval depth.")
        if args.semantic_threshold is not None and not 0 < args.semantic_threshold <= 1:
            raise ValueError("Invalid semantic threshold.")
        cases = select_cases(load_benchmark_jsonl(args.benchmark), args.case_id)
        chunks = load_document_chunks_jsonl(args.chunks_file)
        embedding_model = SentenceTransformerEmbeddingModel(args.dense_model) if args.semantic_threshold is not None and args.check == "generation" else None
        retriever = _build_retrievers(chunks, {args.retrieval_config}, args, embedding_model=embedding_model)[args.retrieval_config]
        generator = _build_ollama_generator(args) if args.check == "generation" else None
        for record in diagnose_cases(
            cases, chunks, retriever, generator=generator, top_k=args.top_k,
            semantic_scorer=EmbeddingSemanticScorer(embedding_model) if embedding_model is not None else None,
            min_semantic_score=args.semantic_threshold,
        ):
            print(json.dumps(record, ensure_ascii=True))
    except Exception as exc:
        print(json.dumps({"status": "failed", "error_type": type(exc).__name__}), file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
