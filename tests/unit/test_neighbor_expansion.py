from dataclasses import asdict
from datetime import date
import json

import pytest

from app.config import Settings
from app.evaluation.benchmark import BenchmarkCase
from app.evaluation.neighbors import diagnose_neighbor_cases
from app.generation.authority import DocumentAuthorityCatalog
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.service import GenerationDiagnostics, GroundedGenerationService
from app.ingestion.documents import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.neighbors import ContextualNeighborExpander, NeighborExpansionConfig
from scripts import diagnose_generation as diagnostic
from scripts import evaluate_benchmark as benchmark


def chunk(index, text=None, *, document="synthetic-policy", section="Leave", metadata=None):
    return DocumentChunk(chunk_id=f"{document}-{index:04d}",
                         text=text or f"Synthetic rule number {index} applies to employees.",
                         source_filename=document + ".pdf", source_path="synthetic://" + document,
                         page_numbers=[max(1, index // 2)], section_path=[section] if section else [],
                         metadata={"chunk_index": index, **(metadata or {})})


def result(record, rank=1):
    return RetrievalResult(rank=rank, chunk_id=record.chunk_id, score=10.0 / rank, chunk=record)


def expand(records, indexes=(5,), *, excluded=(), question="What is the annual leave rule?", config=None):
    expander = ContextualNeighborExpander(records, config=config or NeighborExpansionConfig(enabled=True),
                                         excluded_chunk_ids=excluded)
    seeds = [result(next(record for record in records if record.metadata["chunk_index"] == index), rank)
             for rank, index in enumerate(indexes, 1)]
    return expander.expand(question, seeds, DocumentAuthorityCatalog(records, as_of=date(2026, 1, 1)))


def indexes(expansion):
    return [item.chunk.metadata["chunk_index"] for item in expansion.evidence]


@pytest.mark.parametrize("before,after", [
    ("Only permanent employees qualify.", "Employees receive 24 days of annual leave."),
    ("Leave approval must be recorded.", "Except contractors, employees qualify for carryover."),
    ("If employees complete probation, they qualify.", "The annual leave allowance is 24 days."),
])
def test_split_fact_exception_condition_and_default_window(before, after):
    records = [chunk(4, before), chunk(5, "Annual leave is governed by this rule."), chunk(6, after)]
    outcome = expand(records)
    assert indexes(outcome) == [4, 5, 6]
    assert outcome.diagnostics.neighbor_added_count == 2
    assert outcome.diagnostics.deduplicated_count == 0


@pytest.mark.parametrize("present,expected", [([3, 5, 6, 7], [5, 6, 7]), ([3, 4, 5, 7], [3, 4, 5])])
def test_missing_side_prefers_second_on_available_side(present, expected):
    assert indexes(expand([chunk(index) for index in present])) == expected


def test_overlapping_windows_deduplicate_and_preserve_document_order():
    outcome = expand([chunk(index) for index in (4, 5, 6, 7)], (5, 6))
    assert indexes(outcome) == [4, 5, 6, 7]
    assert outcome.diagnostics.proposed_chunk_count == 6
    assert outcome.diagnostics.deduplicated_count == 2


def test_document_boundary_cannot_supply_neighbor():
    records = [chunk(5), chunk(6, document="synthetic-other-document")]
    assert indexes(expand(records)) == [5]


def test_version_authority_is_enforced_and_historical_expansion_still_works():
    def version(name, version, effective):
        return [chunk(1, f"Document: Synthetic Leave\nVersion: {version}\nEffective: {effective}\nOwner: HR", document=name),
                chunk(5, "Employees receive annual leave.", document=name),
                chunk(6, "Employees must obtain leave approval.", document=name)]
    current, old = version("synthetic-policy-current", 2, "2025-01-01"), version("synthetic-policy-superseded", 1, "2023-01-01")
    records = [*current, *old]
    catalog = DocumentAuthorityCatalog(records, as_of=date(2026, 1, 1))
    expander = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True))
    seeds = [result(old[1]), result(current[1], 2)]
    actual = expander.expand("What is the current annual leave rule?", seeds, catalog)
    assert {item.chunk.source_filename for item in actual.evidence} == {current[1].source_filename}
    historical = expander.expand("What was the annual leave rule on 2024-01-01?", seeds, catalog)
    assert {item.chunk.source_filename for item in historical.evidence} == {old[1].source_filename}
    assert len(historical.evidence) == 2


def test_authority_conflict_and_lone_obsolete_seed_cannot_bypass_filtering():
    records = [chunk(5, document="synthetic-policy"), chunk(6, document="synthetic-policy-superseded")]
    expander = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True))
    active = expander.expand("What is the leave rule?", [result(record) for record in records], DocumentAuthorityCatalog(records))
    assert [item.chunk_id for item in active.evidence] == [records[0].chunk_id]
    conflicting = [chunk(1, "Document: Synthetic Leave\nVersion: 2\nEffective: 2025-01-01", document=name)
                   for name in ("synthetic-copy-a", "synthetic-copy-b")]
    conflicting += [chunk(5, document=name) for name in ("synthetic-copy-a", "synthetic-copy-b")]
    assert ContextualNeighborExpander(conflicting, config=NeighborExpansionConfig(enabled=True)).expand(
        "What is the leave rule?", [result(item) for item in conflicting[2:]], DocumentAuthorityCatalog(conflicting)
    ).evidence == ()
    lone = [chunk(5, document="synthetic-policy-superseded"), chunk(6, document="synthetic-policy-superseded")]
    assert expand(lone).evidence == ()


def test_boilerplate_skipped_then_bounded_second_chunk_found():
    records = [chunk(index) for index in (3, 4, 5)]
    records[1].metadata["retrieval_excluded"] = True
    outcome = expand(records, excluded=[records[1].chunk_id])
    assert indexes(outcome) == [3, 5]
    assert outcome.diagnostics.neighbor_skipped_boilerplate_count == 1
    assert all(item.chunk_id != records[1].chunk_id for item in outcome.evidence)


def test_metadata_only_neighbor_not_answer_evidence_and_fallback_used():
    records = [chunk(4, "Document: Synthetic Leave\nVersion: 2\nEffective: 2025-01-01\nOwner: HR"),
               chunk(5), chunk(6), chunk(7)]
    outcome = expand(records)
    assert indexes(outcome) == [5, 6, 7]
    assert outcome.diagnostics.neighbor_skipped_metadata_count == 1


def test_mixed_metadata_and_fact_uses_existing_cleaned_authority_view():
    records = [chunk(4, "Document: Synthetic Leave\nVersion: 2\nEffective: 2025-01-01\nOwner: HR\nEmployees must retain approval."), chunk(5)]
    outcome = expand(records)
    assert indexes(outcome) == [4, 5]
    assert outcome.evidence[0].chunk.text == "Employees must retain approval."
    assert "Document:" in records[0].text


def test_header_only_neighbor_not_standalone_factual_evidence():
    records = [chunk(4, "Leave"), chunk(5), chunk(6), chunk(7)]
    assert indexes(expand(records)) == [5, 6, 7]


def test_table_continuation_preserves_headers_and_blocks_unrelated_table():
    table = lambda ref, name, value: {"self_ref": ref, "headers": ["Destination", "Rate"],
                                    "rows": [[name, value]]}
    records = [chunk(4, "| North | 80 |", metadata={"tables": [table("#/tables/0", "North", 80)]}),
               chunk(5, "| South | 60 |", metadata={"tables": [table("#/tables/0", "South", 60)]}),
               chunk(6, "| West | 40 |", section="Different section", metadata={"tables": [table("#/tables/0", "West", 40)]}),
               chunk(7, "| East | 90 |", metadata={"tables": [table("#/tables/1", "East", 90)]})]
    outcome = expand(records)
    assert indexes(outcome) == [4, 5, 6]
    assert all(item.chunk.metadata["tables"][0]["headers"] == ["Destination", "Rate"] for item in outcome.evidence)
    units = extract_evidence_units(outcome.evidence)
    assert all(unit.kind == "table_row" and "Destination" in unit.table["headers"] for unit in units)
    assert indexes(expand([records[1], records[3]], (5,))) == [5]


def test_section_boundary_blocks_farther_search_even_if_section_returns():
    records = [chunk(4), chunk(5), chunk(6, section="Other policy"), chunk(7)]
    outcome = expand(records)
    assert indexes(outcome) == [4, 5]
    assert outcome.diagnostics.neighbor_skipped_boundary_count == 1


def test_different_section_heading_blocks_search_not_just_heading_text():
    records = [chunk(5), chunk(6, "Other policy", section="Other policy"), chunk(7)]
    outcome = expand(records)
    assert indexes(outcome) == [5]
    assert outcome.diagnostics.neighbor_skipped_boundary_count == 1


def test_global_per_seed_and_search_budgets():
    records = [chunk(index) for index in range(1, 12)]
    outcome = expand(records, (5, 6), config=NeighborExpansionConfig(enabled=True, max_expanded_chunks_total=3))
    assert len(outcome.evidence) == 3
    assert {5, 6} <= set(indexes(outcome))
    assert outcome.diagnostics.budget_dropped_count == 1
    assert indexes(expand([chunk(2), chunk(5), chunk(8)])) == [5]


def test_configurable_direction_and_disabled_default():
    records = [chunk(index) for index in (3, 4, 5, 6, 7)]
    assert indexes(expand(records, config=NeighborExpansionConfig(enabled=True, chunks_before=2, chunks_after=0))) == [3, 4, 5]
    assert indexes(expand(records, config=NeighborExpansionConfig())) == [5]


@pytest.mark.parametrize("options", [{"chunks_before": 2, "chunks_after": 2}, {"max_search_distance": 5},
                                     {"max_expanded_chunks_total": 0}, {"chunks_before": -1}])
def test_invalid_configuration(options):
    with pytest.raises(ValueError):
        NeighborExpansionConfig(**options)


def test_original_ids_pages_metadata_and_raw_records_unchanged():
    records = [chunk(index) for index in (4, 5, 6)]
    before = [record.model_dump() for record in records]
    outcome = expand(records)
    assert [record.model_dump() for record in records] == before
    assert [item.chunk.model_dump() for item in outcome.evidence] == before
    assert [item.rank for item in outcome.evidence] == [1, 2, 3]


def test_ambiguous_order_refuses_to_guess_neighbors():
    records = [chunk(5), chunk(5, document="synthetic-policy")]
    records[1].chunk_id = "synthetic-policy-distinct-id"
    assert indexes(expand(records)) == [5]


class FlatScorer:
    def predict(self, pairs):
        from app.generation.answerability import CONTENT_FREE_RESPONSES
        return [0.0 if text in CONTENT_FREE_RESPONSES else 1.0 for _, text in pairs]


def test_service_expands_after_authority_before_selector_with_unchanged_generation_rules():
    records = [chunk(4, "Employees must obtain leave approval."), chunk(5, "Employees receive 24 days of annual leave."),
               chunk(6, "Employees must retain leave approval.")]
    class FakeGenerator:
        def __init__(self):
            self.prompts = []
        def generate(self, prompt):
            self.prompts.append(prompt)
            return json.dumps({"status": "answered", "evidence_ids": ["E1"]})
    class SeedScorer:
        def predict(self, pairs):
            return [10.0 if "24 days" in text else 0.0 for _, text in pairs]
    generator = FakeGenerator()
    service = GroundedGenerationService(generator, authority_chunks=records,
        evidence_selector=StatementEvidenceSelector(SeedScorer()),
        neighbor_expander=ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True)))
    trace = GenerationDiagnostics()
    answer = service.answer("How many annual leave days do employees receive?", [result(records[1])], diagnostics=trace)
    assert answer.status == "answered"
    assert trace.neighbor_added_count == 2
    assert trace.generation_calls == 1
    assert service.min_token_overlap == 0.65 and service.generation_mode == "extractive"
    assert service.min_semantic_score is None
    assert {citation.chunk_id for citation in answer.citations} == {records[1].chunk_id}


def test_safe_diagnostics_do_not_emit_text_metadata_values_or_paths():
    records = [chunk(4, "SYNTHETIC_SECRET_NEIGHBOR"), chunk(5, "SYNTHETIC_SECRET_SEED"), chunk(6, "SYNTHETIC_SECRET_OTHER")]
    case = BenchmarkCase(id="SAFE001", category="factual", question="SYNTHETIC_SECRET_QUESTION",
                         reference_answer="SYNTHETIC_SECRET_ANSWER", required_chunk_ids=[records[1].chunk_id])
    class Retriever:
        def search(self, question, *, top_k):
            return [result(records[1])]
    expander = ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True))
    report = diagnose_neighbor_cases([case], Retriever(), DocumentAuthorityCatalog(records), expander, top_k=1)
    encoded = json.dumps(report)
    assert "SECRET" not in encoded and "synthetic://" not in encoded
    generated = list(diagnostic.diagnose_cases([case], records, Retriever(), neighbor_expander=expander))
    assert generated[0]["neighbor_added_count"] == 2
    assert "SECRET" not in json.dumps(generated)


def test_cli_flags_default_off_and_settings_default_off(tmp_path):
    assert benchmark.parse_args([]).neighbor_expansion_enabled is False
    settings = Settings(api_key="synthetic", ollama_base_url="http://localhost:11434", ollama_model="synthetic",
                        source_dir=tmp_path, index_dir=tmp_path, model_artifacts_dir=tmp_path)
    assert settings.neighbor_expansion_enabled is False


def test_exact_statement_dedup_is_opt_in_and_retains_provenance():
    records = [chunk(4, "Employees require written approval."), chunk(5, "Employees receive annual leave."),
               chunk(6, "Employees require written approval."),
               chunk(7, "Employees require written approval.", section="Different rule"),
               chunk(4, "Employees require written approval.", document="synthetic-other-policy")]
    evidence = [result(record, rank) for rank, record in enumerate(records, 1)]
    selector = StatementEvidenceSelector(FlatScorer())
    assert selector.select("What approvals apply?", evidence).candidate_count == 5
    pack = selector.select("What approvals apply?", evidence, deduplicate_statements=True)
    assert pack.candidate_count == 4 and pack.deduplicated_statement_count == 1
    assert records[0].chunk_id in {unit.chunk.chunk_id for unit in pack.units}
    assert records[2].chunk_id not in {unit.chunk.chunk_id for unit in pack.units}
    assert records[3].chunk_id in {unit.chunk.chunk_id for unit in pack.units}
    assert records[4].chunk_id in {unit.chunk.chunk_id for unit in pack.units}


def test_neighbor_can_be_cited_and_grounded_without_new_model_or_rule_changes():
    records = [chunk(4, "Employees require written approval for annual leave."),
               chunk(5, "Employees receive 24 days of annual leave.")]
    class ApprovalScorer:
        def predict(self, pairs):
            return [10.0 if "approval" in text else 0.0 for _, text in pairs]
    class Generator:
        def generate(self, prompt):
            return json.dumps({"status": "answered", "evidence_ids": ["E1"]})
    model = ApprovalScorer()
    selector = StatementEvidenceSelector(model)
    service = GroundedGenerationService(Generator(), authority_chunks=records, evidence_selector=selector,
        neighbor_expander=ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True)))
    answer = service.answer("What annual leave approval is required?", [result(records[1])])
    assert answer.status == "answered"
    assert answer.citations[0].chunk_id == records[0].chunk_id
    assert answer.citations[0].page_numbers == records[0].page_numbers
    assert selector.scoring_model is model and service.min_token_overlap == 0.65


def test_generation_selector_never_observes_superseded_candidates():
    records = []
    for document, version, value in (("synthetic-current", 2, 24), ("synthetic-superseded", 1, 18)):
        records.extend([chunk(1, f"Document: Synthetic Leave\nVersion: {version}\nEffective: 202{version + 3}-01-01", document=document),
                        chunk(5, f"Employees receive {value} days of annual leave.", document=document),
                        chunk(6, "Employees require written approval for annual leave.", document=document)])
    class ObservingSelector(StatementEvidenceSelector):
        def select(self, question, evidence, **kwargs):
            assert evidence and all(item.chunk.source_filename == "synthetic-current.pdf" for item in evidence)
            return super().select(question, evidence, **kwargs)
    class Generator:
        def generate(self, prompt):
            assert "18 days" not in prompt and "synthetic-superseded" not in prompt
            return json.dumps({"status": "answered", "evidence_ids": ["E1"]})
    service = GroundedGenerationService(Generator(), authority_chunks=records,
        evidence_selector=ObservingSelector(FlatScorer()),
        neighbor_expander=ContextualNeighborExpander(records, config=NeighborExpansionConfig(enabled=True)))
    answer = service.answer("What is the current annual leave rule?", [result(records[4]), result(records[1], 2)])
    assert answer.status == "answered"
    assert all(citation.source_filename == "synthetic-current.pdf" for citation in answer.citations)


def test_manual_remove_cannot_return_as_neighbor_but_keep_can():
    from app.evaluation.manual_boilerplate import _review_rows, apply_review

    records = [chunk(1, "Employees receive annual leave after completing probation and obtaining written approval from their assigned manager.", section=""),
               chunk(2, "Synthetic imprint marker", section=""), chunk(3, "Synthetic ledger marker", section="")]
    rows = _review_rows(records)
    assert len(rows) == 2
    for row in rows:
        row["manual_decision"] = "REMOVE" if row["chunk_id"] == records[1].chunk_id else "KEEP"
    marked = apply_review(records, rows)
    outcome = expand(marked, (1,))
    assert indexes(outcome) == [1, 3]
    assert all(item.chunk_id != records[1].chunk_id for item in outcome.evidence)
    assert "retrieval_excluded" not in records[1].metadata


def test_expanded_model_diagnostic_requires_explicit_cases_before_model_loading(monkeypatch, capsys):
    args = diagnostic.parse_args(["--benchmark", "synthetic.jsonl", "--chunks-file", "synthetic-chunks.jsonl",
                                  "--check", "generation", "--neighbor-expansion"])
    monkeypatch.setattr(diagnostic, "parse_args", lambda: args)
    monkeypatch.setattr(diagnostic, "load_benchmark_jsonl", lambda path: [])
    monkeypatch.setattr(diagnostic, "load_document_chunks_jsonl", lambda path: [])
    def forbidden(*args, **kwargs):
        pytest.fail("No retrieval model or Ollama may load without explicit case selection.")
    monkeypatch.setattr(diagnostic, "_build_retrievers", forbidden)
    monkeypatch.setattr(diagnostic, "_build_ollama_generator", forbidden)
    with pytest.raises(SystemExit):
        diagnostic.main()
    assert json.loads(capsys.readouterr().err) == {"status": "failed", "error_type": "ValueError"}


def test_synthetic_comparison_uses_identical_seeds_and_reports_separate_coverage():
    from app.evaluation.synthetic_neighbors import compare_context_expansion

    report = compare_context_expansion(FlatScorer(), repeats=1)
    assert report["case_count"] == 10 and report["generation_calls"] == 0
    before, after = report["baseline"], report["expanded"]
    assert before["raw_retrieval"] == after["raw_retrieval"]
    assert before["raw_retrieval"]["hit@10"] == 1.0
    assert before["complete_pack_rate"] < after["complete_pack_rate"] == 1.0
    assert after["pack_unit_recall"] == after["candidate_unit_recall"] == 1.0
    assert after["chunk_duplicate_rate_before_dedup"] > 0
    assert after["chunk_duplicate_rate_after_dedup"] == 0
    assert after["statement_duplicates_per_pass"] == 1
    assert "question" not in json.dumps(report) and "synthetic-" not in json.dumps(report)


def test_benchmark_retrieval_mode_reports_safe_expansion_without_generation(monkeypatch):
    records = [chunk(4, "SYNTHETIC_SECRET_NEIGHBOR"), chunk(5, "SYNTHETIC_SECRET_SEED")]
    case = BenchmarkCase(id="SAFE002", category="multi_chunk", question="SYNTHETIC_SECRET_QUESTION",
                         required_chunk_ids=[record.chunk_id for record in records])
    class Retriever:
        def search(self, question, *, top_k):
            return [result(records[1])]
    args = benchmark.parse_args(["--synthetic", "--mode", "retrieval", "--retrieval-config", "bm25",
                                 "--neighbor-expansion"])
    monkeypatch.setattr(benchmark, "_load_chunks", lambda args: records)
    monkeypatch.setattr(benchmark, "load_benchmark_jsonl", lambda path: [case])
    monkeypatch.setattr(benchmark, "_build_retrievers", lambda *args, **kwargs: {"bm25": Retriever()})
    monkeypatch.setattr(benchmark, "write_private_results", lambda *args, **kwargs: None)
    def forbidden(*args, **kwargs):
        pytest.fail("Retrieval-only expansion must not construct a generator.")
    monkeypatch.setattr(benchmark, "_build_ollama_generator", forbidden)
    report = benchmark.run(args)
    assert report["pipeline_metrics"] is None
    assert report["retrieval_metrics"]["bm25"]["hit@10"] == 1
    assert report["retrieval_metrics"]["bm25"]["full_evidence@10"] == 0
    assert report["neighbor_expansion"]["bm25"]["cases"][0]["neighbor_added_count"] == 1
    assert "SECRET" not in json.dumps(report) and "synthetic://" not in json.dumps(report)


def test_rag_service_settings_opt_in_reuses_selector_and_current_api_contract(tmp_path):
    from app.ingestion import IngestedDocument
    from app.services.rag_service import RagService, RetrievalState

    records = [chunk(4, "Employees require written approval for annual leave."),
               chunk(5, "Employees receive 24 days of annual leave.")]
    source = tmp_path / "synthetic.pdf"
    source.write_bytes(b"Synthetic placeholder; injected ingestion never reads PDF bytes.")
    settings = Settings(api_key="synthetic", ollama_base_url="http://localhost:11434", ollama_model="synthetic",
                        source_dir=tmp_path, index_dir=tmp_path, model_artifacts_dir=tmp_path,
                        neighbor_expansion_enabled=True)
    class Retriever:
        def search(self, question, *, top_k):
            return [result(records[1])]
    class Generator:
        def generate(self, prompt):
            return json.dumps({"status": "answered", "evidence_ids": ["E1"]})
    selector = StatementEvidenceSelector(FlatScorer())
    generation = GroundedGenerationService(Generator())
    service = RagService(settings, generation_service=generation,
        ingestion_runner=lambda paths: [IngestedDocument(source_filename="synthetic.pdf", source_path=str(source),
                                                         chunks=records, chunk_count=len(records), warnings=[])],
        index_builder=lambda chunks: RetrievalState(Retriever(), len(chunks), evidence_selector=selector))
    summary = service.ingest(["synthetic.pdf"])
    assert summary.chunks_created == 2
    assert service._state.evidence_selector is selector
    assert service._state.neighbor_expander is not None
    assert service.query("What annual leave rules apply?").status == "answered"
