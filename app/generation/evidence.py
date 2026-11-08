"""Question-to-statement relevance selection. Never a grounding decision."""
from __future__ import annotations

import math
import re
import time
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.rerank import PairScoringModel
from app.generation.intent import detect_query_intent, evidence_facets
from app.generation.coverage import CoverageDecision, CoverageGroup, CoveragePlan, comparison_groups
from app.generation.table_projection import project_table_units
from app.generation.coverage_planning import plan_candidate_coverage, suppress_redundant_fragments
from app.generation.section_coverage import deduplicate_prerequisites, prerequisite_document


@dataclass(frozen=True)
class EvidenceUnit:
    unit_id: str
    text: str
    chunk: DocumentChunk
    kind: str = "sentence"
    table: dict | None = None


@dataclass(frozen=True)
class EvidencePack:
    units: tuple[EvidenceUnit, ...]
    evidence: tuple[RetrievalResult, ...]
    candidate_count: int
    excluded_count: int
    selection_seconds: float
    deduplicated_statement_count: int = 0
    coverage_groups: tuple[CoverageGroup, ...] = ()
    candidate_coverage_groups: tuple[CoverageGroup, ...] = ()
    coverage_plan: CoveragePlan | None = None

    def __post_init__(self):
        if self.coverage_plan is not None:
            # Compatibility views share the canonical decisions, including on copies.
            object.__setattr__(self, "candidate_coverage_groups", self.coverage_plan.groups)
            object.__setattr__(self, "coverage_groups", self.coverage_plan.mapped_groups(self.units))


def extract_evidence_units(evidence: Sequence[RetrievalResult], *, group_lists: bool = False) -> list[EvidenceUnit]:
    """Keep original provenance; a multi-page chunk retains all its known pages.

    Structured rows replace their Markdown duplicates. List introductions and
    adjacent explicit qualification sentences travel with the affected statement.
    Explicit list requests keep a contiguous source list as one candidate, so packing
    cannot silently keep just one member. Existing size/token limits still apply.
    This conservative boundary detector is not a complete discourse parser.
    """
    units = []
    for result in evidence:
        chunk = result.chunk
        tables = chunk.metadata.get("tables", [])
        tables = tables if isinstance(tables, list) else []
        prose = []
        introduction = ""
        in_list = False
        for line in chunk.text.splitlines():
            line = line.strip()
            if not line:
                in_list = False
                continue
            if line in chunk.section_path or re.match(r"^#{1,6}\s|^[=-]{3,}$", line):
                in_list = False
                continue
            if tables and line.startswith("|") and line.endswith("|"):
                in_list = False
                continue
            if line.endswith(":"):
                introduction = line
                in_list = False
                continue
            bullet = bool(re.match(r"^(?:[-*\u2022]|\d+[.)])\s+", line))
            line = re.sub(r"^(?:[-*\u2022]|\d+[.)])\s+", "", line)
            if introduction:
                line = introduction + " " + line
            if not bullet:
                introduction = ""
            if group_lists and bullet:
                if in_list:
                    previous, kind = prose[-1]
                    prose[-1] = (previous + "\n" + line, kind)
                else:
                    prose.append((line, "list"))
                in_list = True
                continue
            in_list = False
            for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
                if prose and not bullet and re.match(r"^(?:If|Except|Unless|Only|Provided|However|Otherwise|This|These|They|It|Subject to)\b", sentence):
                    previous, kind = prose[-1]
                    prose[-1] = (previous + " " + sentence, kind)
                else:
                    prose.append((sentence, "list" if bullet else "sentence"))
        seen = set()
        for index, (text, kind) in enumerate(prose, 1):
            if text in seen:
                continue
            seen.add(text)
            units.append(EvidenceUnit(f"{chunk.chunk_id}:s{index}", text, chunk, kind))
        for table_index, table in enumerate(tables, 1):
            if not isinstance(table, dict):
                continue
            headers = [str(value) for value in table.get("headers", [])]
            records = table.get("row_records", [])
            if not records:
                records = [dict(zip(headers, row)) for row in table.get("rows", [])]
            for row_index, record in enumerate(records, 1):
                if not isinstance(record, dict) or not record:
                    continue
                columns = headers or [str(key) for key in record]
                text = "Table row: " + "; ".join(f"{key} = {value}" for key, value in record.items())
                selected_table = dict(headers=columns, rows=[[record.get(key, "") for key in columns]],
                                      row_records=[record], self_ref=table.get("self_ref"),
                                      original_row_index=row_index, num_rows=2, num_cols=len(columns))
                units.append(EvidenceUnit(f"{chunk.chunk_id}:t{table_index}:r{row_index}", text, chunk, "table_row", selected_table))
    return units


def project_evidence(units: Sequence[EvidenceUnit]) -> tuple[RetrievalResult, ...]:
    """Build selected-only chunk views without mutating or losing citation identity."""
    grouped: dict[str, list[EvidenceUnit]] = {}
    for unit in units:
        grouped.setdefault(unit.chunk.chunk_id, []).append(unit)
    results = []
    for rank, selected in enumerate(grouped.values(), 1):
        original = selected[0].chunk
        chunk = original.model_copy(update={
            "text": "\n".join(unit.text for unit in selected),
            "metadata": {**original.metadata, "tables": [unit.table for unit in selected if unit.table],
                         "selected_evidence": True},
        })
        results.append(RetrievalResult(rank=rank, score=0, chunk_id=chunk.chunk_id, chunk=chunk))
    return tuple(results)


def focus_table_units(question: str, units: Sequence[EvidenceUnit]) -> list[EvidenceUnit]:
    """Compatibility entry point for focused, provenance-preserving row views."""
    return project_table_units(question, units)


def dominant_document(question, ranked):
    """Aggregate relative rank mass, capped at five distinct units per document.

    Three units and a 1.5x lead are required for a structural reservation. This
    is an allocation heuristic, never a relevance/grounding acceptance threshold.
    """
    intent = detect_query_intent(question)
    if intent.comparison or re.search(r"\b(?:compare|versus|vs|between)\b", question, re.I):
        return None
    scores, counts, anchors = Counter(), Counter(), {}
    for rank, (_, unit) in enumerate(ranked, 1):
        document = unit.chunk.source_path or unit.chunk.source_filename
        counts[document] += 1
        if counts[document] <= 5:
            scores[document] += 1 / rank
        context = " ".join(unit.chunk.section_path) + " " + unit.text
        anchors.setdefault(document, set()).update(intent.anchors.intersection(re.findall(r"[^\W\d_]+", context.casefold())))
    if not scores:
        return None
    ordered = sorted(scores, key=lambda key: (-scores[key], key))
    best = ordered[0]
    if counts[best] < 3 or len(ordered) > 1 and scores[best] < 1.5 * scores[ordered[1]]:
        return None
    # Explicitly requested additional subjects bypass single-document reservation.
    if re.search(r"\band\b", question, re.I) and any(anchors[key] - anchors[best] for key in ordered[1:]):
        return None
    return best


def pack_ranked_units(question, ranked, *, max_statements, max_chars, coverage_groups=()):
    """Reserve dominant-source capacity and cover sections before repeated facts."""
    intent = detect_query_intent(question)
    original_ranked = ranked
    reserved = {identifier for group in coverage_groups if group.required for identifier in group.reserved_unit_ids}
    preselected = [row for row in ranked if row[1].unit_id in reserved]
    if len(preselected) != len(reserved) or len(preselected) > max_statements or sum(len(unit.text) for _, unit in preselected) > max_chars:
        raise ValueError("Invalid candidate coverage allocation.")
    ranked = [row for row in ranked if row[1].unit_id not in reserved]
    if intent.comparison:
        all_rows = sorted([*preselected, *ranked], key=lambda row: (-row[0], row[1].unit_id))
        groups = [group for group in comparison_groups([unit for _, unit in all_rows]) if group.complete]
        if groups:
            by_id = {unit.unit_id: (score, unit) for score, unit in all_rows}
            membership = {identifier: group for group in groups for identifier in group.unit_ids}
            paired, used_chars, used_ids = list(preselected), sum(len(unit.text) for _, unit in preselected), set(reserved)
            for score, unit in ranked:
                if unit.unit_id in used_ids:
                    continue
                group = membership.get(unit.unit_id)
                members = [by_id[key] for key in group.unit_ids] if group else [(score, unit)]
                size = sum(len(unit.text) for _, unit in members)
                if len(paired) + len(members) <= max_statements and used_chars + size <= max_chars:
                    paired.extend(members)
                    used_ids.update(member.unit_id for _, member in members)
                    used_chars += size
            paired.sort(key=lambda row: (-row[0], row[1].unit_id))
            return tuple(unit for _, unit in paired)
    selected = list(preselected)
    documents, chunks = Counter(), Counter()
    sections, covered_facets, covered_anchors, covered_scopes = set(), set(), set(), set()
    primary = (original_ranked[0][1].chunk.source_path or original_ranked[0][1].chunk.source_filename) if original_ranked else None
    dominant = dominant_document(question, original_ranked) if max_statements >= 3 else None
    primary = dominant or primary
    dominant_anchors = set()
    if dominant:
        for _, unit in original_ranked:
            if (unit.chunk.source_path or unit.chunk.source_filename) == dominant:
                dominant_anchors.update(intent.anchors.intersection(re.findall(r"[^\W\d_]+", (" ".join(unit.chunk.section_path) + " " + unit.text).casefold())))
    reservation = min(5, max_statements)
    family_scopes = {}
    for _, unit in [*selected, *ranked]:
        family = unit.chunk.metadata.get("comparison_family")
        scope = unit.chunk.metadata.get("comparison_scope")
        if family and scope:
            family_scopes.setdefault(family, set()).add(scope)
    comparison_scopes = set()
    remaining = max_chars - sum(len(unit.text) for _, unit in selected)
    for _, unit in selected:
        document = unit.chunk.source_path or unit.chunk.source_filename
        documents[document] += 1
        chunks[unit.chunk.chunk_id] += 1
        sections.add((document, tuple(unit.chunk.section_path)))
        text = " > ".join(unit.chunk.section_path) + "\n" + unit.text
        covered_facets.update(evidence_facets(text))
        covered_anchors.update(intent.anchors.intersection(re.findall(r"[^\W\d_]+", text.casefold())))
        covered_scopes.add(unit.chunk.metadata.get("comparison_scope"))
        comparison_scopes.update(family_scopes.get(unit.chunk.metadata.get("comparison_family"), set()))
    while ranked and len(selected) < max_statements:
        ranked = [row for row in ranked if len(row[1].text) <= remaining]
        if not ranked:
            break
        missing = comparison_scopes - covered_scopes
        # Reserve capacity for proven comparison scopes, not arbitrary documents.
        reserve = [row for row in ranked if row[1].chunk.metadata.get("comparison_scope") in missing]
        pool = reserve if intent.comparison and missing and max_statements - len(selected) <= len(missing) and reserve else ranked
        if dominant:
            own = [row for row in pool if (row[1].chunk.source_path or row[1].chunk.source_filename) == dominant]
            if own and documents[dominant] < reservation:
                pool = own
            else:
                # Other sources must add a requested facet/subject absent from the
                # dominant source, not merely repeat the same topical vocabulary.
                pool = [row for row in pool if (row[1].chunk.source_path or row[1].chunk.source_filename) == dominant
                        or intent.anchors.intersection(re.findall(r"[^\W\d_]+", (" ".join(row[1].chunk.section_path) + " " + row[1].text).casefold())) - dominant_anchors]
                if not pool:
                    break
            if intent.broad:
                siblings = [row for row in pool if (dominant, tuple(row[1].chunk.section_path)) not in sections
                            and (row[1].chunk.source_path or row[1].chunk.source_filename) == dominant]
                if siblings:
                    pool = siblings
        near = [row for row in pool if row[0] >= pool[0][0] - .25]

        def priority(row):
            score, unit = row
            document = unit.chunk.source_path or unit.chunk.source_filename
            section = (document, tuple(unit.chunk.section_path))
            text = " > ".join(unit.chunk.section_path) + "\n" + unit.text
            facets = evidence_facets(text)
            anchors = intent.anchors.intersection(re.findall(r"[^\W\d_]+", text.casefold()))
            new_facets = (facets & intent.facets) - covered_facets
            scope = unit.chunk.metadata.get("comparison_scope")
            return (
                -(scope in missing) if intent.comparison else 0,
                -len(new_facets),
                -(unit.kind == "table_row") if intent.table else 0,
                -len(anchors - covered_anchors) if intent.broad else 0,
                -(document == primary or bool(anchors)) if intent.broad else 0,
                -(section not in sections) if intent.broad else 0,
                -(document == primary) if intent.broad else 0,
                documents[document], chunks[unit.chunk.chunk_id], -score, unit.unit_id,
            )

        chosen = min(near, key=priority)
        ranked.remove(chosen)
        selected.append(chosen)
        unit = chosen[1]
        document = unit.chunk.source_path or unit.chunk.source_filename
        documents[document] += 1
        chunks[unit.chunk.chunk_id] += 1
        sections.add((document, tuple(unit.chunk.section_path)))
        text = " > ".join(unit.chunk.section_path) + "\n" + unit.text
        covered_facets.update(evidence_facets(text))
        covered_anchors.update(intent.anchors.intersection(re.findall(r"[^\W\d_]+", text.casefold())))
        covered_scopes.add(unit.chunk.metadata.get("comparison_scope"))
        comparison_scopes.update(family_scopes.get(unit.chunk.metadata.get("comparison_family"), set()))
        remaining -= len(unit.text)
    selected.sort(key=lambda row: (-row[0], row[1].unit_id))
    return tuple(unit for _, unit in selected)


class StatementEvidenceSelector:
    """Borrow an existing cross-encoder and select a bounded ranked prefix.

    Raw scores are not calibrated: even relevant statements may score below zero.
    Structural dominance reserves up to five slots; sibling sections receive real
    capacity. Otherwise intent breaks near ties. No score determines support.
    """

    def __init__(self, scoring_model: PairScoringModel, *, max_statements: int = 6,
                 max_chars: int = 6000, max_statement_chars: int = 1600, excluded_chunk_ids=()) -> None:
        if not 1 <= max_statements <= 8 or max_chars <= 0 or max_statement_chars <= 0:
            raise ValueError("Invalid evidence selection limits.")
        self.scoring_model = scoring_model
        self.max_statements = max_statements
        self.max_chars = max_chars
        self.max_statement_chars = max_statement_chars
        self.excluded_chunk_ids = frozenset(excluded_chunk_ids)

    def selection_is_relevant(self, question: str, selected: Sequence[EvidenceUnit], pack: EvidencePack) -> bool:
        from app.generation.relevance import selection_is_relevant

        return selection_is_relevant(question, selected, pack.units)

    def selection_answers_question(self, question: str, selected: Sequence[EvidenceUnit], pack: EvidencePack) -> bool:
        from app.generation.answerability import selection_answers_question

        return self.selection_is_relevant(question, selected, pack) and selection_answers_question(
            question, selected, self.scoring_model)

    def select(self, question: str, evidence: Sequence[RetrievalResult], *, deduplicate_statements: bool = False) -> EvidencePack:
        started = time.perf_counter()
        intent = detect_query_intent(question)
        group_lists = intent.broad and not intent.comparison and bool(re.search(r"\b(?:list|all)\b", question, re.I))
        candidates = suppress_redundant_fragments(question, focus_table_units(question,
            extract_evidence_units(evidence, group_lists=group_lists)))
        duplicate_count = 0
        if deduplicate_statements:
            unique = {}
            for unit in candidates:
                key = (unit.chunk.source_path or unit.chunk.source_filename, unit.chunk.source_filename,
                       tuple(unit.chunk.section_path), unit.kind,
                       (unit.table or {}).get("self_ref"), " ".join(unit.text.split()))
                unique.setdefault(key, unit)
            duplicate_count = len(candidates) - len(unique)
            candidates = list(unique.values())
        usable = [unit for unit in candidates if len(unit.text) <= self.max_statement_chars]
        pairs = [(question, " > ".join(unit.chunk.section_path) + "\n" + unit.text) for unit in usable]
        encoder = getattr(self.scoring_model, "_model", None)
        if encoder is not None and pairs:
            encoded = encoder.tokenizer([q for q, _ in pairs], [s for _, s in pairs],
                                        padding=False, truncation=False, verbose=False)
            limit = encoder.max_length or encoder.tokenizer.model_max_length
            fits = [len(ids) <= limit for ids in encoded["input_ids"]]
            usable = [unit for unit, fit in zip(usable, fits) if fit]
            pairs = [pair for pair, fit in zip(pairs, fits) if fit]
        scores = [float(score) for score in self.scoring_model.predict(pairs)] if pairs else []
        if len(scores) != len(usable) or not all(math.isfinite(score) for score in scores):
            raise ValueError("Invalid evidence selection scores.")
        ranked = sorted(zip(scores, usable),
                        key=lambda row: (-row[0], row[1].unit_id))
        unique = {}
        for score, unit in ranked:
            key = (unit.chunk.source_path or unit.chunk.source_filename,
                   unit.chunk.metadata.get("comparison_scope"), tuple(unit.chunk.section_path), unit.kind,
                   (unit.table or {}).get("self_ref"), " ".join(unit.text.casefold().split()))
            unique.setdefault(key, (score, unit))
        duplicate_count += len(ranked) - len(unique)
        ranked = list(unique.values())
        dominant = dominant_document(question, ranked) if self.max_statements >= 3 else None
        if self.max_statements >= 3:
            dominant = prerequisite_document(question, ranked, dominant)
        distinct = deduplicate_prerequisites(question, ranked, dominant)
        distinct_ids = {unit.unit_id for _, unit in distinct}
        corroborating = [unit for _, unit in ranked if unit.unit_id not in distinct_ids]
        duplicate_count += len(ranked) - len(distinct)
        ranked = distinct
        optional_groups = tuple(CoverageGroup(f"corroboration-{index}", "corroborating_prerequisite", (unit.unit_id,),
            decision=CoverageDecision(False, "dominant_prerequisite_corroboration"))
            for index, unit in enumerate(corroborating, 1))
        plan = plan_candidate_coverage(question, ranked, dominant=dominant,
                                       max_statements=self.max_statements, max_chars=self.max_chars,
                                       optional_groups=optional_groups, scoring_model=self.scoring_model)
        units = pack_ranked_units(question, ranked, max_statements=self.max_statements,
                                  max_chars=self.max_chars, coverage_groups=plan.groups)
        return EvidencePack(units, project_evidence(units), len(candidates), len(candidates) - len(usable),
                            time.perf_counter() - started, duplicate_count,
                            coverage_plan=plan)


def selector_for_retriever(retriever, *, max_statements=6) -> StatementEvidenceSelector:
    """Require an explicit model owner; never silently load a second encoder."""
    excluded, visited = set(), set()
    def collect(node):
        if id(node) in visited:
            return
        visited.add(id(node))
        excluded.update(getattr(node, "excluded_chunk_ids", ()))
        for child in getattr(node, "retrievers", ()):
            collect(child)
        child = getattr(node, "retriever", None)
        if child is not None:
            collect(child)
    collect(retriever)
    return StatementEvidenceSelector(retriever.reranker.scoring_model, max_statements=max_statements,
                                     excluded_chunk_ids=excluded)
