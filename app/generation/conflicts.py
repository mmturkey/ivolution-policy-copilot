from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from app.retrieval.models import RetrievalResult


@dataclass(frozen=True)
class ConflictDecision:
    status: str
    reason: str
    chunk_ids: list[str]


SUPERSESSION_TERMS = ("replaces", "supersedes", "takes precedence over")


def analyze_conflicts(question: str, evidence: Sequence[RetrievalResult]) -> ConflictDecision | None:
    relevant_topics = _question_topics(question)
    if not relevant_topics:
        return None

    scoped_evidence = _scope_evidence_to_question_year(question, evidence)
    superseding = [
        result.chunk_id
        for result in scoped_evidence
        if any(term in result.chunk.text.lower() for term in SUPERSESSION_TERMS)
        and any(topic in relevant_topics for topic, _value in _extract_policy_claims(result.chunk.text))
    ]
    if superseding:
        return ConflictDecision(
            status="superseded",
            reason="explicit_supersession",
            chunk_ids=superseding,
        )

    claims_by_topic: dict[str, dict[str, list[str]]] = {}
    for result in scoped_evidence:
        for topic, value in _extract_policy_claims(result.chunk.text):
            if topic not in relevant_topics:
                continue
            claims_by_topic.setdefault(topic, {}).setdefault(value, []).append(result.chunk_id)

    for topic, values in claims_by_topic.items():
        if len(values) > 1:
            chunk_ids = sorted({chunk_id for ids in values.values() for chunk_id in ids})
            return ConflictDecision(
                status="conflict",
                reason=f"unresolved_conflict:{topic}",
                chunk_ids=chunk_ids,
            )

    return None


def _question_topics(question: str) -> set[str]:
    lowered = question.lower()
    topics: set[str] = set()
    if "leave" in lowered or "vacation" in lowered:
        topics.add("annual_leave_days")
    if "meal" in lowered and ("reimburse" in lowered or "travel" in lowered or "cap" in lowered):
        topics.add("meal_reimbursement_usd")
    if re.search(r"\b(?:equipment\s+)?purchase\s+limit\b|\bspending\s+limit\b", lowered):
        topics.add("generic_limit")
    return topics


def _scope_evidence_to_question_year(
    question: str,
    evidence: Sequence[RetrievalResult],
) -> Sequence[RetrievalResult]:
    years = set(re.findall(r"\b20\d{2}\b", question))
    if not years:
        return evidence

    scoped = [
        result
        for result in evidence
        if any(year in _result_scope_text(result) for year in years)
    ]
    return scoped or evidence


def _result_scope_text(result: RetrievalResult) -> str:
    chunk = result.chunk
    return " ".join([chunk.source_filename, chunk.text, *chunk.section_path])


def _extract_policy_claims(text: str) -> list[tuple[str, str]]:
    claims: list[tuple[str, str]] = []
    lowered = text.lower()

    for match in re.finditer(r"\b(\d+)\s+annual leave days\b", lowered):
        claims.append(("annual_leave_days", match.group(1)))
    for match in re.finditer(r"\bmeals? (?:are )?reimbursed up to (\d+)\s+usd\b", lowered):
        claims.append(("meal_reimbursement_usd", match.group(1)))
    for match in re.finditer(r"\blimit\s*(?:=|is|of)?\s*(\d+)\b", lowered):
        claims.append(("generic_limit", match.group(1)))

    return claims
