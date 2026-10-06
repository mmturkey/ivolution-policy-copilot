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


def extract_evidence_units(evidence: Sequence[RetrievalResult]) -> list[EvidenceUnit]:
    """Keep original provenance; a multi-page chunk retains all its known pages.

    Structured rows replace their Markdown duplicates. List introductions and
    adjacent explicit qualification sentences travel with the affected statement.
    This conservative boundary detector is not a complete discourse parser.
    """
    units = []
    for result in evidence:
        chunk = result.chunk
        tables = chunk.metadata.get("tables", [])
        tables = tables if isinstance(tables, list) else []
        prose = []
        introduction = ""
        for line in chunk.text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line in chunk.section_path or re.match(r"^#{1,6}\s|^[=-]{3,}$", line):
                continue
            if tables and line.startswith("|") and line.endswith("|"):
                continue
            if line.endswith(":"):
                introduction = line
                continue
            bullet = bool(re.match(r"^(?:[-*\u2022]|\d+[.)])\s+", line))
            line = re.sub(r"^(?:[-*\u2022]|\d+[.)])\s+", "", line)
            if introduction:
                line = introduction + " " + line
            if not bullet:
                introduction = ""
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


class StatementEvidenceSelector:
    """Borrow an existing cross-encoder and select a bounded ranked prefix.

    Raw scores are not calibrated: even relevant statements may score below zero.
    Diversity only breaks near ties (0.25 raw-score margin); there is no per-source
    quota that can force a much weaker statement ahead of a strong one.
    """

    def __init__(self, scoring_model: PairScoringModel, *, max_statements: int = 6,
                 max_chars: int = 6000, max_statement_chars: int = 1600) -> None:
        if not 1 <= max_statements <= 8 or max_chars <= 0 or max_statement_chars <= 0:
            raise ValueError("Invalid evidence selection limits.")
        self.scoring_model = scoring_model
        self.max_statements = max_statements
        self.max_chars = max_chars
        self.max_statement_chars = max_statement_chars

    def selection_is_relevant(self, question: str, selected: Sequence[EvidenceUnit], pack: EvidencePack) -> bool:
        from app.generation.relevance import selection_is_relevant

        return selection_is_relevant(question, selected, pack.units)

    def select(self, question: str, evidence: Sequence[RetrievalResult], *, deduplicate_statements: bool = False) -> EvidencePack:
        started = time.perf_counter()
        candidates = extract_evidence_units(evidence)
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
        selected = []
        documents, chunks = Counter(), Counter()
        remaining = self.max_chars
        while ranked and len(selected) < self.max_statements:
            ranked = [row for row in ranked if len(row[1].text) <= remaining]
            if not ranked:
                break
            near = [row for row in ranked if row[0] >= ranked[0][0] - .25]
            chosen = min(near, key=lambda row: (documents[row[1].chunk.source_path or row[1].chunk.source_filename], chunks[row[1].chunk.chunk_id], -row[0], row[1].unit_id))
            ranked.remove(chosen)
            selected.append(chosen)
            documents[chosen[1].chunk.source_path or chosen[1].chunk.source_filename] += 1
            chunks[chosen[1].chunk.chunk_id] += 1
            remaining -= len(chosen[1].text)
        selected.sort(key=lambda row: (-row[0], row[1].unit_id))
        units = tuple(unit for _, unit in selected)
        return EvidencePack(units, project_evidence(units), len(candidates), len(candidates) - len(usable),
                            time.perf_counter() - started, duplicate_count)


def selector_for_retriever(retriever, *, max_statements=6) -> StatementEvidenceSelector:
    """Require an explicit model owner; never silently load a second encoder."""
    return StatementEvidenceSelector(retriever.reranker.scoring_model, max_statements=max_statements)
