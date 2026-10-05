"""Post-selection incompatibility vetoes, never positive relevance acceptance."""
from __future__ import annotations

import re
from collections.abc import Sequence

from app.generation.evidence import EvidenceUnit
from app.generation.repair import _entity_tokens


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


def explicit_mismatch(question: str, unit: EvidenceUnit) -> bool:
    """Bounded contradiction checks, not an unrestricted question/condition parser."""
    question, statement = question.lower(), unit.text.lower()
    requested_ids, source_ids = _entity_tokens(question), _entity_tokens(statement)
    # Missing repetition is not a contradiction: complementary units often omit IDs.
    if requested_ids and source_ids and requested_ids.isdisjoint(source_ids):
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


def selection_is_relevant(
    question: str,
    selected: Sequence[EvidenceUnit],
    available: Sequence[EvidenceUnit],
) -> bool:
    """Return false only for invalid membership or explicit incompatibility.

    True means no veto was found, NOT proof of relevance. The upstream selector
    and explicit LLM choice remain responsible for positive responsiveness.
    A complementary unit may be compatible with any requested component.
    """
    if not selected or not available:
        return False
    by_id = {unit.unit_id: unit for unit in available}
    if any(by_id.get(unit.unit_id) != unit for unit in selected):
        return False
    components = question_components(question)
    return all(any(not explicit_mismatch(part, unit) for part in components) for unit in selected)
