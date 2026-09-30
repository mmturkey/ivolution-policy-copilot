from __future__ import annotations

from pydantic import BaseModel, Field

from app.ingestion.documents import DocumentChunk
from app.retrieval.synthetic import build_synthetic_corpus


class GenerationEvaluationCase(BaseModel):
    case_id: str
    question: str
    evidence_chunk_ids: list[str]
    expected_status: str
    expected_citation_ids: list[str] = Field(default_factory=list)
    expected_answer_terms: list[str] = Field(default_factory=list)


def build_generation_corpus() -> list[DocumentChunk]:
    chunks = build_synthetic_corpus()
    chunks.extend(
        [
            _chunk(
                "leave-2024-superseded-0001",
                "Synthetic Leave Policy 2024",
                "The 2024 leave policy grants 21 annual leave days.",
                page=10,
                section=["Human Resources", "Leave Policy", "2024"],
            ),
            _chunk(
                "leave-2026-superseding-0001",
                "Synthetic Leave Policy 2026",
                "The 2026 leave policy grants 24 annual leave days and explicitly replaces the 2024 leave policy.",
                page=11,
                section=["Human Resources", "Leave Policy", "2026"],
            ),
            _chunk(
                "spend-policy-a-0001",
                "Synthetic Spend Policy A",
                "The equipment purchase limit is 300 USD.",
                page=12,
                section=["Finance", "Equipment Spending"],
            ),
            _chunk(
                "spend-policy-b-0001",
                "Synthetic Spend Policy B",
                "The equipment purchase limit is 500 USD.",
                page=13,
                section=["Finance", "Equipment Spending"],
            ),
        ]
    )
    return chunks


def build_generation_evaluation_cases() -> list[GenerationEvaluationCase]:
    return [
        GenerationEvaluationCase(
            case_id="supported_leave",
            question="How many annual leave days are granted by the 2025 leave policy?",
            evidence_chunk_ids=["hr-leave-2025-0001"],
            expected_status="answered",
            expected_citation_ids=["hr-leave-2025-0001"],
            expected_answer_terms=["24", "annual leave"],
        ),
        GenerationEvaluationCase(
            case_id="refuse_unavailable",
            question="What is the dental insurance copay?",
            evidence_chunk_ids=[],
            expected_status="refused",
        ),
        GenerationEvaluationCase(
            case_id="table_torque",
            question="What torque is listed for tag VX-9?",
            evidence_chunk_ids=["equipment-table-0001"],
            expected_status="answered",
            expected_citation_ids=["equipment-table-0001"],
            expected_answer_terms=["18", "Nm"],
        ),
        GenerationEvaluationCase(
            case_id="explicit_supersession",
            question="How many annual leave days does the current leave policy grant?",
            evidence_chunk_ids=["leave-2024-superseded-0001", "leave-2026-superseding-0001"],
            expected_status="answered",
            expected_citation_ids=["leave-2026-superseding-0001"],
            expected_answer_terms=["24", "annual leave"],
        ),
        GenerationEvaluationCase(
            case_id="unresolved_conflict",
            question="What is the equipment purchase limit?",
            evidence_chunk_ids=["spend-policy-a-0001", "spend-policy-b-0001"],
            expected_status="conflict",
            expected_citation_ids=["spend-policy-a-0001", "spend-policy-b-0001"],
        ),
    ]


def _chunk(
    chunk_id: str,
    filename: str,
    text: str,
    *,
    page: int,
    section: list[str],
) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        text=text,
        source_filename=f"{filename.lower().replace(' ', '_')}.pdf",
        source_path=f"synthetic://{filename.lower().replace(' ', '_')}.pdf",
        page_numbers=[page],
        section_path=section,
        metadata={"tables": []},
    )
