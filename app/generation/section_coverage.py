"""Conservative section allocation cues, never factual support decisions."""
import re

from app.generation.table_projection import normalized_words


_CAVEAT = re.compile(r"^(?:however|except|unless|limitations?|caveat|subject to)\b", re.I)
_FOLLOWUP = re.compile(r"\b(?:returns?|follow[ -]?up|procedures?|process(?:es)?|interactions?|administration|document control)\b", re.I)
_PRIMARY = re.compile(r"\b(?:receive|receives|provides?|offers?|grants?|entitled|available|includes?|covers?|means?|defined as|consists of|refers to|submit|submits|carry over)\b", re.I)
_DETAIL = re.compile(r"\b(?:once|twice|frequency|caveats?|limitations?|follow[ -]?up|limited to|maximum frequency)\b|\b(?:at most|no more than|maximum of|capped at)\s+\d+\s+(?:claims?|requests?|times)\b", re.I)


def answer_role(unit):
    """A standalone cap/caveat is not the primary definition or entitlement.

    This only chooses a representative; conditions embedded in a full rule are
    never removed, and all selected source text still undergoes normal checks.
    """
    text = re.split(r"(?<=[.!?])\s+(?=[A-Z])", unit.text, maxsplit=1)[0]
    if _CAVEAT.search(text) or _DETAIL.search(text):
        return 2
    if unit.table or _PRIMARY.search(text) or re.search(r"\b(?:is|are)\s+(?:an?|the)\s+", text, re.I):
        return 0
    return 1


def direct_section(intent, members):
    """Require concept-specific answer sections, not every related follow-up topic.

    An unconstrained programme overview retains the existing overview behavior.
    No absolute relevance score is used as acceptance or factual support.
    """
    def concepts(words):
        return {word[:-1] if word.endswith("s") and not word.endswith("ss") else word
                for word in words if word not in {"give", "show", "tell", "available", "applicable", "provided", "offered"}}
    anchors = concepts(intent.anchors)
    heading = normalized_words(members[0].chunk.section_path[-1]) if members[0].chunk.section_path else ""
    followups = [concepts(normalized_words(match).split()) - {"up"} for match in _FOLLOWUP.findall(heading)]
    if followups and not any(signal <= anchors for signal in followups):
        return False
    if not anchors:
        return True
    title_match = bool(anchors.intersection(concepts(heading.split())))
    return any(answer_role(unit) == 0 and (title_match or
               anchors.intersection(concepts(normalized_words(unit.text).split()))) for unit in members)


def representative(members, by_id, rank, reserved, scores=None):
    """Prefer a primary answer over a standalone caveat; relevance remains primary
    among equivalent types. Original source order is the secondary signal.
    """
    def priority(identifier):
        unit = by_id[identifier]
        index = unit.chunk.metadata.get("chunk_index")
        index = index if isinstance(index, int) else min(unit.chunk.page_numbers, default=0)
        ordinal = re.search(r":s(\d+)$", identifier)
        return (answer_role(unit), identifier not in reserved,
                -scores[identifier] if scores is not None else rank[identifier], index,
                int(ordinal[1]) if ordinal else 0, rank[identifier], identifier)
    return min(members, key=priority)


def prerequisite_key(unit):
    """Normalize a few recognizable confirmation/action prerequisite grammars.

    Other rules use exact normalized text. Actors, qualifiers and values are
    retained; this is deliberately not a general semantic deduplicator.
    """
    text = normalized_words(unit.text)
    if re.search(r"\b(?:not|no|never|unless|except|unconfirmed)\b", text):
        return ("exact", text)
    patterns = (
        r"(?P<actor>.+?) (?:require|requires|need|needs) (?:(?P<qualifier>.+?) )?confirmation before (?P<action>.+)",
        r"(?P<actor>.+?) may (?P<action>.+?) only after being (?:(?P<qualifier>.+?) )?confirmed",
        r"only (?:(?P<qualifier>.+?) )?confirmed (?P<actor>\w+) (?:may|can) (?P<action>.+)",
        r"(?P<actor>.+?) (?:may|can) (?P<action>.+?) only if (?:they are |already )?(?:(?P<qualifier>.+?) )?confirmed",
        r"(?P<actor>.+?) (?:must be|are required to be) (?:(?P<qualifier>.+?) )?confirmed before (?P<action>.+)",
    )
    for pattern in patterns:
        match = re.fullmatch(pattern, text)
        if match:
            action = match["action"]
            action = re.sub(r"^application$", "apply", action)
            # Normalize only recognized action grammar, keeping its object and
            # every qualifier/condition. Do not stem arbitrary prerequisite text.
            forms = {"applying": "apply", "submitting": "submit", "participating": "participate",
                     "joining": "join", "registering": "register"}
            action = re.sub(r"^(?:applying|submitting|participating|joining|registering)\b",
                            lambda match: forms[match[0]], action)
            return ("confirmed_action", match["actor"], match["qualifier"] or "", action)
    return ("exact", normalized_words(unit.text))


def prerequisite_document(question, ranked, dominant):
    """Don't let a single corroborator displace a source with distinct own rules.

    Only a shared recognized prerequisite and a unique multi-rule source justify
    this preference. Otherwise the existing relative-rank dominance is retained.
    """
    from app.generation.intent import detect_query_intent
    from app.generation.coverage_planning import qualification_rule
    from app.generation.relevance import explicit_mismatch, question_components

    if dominant or not detect_query_intent(question).facets & {"eligibility", "conditions"}:
        return dominant
    documents = {}
    for _, unit in ranked:
        if qualification_rule(unit) and any(not explicit_mismatch(part, unit) for part in question_components(question)):
            document = unit.chunk.source_path or unit.chunk.source_filename
            documents.setdefault(document, set()).add(prerequisite_key(unit))
    if len(documents) < 2:
        return dominant
    ordered = sorted(documents, key=lambda key: (-len(documents[key]), key))
    primary = ordered[0]
    if len(documents[primary]) >= 3 and len(documents[primary]) > len(documents[ordered[1]]) and any(
            documents[primary] & keys for document, keys in documents.items() if document != primary):
        return primary
    return dominant


def deduplicate_prerequisites(question, ranked, dominant):
    """Prefer an identical recognizable prerequisite from the dominant source."""
    from app.generation.intent import detect_query_intent
    from app.generation.coverage_planning import qualification_rule

    if not dominant or not detect_query_intent(question).facets & {"eligibility", "conditions"}:
        return ranked
    own = {prerequisite_key(unit) for _, unit in ranked
           if (unit.chunk.source_path or unit.chunk.source_filename) == dominant and qualification_rule(unit)}
    return [(score, unit) for score, unit in ranked
            if (unit.chunk.source_path or unit.chunk.source_filename) == dominant
            or not qualification_rule(unit) or prerequisite_key(unit) not in own]
