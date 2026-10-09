"""Post-selection incompatibility vetoes, never positive relevance acceptance."""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from app.generation.evidence import EvidenceUnit
from app.generation.repair import _entity_tokens


_ROLES = r"employees?|staff|personnel|workers?|contractors?|interns?|trainees?|managers?|supervisors?|visitors?|vendors?|finance|payroll"
_QUESTION_ACTOR = re.compile(rf"\b(?:do|does|can|may|must|should|are|is|for)\s+(?:the\s+)?({_ROLES})\b")
_STATEMENT_ACTOR = re.compile(rf"^(?:the\s+)?({_ROLES})\b")
_APPROVAL = re.compile(r"\b(with|without)\s+(?:\w+\s+){0,2}(approval|authorization|receipts?)\b")

# Generic policy vocabulary cannot identify a topic on its own. No domain/topic
# dictionary: unfamiliar syntax or a complex object abstains rather than guessing.
_TOPIC_GENERIC = frozenset("a an the company employee policy benefit allowance coverage condition "
                          "version rule package current previous many available provide provided".split())
_TOPIC_GRAMMAR = frozenset("and or of for to from in on at with without if unless not "
                          "what which who when where why how is are was were do does can may".split())
_TOPIC_FORMS = (
    r"^(?:what|which)\s+(.+?)\s+(?:is|are|was|were)\b",
    r"^(?:is|are)\s+(.+?)\s+(?:allowed|permitted|available|provided)\b",
    r"\b(?:provide|offer|include|receive|bring)\s+(.+?)(?=\s+(?:to|for|in|at|under)\b|[?.!]|$)",
    r"^(?:describe|explain|list|summarize)\s+(.+?)(?=\s+(?:available|provided)\b|[?.!]|$)",
    r"\b(?:eligible|qualify|qualifies)\s+for\s+(.+?)(?=[?.!]|$)",
)


def _topic_words(text):
    words = re.findall(r"[^\W\d_]+", unicodedata.normalize("NFKC", text).casefold())
    def singular(word):
        if len(word) > 4 and word.endswith("ies"):
            return word[:-3] + "y"
        if word.endswith(("sses", "shes", "ches", "xes")):
            return word[:-2]
        if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")) and word not in {"does", "this", "was"}:
            return word[:-1]
        return word
    return tuple(singular(word) for word in words)


def requested_topic_anchors(question: str) -> tuple[tuple[str, ...], ...]:
    """Recognize one short explicit object; ambiguous/compound questions abstain."""
    question = unicodedata.normalize("NFKC", question).casefold().strip()
    if re.search(r"[,;]|\b(?:and|or)\b", question):
        return ()

    def anchor(phrase, *, allow_single=False):
        words = _topic_words(phrase)
        if any(word in _TOPIC_GRAMMAR for word in words):
            return ()
        distinctive = tuple(word for word in words if word not in _TOPIC_GENERIC)
        qualified = (allow_single or len(distinctive) > 1
                     or any(word in _TOPIC_GENERIC - {"a", "an", "the"} for word in words))
        if qualified and 1 <= len(distinctive) <= 3 and all(re.fullmatch(r"[a-z]+", word) for word in distinctive):
            return (distinctive,)
        return ()

    recipient = rf"(?:the\s+)?(?:{_ROLES})(?:'s|s')?"
    object_forms = (
        rf"\bproviding\s+{recipient}\s+with\s+(.+?)(?=[?.!]|$)",
        rf"\breimburse\s+(?:{recipient}\s+)?(.+?)(?=[?.!]|$)",
        rf"\bpay\s+for\s+(?:{recipient}\s+)?(.+?)(?=[?.!]|$)",
        r"^what\s+(.+?)\s+(?:does|do)\s+(?:the\s+)?[^\s?]+\s+(?:provide|offer|reimburse)\b",
        r"\bpolicy\s+for\s+[a-z]+ing\s+(.+?)(?=\s+(?:into|in|on|at|to|from|with|without|under)\b|[?.!]|$)",
    )
    for form in object_forms:
        if match := re.search(form, question):
            return anchor(match.group(1), allow_single=True)

    for form in _TOPIC_FORMS:
        match = re.search(form, question)
        if match:
            return anchor(match.group(1))
    return ()


@dataclass(frozen=True)
class TopicAlignmentDiagnostic:
    result: bool | None
    reason: str
    matched_tokens: tuple[str, ...] = ()


def topic_alignment_diagnostic(question: str, units: Sequence[EvidenceUnit]) -> TopicAlignmentDiagnostic:
    """Explain the shared negative guard without changing its boolean contract.

    Inspect only supplied units and their headings/titles, never unselected chunk
    text or filesystem directories. Both coverage planning and selection use this.
    """
    anchors = requested_topic_anchors(question)
    if not anchors:
        return TopicAlignmentDiagnostic(None, "topic extraction abstained")
    anchor = anchors[0]
    anchor_tokens = set(anchor)
    for unit in units:
        chunk = unit.chunk
        title_context = [chunk.source_filename]
        for metadata in (chunk.metadata, chunk.metadata.get("document_metadata", {})):
            if isinstance(metadata, dict):
                title_context.extend(value for key in ("document_name", "document_title", "source_title", "title")
                                     if isinstance(value := metadata.get(key), str))
        title_tokens = set(_topic_words(" ".join(title_context)))
        section_tokens = set(_topic_words(" ".join(chunk.section_path)))
        exact_tokens = title_tokens | section_tokens | set(_topic_words(unit.text))
        if anchor_tokens <= exact_tokens:
            return TopicAlignmentDiagnostic(True, "exact anchor match", anchor)
        if len(anchor) < 2:
            continue
        structural_matches = tuple(token for token in anchor if token in title_tokens | section_tokens)
        if len(structural_matches) >= 2:
            return TopicAlignmentDiagnostic(True, "structural partial anchor match", structural_matches)
        if (len(anchor) == 2 and len(structural_matches) == 1
                and structural_matches[0] in title_tokens and structural_matches[0] in section_tokens):
            return TopicAlignmentDiagnostic(True, "structural partial anchor match", structural_matches)
    return TopicAlignmentDiagnostic(False, "topic anchor absent from evidence context")


def topic_alignment(question: str, units: Sequence[EvidenceUnit]) -> bool | None:
    """Shared veto result; True means compatible, not proof of answerability."""
    return topic_alignment_diagnostic(question, units).result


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
    return (all(any(not explicit_mismatch(part, unit) for part in components) for unit in selected)
            and topic_alignment(question, selected) is not False)
