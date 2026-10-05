from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


AnswerStatus = Literal["answered", "refused", "conflict"]
GenerationMode = Literal["extractive", "freeform"]


class EvidenceSelectionGeneration(BaseModel):
    """An ID-only choice, never model-authored factual prose."""

    model_config = ConfigDict(extra="forbid", strict=True)
    status: Literal["answered", "refused"]
    evidence_ids: list[Annotated[str, Field(pattern=r"^E[1-8]$")]] = Field(max_length=8)

    @model_validator(mode="after")
    def validate_selection(self) -> "EvidenceSelectionGeneration":
        if (self.status == "answered") != bool(self.evidence_ids):
            raise ValueError("Selection is inconsistent with status.")
        return self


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
    # One original chunk ID per returned extractive statement, kept off the wire.
    statement_chunk_ids: list[str] = Field(default_factory=list, exclude=True)
