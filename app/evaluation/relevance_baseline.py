"""Frozen lead-rank/abstention baseline B. Evaluation only, never production."""
from __future__ import annotations

import math
import re
from collections.abc import Sequence

from app.generation.evidence import EvidenceUnit
from app.generation.repair import _entity_tokens
from app.retrieval.rerank import PairScoringModel


ABSTENTION_COMPARATOR = "The requested information is not provided in this document."
_ROLES = r"employees?|staff|personnel|workers?|contractors?|interns?|trainees?|managers?|supervisors?|visitors?|vendors?|finance|payroll"
_QUESTION_ACTOR = re.compile(rf"\b(?:do|does|can|may|must|should|are|is|for)\s+(?:the\s+)?({_ROLES})\b")
_STATEMENT_ACTOR = re.compile(rf"^(?:the\s+)?({_ROLES})\b")
_APPROVAL = re.compile(r"\b(with|without)\s+(?:\w+\s+){0,2}(approval|authorization|receipts?)\b")


def question_components(question: str) -> tuple[str, ...]:
    """Split explicit interrogative clauses, not arbitrary conjunctions in rules."""
    parts = re.split(r"[?;]+|\band\s+(?=(?:who|what|which|where|when|how|whether|can|do|does|is|are)\b)",
                     question, flags=re.IGNORECASE)
    parts = tuple(part.strip() for part in parts if part.strip())
    return parts if 1 <= len(parts) <= 8 else (question,)


def _role(match: re.Match | None) -> str | None:
    if match is None:
        return None
    role = match.group(1).rstrip("s")
    return "employee" if role in {"staff", "personnel", "worker", "employee"} else role


def legacy_explicit_mismatch(question: str, unit: EvidenceUnit) -> bool:
    """Bounded contradiction checks, not an unrestricted question/condition parser."""
    question, statement = question.lower(), unit.text.lower()
    if not _entity_tokens(question) <= _entity_tokens(statement):
        return True
    actor = _role(_QUESTION_ACTOR.search(question))
    source_actor = _role(_STATEMENT_ACTOR.search(statement))
    if actor and source_actor and actor != source_actor:
        return True
    for query_form, query_object in _APPROVAL.findall(question):
        if any(query_object.rstrip("s") == obj.rstrip("s") and query_form != form
               for form, obj in _APPROVAL.findall(statement)):
            return True
    # These are explicit contrasted scopes, not inferred eligibility or policy facts.
    for left, right, noun in (("personal", "business", "travel"), ("domestic", "international", "travel")):
        for requested, other in ((left, right), (right, left)):
            if re.search(rf"\b{requested}\s+{noun}\b", question) and re.search(rf"\b{other}\s+{noun}\b", statement) and not re.search(rf"\b{requested}\s+{noun}\b", statement):
                return True
    # A yes/no question may legitimately be answered by a negated rule. Only a
    # request for prohibited activities conflicts with an explicitly allowed rule.
    if re.search(r"\b(?:which|what)\b.*\b(?:prohibited|forbidden)\b", question):
        if re.search(r"\b(?:allowed|permitted)\b", statement) and not re.search(r"\b(?:not|never|prohibited|forbidden)\b", statement):
            return True
    return False


def lead_rank_guard(
    question: str,
    selected: Sequence[EvidenceUnit],
    available: Sequence[EvidenceUnit],
    scoring_model: PairScoringModel,
) -> bool:
    """Each chosen unit must lead a component ranking and beat abstention.

    Scores determine order only. There is no absolute cutoff or entailment claim.
    All-negative pools can still be misranked; the LLM must independently choose
    or refuse, and factual verification remains mandatory after this check.
    """
    if not selected or not available:
        return False
    by_id = {unit.unit_id: unit for unit in available}
    if any(by_id.get(unit.unit_id) != unit for unit in selected):
        return False
    components = question_components(question)
    texts = [" > ".join(unit.chunk.section_path) + "\n" + unit.text for unit in available]
    pairs = [(part, text) for part in components for text in [*texts, ABSTENTION_COMPARATOR]]
    encoder = getattr(scoring_model, "_model", None)
    if encoder is not None:
        encoded = encoder.tokenizer([q for q, _ in pairs], [s for _, s in pairs],
                                    padding=False, truncation=False, verbose=False)
        limit = encoder.max_length or encoder.tokenizer.model_max_length
        if any(len(ids) > limit for ids in encoded["input_ids"]):
            raise ValueError("Relevance comparison exceeds model context.")
    scores = [float(score) for score in scoring_model.predict(pairs)]
    if len(scores) != len(pairs) or not all(math.isfinite(score) for score in scores):
        raise ValueError("Invalid relevance comparison scores.")
    responsive = set()
    width = len(available) + 1
    for index, part in enumerate(components):
        row = scores[index * width:(index + 1) * width]
        best = max(row[:-1])
        for unit, score in zip(available, row[:-1]):
            if score == best and score > row[-1] and not legacy_explicit_mismatch(part, unit):
                responsive.add(unit.unit_id)
    return all(unit.unit_id in responsive for unit in selected)
