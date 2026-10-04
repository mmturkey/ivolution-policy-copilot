"""Isolated cross-encoder support experiment. No production service imports this.

Scores express relevance, not entailment or calibrated probabilities. A threshold
has no default: the experiment must explicitly supply one to exercise fallback.
"""
from __future__ import annotations

import math
import re
from collections.abc import Sequence

from app.generation.authority import DocumentAuthorityCatalog
from app.generation.conflicts import analyze_conflicts
from app.generation.grounding import (
    ClaimAssessment, GroundingAssessment, _claim_tokens, _split_claims, _token_overlap,
)
from app.generation.repair import _hard_gates_match, select_repair_evidence
from app.retrieval.models import RetrievalResult
from app.retrieval.rerank import PairScoringModel


class CrossEncoderSupportScorer:
    """Borrow a reranker's scoring_model; never create or download another model."""

    def __init__(self, model: PairScoringModel) -> None:
        self.model = model

    def score_pairs(self, pairs: Sequence[tuple[str, str]]) -> list[float]:
        if not pairs:
            return []
        # Sentence Transformers otherwise silently truncates long pairs.
        encoder = getattr(self.model, "_model", None)
        if encoder is not None:
            encoded = encoder.tokenizer(
                [a for a, _ in pairs], [b for _, b in pairs], truncation=False,
                padding=False, verbose=False,
            )
            limit = encoder.max_length or encoder.tokenizer.model_max_length
            if any(len(ids) > limit for ids in encoded["input_ids"]):
                raise ValueError("Cross-encoder input exceeds local model window.")
        scores = [float(value) for value in self.model.predict(pairs)]
        if len(scores) != len(pairs) or not all(math.isfinite(value) for value in scores):
            raise ValueError("Invalid cross-encoder scores.")
        return scores

    def score(self, claim: str, statements: Sequence[str]) -> list[float]:
        return self.score_pairs([(claim, statement) for statement in statements])


def hard_gates_pass(claim: str, statement: str) -> bool:
    """Reuse strict repair guards and compare explicit condition payloads too.

    This intentionally under-recognizes grammatical equivalence; it is not an
    actor parser or an entailment model. Production guards are not changed.
    """
    def conditions(text: str) -> set[str]:
        return set(re.findall(
            r"\b(?:if|unless|except|only|before|after|with|without|until)\b[^,;.!?]*",
            text,
        ))
    return _hard_gates_match(claim, statement) and conditions(claim) == conditions(statement)


def _assess_claim(claim, evidence, scorer, threshold):
    candidates = [
        (_token_overlap(_claim_tokens(claim), _claim_tokens(statement)), statement, result.chunk_id)
        for result in evidence for statement in _split_claims(result.chunk.text)
    ]
    if not candidates:
        return ClaimAssessment(False, "insufficient_claim_support")
    overlap = max(row[0] for row in candidates)
    selected = [row for row in candidates if row[0] == overlap]
    path = "lexical"
    if overlap < 0.65:
        if scorer is None or threshold is None:
            return ClaimAssessment(False, "insufficient_claim_support")
        try:
            scores = list(scorer.score(claim, [row[1] for row in candidates]))
            if len(scores) != len(candidates) or not all(math.isfinite(value) for value in scores):
                raise ValueError("Invalid scores.")
        except Exception:
            return ClaimAssessment(False, "cross_encoder_unavailable")
        highest = max(scores)
        if highest < threshold:
            return ClaimAssessment(False, "insufficient_claim_support")
        selected = [row for row, value in zip(candidates, scores) if abs(value - highest) <= 1e-8]
        path = "cross_encoder"
    if not all(hard_gates_pass(claim, statement) for _, statement, _ in selected):
        return ClaimAssessment(False, "hard_gate_failure")
    return ClaimAssessment(True, "supported", tuple(sorted({row[2] for row in selected})), path)


def assess_cross_encoder_support(
    answer: str, cited_chunk_ids: Sequence[str], evidence: Sequence[RetrievalResult], *,
    question: str, catalog: DocumentAuthorityCatalog | None = None,
    scorer: CrossEncoderSupportScorer | None = None, threshold: float | None = None,
) -> GroundingAssessment:
    """Exercise candidate support with real authority, citation and per-claim gates.

    This is an evaluation entry point, not a production acceptance path. It returns
    the existing assessment model so bounded citation repair can consume its result.
    """
    if threshold is not None and not math.isfinite(threshold):
        raise ValueError("Cross-encoder threshold must be finite.")
    ids = set(cited_chunk_ids)
    if not ids <= {result.chunk_id for result in evidence}:
        return GroundingAssessment(False, "invalid_citation")
    catalog = catalog or DocumentAuthorityCatalog([result.chunk for result in evidence])
    authority = catalog.resolve(question, evidence)
    if authority.status == "conflict":
        return GroundingAssessment(False, "authority_conflict")
    allowed = select_repair_evidence(question, authority.evidence, catalog)
    if not ids <= {result.chunk_id for result in allowed}:
        return GroundingAssessment(False, "authority_excluded")
    conflict = analyze_conflicts(question, allowed, resolve_authority=False)
    if conflict and conflict.status == "conflict":
        return GroundingAssessment(False, "authority_conflict")
    claims = _split_claims(answer)
    if not claims:
        return GroundingAssessment(False, "empty_answer")
    cited = [result for result in allowed if result.chunk_id in ids]
    assessments = tuple(_assess_claim(claim, cited, scorer, threshold) for claim in claims)
    if all(item.supported for item in assessments):
        return GroundingAssessment(True, "supported", assessments)
    full = tuple(_assess_claim(claim, allowed, scorer, threshold) for claim in claims)
    repairable = all(item.supported for item in full)
    assessments = tuple(
        ClaimAssessment(False, "missing_citation_support", whole.supporting_chunk_ids)
        if not part.supported and whole.supported else part
        for part, whole in zip(assessments, full)
    )
    reason = "missing_citation_support" if repairable else next(item.reason for item in full if not item.supported)
    return GroundingAssessment(False, reason, assessments, repairable)
