"""Bounded completeness within curated evidence, not a support/authority verifier."""
from collections import defaultdict
from dataclasses import dataclass, replace
import re

from app.generation.grounding import GenerationValidationError
from app.generation.intent import QueryIntent, detect_query_intent, evidence_facets
from app.generation.table_projection import normalized_words, requested_columns


@dataclass(frozen=True)
class CoverageDecision:
    required: bool
    reason: str
    reserved_unit_ids: tuple[str, ...] = ()
    planned: bool = True


@dataclass(frozen=True, init=False)
class CoverageGroup:
    group_id: str
    kind: str
    unit_ids: tuple[str, ...]
    all_members: bool = False
    complete: bool = True
    decision: CoverageDecision

    def __init__(self, group_id, kind, unit_ids, required=None, all_members=False,
                 complete=True, reason=None, reserved_unit_ids=None, decision=None):
        # Legacy constructor/replace arguments remain usable during planning only.
        # Post-pack copies carry the finalized decision, never another required flag.
        if decision is None:
            decision = CoverageDecision(True if required is None else required,
                reason or "", reserved_unit_ids or (), planned=False)
        elif not decision.planned:
            decision = replace(decision,
                required=decision.required if required is None else required,
                reason=decision.reason if reason is None else reason,
                reserved_unit_ids=decision.reserved_unit_ids if reserved_unit_ids is None else reserved_unit_ids)
        for name, value in (("group_id", group_id), ("kind", kind), ("unit_ids", unit_ids),
                            ("all_members", all_members), ("complete", complete), ("decision", decision)):
            object.__setattr__(self, name, value)

    @property
    def required(self):
        return self.decision.required

    @property
    def reason(self):
        return self.decision.reason

    @property
    def reserved_unit_ids(self):
        return self.decision.reserved_unit_ids


def coverage_members(group):
    """A required planned section is satisfied by its reserved representative."""
    return group.reserved_unit_ids if group.required and group.reserved_unit_ids else group.unit_ids


@dataclass(frozen=True)
class CoveragePlan:
    """Request-local semantic decisions owned by plan_candidate_coverage().

    Everything after packing is an ID/membership projection of these groups.
    Required flags, representatives and materiality are never inferred again.
    """
    groups: tuple[CoverageGroup, ...]
    intent: QueryIntent | None = None

    def mapped_groups(self, units):
        available = {unit.unit_id for unit in units}
        mapped = []
        for group in self.groups:
            expected = coverage_members(group)
            members = tuple(identifier for identifier in expected if identifier in available)
            if members or group.required:
                require_all = group.all_members or bool(group.required and group.reserved_unit_ids)
                complete = group.complete and (len(members) == len(expected) if require_all else bool(members))
                mapped.append(replace(group, unit_ids=members, complete=complete))
        return tuple(mapped)

    def evidence_ids(self, units):
        return {unit.unit_id: f"E{i}" for i, unit in enumerate(units, 1)}

    def prompt_rows(self, units):
        return coverage_prompt_rows(self.mapped_groups(units), units, ids=self.evidence_ids(units))


def _section(unit):
    if unit.chunk.metadata.get("comparison_section_key"):
        return tuple(unit.chunk.metadata["comparison_section_key"])
    return tuple(normalized_words(part) for part in unit.chunk.section_path)


def comparison_groups(units):
    """Pair only same-family, same-facet units with unambiguous version roles."""
    buckets, sections = defaultdict(list), defaultdict(list)
    for unit in units:
        meta = unit.chunk.metadata
        family = meta.get("comparison_family")
        if not family or not meta.get("comparison_scope"):
            continue
        sections[(tuple(family), _section(unit))].append(unit)
        if unit.table:
            record = unit.table["row_records"][0]
            headers = unit.table["headers"]
            facet = ("row", normalized_words(record.get(headers[0], "")),
                     tuple(normalized_words(header) for header in headers[1:]))
        else:
            # Retain actors, rule verbs and conditions; ignore changed scalar values
            # and negation so supported version differences can be compared.
            words = normalized_words(unit.text).split()
            facet = ("prose", tuple(word for word in words if not any(c.isdigit() for c in word)
                                     and word not in {"not", "no", "never", "do", "does", "did"}))
        buckets[(tuple(family), _section(unit), facet)].append(unit)
    # A section with exactly one prose rule in each version is itself a usable
    # field identity (including changed units/wording). Multiple rules require
    # a matching predicate; never cross-pair ambiguous siblings.
    for key, members in sections.items():
        scopes = [unit.chunk.metadata["comparison_scope"] for unit in members]
        specific_section = bool(key[1]) and key[1][-1] not in {"rules", "policy", "policies", "general", "overview", "programme", "program"}
        if specific_section and len(members) >= 2 and len(scopes) == len(set(scopes)) and all(not unit.table for unit in members):
            for bucket in [bucket for bucket in buckets if bucket[:2] == key]:
                del buckets[bucket]
            buckets[(*key, ("single_section_rule",))] = members
    groups = []
    for members in buckets.values():
        scopes = [unit.chunk.metadata["comparison_scope"] for unit in members]
        roles = {unit.chunk.metadata.get("authority_role") for unit in members}
        complete = len(scopes) == len(set(scopes)) and len(scopes) >= 2 and roles == {"current", "comparison_only"}
        groups.append(CoverageGroup(f"comparison-{len(groups) + 1}", "comparison_pair",
                                    tuple(unit.unit_id for unit in members), required=False,
                                    all_members=True, complete=complete))
    return tuple(groups)


def classification_table_key(unit):
    """Table references are document-local; fallback IDs include table ordinal."""
    return (unit.chunk.source_path or unit.chunk.source_filename,
            unit.table.get("self_ref") or unit.unit_id.rsplit(":r", 1)[0])


def derive_coverage_groups(question, units, *, candidate_units=None):
    """Mark distinct focused rules/sections/rows; unrelated curated items stay optional."""
    intent = detect_query_intent(question)
    if intent.comparison:
        curated_ids = {unit.unit_id for unit in units}
        groups = []
        for group in comparison_groups(units if candidate_units is None else candidate_units):
            members = tuple(identifier for identifier in group.unit_ids if identifier in curated_ids)
            if members:
                groups.append(CoverageGroup(group.group_id, group.kind, members, required=False,
                                            all_members=True, complete=group.complete and len(members) == len(group.unit_ids)))
        return tuple(groups)
    groups = []
    by_section = defaultdict(list)
    for unit in units:
        document = unit.chunk.source_path or unit.chunk.source_filename
        by_section[(document, _section(unit))].append(unit)
        section_facets = evidence_facets(" ".join(unit.chunk.section_path))
        if intent.facets & {"eligibility", "conditions", "timing", "payment"} & section_facets:
            groups.append(CoverageGroup(f"rule-{len(groups) + 1}", "focused_rule", (unit.unit_id,)))
    if intent.broad:
        documents = {key[0] for key in by_section}
        for (document, section), members in by_section.items():
            context = " ".join(section)
            if len(documents) == 1 or intent.anchors.intersection(context.split()):
                groups.append(CoverageGroup(f"section-{len(groups) + 1}", "sibling_section",
                                            tuple(unit.unit_id for unit in members)))
    purposes = requested_columns(question)
    tables = defaultdict(list)
    for unit in units:
        if unit.table and unit.table.get("row_key"):
            tables[classification_table_key(unit)].append(unit)
    # Naming a row in one table must not suppress an overview of another table.
    query_words = f" {normalized_words(question)} "
    if purposes & {"classification", "definition"}:
        for rows in tables.values():
            named_row = any(f" {normalized_words(next(iter(unit.table['row_key'].values())))} " in query_words
                            for unit in rows)
            if len(rows) < 2 or named_row:
                continue
            for unit in rows:
                groups.append(CoverageGroup(f"row-{len(groups) + 1}", "classification_row", (unit.unit_id,)))
    return tuple(groups)


def coverage_prompt_rows(groups, units, *, ids=None):
    ids = ids if ids is not None else {unit.unit_id: f"E{i}" for i, unit in enumerate(units, 1)}
    return [dict(group_id=group.group_id, kind=group.kind,
                 evidence_ids=[ids[identifier] for identifier in coverage_members(group) if identifier in ids],
                 required=group.required, all_members=group.all_members, complete=group.complete,
                 reason=group.reason)
            for group in groups]


def complete_selection(selected, pack, *, is_relevant):
    """Add only validated required curated IDs; a model refusal remains a refusal."""
    if not selected:
        return ()
    available = {unit.unit_id: unit for unit in pack.units}
    chosen = {unit.unit_id for unit in selected}
    if not chosen <= available.keys():
        raise GenerationValidationError("invalid_evidence_selection")
    if not is_relevant(selected):
        raise GenerationValidationError("irrelevant_evidence_selection")
    for group in pack.coverage_groups:
        members = set(coverage_members(group))
        if not group.required and not members.intersection(chosen):
            continue
        if not group.complete or not members <= available.keys():
            raise GenerationValidationError("incomplete_version_comparison" if group.kind == "comparison_pair" else "incomplete_evidence_coverage")
        if group.all_members:
            chosen.update(members)
        elif not members.intersection(chosen):
            chosen.add(next(unit.unit_id for unit in pack.units if unit.unit_id in members))
    result = tuple(unit for unit in pack.units if unit.unit_id in chosen)
    if not is_relevant(result):
        raise GenerationValidationError("irrelevant_evidence_selection")
    return result


def validate_comparison_pairs(units):
    if any(not group.complete for group in comparison_groups(units)):
        raise GenerationValidationError("incomplete_version_comparison")
