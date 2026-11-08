"""Opt-in experiment: source-order context packing, with no semantic allocation.

Not selected by the production settings. The caller supplies a model tokenizer
and explicit context limits; missing or invalid limits fail closed.
"""
from __future__ import annotations

import json
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Annotated, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.generation.coverage import CoveragePlan
from app.generation.evidence import EvidencePack, extract_evidence_units, project_evidence
from app.generation.intent import detect_query_intent
from app.generation.prompting import build_extractive_prompt


class FullContextDecision(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    status: Literal['answered', 'refused']
    evidence_ids: list[Annotated[str, Field(pattern=r'^E[1-9][0-9]*$')]] = Field(max_length=256)

    @model_validator(mode='after')
    def consistent(self):
        if (self.status == 'answered') != bool(self.evidence_ids):
            raise ValueError('Selection is inconsistent with status.')
        return self


@dataclass(frozen=True)
class ContextBudget:
    context_tokens: int = 8192
    evidence_tokens: int = 5000
    output_tokens: int = 1024
    transport_reserve: int = 256

    def __post_init__(self):
        if min(self.context_tokens, self.evidence_tokens, self.output_tokens, self.transport_reserve) <= 0:
            raise ValueError('Positive context limits required.')
        if self.evidence_tokens + self.output_tokens + self.transport_reserve >= self.context_tokens:
            raise ValueError('Context budget leaves no instruction capacity.')


def evidence_json(units):
    rows = []
    for i, unit in enumerate(units, 1):
        row = dict(evidence_id=f'E{i}', text=unit.text, section_path=unit.chunk.section_path)
        if unit.chunk.metadata.get('authority_role'):
            row.update(authority_role=unit.chunk.metadata['authority_role'],
                       version_scope=unit.chunk.metadata['comparison_label'])
        rows.append(row)
    return json.dumps(rows, ensure_ascii=True)


def exact_deduplicate(units):
    """Exact text only; scopes remain distinct for explicit version comparisons.

    A flattened prose fragment is redundant only if its ENTIRE text equals one
    complete structured cell in the SAME chunk. Qualified prose is not a cell.
    """
    cells = defaultdict(set)
    for u in units:
        for record in (u.table or {}).get('row_records', []):
            cells[u.chunk.chunk_id].update(str(value) for value in record.values())
            # The saved corpus also carries literal flattened cell renderings.
            # Derive them solely from this same retained row. Whole-string
            # equality excludes appended conditions and other qualified prose.
            if record:
                row_label = str(next(iter(record.values())))
                for key, value in list(record.items())[1:]:
                    rendered = f'{row_label}, {key} = {value}'
                    cells[u.chunk.chunk_id].update((rendered, rendered+'.'))
    seen, kept = set(), []
    for u in units:
        if u.kind != 'table_row' and u.text in cells[u.chunk.chunk_id]:
            continue
        key = (u.chunk.metadata.get('comparison_scope'), u.text)
        if key not in seen:
            kept.append(u)
            seen.add(key)
    return kept


class FullContextPacker:
    def __init__(self, count_tokens: Callable[[str], int], budget: ContextBudget = ContextBudget()):
        self.count_tokens = count_tokens
        self.budget = budget
        self.last_metrics = {}

    def select(self, question, evidence, **kwargs):
        started = time.perf_counter()
        # Same extraction entry point; retain its existing explicit-list grouping.
        import re
        intent = detect_query_intent(question)
        group_lists = intent.broad and not intent.comparison and bool(re.search(r'\b(?:list|all)\b', question, re.I))
        candidates = extract_evidence_units(evidence, group_lists=group_lists)
        distinct = exact_deduplicate(candidates)
        plan = CoveragePlan((), intent=intent)
        packed, deferred = [], []
        source_tokens = defaultdict(int)
        # At most half the evidence budget on a source during pass 1. Pass 2
        # fills unused capacity in original order. No relevance model is called.
        def fits(unit):
            trial = [*packed, unit]
            return (len(trial) <= 256 and
                    self.count_tokens(evidence_json(trial)) <= self.budget.evidence_tokens and
                    self.count_tokens(build_extractive_prompt(question, trial, coverage_plan=plan)) +
                    self.budget.output_tokens + self.budget.transport_reserve <= self.budget.context_tokens)
        if self.count_tokens(build_extractive_prompt(question, [], coverage_plan=plan)) + self.budget.output_tokens + self.budget.transport_reserve >= self.budget.context_tokens:
            raise ValueError('Question/instructions exceed model context budget.')
        for unit in distinct:
            source = unit.chunk.source_path or unit.chunk.source_filename
            cost = self.count_tokens(unit.text)
            if source_tokens[source] + cost <= self.budget.evidence_tokens // 2 and fits(unit):
                packed.append(unit)
                source_tokens[source] += cost
            else:
                deferred.append(unit)
        for unit in deferred:
            if fits(unit):
                packed.append(unit)
        # Restore retrieval and source order after the diversity pass.
        order = {u.unit_id:i for i,u in enumerate(distinct)}
        packed.sort(key=lambda u:order[u.unit_id])
        # ID digit changes can change tokenization after reordering.
        while packed and (self.count_tokens(evidence_json(packed)) > self.budget.evidence_tokens or
                          self.count_tokens(build_extractive_prompt(question, packed, coverage_plan=plan)) + self.budget.output_tokens + self.budget.transport_reserve > self.budget.context_tokens):
            packed.pop()
        self.last_metrics = dict(evidence_units=len(packed), evidence_tokens=self.count_tokens(evidence_json(packed)),
                                 prompt_tokens=self.count_tokens(build_extractive_prompt(question, packed, coverage_plan=plan)),
                                 candidate_count=len(candidates), deduplicated_count=len(candidates)-len(distinct))
        return EvidencePack(tuple(packed), project_evidence(packed), len(candidates), len(distinct)-len(packed),
                            time.perf_counter()-started, len(candidates)-len(distinct), coverage_plan=plan)
