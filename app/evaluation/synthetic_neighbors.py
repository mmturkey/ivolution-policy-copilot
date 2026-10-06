"""Controlled synthetic context study, not a private retrieval accuracy estimate."""

from dataclasses import dataclass
from datetime import date
from statistics import mean
import time

import numpy as np

from app.evaluation.benchmark import BenchmarkCase, evaluate_retrieval
from app.generation.authority import DocumentAuthorityCatalog
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.neighbors import ContextualNeighborExpander, NeighborExpansionConfig


@dataclass(frozen=True)
class ContextFixture:
    case: BenchmarkCase
    chunks: tuple[DocumentChunk, ...]
    seeds: tuple[RetrievalResult, ...]


def build_context_fixtures():
    fixtures = []

    def add(name, question, rows, seeds, required, *, sections=None, tables=None, excluded=()):
        chunks = tuple(DocumentChunk(
            chunk_id=f"synthetic-{name}-{index:04d}", text=text,
            source_filename=f"synthetic-{name}.pdf", source_path=f"synthetic://{name}",
            page_numbers=[1 if index < 6 else 2],
            section_path=[(sections or {}).get(index, "Synthetic policy")],
            metadata={"chunk_index": index, "retrieval_excluded": index in excluded,
                      **({"tables": [tables[index]]} if tables and index in tables else {})},
        ) for index, text in rows.items())
        by_index = {item.metadata["chunk_index"]: item for item in chunks}
        case = BenchmarkCase(id=f"S{len(fixtures) + 1:03d}", category="table" if tables else "multi_chunk",
                             question=question, required_chunk_ids=[by_index[i].chunk_id for i in required])
        ranked = tuple(RetrievalResult(rank=rank, score=1.0 / rank, chunk_id=by_index[i].chunk_id,
                                      chunk=by_index[i]) for rank, i in enumerate(seeds, 1))
        fixtures.append(ContextFixture(case, chunks, ranked))

    add("split", "What leave allowance and approval do employees require?",
        {5: "Employees receive 24 days of annual leave.", 6: "Employees require manager approval for annual leave."}, [5], [5, 6])
    add("exception", "What is the travel reimbursement rule and contractor exception?",
        {4: "Employees retain receipts for approved travel.", 5: "Employees receive reimbursement for approved travel.",
         6: "Contractors do not receive travel reimbursement."}, [5], [5, 6])
    add("condition", "When do employees qualify for relocation reimbursement?",
        {4: "Only employees completing probation qualify for relocation reimbursement.",
         5: "Employees receive relocation reimbursement after written approval."}, [5], [4, 5])
    add("forward", "What equipment allowance, approval and receipt rules apply?",
        {5: "Employees receive an equipment allowance of 80 credits.",
         6: "Employees require approval before purchasing equipment.",
         7: "Employees retain equipment purchase receipts."}, [5], [5, 6, 7])
    add("backward", "What training funding, attendance and certification rules apply?",
        {3: "Employees require approval for training funding.", 4: "Employees record training attendance.",
         5: "Employees submit certification after training."}, [5], [3, 4, 5])
    add("overlap", "What are the four onboarding requirements?",
        {4: "Employees sign an onboarding agreement.", 5: "Employees complete onboarding training.",
         6: "Employees obtain an onboarding badge.", 7: "Employees submit onboarding completion records."}, [5, 6], [4, 5, 6, 7])
    table = lambda destination, rate: {"self_ref": "#/tables/0", "headers": ["Destination", "Rate"],
                                      "rows": [[destination, rate]]}
    add("table", "What are the North, South and West travel rates?",
        {4: "| North | 80 |", 5: "| South | 60 |", 6: "| West | 40 |"}, [5], [4, 5, 6],
        tables={4: table("North", 80), 5: table("South", 60), 6: table("West", 40)},
        sections={6: "Synthetic table continuation"})
    add("boundary", "What is the annual leave approval rule?",
        {4: "Visitors sign the building register.", 5: "Employees require manager approval for annual leave.",
         6: "Contractors return building access cards."}, [5], [5],
        sections={4: "Building access", 6: "Building access"})
    add("footer", "What leave allowance and approval rules apply?",
        {3: "Employees require manager approval for annual leave.", 4: "Synthetic redundant footer.",
         5: "Employees receive 24 days of annual leave."}, [5], [3, 5], excluded=[4])
    add("repetition", "What leave allowance and written approval rules apply?",
        {4: "Employees require written approval for annual leave.", 5: "Employees receive 24 days of annual leave.",
         6: "Employees require written approval for annual leave."}, [5], [5, 6])
    return fixtures


def _unit_key(unit):
    return (unit.chunk.source_filename, unit.kind, " ".join(unit.text.split()))


def compare_context_expansion(scoring_model, *, repeats=3):
    """Identical controlled seeds; actual selector inference; no generation calls.

    Raw Hit/FullEvidence are deliberately unchanged. Pack coverage is separate
    from retrieval and is not a claim about generation or citation completeness.
    Latencies exclude one-time model loading and include authority processing.
    """
    if repeats < 1:
        raise ValueError("Synthetic repeat count must be positive.")
    fixtures = build_context_fixtures()
    chunks = [chunk for fixture in fixtures for chunk in fixture.chunks]
    catalog = DocumentAuthorityCatalog(chunks, as_of=date(2026, 1, 1))
    expander = ContextualNeighborExpander(chunks, config=NeighborExpansionConfig(enabled=True))
    selector = StatementEvidenceSelector(scoring_model)

    class FixedSeeds:
        def search(self, query, *, top_k):
            return list(next(fixture.seeds for fixture in fixtures if fixture.case.question == query))[:top_k]

    raw = evaluate_retrieval("controlled_seeds", FixedSeeds(), [fixture.case for fixture in fixtures],
                             top_ks=(1, 3, 5, 10))["metrics"]
    raw = {key: value for key, value in raw.items() if key.startswith(("hit@", "full_evidence@", "mrr"))}
    # Warm the shared model before recording both arms; alternate arm order.
    selector.select(fixtures[0].case.question, fixtures[0].seeds)
    rows = {False: [], True: []}
    for repeat in range(repeats):
        for fixture in fixtures:
            for enabled in ((False, True) if repeat % 2 == 0 else (True, False)):
                started = time.perf_counter()
                authority = catalog.resolve(fixture.case.question, fixture.seeds)
                expansion = expander.expand(fixture.case.question, authority.evidence, catalog) if enabled else None
                evidence = expansion.evidence if expansion else authority.evidence
                pack = selector.select(fixture.case.question, evidence, deduplicate_statements=enabled)
                elapsed = time.perf_counter() - started
                required = set(fixture.case.required_chunk_ids)
                gold_chunks = [RetrievalResult(rank=i, chunk_id=chunk.chunk_id, score=0, chunk=chunk)
                               for i, chunk in enumerate(fixture.chunks, 1) if chunk.chunk_id in required]
                gold_units = {_unit_key(unit) for unit in extract_evidence_units(gold_chunks)}
                candidate_units = {_unit_key(unit) for unit in extract_evidence_units(evidence)}
                selected_units = {_unit_key(unit) for unit in pack.units}
                ids = [item.chunk_id for item in evidence]
                diagnostics = expansion.diagnostics if expansion else None
                proposed = diagnostics.proposed_chunk_count if diagnostics else len(evidence)
                duplicates = diagnostics.deduplicated_count if diagnostics else 0
                rows[enabled].append({
                    "candidate_unit_recall": len(gold_units & candidate_units) / len(gold_units),
                    "pack_unit_recall": len(gold_units & selected_units) / len(gold_units),
                    "complete_pack": gold_units <= selected_units,
                    "context_full@5": required <= set(ids[:5]),
                    "context_full@10": required <= set(ids[:10]),
                    "added": diagnostics.neighbor_added_count if diagnostics else 0,
                    "duplicates": duplicates, "proposed": proposed,
                    "post_duplicates": len(ids) - len(set(ids)),
                    "statement_duplicates": pack.deduplicated_statement_count,
                    "statements": pack.candidate_count, "ranking_seconds": pack.selection_seconds,
                    "expansion_seconds": diagnostics.expansion_seconds if diagnostics else 0,
                    "total_seconds": elapsed,
                })

    def summarize(values):
        return {
            "raw_retrieval": dict(raw),
            "candidate_unit_recall": mean(row["candidate_unit_recall"] for row in values),
            "pack_unit_recall": mean(row["pack_unit_recall"] for row in values),
            "complete_pack_rate": mean(row["complete_pack"] for row in values),
            "expanded_context_full@5": mean(row["context_full@5"] for row in values),
            "expanded_context_full@10": mean(row["context_full@10"] for row in values),
            "added_chunks_per_pass": sum(row["added"] for row in values) / repeats,
            "chunk_duplicate_rate_before_dedup": sum(row["duplicates"] for row in values) / sum(row["proposed"] for row in values),
            "chunk_duplicate_rate_after_dedup": sum(row["post_duplicates"] for row in values) / sum(row["proposed"] for row in values),
            "statement_duplicates_per_pass": sum(row["statement_duplicates"] for row in values) / repeats,
            "statement_candidates_per_pass": sum(row["statements"] for row in values) / repeats,
            "mean_ranking_ms": 1000 * mean(row["ranking_seconds"] for row in values),
            "p95_ranking_ms": 1000 * float(np.percentile([row["ranking_seconds"] for row in values], 95)),
            "mean_expansion_ms": 1000 * mean(row["expansion_seconds"] for row in values),
            "mean_total_preparation_ms": 1000 * mean(row["total_seconds"] for row in values),
        }
    baseline, expanded = summarize(rows[False]), summarize(rows[True])
    return {"study": "synthetic_controlled_seed_context", "case_count": len(fixtures), "repeats": repeats,
            "generation_calls": 0, "baseline": baseline, "expanded": expanded,
            "mean_added_preparation_ms": expanded["mean_total_preparation_ms"] - baseline["mean_total_preparation_ms"]}


def build_seed_pool_fixtures():
    """Broad ranked pools, including cap pressure, existing neighbors and other sources.

    Twelve-candidate cases match the diagnostic's approximate pool depth. Other
    cases intentionally fill the 24-chunk cap to expose the old seed-reservation
    failure. These controlled rankings are not learned/private retrieval results.
    """
    initial = build_context_fixtures()
    payroll = DocumentChunk(chunk_id="synthetic-payroll-0001", text="Payroll staff submit timesheets by Friday.",
                            source_filename="synthetic-payroll.pdf", source_path="synthetic://payroll",
                            section_path=["Payroll"], metadata={"chunk_index": 1})
    mixed = tuple(chunk.model_copy(update={"chunk_id": chunk.chunk_id.replace("synthetic-split", "synthetic-multidoc"),
                                          "source_filename": "synthetic-multidoc.pdf", "source_path": "synthetic://multidoc"})
                  for chunk in initial[0].chunks)
    initial.append(ContextFixture(
        BenchmarkCase(id="S011", category="multi_chunk",
                      question="What leave allowance, approval and payroll timesheet deadline rules apply?",
                      required_chunk_ids=[chunk.chunk_id for chunk in [*mixed, payroll]]),
        (*mixed, payroll),
        (RetrievalResult(rank=1, score=1, chunk_id=mixed[0].chunk_id, chunk=mixed[0]),),
    ))
    fixtures = []
    for index, fixture in enumerate(initial):
        pool = [result.chunk for result in fixture.seeds]
        extra = [chunk for chunk in fixture.chunks if chunk.source_filename == "synthetic-payroll.pdf"]
        # One control has its valid neighbors already retrieved: additions must be zero.
        if index == 9:
            pool = list(fixture.chunks)
        records = list(fixture.chunks)
        target = 12 if index < 2 else 24
        noise_index = 0
        while len(pool) < target:
            if len(pool) == 4 and extra:
                pool.extend(extra)
                continue
            noise_index += 1
            document = f"synthetic-noise-{fixture.case.id}-{noise_index}"
            noise = DocumentChunk(chunk_id=f"{document}-0001", text="Synthetic unrelated archive inventory entry.",
                                  source_filename=document + ".pdf", source_path="synthetic://" + document,
                                  section_path=["Archive"], metadata={"chunk_index": 1})
            records.append(noise)
            pool.append(noise)
        ranked = tuple(RetrievalResult(rank=rank, score=1 / rank, chunk_id=chunk.chunk_id, chunk=chunk)
                       for rank, chunk in enumerate(pool, 1))
        fixtures.append(ContextFixture(fixture.case, tuple(records), ranked))
    return fixtures


def compare_seed_strategies(scoring_model, *, repeats=3):
    """A: no expansion; B: previous all-seed behavior; C: four seeds + bounded merge."""
    if repeats < 1:
        raise ValueError("Synthetic repeat count must be positive.")
    fixtures = build_seed_pool_fixtures()
    chunks = [chunk for fixture in fixtures for chunk in fixture.chunks]
    catalog = DocumentAuthorityCatalog(chunks, as_of=date(2026, 1, 1))
    old = ContextualNeighborExpander(chunks, config=NeighborExpansionConfig(
        enabled=True, neighbor_seed_count=64, neighbor_non_seed_count=0))
    top = ContextualNeighborExpander(chunks, config=NeighborExpansionConfig(enabled=True))
    selector = StatementEvidenceSelector(scoring_model)
    arms = {"no_expansion": None, "expand_all_candidates": old, "top_seed_expansion": top}
    selector.select(fixtures[0].case.question, fixtures[0].seeds)
    measurements = {name: [] for name in arms}
    for repeat in range(repeats):
        names = list(arms)
        names = names[repeat % 3:] + names[:repeat % 3]
        for fixture in fixtures:
            required = set(fixture.case.required_chunk_ids)
            original_ids = {item.chunk_id for item in fixture.seeds}
            gold = [RetrievalResult(rank=i, score=0, chunk_id=chunk.chunk_id, chunk=chunk)
                    for i, chunk in enumerate(fixture.chunks, 1) if chunk.chunk_id in required]
            gold_units = {_unit_key(unit) for unit in extract_evidence_units(gold)}
            for name in names:
                started = time.perf_counter()
                authority = catalog.resolve(fixture.case.question, fixture.seeds)
                expander = arms[name]
                expansion = expander.expand(fixture.case.question, authority.evidence, catalog) if expander else None
                evidence = expansion.evidence if expansion else authority.evidence
                pack = selector.select(fixture.case.question, evidence, deduplicate_statements=expander is not None)
                elapsed = time.perf_counter() - started
                ids = {item.chunk_id for item in evidence}
                unit_ids = {_unit_key(unit) for unit in extract_evidence_units(evidence)}
                pack_ids = {_unit_key(unit) for unit in pack.units}
                details = expansion.diagnostics if expansion else None
                measurements[name].append({
                    "novel": len(ids - original_ids), "useful_novel": len((ids - original_ids) & required),
                    "candidate_recall": len(unit_ids & gold_units) / len(gold_units),
                    "pack_recall": len(pack_ids & gold_units) / len(gold_units),
                    "complete": gold_units <= pack_ids, "chunks": len(evidence),
                    "statements": pack.candidate_count,
                    "duplicates": details.deduplicated_count if details else 0,
                    "proposed": details.proposed_chunk_count if details else len(evidence),
                    "after_duplicates": len(evidence) - len(ids),
                    "statement_duplicates": pack.deduplicated_statement_count,
                    "ranking_ms": pack.selection_seconds * 1000,
                    "expansion_ms": details.expansion_seconds * 1000 if details else 0,
                    "total_ms": elapsed * 1000,
                })

    def summary(rows):
        return {
            "novel_neighbors_per_pass": sum(row["novel"] for row in rows) / repeats,
            "novel_useful_neighbors_per_pass": sum(row["useful_novel"] for row in rows) / repeats,
            "candidate_unit_recall": mean(row["candidate_recall"] for row in rows),
            "pack_unit_recall": mean(row["pack_recall"] for row in rows),
            "complete_pack_rate": mean(row["complete"] for row in rows),
            "mean_candidate_chunks": mean(row["chunks"] for row in rows),
            "statement_candidates_per_pass": sum(row["statements"] for row in rows) / repeats,
            "duplicates_before_dedup_per_pass": sum(row["duplicates"] for row in rows) / repeats,
            "duplicate_rate_before_dedup": sum(row["duplicates"] for row in rows) / sum(row["proposed"] for row in rows),
            "duplicates_after_dedup_per_pass": sum(row["after_duplicates"] for row in rows) / repeats,
            "statement_duplicates_per_pass": sum(row["statement_duplicates"] for row in rows) / repeats,
            "mean_ranking_ms": mean(row["ranking_ms"] for row in rows),
            "p95_ranking_ms": float(np.percentile([row["ranking_ms"] for row in rows], 95)),
            "mean_expansion_ms": mean(row["expansion_ms"] for row in rows),
            "mean_total_preparation_ms": mean(row["total_ms"] for row in rows),
        }
    report = {"study": "synthetic_broad_pool_seed_selection", "case_count": len(fixtures),
              "repeats": repeats, "generation_calls": 0,
              "pool_depths": sorted({len(fixture.seeds) for fixture in fixtures}),
              "seed_count": 4, "non_seed_count": 8, "global_cap": 24,
              "arms": {name: summary(rows) for name, rows in measurements.items()}}
    report["novel_useful_context_demonstrated"] = report["arms"]["top_seed_expansion"]["novel_useful_neighbors_per_pass"] > 0
    return report
