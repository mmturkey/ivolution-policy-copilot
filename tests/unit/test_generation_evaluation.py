from scripts.evaluate_generation import SyntheticExpectedGenerator

from app.generation.evaluation import evaluate_generation_service
from app.generation.service import GroundedGenerationService
from app.generation.synthetic import build_generation_corpus, build_generation_evaluation_cases
from app.retrieval.models import RetrievalResult


def test_generation_evaluation_is_stable_with_synthetic_generator():
    service = GroundedGenerationService(SyntheticExpectedGenerator(), generation_mode="freeform")
    cases = build_generation_evaluation_cases()
    evidence_by_case = _evidence_by_case()

    first = evaluate_generation_service(service, cases, evidence_by_case)
    second = evaluate_generation_service(service, cases, evidence_by_case)

    assert first["metrics"] == second["metrics"]
    assert first["num_cases"] == 5
    assert first["metrics"]["supported_answer_success"] == 1.0
    assert first["metrics"]["refusal_correctness"] == 1.0
    assert first["metrics"]["conflict_correctness"] == 1.0


def _evidence_by_case():
    corpus = {chunk.chunk_id: chunk for chunk in build_generation_corpus()}
    return {
        case.case_id: [
            RetrievalResult(rank=index + 1, chunk_id=chunk_id, score=1.0, chunk=corpus[chunk_id])
            for index, chunk_id in enumerate(case.evidence_chunk_ids)
        ]
        for case in build_generation_evaluation_cases()
    }
