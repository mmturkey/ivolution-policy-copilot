"""Retry eligibility and coverage guards, never a final support decision."""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from app.generation.authority import DocumentAuthorityCatalog
from app.generation.grounding import (
    GroundingAssessment, NEGATION_PATTERN, _claim_tokens, _diagnostic_date_unit_match,
    _numbers, _split_claims, _token_overlap, _values_match,
)
from app.retrieval.models import RetrievalResult


# A number, unit, actor, generic action or broad modifier alone is not a rule anchor.
NON_ANCHORS = {
    "annual", "yearly", "staff", "personnel", "workers", "people", "finance", "payroll", "hr",
    "receive", "obtain", "gain", "get", "work", "rule", "rules", "allowed", "required",
    "usd", "eur", "egp", "nm", "mm", "cm", "kg", "hours", "hour", "day", "minutes", "minute",
}
ACTOR_VERB = re.compile(r"\b(?:receive[sd]?|obtain[sd]?|gain[sd]?|get[st]?|work[sd]?|review[sd]?|approve[sd]?|grant[sd]?|require[sd]?|submit[st]?|send[st]?|can|may|must|shall|should|is|are)\b")
QUALIFIERS = re.compile(r"\b(?:if|unless|except|only|before|after|with|without|until|may|must|can|cannot|shall)\b")
OBSOLETE_MARKER = re.compile(r"\b(?:superseded|obsolete|deprecated|archived)\b", re.IGNORECASE)
INFLECTIONS = {
    "requests": "request", "allowances": "allowance", "entitlements": "entitlement",
    "supervisors": "supervisor", "managers": "manager", "policies": "policy",
    "vacations": "vacation", "reviews": "review", "reviewed": "review",
}
PREDICATES = {
    **dict.fromkeys(("receive", "receives", "received", "obtain", "obtains", "obtained", "get", "gets", "gain", "gains"), "receipt"),
    **dict.fromkeys(("work", "works", "worked"), "work"),
    **dict.fromkeys(("review", "reviews", "reviewed"), "review"),
    **dict.fromkeys(("approve", "approves", "approved"), "approve"),
    **dict.fromkeys(("grant", "grants", "granted"), "grant"),
}


def select_repair_evidence(question: str, evidence: Sequence[RetrievalResult], catalog: DocumentAuthorityCatalog) -> list[RetrievalResult]:
    """Do not retry from a lone obsolete marker without a positive authority decision."""
    selected = []
    for result in evidence:
        if OBSOLETE_MARKER.search(result.chunk.source_filename.replace("_", " ")):
            proof = catalog.resolve(question, [result])
            if proof.status != "selected" or result.chunk_id not in {item.chunk_id for item in proof.evidence}:
                continue
        selected.append(result)
    return selected


@dataclass(frozen=True)
class RepairPlan:
    repair_type: str = "none"
    reason: str = "not_eligible"
    candidate_chunk_ids: tuple[tuple[str, ...], ...] = ()

    @property
    def eligible(self) -> bool:
        return self.repair_type != "none"


def _anchors(text: str) -> set[str]:
    # Repair-only normalization; never modify the final verifier's token rules.
    text = text.lower()
    text = re.sub(r"\bcarry[-_ ]over\b", "carryover", text)
    text = re.sub(r"(?<=[a-z])[-_](?=[a-z])", " ", text)
    tokens = {INFLECTIONS.get(token, token) for token in _claim_tokens(text)}
    return {token for token in tokens if token.isalpha() and token not in NON_ANCHORS and token != "policy"}


def _meaning_anchors(text: str) -> set[str]:
    # Scoped terminology equivalence, not an unrestricted synonym dictionary.
    text = re.sub(r"(?<=[a-z])[-_](?=[a-z])", " ", text.lower())
    text = re.sub(r"\b(annual|yearly)\s+vacations?\b", r"\1 leave", text)
    return _anchors(text)


def _entity_tokens(text: str) -> set[str]:
    return {token for token in _claim_tokens(text) if not token.isalpha() and any(c.isalpha() for c in token)}


def _same_predicate(left: str, right: str) -> bool:
    def predicate(text):
        return next((PREDICATES[word] for word in re.findall(r"\b[a-z]+\b", text) if word in PREDICATES), None)
    a, b = predicate(left), predicate(right)
    return a is None or b is None or a == b


def _actor(text: str) -> str | None:
    verb = ACTOR_VERB.search(text)
    if verb is None or verb.start() == 0:
        return None
    subject = re.sub(r"^(?:the|a|an)\s+", "", text[:verb.start()].strip())
    if subject in {"staff", "employees", "employee", "personnel", "workers"}:
        return "employees"
    return " ".join(INFLECTIONS.get(word, word) for word in subject.split())


def _same_actor(left: str, right: str) -> bool:
    a, b = _actor(left), _actor(right)
    return a is None or b is None or a == b


def _hard_gates_match(claim: str, statement: str) -> bool:
    return (
        bool(NEGATION_PATTERN.search(claim)) == bool(NEGATION_PATTERN.search(statement))
        and _numbers(claim) <= _numbers(statement)
        and _diagnostic_date_unit_match(claim, statement)
        and _values_match(claim, statement)
        and _same_actor(claim, statement)
        and _same_predicate(claim, statement)
        and set(QUALIFIERS.findall(claim)) == set(QUALIFIERS.findall(statement))
        and _entity_tokens(claim) <= _entity_tokens(statement)
    )


def plan_repair(answer: str, evidence: Sequence[RetrievalResult], assessment: GroundingAssessment) -> RepairPlan:
    """A candidate permits one attempt; it does not make the original claim true."""
    if assessment.supported:
        return RepairPlan(reason="already_supported")
    if assessment.repairable:
        return RepairPlan("citation", "missing_citation_support")
    if assessment.reason != "insufficient_claim_support":
        return RepairPlan(reason="hard_gate_failure" if assessment.reason in {"numeric_mismatch", "polarity_mismatch"} else "no_candidate")
    claims = _split_claims(answer)
    if not claims or not evidence:
        return RepairPlan(reason="no_candidate")
    candidates_by_claim = []
    used_fallback = False
    for claim in claims:
        # Use answer text, not filenames/section labels or authority-only metadata.
        candidates = [(_token_overlap(_claim_tokens(claim), _claim_tokens(statement)), statement, result.chunk_id)
                      for result in evidence for statement in _split_claims(result.chunk.text)]
        if not candidates:
            return RepairPlan(reason="no_candidate")
        best_score = max(candidate[0] for candidate in candidates)
        # Zero shared tokens is no identified candidate, even in a one-statement corpus.
        if best_score == 0:
            return RepairPlan(reason="no_candidate")
        best = [candidate for candidate in candidates if candidate[0] == best_score]
        anchors = _anchors(claim)
        anchor_best = [candidate for candidate in best if anchors and anchors <= _anchors(candidate[1])]
        if anchor_best:
            selected = anchor_best
            if any(not _hard_gates_match(claim, statement) for _, statement, _ in selected):
                return RepairPlan(reason="hard_gate_failure")
            if len({statement for _, statement, _ in selected}) != 1:
                return RepairPlan(reason="ambiguous_candidate")
        else:
            if any(not _hard_gates_match(claim, statement) for _, statement, _ in best):
                return RepairPlan(reason="hard_gate_failure")
            # A partly matched rule with an unexplained extra word is not anchor-free.
            # In particular, 'leave payouts' must not be rewritten into 'leave'.
            if anchors and any(anchors & _anchors(statement) for _, statement, _ in best):
                return RepairPlan(reason="no_candidate")
            plausible = [candidate for candidate in candidates if candidate[0] > 0 and _hard_gates_match(claim, candidate[1])]
            if len(plausible) != 1:
                return RepairPlan(reason="ambiguous_candidate")
            selected = plausible
            used_fallback = True
        candidates_by_claim.append(tuple(sorted({chunk_id for _, _, chunk_id in selected})))
    reason = "unique_candidate_fallback" if used_fallback else "anchor_match"
    return RepairPlan("rewrite", reason, tuple(candidates_by_claim))


def rewrite_preserves_coverage(original: str, repaired: str, plan: RepairPlan, final: GroundingAssessment) -> bool:
    """Require one-to-one claim coverage, same values/polarity and original candidates."""
    if plan.repair_type == "citation":
        return original.strip() == repaired.strip()
    old_claims, new_claims = _split_claims(original), _split_claims(repaired)
    if not final.supported or len(old_claims) != len(new_claims) or len(old_claims) != len(final.claims) or len(old_claims) != len(plan.candidate_chunk_ids):
        return False
    # Keep order so a lost claim cannot be replaced by repeating another valid claim.
    for old, new, ids, claim in zip(old_claims, new_claims, plan.candidate_chunk_ids, final.claims):
        if not (set(ids) & set(claim.supporting_chunk_ids) and _meaning_anchors(old) == _meaning_anchors(new)):
            return False
        if bool(NEGATION_PATTERN.search(old)) != bool(NEGATION_PATTERN.search(new)):
            return False
        if not (_values_match(old, new) and _values_match(new, old) and _same_actor(old, new) and _same_predicate(old, new)):
            return False
        if set(QUALIFIERS.findall(old)) != set(QUALIFIERS.findall(new)):
            return False
        if _entity_tokens(old) != _entity_tokens(new):
            return False
    return True
