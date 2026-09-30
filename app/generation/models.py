from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


AnswerStatus = Literal["answered", "refused", "conflict"]


class Citation(BaseModel):
    chunk_id: str
    source_filename: str
    page_numbers: list[int] = Field(default_factory=list)
    section_path: list[str] = Field(default_factory=list)


class ModelGeneration(BaseModel):
    status: AnswerStatus
    answer: str | None = None
    citation_chunk_ids: list[str] = Field(default_factory=list)
    reason: str | None = None


class GroundedAnswer(BaseModel):
    status: AnswerStatus
    answer: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    reason: str
