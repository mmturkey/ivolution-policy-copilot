import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.generation.ollama import OllamaConfig, OllamaGenerator
from app.generation.service import GroundedGenerationService
from app.generation.synthetic import build_generation_corpus, build_generation_evaluation_cases
from app.retrieval.models import RetrievalResult
from app.generation.evidence import StatementEvidenceSelector
from app.retrieval import SentenceTransformersCrossEncoderModel


def main() -> None:
    config = OllamaConfig.from_env()
    service = GroundedGenerationService(OllamaGenerator(config),
        evidence_selector=StatementEvidenceSelector(SentenceTransformersCrossEncoderModel()))
    corpus = {chunk.chunk_id: chunk for chunk in build_generation_corpus()}
    summaries = []

    for case in build_generation_evaluation_cases():
        evidence = [
            RetrievalResult(rank=index + 1, chunk_id=chunk_id, score=1.0, chunk=corpus[chunk_id])
            for index, chunk_id in enumerate(case.evidence_chunk_ids)
        ]
        answer = service.answer(case.question, evidence)
        summaries.append(
            {
                "case_id": case.case_id,
                "expected_status": case.expected_status,
                "status": answer.status,
                "citation_ids": [citation.chunk_id for citation in answer.citations],
                "reason": answer.reason,
            }
        )

    print(json.dumps({"model": config.model, "base_url": config.base_url, "cases": summaries}, indent=2))


if __name__ == "__main__":
    main()
