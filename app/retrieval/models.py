from __future__ import annotations

from pydantic import BaseModel, Field

from app.ingestion.documents import DocumentChunk


class RetrievalResult(BaseModel):
    rank: int
    chunk_id: str
    score: float
    chunk: DocumentChunk


class EvaluationQuestion(BaseModel):
    question_id: str
    question: str
    expected_chunk_ids: list[str] = Field(default_factory=list)
    answerable: bool = True
    category: str
