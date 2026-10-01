from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class IngestRequest(BaseModel):
    files: list[str] = Field(min_length=1, max_length=100)


class IngestResponse(BaseModel):
    status: Literal["completed"]
    documents_processed: int = Field(ge=0)
    chunks_created: int = Field(ge=0)
    warnings: list[str] = Field(default_factory=list)


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def reject_blank_question(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Question must not be blank.")
        return value


class CitationResponse(BaseModel):
    chunk_id: str
    source_filename: str
    page_numbers: list[int]
    section_path: list[str]


class QueryResponse(BaseModel):
    status: Literal["answered", "refused", "conflict"]
    answer: str | None
    citations: list[CitationResponse]
    reason: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    api: Literal["ok"]
    ollama: Literal["ok", "unavailable"]
    model: Literal["available", "missing", "unavailable"]
    retrieval_ready: bool
