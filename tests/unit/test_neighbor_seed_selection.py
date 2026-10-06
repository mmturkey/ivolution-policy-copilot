from dataclasses import asdict
import json

import pytest

from app.evaluation.benchmark import BenchmarkCase
from app.evaluation.neighbors import diagnose_neighbor_cases
from app.evaluation.synthetic_neighbors import compare_seed_strategies
from app.generation.authority import DocumentAuthorityCatalog
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.neighbors import ContextualNeighborExpander, NeighborExpansionConfig, neighbor_expander_from_args
from scripts.diagnose_generation import parse_args


def chunk(index, text="Employees require written approval.", *, document="synthetic-policy", section="Policy", metadata=None):
    return DocumentChunk(chunk_id=f"{document}-{index:04d}", text=text,
                         source_filename=document + ".pdf", source_path="synthetic://" + document,
                         page_numbers=[index], section_path=[section],
                         metadata={"chunk_index": index, **(metadata or {})})


def result(record, rank):
    return RetrievalResult(rank=rank, score=100 - rank, chunk_id=record.chunk_id, chunk=record)


def scenario():
    local = [chunk(4, "Only permanent employees qualify for annual leave."),
             chunk(5, "Employees receive 24 days of annual leave."),
             chunk(6, "Employees require written approval for annual leave.")]
    other = [chunk(1, "Synthetic unrelated inventory entry.", document=f"synthetic-other-{index}") for index in range(11)]
    other[3].text = "Payroll staff submit timesheets by Friday."
    pool = [result(local[1], 1), *[result(record, rank) for rank, record in enumerate(other, 2)]]
    return [*local, *other], pool


def test_four_high_ranked_seeds_gain_unseen_neighbors_and_keep_non_seeds():
    records, pool = scenario()
    before = [item.model_dump() for item in pool]
    expander = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True))
    outcome = expander.expand("What are the leave and payroll rules?", list(reversed(pool)), DocumentAuthorityCatalog(records))
    ids = {item.chunk_id for item in outcome.evidence}
    assert outcome.diagnostics.seed_chunk_ids == tuple(item.chunk_id for item in pool[:4])
    assert {records[0].chunk_id, records[2].chunk_id} <= ids
    assert pool[4].chunk_id in ids and pool[-1].chunk_id in ids
    assert outcome.diagnostics.neighbor_added_count == 2
    assert outcome.diagnostics.non_seed_retained_count == 8
    assert outcome.diagnostics.authoritative_candidate_count == 12
    assert outcome.diagnostics.merged_candidate_count == 14
    assert [item.model_dump() for item in pool] == before
    assert [item.rank for item in outcome.evidence] == list(range(1, len(outcome.evidence) + 1))


def test_existing_candidates_are_rediscoveries_not_novel_additions():
    records, pool = scenario()
    pool = [*pool[:4], result(records[0], 5), result(records[2], 6)]
    outcome = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True)).expand(
        "What leave rules apply?", pool, DocumentAuthorityCatalog(records))
    assert outcome.diagnostics.neighbor_added_count == 0
    assert outcome.diagnostics.neighbor_rediscovered_count == 2
    assert outcome.diagnostics.non_seed_retained_count == 2
    assert outcome.diagnostics.deduplicated_count == 2


def test_bounded_merge_keeps_complementary_document_in_statement_pool():
    records, pool = scenario()
    outcome = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True, neighbor_non_seed_count=2)).expand(
        "What are the leave and payroll rules?", pool, DocumentAuthorityCatalog(records))
    assert pool[4].chunk_id in {item.chunk_id for item in outcome.evidence}
    assert outcome.diagnostics.non_seed_retained_count == 2
    assert outcome.diagnostics.non_seed_omitted_count == 6
    assert len(outcome.evidence) == 8
    assert len(records) == 14 and len(pool) == 12


def test_tight_budget_reserves_other_document_and_reports_omissions():
    records, pool = scenario()
    outcome = ContextualNeighborExpander(records, config=NeighborExpansionConfig(
        enabled=True, max_expanded_chunks_total=6)).expand("What are the leave rules?", pool, DocumentAuthorityCatalog(records))
    assert len(outcome.evidence) == 6
    assert set(item.chunk_id for item in pool[:5]) <= {item.chunk_id for item in outcome.evidence}
    assert outcome.diagnostics.neighbor_added_count == 1
    assert outcome.diagnostics.non_seed_retained_count == 1
    assert outcome.diagnostics.budget_dropped_count == 8


def test_authority_is_resolved_before_top_seed_selection_and_non_seed_merge():
    records, pool = scenario()
    old = [chunk(1, "Document: Synthetic Leave\nVersion: 1\nEffective: 2023-01-01", document="synthetic-policy-superseded"),
           chunk(5, "Employees receive 18 days of annual leave.", document="synthetic-policy-superseded"),
           chunk(6, "Employees require approval for annual leave.", document="synthetic-policy-superseded")]
    current = chunk(1, "Document: Synthetic Leave\nVersion: 2\nEffective: 2025-01-01")
    records += [current, *old]
    pool = [result(old[1], 1), *[item.model_copy(update={"rank": item.rank + 1}) for item in pool], result(old[2], 14)]
    expander = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True))
    outcome = expander.expand("What is the current annual leave rule?", pool, DocumentAuthorityCatalog(records))
    assert outcome.diagnostics.seed_chunk_ids[0] == records[1].chunk_id
    assert not any("superseded" in item.chunk_id for item in outcome.evidence)
    assert expander.expand("What was the annual leave rule on 2024-01-01?", pool, DocumentAuthorityCatalog(records)).evidence == ()
    historical_pool = [item for item in pool if item.chunk.source_filename in {"synthetic-policy.pdf", "synthetic-policy-superseded.pdf"}]
    historical = expander.expand("What was the annual leave rule on 2024-01-01?", historical_pool, DocumentAuthorityCatalog(records))
    assert old[1].chunk_id in {item.chunk_id for item in historical.evidence}
    assert not any(item.chunk.source_filename == "synthetic-policy.pdf" for item in historical.evidence)


def test_boilerplate_cannot_enter_as_seed_neighbor_or_non_seed():
    records, pool = scenario()
    records[0].metadata["retrieval_excluded"] = True
    removed_other = pool[4].chunk_id
    pool.append(result(records[0], 13))
    outcome = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True),
                                         excluded_chunk_ids=[removed_other]).expand(
        "What leave rules apply?", pool, DocumentAuthorityCatalog(records))
    ids = {item.chunk_id for item in outcome.evidence}
    assert records[0].chunk_id not in ids and removed_other not in ids
    assert records[2].chunk_id in ids
    assert outcome.diagnostics.neighbor_skipped_boilerplate_count >= 2


def test_table_continuity_survives_seed_limiting_without_merging_unrelated_rows():
    def table(ref, region):
        return {"self_ref": ref, "headers": ["Region", "Rate"], "rows": [[region, 80]]}
    records = [chunk(4, "| North | 80 |", metadata={"tables": [table("#/tables/0", "North")]}),
               chunk(5, "| South | 80 |", metadata={"tables": [table("#/tables/0", "South")]}),
               chunk(6, "| West | 80 |", section="Continuation", metadata={"tables": [table("#/tables/0", "West")]}),
               chunk(7, "| East | 80 |", metadata={"tables": [table("#/tables/1", "East")]})]
    outcome = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True, neighbor_seed_count=1)).expand(
        "What are the travel rates?", [result(records[1], 1)], DocumentAuthorityCatalog(records))
    assert [item.chunk_id for item in outcome.evidence] == [item.chunk_id for item in records[:3]]
    assert all(item.chunk.metadata["tables"][0]["headers"] == ["Region", "Rate"] for item in outcome.evidence)


def test_overlapping_seed_and_duplicate_pool_ids_deduplicate_globally():
    records = [chunk(index) for index in (4, 5, 6, 7)]
    pool = [result(records[1], 1), result(records[2], 2), result(records[1], 3)]
    outcome = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True, neighbor_seed_count=2)).expand(
        "What is the leave rule?", pool, DocumentAuthorityCatalog(records))
    assert [item.chunk_id for item in outcome.evidence] == [item.chunk_id for item in records]
    assert outcome.diagnostics.neighbor_added_count == 2
    assert outcome.diagnostics.deduplicated_count == 3


@pytest.mark.parametrize("options", [{"neighbor_seed_count": 0}, {"neighbor_seed_count": 65},
                                     {"neighbor_non_seed_count": -1}, {"neighbor_non_seed_count": 65}])
def test_invalid_seed_and_merge_configuration(options):
    with pytest.raises(ValueError):
        NeighborExpansionConfig(**options)


def test_cli_seed_count_is_configurable_and_defaults_stay_opt_in():
    args = parse_args(["--benchmark", "synthetic.jsonl", "--chunks-file", "synthetic-chunks.jsonl"])
    assert args.neighbor_seed_count == 4 and args.neighbor_non_seed_count == 8
    assert neighbor_expander_from_args([], args) is None
    args = parse_args(["--benchmark", "synthetic.jsonl", "--chunks-file", "synthetic-chunks.jsonl",
                       "--neighbor-expansion", "--neighbor-seed-count", "3", "--neighbor-non-seed-count", "5"])
    config = neighbor_expander_from_args([], args).config
    assert config.neighbor_seed_count == 3 and config.neighbor_non_seed_count == 5


def test_new_metadata_only_diagnostics_do_not_emit_private_values():
    records, pool = scenario()
    records[0].text = "SYNTHETIC_SECRET_EVIDENCE"
    case = BenchmarkCase(id="SYN-SAFE", category="factual", question="SYNTHETIC_SECRET_QUESTION",
                         required_chunk_ids=[pool[0].chunk_id])
    class Retriever:
        def search(self, question, *, top_k):
            return pool
    expander = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True))
    report = diagnose_neighbor_cases([case], Retriever(), DocumentAuthorityCatalog(records), expander, top_k=12)
    assert report["aggregate"]["neighbor_added_count"] == 2
    assert report["aggregate"]["non_seed_retained_count"] == 8
    assert "SECRET" not in json.dumps(report) and "synthetic://" not in json.dumps(report)
    assert set(report["cases"][0]) == {"case_id", *asdict(expander.expand(case.question, pool, DocumentAuthorityCatalog(records)).diagnostics)}


def test_three_arm_comparison_adds_novel_useful_context_not_just_rediscoveries():
    class Scorer:
        def predict(self, pairs):
            return [0.0 if "unrelated archive" in text else 10.0 for _, text in pairs]
    report = compare_seed_strategies(Scorer(), repeats=1)
    assert report["case_count"] == 11 and report["generation_calls"] == 0
    assert report["pool_depths"] == [12, 24]
    assert report["novel_useful_context_demonstrated"] is True
    a, b, c = [report["arms"][name] for name in ("no_expansion", "expand_all_candidates", "top_seed_expansion")]
    assert a["novel_neighbors_per_pass"] == 0
    assert c["novel_useful_neighbors_per_pass"] > b["novel_useful_neighbors_per_pass"] > 0
    assert c["pack_unit_recall"] == c["complete_pack_rate"] == 1.0
    assert c["mean_candidate_chunks"] < a["mean_candidate_chunks"]
    assert c["duplicates_before_dedup_per_pass"] > 0
    assert c["duplicates_after_dedup_per_pass"] == 0
    assert "question" not in json.dumps(report) and "synthetic-" not in json.dumps(report)
