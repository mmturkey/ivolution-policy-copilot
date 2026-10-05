"""Synthetic ranking, provenance and generation boundaries; no real model calls."""
import json
import pytest

from app.evaluation import BenchmarkCase, evaluate_retrieval
from app.evaluation.evidence_selection import evaluate_evidence_selection, synthetic_selection_cases
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units, selector_for_retriever
from app.generation.grounding import assess_grounding
from app.generation.prompting import build_grounded_prompt
from app.generation.service import GenerationDiagnostics, GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.rerank import CrossEncoderReranker, RerankingRetriever
from scripts.diagnose_generation import diagnose_cases
from scripts.evaluate_benchmark import _build_evidence_selector, parse_args


def evidence(*texts):
    return [RetrievalResult(rank=i, score=1, chunk_id=f"syn-{i}", chunk=DocumentChunk(
        chunk_id=f"syn-{i}", text=text, source_filename=f"synthetic-{i}.pdf", source_path=f"synthetic-{i}.pdf",
        page_numbers=[2, 3], section_path=["Synthetic section"],
    )) for i, text in enumerate(texts, 1)]


class Model:
    def __init__(self, scores):
        self.scores, self.calls, self.seen = scores, 0, []
    def predict(self, pairs):
        self.calls += 1
        self.seen.extend(pairs)
        return [self.scores(text) for _, text in pairs]


class Generator:
    def __init__(self, answer, ids):
        self.answer, self.ids, self.prompts = answer, ids, []
    def generate(self, prompt):
        self.prompts.append(prompt)
        return json.dumps(dict(status="answered", answer=self.answer, citation_chunk_ids=self.ids))


def test_relevant_sentence_beats_same_topic_distractor_and_preserves_source():
    items = evidence("Finance reviews expense claims. Managers approve expense claims.", "The cafeteria is open.")
    model = Model(lambda text: 9 if "Managers approve" in text else 2 if "Finance reviews" in text else -9)
    pack = StatementEvidenceSelector(model, max_statements=1).select("Who approves claims?", items)
    assert [unit.text for unit in pack.units] == ["Managers approve expense claims."]
    selected = pack.evidence[0].chunk
    assert selected.chunk_id == items[0].chunk_id
    assert selected.page_numbers == [2, 3] and selected.section_path == ["Synthetic section"]
    assert selected.source_filename == items[0].chunk.source_filename
    assert selected.source_path == items[0].chunk.source_path
    assert "Finance reviews" in items[0].chunk.text and "Finance reviews" not in selected.text
    assert pack.candidate_count == 3 and pack.selection_seconds >= 0


def test_table_selection_carries_headers_and_only_selected_row():
    case = next(case for case in synthetic_selection_cases() if case.category == "table")
    items = [RetrievalResult(rank=i, score=1, chunk_id=c.chunk_id, chunk=c) for i, c in enumerate(case.chunks, 1)]
    model = Model(lambda text: 9 if "Bolt = M8; Torque = 18 Nm" in text else -5)
    pack = StatementEvidenceSelector(model, max_statements=1).select(case.question, items)
    assert len(pack.units) == 1 and pack.units[0].kind == "table_row"
    selected = pack.evidence[0].chunk
    assert selected.metadata["tables"][0]["headers"] == ["Bolt", "Torque"]
    assert selected.metadata["tables"][0]["row_records"] == [{"Bolt": "M8", "Torque": "18 Nm"}]
    prompt = build_grounded_prompt(case.question, pack.evidence)
    assert "M8" in prompt and "18 Nm" in prompt
    assert "M6" not in prompt and "36 Nm" not in prompt
    assert prompt.count("Table row:") == 1


def test_list_intro_and_attached_exception_are_not_lost():
    items = evidence("Visitor registration requires:\n- A photo ID.\n- A host invitation.",
                     "Receipts are required. Except for prepaid meals, which use a booking reference.")
    units = extract_evidence_units(items)
    assert units[0].kind == units[1].kind == "list"
    assert all(unit.text.startswith("Visitor registration requires:") for unit in units[:2])
    assert len(units) == 3 and "Except for prepaid meals" in units[2].text


def test_contextual_headings_are_not_standalone_answer_candidates():
    units = extract_evidence_units(evidence("Synthetic section\n# Registration\nBring:\nA photo ID."))
    assert [unit.text for unit in units] == ["Bring: A photo ID."]


def test_multiple_documents_retained_and_unrelated_units_excluded():
    items = evidence("Managers approve claims.", "Claims are due within 7 days.", "Printers use paper.")
    pack = StatementEvidenceSelector(Model(lambda text: -8 if "Printers" in text else 8), max_statements=2).select("Who approves and when?", items)
    assert {result.chunk_id for result in pack.evidence} == {items[0].chunk_id, items[1].chunk_id}


def test_diversity_only_breaks_near_ties():
    items = evidence("First rule. Second rule.", "Other rule.")
    def choose(other_score):
        model = Model(lambda text: 10 if "First" in text else 9.9 if "Second" in text else other_score)
        return StatementEvidenceSelector(model, max_statements=2).select("Rules?", items)
    assert len(choose(9.8).evidence) == 2
    assert len(choose(3).evidence) == 1


def test_compact_pack_excludes_whole_overlong_units():
    items = evidence("A" * 2000, "A short rule.")
    pack = StatementEvidenceSelector(Model(lambda _: 8), max_chars=30).select("Rules?", items)
    assert len(pack.units) == 1 and pack.excluded_count == 1
    assert pack.units[0].text == "A short rule."


def test_generation_and_repair_receive_selected_evidence_only():
    items = evidence("Employees receive 24 days of annual leave. SYNTHETIC_UNSELECTED secret filler.")
    selector = StatementEvidenceSelector(Model(lambda text: -5 if "secret filler" in text else 8), max_statements=1)
    generator = Generator("Employees receive 24 days of annual leave.", [items[0].chunk_id])
    service = GroundedGenerationService(generator, generation_mode="freeform", evidence_selector=selector)
    trace = GenerationDiagnostics()
    answer = service.answer("Leave allowance?", items, diagnostics=trace)
    assert answer.status == "answered" and len(generator.prompts) == 1
    assert "SYNTHETIC_UNSELECTED" not in generator.prompts[0]
    assert trace.evidence_candidate_count == 2 and trace.evidence_selected_count == 1
    assert trace.selected_chunk_ids == (items[0].chunk_id,)
    assert service.min_token_overlap == .65 and service.min_semantic_score is None
    generator = Generator("SYNTHETIC_UNSELECTED secret filler.", [items[0].chunk_id])
    service = GroundedGenerationService(generator, generation_mode="freeform", evidence_selector=selector)
    assert service.answer("Leave allowance?", items).status == "refused"
    assert len(generator.prompts) <= 2


def test_high_relevance_cannot_override_final_numeric_grounding():
    items = evidence("Employees receive 24 days of annual leave.")
    generator = Generator("Employees receive 25 days of annual leave.", [items[0].chunk_id])
    service = GroundedGenerationService(generator, generation_mode="freeform", evidence_selector=StatementEvidenceSelector(Model(lambda _: 100)))
    assert service.answer("Leave allowance?", items).status == "refused"
    assert not assess_grounding(generator.answer, generator.ids, items).supported


def test_empty_or_failed_selection_never_calls_generator():
    items = evidence("Printers use paper.")
    for candidates in (evidence(""), items):
        generator = Generator("Unsupported", [items[0].chunk_id])
        service = GroundedGenerationService(generator, generation_mode="freeform", evidence_selector=StatementEvidenceSelector(Model(lambda _: float("nan"))))
        assert service.answer("Leave policy?", candidates).status == "refused"
        assert generator.prompts == []


def test_negative_raw_score_is_not_a_reason_to_discard_the_best_evidence():
    items = evidence("Send receipts to finance.", "The cafeteria is open.")
    selector = StatementEvidenceSelector(Model(lambda text: -1 if "receipts" in text else -10), max_statements=1)
    assert selector.select("Where should expense records go?", items).units[0].text == items[0].chunk.text


def test_authority_filtering_precedes_scoring_and_metadata_is_not_answer_evidence():
    case = next(case for case in synthetic_selection_cases() if case.category == "versioned")
    items = [RetrievalResult(rank=i, score=1, chunk_id=c.chunk_id, chunk=c) for i, c in enumerate(case.chunks, 1)]
    model = Model(lambda text: 8 if "annual leave" in text else -8)
    generator = Generator("Employees receive 24 days of annual leave.", ["syn-current"])
    service = GroundedGenerationService(generator, generation_mode="freeform", authority_chunks=[*case.chunks, *case.metadata_chunks],
        evidence_selector=StatementEvidenceSelector(model))
    answer = service.answer(case.question, items)
    assert answer.status == "answered" and answer.citations[0].chunk_id == "syn-current"
    assert all("18 days" not in text and "Version:" not in text for _, text in model.seen)
    assert "syn-old" not in generator.prompts[0] and "-meta" not in generator.prompts[0]


def test_unresolved_authority_conflict_cannot_be_hidden_by_selection():
    items = evidence("Document: Synthetic Policy\nVersion: 2\nEffective: 2024-01-01\nEmployees receive leave.",
                     "Document: Synthetic Policy\nVersion: 1\nEffective: 2025-01-01\nEmployees receive leave.")
    model = Model(lambda _: 8)
    generator = Generator("Employees receive leave.", [items[0].chunk_id])
    service = GroundedGenerationService(generator, generation_mode="freeform", authority_chunks=[item.chunk for item in items],
        evidence_selector=StatementEvidenceSelector(model))
    assert service.answer("Current leave policy?", items).status == "conflict"
    assert model.calls == 0 and generator.prompts == []


def test_builder_borrows_existing_reranker_instead_of_loading_a_model(monkeypatch):
    model = Model(lambda _: 8)
    retriever = RerankingRetriever(None, CrossEncoderReranker(model))
    def forbidden(*args, **kwargs):
        raise AssertionError("Duplicate model loaded.")
    monkeypatch.setattr("scripts.evaluate_benchmark.SentenceTransformersCrossEncoderModel", forbidden)
    selector = _build_evidence_selector(retriever, parse_args(["--synthetic"]))
    assert selector.scoring_model is model
    assert selector_for_retriever(retriever).scoring_model is model


def test_api_atomic_state_keeps_selector_and_requests_deeper_pool(tmp_path):
    from app.config import Settings
    from app.ingestion import IngestedDocument
    from app.services.rag_service import RagService, RetrievalState
    source = tmp_path / "source"
    source.mkdir()
    (source / "synthetic.pdf").touch()
    settings = Settings(api_key="synthetic", ollama_base_url="http://localhost:11434", ollama_model="synthetic",
                        source_dir=source, index_dir=tmp_path / "indexes", model_artifacts_dir=tmp_path / "models")
    items = evidence("Employees receive 24 days of annual leave.")
    class Retriever:
        requested = []
        def search(self, query, *, top_k=5):
            self.requested.append(top_k)
            return items
    retriever = Retriever()
    selector = StatementEvidenceSelector(Model(lambda _: 8))
    generator = Generator(items[0].chunk.text, [items[0].chunk_id])
    service = RagService(settings,
        ingestion_runner=lambda paths: [IngestedDocument(source_filename="synthetic.pdf", source_path="synthetic.pdf", chunk_count=1, chunks=[items[0].chunk])],
        index_builder=lambda chunks: RetrievalState(retriever, 1, evidence_selector=selector),
        generation_service=GroundedGenerationService(generator, generation_mode="freeform"))
    service.ingest(["synthetic.pdf"])
    assert service._state.evidence_selector is selector
    assert service.query("Leave allowance?").status == "answered"
    assert retriever.requested == [12] and len(generator.prompts) == 1


def test_api_index_constructs_only_one_cross_encoder(monkeypatch, tmp_path):
    from app.config import Settings
    from app.services import rag_service
    model = Model(lambda _: 8)
    created = []
    def make_reranker():
        created.append(True)
        return CrossEncoderReranker(model)
    class Dense:
        def __init__(self, chunks):
            self.embedding_model = object()
    monkeypatch.setattr(rag_service, "CrossEncoderReranker", make_reranker)
    monkeypatch.setattr(rag_service, "DenseRetriever", Dense)
    settings = Settings(api_key="synthetic", ollama_base_url="http://localhost:11434", ollama_model="synthetic",
                        source_dir=tmp_path, index_dir=tmp_path, model_artifacts_dir=tmp_path)
    service = rag_service.RagService(settings, generation_service=GroundedGenerationService(None, generation_mode="freeform"))
    state = service._build_index([evidence("A synthetic rule.")[0].chunk])
    assert len(created) == 1
    assert state.evidence_selector.scoring_model is state.retriever.reranker.scoring_model is model


def test_diagnostic_reports_actual_selected_pack_without_text():
    items = evidence("Employees receive 24 days of annual leave. SYNTHETIC_SECRET_SENTENCE.")
    class Retriever:
        def search(self, query, *, top_k=5):
            return items
    case = BenchmarkCase(id="SYN-selection", category="factual", question="SYNTHETIC_SECRET_QUESTION",
                         required_chunk_ids=[items[0].chunk_id])
    selector = StatementEvidenceSelector(Model(lambda text: -5 if "SECRET" in text else 8), max_statements=1)
    generator = Generator("Employees receive 24 days of annual leave.", [items[0].chunk_id])
    [record] = diagnose_cases([case], [item.chunk for item in items], Retriever(), generation_mode="freeform", generator=generator, evidence_selector=selector)
    assert record["evidence_selected_count"] == 1 and record["generation_calls"] == 1
    assert record["generations"][0]["claims"][0]["citation_support"]
    assert "SECRET" not in json.dumps(record) and "24 days" not in json.dumps(record)


def test_deeper_metrics_preserve_top_five_and_answerable_denominators():
    items = evidence(*(f"Synthetic sentence {i}." for i in range(12)))
    class Retriever:
        def search(self, query, *, top_k=5):
            return items[:top_k]
    cases = [BenchmarkCase(id="SYN-deep", category="multi_chunk", question="Synthetic?", required_chunk_ids=["syn-1", "syn-8"]),
             BenchmarkCase(id="SYN-late", category="factual", question="Synthetic late?", required_chunk_ids=["syn-8"]),
             BenchmarkCase(id="SYN-unavailable", category="out_of_corpus", question="Unknown?", answerable=False, expected_status="refused")]
    old = evaluate_retrieval("bm25", Retriever(), cases)
    new = evaluate_retrieval("bm25", Retriever(), cases, top_ks=(1, 3, 5, 10))
    for metric in ("hit@1", "hit@3", "hit@5", "full_evidence@5", "mrr"):
        assert old["metrics"][metric] == new["metrics"][metric]
    assert new["metrics"]["hit@10"] == new["metrics"]["full_evidence@10"] == 1
    assert new["metrics"]["answerable_denominator"] == new["metrics"]["full_evidence_denominator"] == 2
    assert new["metrics"]["mrr"] == .5 and new["metrics"]["mrr@10"] == .5625
    assert new["cases"][-1]["hits"] == {}


def test_synthetic_gold_ids_exist_and_metrics_are_deterministic_except_timing():
    cases = synthetic_selection_cases()
    for case in cases:
        items = [RetrievalResult(rank=i, score=1, chunk_id=c.chunk_id, chunk=c) for i, c in enumerate(case.chunks, 1)]
        assert case.required_unit_ids <= {unit.unit_id for unit in extract_evidence_units(items)}
    model = Model(lambda _: 5)
    first, second = evaluate_evidence_selection(model), evaluate_evidence_selection(model)
    assert first["metrics"] == second["metrics"] and first["model_reused"]
    assert first["cases"] >= 10
