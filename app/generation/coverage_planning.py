"""Candidate-level allocation before E1-E6; no new model or support threshold."""
from collections import defaultdict
from dataclasses import replace
import re
import unicodedata

from app.generation.coverage import CoverageDecision, CoverageGroup, CoveragePlan, _section, classification_table_key, comparison_groups, derive_coverage_groups
from app.generation.section_coverage import answer_role, direct_section, representative, prerequisite_key
from app.generation.intent import detect_query_intent, evidence_facets
from app.generation.table_projection import column_semantics, normalized_words, requested_columns, requests_row_requirements


_ADMIN = r"\b(?:tax treatment|taxable|withholding|accounting|bookkeeping)\b"
_QUALIFICATION = r"\b(?:eligib\w*|qualif\w*|prerequisites?|apply|applying|application|participat\w*|join|applicants?|candidates?)\b"
_PREREQUISITE = r"\b(?:must|requires?|required|needs?|only|unless|provided|subject to|at least|no more than)\b"


def version_history_requested(question):
    return bool(re.search(r"\b(?:version history|revision history|supersession history|effective dates|when.*(?:superseded|replaced))\b", question, re.I))


def business_rule_text(text):
    """Ignore only explicit document-control context for difference allocation."""
    labels = r"(?:document(?: name| id| identifier| owner| control| version| revision| effective date| status)?|doc id|policy id|owner|version|revision|effective(?: date)?|approved by|reviewed by|controlled by|superseded by)"
    control = r"(?:(?:this|the) (?:policy|document)\s+)?(?:supersedes|replaces|is superseded by|is (?:owned|controlled|approved|managed) by)\b"
    rule_language = r"\b(?:must|shall|required|require|requires|may|can|cannot|receive|receives|entitled|eligible|qualified|approve|approves|submit|submits|provides?|grants?|allows?|permits?|prohibits?|unless|except|only|provided)\b"

    def control_only(fragment):
        fragment = fragment.strip(" .")
        if not fragment or re.search(rule_language, fragment, re.I):
            return False
        return bool(re.match(labels + r"\s*:", fragment, re.I) or re.match(control, fragment, re.I) or
                    re.fullmatch(r"(?:version|revision)\s+v?\d+(?:\.\d+)*(?:\s+is\s+superseded)?", fragment, re.I) or
                    re.fullmatch(r"(?:effective(?: date)?|revision date)\s+\d{4}-\d{1,2}-\d{1,2}", fragment, re.I) or
                    re.match(r"(?:document (?:id|identifier|owner|control)|owner)\s+", fragment, re.I) or
                    re.fullmatch(r"superseded", fragment, re.I))

    def control_annotation(match):
        fragments = [part.strip() for part in re.split(r"[;/]", match[1]) if part.strip()]
        return " " if fragments and all(control_only(part) for part in fragments) else match[0]

    # This is a materiality view only. Inline control annotations must not create
    # business differences; mixed rule/control annotations remain intact.
    text = re.sub(r"\(([^()]*)\)", control_annotation, text)
    parts = []
    for part in re.split(r"(?<=[.!?])\s+|[\r\n]+|;\s*", text):
        part = part.strip()
        if not part:
            continue
        # Only labelled or explicit document-control clauses are stripped. A
        # control-looking line that also contains a business obligation stays.
        administrative = bool(re.match(labels + r"\s*:", part, re.I) or
                              re.match(control, part, re.I) or
                              re.fullmatch(r"version\s+v?\d+(?:\.\d+)*\s+is\s+superseded[.!]?", part, re.I))
        if administrative and not re.search(rule_language, part, re.I):
            continue
        trailing = re.search(r"\s+(?:and|which)\s+" + control + r".*$", part, re.I)
        if trailing and not re.search(rule_language, trailing[0], re.I):
            part = part[:trailing.start()]
        suffix = re.search(r"(?:\s+-\s+|,\s+)(.+)$", part)
        if suffix and control_only(suffix[1]):
            part = part[:suffix.start()]
        parts.append(part)
    return " ".join(parts)


def qualification_rule(unit):
    """Rule language plus context, independent of an exact heading vocabulary."""
    text = unit.text
    section = " ".join(unit.chunk.section_path)
    explicit = bool(re.search(_QUALIFICATION, text, re.I))
    if re.search(_ADMIN, text, re.I) and not explicit:
        return False
    prerequisite = bool(re.search(_PREREQUISITE, text, re.I))
    assertion = bool(re.search(r"\b(?:is|are|remain|become)\s+(?:not\s+)?(?:eligible|qualified)\b|\b(?:qualify|qualifies)\s+(?:for|to)\b", text, re.I))
    conditional_application = explicit and bool(re.search(r"\b(?:apply|participat\w*|join)\b", text, re.I)) and bool(re.search(r"\b(?:after|before|until|if)\b", text, re.I))
    status_requirement = prerequisite and bool(re.search(r"\b(?:confirmation|confirmed|status)\b", text, re.I))
    return assertion or conditional_application or status_requirement or prerequisite and bool(explicit or
        re.search(r"\b(?:employees?|workers?|staff|participants?|members?|trainees?|interns?|users?)\b", text, re.I)
        or evidence_facets(section) & {"eligibility", "conditions"})


def suppress_redundant_fragments(question, units):
    """Drop only matching excluded-cell fragments, or unrequested admin details.

    Raw chunks are untouched. Matching is limited to the chunk containing the
    projected table and preserves qualified prose and retained-cell collisions.
    """
    ignored, retained = defaultdict(set), defaultdict(set)
    for unit in units:
        view = unit.table or {}
        original = view.get("original_row_record")
        if not original or not view.get("projected_fields"):
            continue
        key_value = next(iter(view["row_key"].values()))
        for header, value in original.items():
            forms = {normalized_words(value), normalized_words(f"{header} {value}"),
                     normalized_words(f"{header} is {value}"), normalized_words(f"{key_value} {header} {value}")}
            target = retained if header in view["headers"] else ignored
            target[unit.chunk.chunk_id].update(form for form in forms if form)
    intent = detect_query_intent(question)
    eligibility = bool(intent.facets & {"eligibility", "conditions"})
    admin_requested = bool(re.search(_ADMIN + r"|\btax\b", question, re.I))
    result = []
    for unit in units:
        if intent.comparison and not version_history_requested(question) and not unit.table and not business_rule_text(unit.text):
            continue
        if unit.table:
            result.append(unit)
            continue
        fingerprint = normalized_words(unit.text)
        if fingerprint in ignored[unit.chunk.chunk_id] - retained[unit.chunk.chunk_id] and not re.search(_PREREQUISITE, unit.text, re.I):
            continue
        if eligibility and not admin_requested and re.search(_ADMIN, unit.text, re.I) and not qualification_rule(unit):
            continue
        result.append(unit)
    return result


def difference_bearing(group, by_id, *, include_version_context=False):
    """Normalized source-content difference, not semantic equivalence/entailment."""
    contents = []
    for identifier in group.unit_ids:
        unit = by_id[identifier]
        text = unit.text
        # A repeated section label is formatting, not a changed policy value.
        if unit.chunk.section_path:
            label, separator, body = text.partition(":")
            if separator and normalized_words(label) == normalized_words(unit.chunk.section_path[-1]):
                text = body
        if unit.table:
            record = unit.table["row_records"][0]
            controls = {"document version", "document revision", "revision number", "document effective date", "document owner"}
            text = "; ".join(f"{header} = {value}" for header, value in record.items()
                             if normalized_words(header) not in controls)
        elif not include_version_context:
            text = business_rule_text(text)
        # Preserve mathematical direction, signed values and percent units; a
        # formatting-only comparison must not hide a changed rule or scalar.
        text = unicodedata.normalize("NFKC", text).casefold()
        contents.append(tuple(re.findall(r"\d+(?:[.,]\d+)*|[^\W\d_]+|>=|<=|!=|[<>=%+\-\u2212]", text)))
    return len(set(contents)) > 1


def plan_candidate_coverage(question, ranked, *, dominant, max_statements, max_chars, optional_groups=(), scoring_model=None):
    """Create the canonical CoveragePlan before packing; finalize required once."""
    from app.generation.relevance import explicit_mismatch, question_components, topic_alignment

    units = [unit for _, unit in ranked]
    intent = detect_query_intent(question)
    if not units:
        return CoveragePlan(tuple(optional_groups), intent)
    def compatible(unit):
        return any(not explicit_mismatch(part, unit) for part in question_components(question))
    by_id = {unit.unit_id: unit for unit in units}
    rank = {unit.unit_id: index for index, unit in enumerate(units)}
    scores = {unit.unit_id: score for score, unit in ranked}
    primary = dominant or (units[0].chunk.source_path or units[0].chunk.source_filename)
    groups = list(derive_coverage_groups(question, units))
    if intent.comparison:
        groups = list(comparison_groups(units))
        valid = [group for group in groups if group.complete]
        strongest = min(valid, key=lambda group: min(rank[key] for key in group.unit_ids)) if valid else None
        primary_family = by_id[strongest.unit_ids[0]].chunk.metadata["comparison_family"] if strongest else None
        planned = []
        for group in groups:
            relevant_family = by_id[group.unit_ids[0]].chunk.metadata["comparison_family"] == primary_family
            history = version_history_requested(question)
            different = group.complete and difference_bearing(group, by_id, include_version_context=history)
            required = intent.broad and relevant_family and different
            reason = "broad_supported_difference" if required else "optional_comparison_facet"
            if not relevant_family:
                reason = "unrequested_comparison_family"
            elif not different:
                reason = "equivalent_or_unvalidated_comparison_facet"
            planned.append(replace(group, required=required, reason=reason))
        groups = planned
    else:
        # Candidate groups exist before packing. Broad sections are restricted to
        # the strongest subject; focused prerequisites can span its headings.
        groups = [replace(group, required=group.required and (group.kind != "sibling_section" or
                          (by_id[group.unit_ids[0]].chunk.source_path or by_id[group.unit_ids[0]].chunk.source_filename) == primary),
                          reason="candidate_coverage") for group in groups]
        if intent.broad:
            groups = [group for group in groups if group.kind != "sibling_section"]
            sections = defaultdict(list)
            documents = {unit.chunk.source_path or unit.chunk.source_filename for unit in units}
            primary_anchors = set()
            for unit in units:
                document = unit.chunk.source_path or unit.chunk.source_filename
                if document == primary:
                    primary_anchors.update(intent.anchors.intersection(normalized_words(" ".join(unit.chunk.section_path) + " " + unit.text).split()))
                if compatible(unit):
                    sections[(document, _section(unit))].append(unit)
            for (document, section), members in sections.items():
                relevant = document == primary and (dominant is not None or len(documents) == 1)
                section_anchors = intent.anchors.intersection(" ".join(section).split())
                relevant |= bool(section_anchors if document == primary else section_anchors - primary_anchors)
                relevant = relevant and direct_section(intent, members)
                groups.append(CoverageGroup(f"section-{len(groups) + 1}", "sibling_section",
                                            tuple(unit.unit_id for unit in members), required=relevant,
                                            reason="direct_broad_answer_section" if relevant else "optional_related_section"))
        if intent.facets & {"eligibility", "conditions"}:
            groups = [group for group in groups if group.kind != "focused_rule"]
            subject = intent.anchors - {"eligible", "eligibility", "qualify", "qualification", "conditions", "requirements", "required", "prerequisites"}
            own = [unit for unit in units if (unit.chunk.source_path or unit.chunk.source_filename) == primary
                   and qualification_rule(unit) and compatible(unit)]
            others = [unit for unit in units if (unit.chunk.source_path or unit.chunk.source_filename) != primary
                      and qualification_rule(unit) and compatible(unit)
                      and subject.intersection(normalized_words(" ".join(unit.chunk.section_path) + " " + unit.text).split())
                      and prerequisite_key(unit) not in {prerequisite_key(member) for member in own}]
            for unit in [*own, *others[:1]]:
                groups.append(CoverageGroup(f"prerequisite-{len(groups) + 1}", "focused_rule", (unit.unit_id,),
                                            reason="cross_section_qualification_rule"))
            # Preserve explicitly requested timing/payment facets as well.
            from app.generation.timing_binding import timing_payment_bound
            for unit in units:
                if (intent.facets & {"timing", "payment"} & evidence_facets(" ".join(unit.chunk.section_path))
                        and timing_payment_bound(question, unit, scoring_model)):
                    groups.append(CoverageGroup(f"timing-{len(groups) + 1}", "focused_rule", (unit.unit_id,),
                                                reason="requested_timing_or_payment_rule"))
        purposes = requested_columns(question)
        # Classification overview activation is independent of broad/list intent.
        # Use the strongest already-ranked table, not every table in its document.
        table_units = [unit for unit in units if unit.table and unit.table.get("row_key")
                       and ((unit.chunk.source_path or unit.chunk.source_filename) == primary
                            or requests_row_requirements(question) and
                            intent.anchors.intersection(normalized_words(unit.table["headers"][0]).split()))
                       and compatible(unit)
                       and any(column_semantics(header) & purposes
                               for header in unit.table.get("projected_fields", []))]
        primary_table = classification_table_key(min(table_units, key=lambda unit: rank[unit.unit_id])) if table_units else None
        groups = [replace(group, required=group.required and
                          classification_table_key(by_id[group.unit_ids[0]]) == primary_table and
                          any(column_semantics(header) & purposes for header in (by_id[group.unit_ids[0]].table or {}).get("projected_fields", [])),
                          reason="projected_classification_row" if group.kind == "classification_row" else group.reason)
                  if group.kind == "classification_row" else group for group in groups]
        if max_statements < 3:
            groups = [replace(group, required=False, reason="small_custom_budget_uses_existing_relevance_packing") for group in groups]

    def source(unit):
        return (unit.chunk.source_path or unit.chunk.source_filename, unit.chunk.metadata.get("comparison_scope"))
    source_units = {}
    for unit in units:
        source_units.setdefault(source(unit), []).append(unit)
    mismatched_sources = {key for key, members in source_units.items()
                          if topic_alignment(question, members) is False}
    groups = [replace(group, required=False, reason="topic_anchor_mismatch")
              if group.required and any(source(by_id[key]) in mismatched_sources for key in group.unit_ids)
              else group for group in groups]

    # Choose a bounded plan, not required groups reverse-engineered from survivors.
    reserved, chars, sections, assignments = set(), 0, set(), {}
    pending = [group for group in groups if group.required]
    required_ids = set()
    while pending:
        def priority(group):
            section = _section(by_id[group.unit_ids[0]])
            return (group.kind == "sibling_section" if intent.facets & {"eligibility", "conditions"} or requested_columns(question) & {"classification", "definition"} else False,
                    section in sections if intent.comparison or intent.broad else False,
                    max(answer_role(by_id[key]) for key in group.unit_ids) if intent.comparison else 0,
                    min(rank[key] for key in group.unit_ids), group.group_id)
        group = min(pending, key=priority)
        pending.remove(group)
        members = set(group.unit_ids) if group.all_members else {
            representative(group.unit_ids, by_id, rank, reserved, scores) if group.kind == "sibling_section"
            else min(group.unit_ids, key=lambda key: (key not in reserved, rank[key]))}
        additional = members - reserved
        size = sum(len(by_id[key].text) for key in additional)
        if len(reserved | members) <= max_statements and chars + size <= max_chars:
            reserved.update(members)
            chars += size
            sections.add(_section(by_id[group.unit_ids[0]]))
            required_ids.add(group.group_id)
            assignments[group.group_id] = tuple(key for key in group.unit_ids if key in members)
    allocated = tuple(replace(group, decision=CoverageDecision(
        required=group.group_id in required_ids,
        reserved_unit_ids=assignments.get(group.group_id, ()),
        reason=group.reason if not group.required or group.group_id in required_ids else "coverage_budget_not_reserved")) for group in groups)
    return CoveragePlan(allocated + tuple(optional_groups), intent)


def curated_coverage_groups(plan, units):
    """Compatibility projection; no new CoverageGroup decisions are made here."""
    canonical = plan if isinstance(plan, CoveragePlan) else CoveragePlan(tuple(plan))
    return canonical.mapped_groups(units)
