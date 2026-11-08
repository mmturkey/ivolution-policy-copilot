"""Deterministic selection/focus hints, never authority or support decisions."""
from dataclasses import dataclass
import re


FACET_PATTERNS = {
    "eligibility": r"\b(?:eligib\w*|qualif\w*|entitled|requirements?)\b|\bwho\s+(?:can|may)\s+(?:apply|participate|join)\b",
    "conditions": r"\b(?:conditions?|if|unless|except\w*|only|provided|subject to)\b",
    "timing": r"\b(?:when|timing|before|after|until|within|deadline|due|schedule|dates?)\b",
    "payment": r"\b(?:pay|paid|payment\w*|payable|payout\w*|disburs\w*)\b",
    "classification": r"\b(?:class(?:ification|ify|ified|ifying)?|categor\w*|types?|tiers?|grades?|levels?|bands?|ratings?)\b",
}
FOCUS_STOPWORDS = frozenset("a an the what which who when where how why is are do does can may must "
                          "and or of for to in on with from all overview list summarize summary explain "
                          "describe outline rules policy policies programme program current previous old "
                          "version versions compare comparison between versus vs changed changes".split())


@dataclass(frozen=True)
class QueryIntent:
    broad: bool
    facets: frozenset[str]
    comparison: bool
    historical: bool
    table: bool
    anchors: frozenset[str]


def detect_query_intent(question: str) -> QueryIntent:
    text = question.casefold()
    # "In a row" describes consecutive events, not a request for table rows.
    # Keep other explicit table cues, including a separate row reference.
    table_text = re.sub(r"\bin a row\b", "", text)
    version_terms = bool(re.search(r"\b(?:versions?|current|previous|prior|old|superseded|obsolete|historical)\b", text))
    explicit_comparison = bool(re.search(r"\b(?:compared?|comparison|differences?|differ|versus|vs)\b|\bchanged?\s+(?:from|since|between)\b", text))
    comparison = explicit_comparison and (version_terms or len(set(re.findall(r"\b20\d{2}\b", text))) > 1)
    facets = frozenset(name for name, pattern in FACET_PATTERNS.items() if re.search(pattern, text))
    broad = is_broad_question(text, comparison=comparison)
    return QueryIntent(
        broad=broad, facets=facets, comparison=comparison,
        historical=bool(re.search(r"\b(?:historical|previous|old|superseded|obsolete|as of|in 20\d{2})\b", text)),
        table="classification" in facets or bool(re.search(r"\b(?:table|columns?|rows?)\b", table_text)),
        anchors=frozenset(word for word in re.findall(r"[^\W\d_]+", text)
                          if len(word) > 2 and word not in FOCUS_STOPWORDS),
    )


def evidence_facets(text: str) -> frozenset[str]:
    return frozenset(name for name, pattern in FACET_PATTERNS.items()
                     if re.search(pattern, text, re.IGNORECASE))


def is_broad_question(text: str, *, comparison: bool = False) -> bool:
    """Open set requests, not scalar/count/time or explicitly named-member queries."""
    text = text.casefold().strip()
    scalar = bool(re.search(r"^\s*(?:how (?:many|much|long)|when|what (?:is|was) (?:the |a )?(?:limit|amount|rate|duration|deadline|date|value)\b)", text))
    if scalar:
        return False
    if re.search(r"\b(?:overview|list|summari[sz]e|summary|outline|describe|explain|all)\b", text):
        return True
    # 'What ... is available/applies?' asks for an open set, including singular
    # mass nouns, unless a scalar or a named/ordinal member narrows it.
    specific = bool(re.search(r"\b(?:limit|amount|rate|duration|deadline|date|value|number|first|second|third|specific|particular)\b", text)
                    or re.search(r"\b(?:for|of|to|under|at)\s+(?:the\s+)?(?:category|class|tier|level|option|grade|band)\s+\S+", text)
                    or re.search(r"\b(?:for|of|to|under|at)\s+(?:the\s+)?\S+\s+(?:category|class|tier|level|option|grade|band)\b", text)
                    or re.search(r"\b(?:category|class|tier|level|option|grade|band)\s+\d+\b", text)
                    or re.search(r"\b[A-Z]{1,5}[-_]?\d+\b", text, re.I))
    open_set = bool(re.search(r"^what\b.+\b(?:is|are|was|were)\s+(?:(?:currently|generally|still)\s+)?(?:available|applicable|provided|offered)\b", text)
                    or re.search(r"^what\b.+\b(?:apply|applies)\b", text)
                    or re.search(r"^what\b.+\b(?:does|do)\b.+\b(?:provide|offer|include|allow)\b", text)
                    or re.search(r"^what (?:are|were)\b.*\b(?:rules|requirements|benefits|steps|options|categories)\b", text))
    definition = bool(re.search(r"\b(?:mean|means|meaning|definition)\b", text))
    if open_set and not specific and not definition:
        return True
    # A whole-document version comparison is broad; a named field is not.
    comparison_scalar = bool(re.search(r"\b(?:limit|amounts?|rates?|duration|deadline|entitlement|procedure|carry[ -]over|timing|classification)\b", text))
    return comparison and not comparison_scalar and bool(re.search(r"\b(?:policy|policies|versions?|changed|changes|differences?)\b", text))
