"""Synthetic DI tests; no model download, document reads, or generation service I/O."""
import json
from dataclasses import asdict

import numpy as np
import pytest

from app.generation.grounding import answer_is_supported, assess_grounding, diagnose_claim_grounding
from app.generation.semantic import EmbeddingSemanticScorer
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from scripts.diagnose_generation import diagnose_cases
from app.evaluation import BenchmarkCase


def evidence(*texts):
    return [RetrievalResult(rank=i, score=1, chunk_id=f"synthetic-{i}", chunk=DocumentChunk(
        chunk_id=f"synthetic-{i}", text=text, source_filename="synthetic.pdf", source_path="synthetic.pdf"
    )) for i, text in enumerate(texts, 1)]


class FixedScorer:
    def __init__(self, score=0.99):
        self.value = score
        self.calls = 0
    def score(self, claim, statements):
        self.calls += 1
        return [self.value] * len(statements)


def check(claim, text, scorer=None):
    items = evidence(text)
    return assess_grounding(claim, [items[0].chunk_id], items,
                            semantic_scorer=scorer or FixedScorer(), min_semantic_score=0.92)


def test_semantic_fallback_requires_opt_in_and_preserves_bool_wrapper():
    items = evidence("Employees receive annual leave.")
    claim = "Staff obtain annual vacation."
    assert not answer_is_supported(claim, [items[0].chunk_id], items, semantic_scorer=FixedScorer())
    assessment = check(claim, items[0].chunk.text)
    assert assessment.supported and assessment.claims[0].support_path == "semantic"
    assert answer_is_supported(claim, [items[0].chunk_id], items, semantic_scorer=FixedScorer(), min_semantic_score=0.92)
    assert not check(claim, items[0].chunk.text, FixedScorer(0.91)).supported


@pytest.mark.parametrize(("claim", "text", "reason"), [
    ("Staff never obtain annual vacation.", "Employees receive annual leave.", "polarity_mismatch"),
    ("Staff obtain 25 vacation days.", "Employees receive 24 annual leave days.", "numeric_mismatch"),
    ("Travel stipend totals 18 EUR.", "Allowance is 18 USD.", "numeric_mismatch"),
    ("Maximum duration amounts to 12 hours.", "Limit is 12 days.", "numeric_mismatch"),
    ("Start is 2031-01-02.", "Effective date is 2031-02-01.", "numeric_mismatch"),
])
def test_high_semantic_scores_cannot_override_hard_gates(claim, text, reason):
    result = check(claim, text)
    assert not result.supported and not result.repairable
    assert result.reason == reason


def test_failed_strong_lexical_gate_cannot_be_rescued_semantically():
    scorer = FixedScorer()
    assert not check("Employees receive 25 annual leave days.", "Employees receive 24 annual leave days.", scorer).supported
    assert scorer.calls == 0


def test_semantic_best_polarity_ties_fail_closed():
    items = evidence("Employees receive annual leave.", "Employees do not receive annual leave.")
    result = assess_grounding("Staff obtain annual vacation.", [item.chunk_id for item in items], items,
                              semantic_scorer=FixedScorer(), min_semantic_score=0.92)
    assert not result.supported and result.reason == "polarity_mismatch"


def test_semantic_best_value_ties_fail_closed():
    items = evidence("Employees receive 24 annual leave days.", "Employees receive 18 annual leave days.")
    result = assess_grounding("Staff obtain 24 vacation days.", [item.chunk_id for item in items], items,
                              semantic_scorer=FixedScorer(), min_semantic_score=0.92)
    assert not result.supported and result.reason == "numeric_mismatch"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), 2.0])
def test_invalid_semantic_scores_fail_closed(value):
    result = check("Staff obtain annual vacation.", "Employees receive annual leave.", FixedScorer(value))
    assert not result.supported and result.reason == "semantic_unavailable"


def test_scorer_exception_is_sanitized():
    class Broken:
        def score(self, claim, statements):
            raise RuntimeError("SYNTHETIC-SECRET-ERROR")
    result = check("Staff obtain annual vacation.", "Employees receive annual leave.", Broken())
    assert result.reason == "semantic_unavailable"
    assert "SECRET" not in repr(result)


class Generator:
    def __init__(self, claim, ids):
        self.claim, self.ids, self.calls = claim, ids, 0
    def generate(self, prompt):
        index = min(self.calls, len(self.ids)-1)
        self.calls += 1
        return json.dumps(dict(status="answered", answer=self.claim, citation_chunk_ids=self.ids[index]))


class SelectiveScorer:
    def score(self, claim, statements):
        return [0.99 if "annual leave" in statement and "vacation" in claim else 0.1 for statement in statements]


def test_semantic_citation_repair_occurs_once_using_other_authoritative_evidence():
    items = evidence("Equipment inspections require supervisor approval.", "Employees receive annual leave.")
    generator = Generator("Staff obtain annual vacation.", [[items[0].chunk_id], [items[1].chunk_id]])
    service = GroundedGenerationService(generator, generation_mode="freeform", semantic_scorer=SelectiveScorer(), min_semantic_score=0.92)
    assert service.answer("Leave policy?", items).status == "answered"
    assert generator.calls == 2


@pytest.mark.parametrize("unsafe", ["Staff never obtain annual vacation.", "Staff obtain 25 vacation days."])
def test_unsafe_semantic_match_does_not_trigger_repair(unsafe):
    items = evidence("Employees receive 24 annual leave days.")
    generator = Generator(unsafe, [[items[0].chunk_id]])
    service = GroundedGenerationService(generator, generation_mode="freeform", semantic_scorer=FixedScorer(), min_semantic_score=0.92)
    assert service.answer("Leave policy?", items).status == "refused"
    assert generator.calls == 1


def test_multiclaim_with_partial_semantic_support_fails_without_repair():
    items = evidence("Employees receive annual leave.")
    result = assess_grounding("Staff obtain annual vacation. Dental care is free.", [items[0].chunk_id], items,
                              semantic_scorer=SelectiveScorer(), min_semantic_score=0.92)
    assert len(result.claims) == 2
    assert result.claims[0].supported and not result.claims[1].supported
    assert not result.supported and not result.repairable


def test_unknown_citation_never_becomes_semantic_support():
    scorer = FixedScorer()
    items = evidence("Employees receive annual leave.")
    result = assess_grounding("Staff obtain annual vacation.", ["unknown"], items, semantic_scorer=scorer, min_semantic_score=0.92)
    assert not result.supported and not result.repairable and result.reason == "invalid_citation"
    assert scorer.calls == 0


def test_obsolete_evidence_never_reaches_semantic_scorer():
    chunks = []
    for source, version, date, text in [
        ("SYN-101_Leave_Policy", 2, "2025-01-01", "Vacation requests require approval."),
        ("SYN-202_Leave_Policy_superseded", 1, "2024-01-01", "Employees receive annual leave."),
    ]:
        for suffix, content in [("0001", f"Document: Synthetic Leave Policy\nVersion: {version}\nEffective: {date}"), ("0002", text)]:
            chunks.append(DocumentChunk(chunk_id=f"{source}-{suffix}", text=content, source_filename=f"{source}.pdf", source_path=f"{source}.pdf"))
    class Recorder(SelectiveScorer):
        seen = []
        def score(self, claim, statements):
            self.seen.extend(statements)
            return super().score(claim, statements)
    scorer = Recorder()
    items = [RetrievalResult(rank=1, score=1, chunk_id=c.chunk_id, chunk=c) for c in (chunks[1], chunks[3])]
    generator = Generator("Staff obtain annual vacation.", [[chunks[1].chunk_id]])
    service = GroundedGenerationService(generator, generation_mode="freeform", authority_chunks=chunks, semantic_scorer=scorer, min_semantic_score=0.92)
    assert service.answer("Current leave policy?", items).status == "refused"
    assert generator.calls == 1
    assert scorer.seen and not any("receive annual leave" in text for text in scorer.seen)
    assert not any("version:" in text for text in scorer.seen)


def test_unresolved_authority_conflict_prevents_semantic_and_generation_calls():
    chunks = [DocumentChunk(chunk_id=f"synthetic-{i}", text=f"Document: Synthetic Policy\nVersion: {version}\nEffective: {date}\nRule needs approval.",
                            source_filename=f"synthetic-{i}.pdf", source_path=f"synthetic-{i}.pdf")
              for i, version, date in [(1, 2, "2024-01-01"), (2, 1, "2025-01-01")]]
    items = [RetrievalResult(rank=1, score=1, chunk_id=c.chunk_id, chunk=c) for c in chunks]
    generator, scorer = Generator("Synthetic rule.", [[chunks[0].chunk_id]]), FixedScorer()
    service = GroundedGenerationService(generator, generation_mode="freeform", authority_chunks=chunks, semantic_scorer=scorer, min_semantic_score=0.92)
    assert service.answer("Current policy?", items).status == "conflict"
    assert generator.calls == scorer.calls == 0


def test_synthetic_calibration_records_are_deterministic_and_text_free():
    from scripts.calibrate_semantic_grounding import PAIRS, measure_pairs
    class Encoder:
        def encode(self, texts):
            return np.ones((len(texts), 3), dtype=np.float32)
    records = measure_pairs(Encoder())
    assert records == measure_pairs(Encoder())
    assert len(records) == 16
    assert {record["category"] for record in records} == {pair[0] for pair in PAIRS}
    assert all(set(record) == {"category", "expected_supported", "semantic_score"} for record in records)
    assert all(claim not in json.dumps(records) and text not in json.dumps(records) for _, _, claim, text in PAIRS)


def test_semantic_diagnostics_contain_only_allowlisted_statistics():
    items = evidence("Employees receive annual leave.")
    claim = "SYNTHETIC-SECRET Staff obtain annual vacation."
    [diagnostic] = diagnose_claim_grounding(claim, [items[0].chunk_id], items, semantic_scorer=FixedScorer(), min_semantic_score=0.92)
    payload = asdict(diagnostic)
    assert diagnostic.cited.support_path == "semantic"
    assert diagnostic.cited.semantic_pass and diagnostic.cited.semantic_score == 0.99
    assert not diagnostic.cited.lexical_pass
    assert "SYNTHETIC-SECRET" not in json.dumps(payload)
    assert all(key not in payload["cited"] for key in ("claim", "text", "question", "answer", "evidence", "values"))


def test_model_adapter_reuses_encoder_and_calculates_cosine():
    class Encoder:
        def encode(self, texts):
            return np.array([[2, 0], [4, 0], [0, 3]])
    encoder = Encoder()
    scorer = EmbeddingSemanticScorer(encoder)
    assert scorer.embedding_model is encoder
    assert scorer.score("synthetic claim", ["synthetic support", "synthetic unrelated"]) == [1.0, 0.0]
    assert scorer.score("synthetic claim", []) == []


def test_encoder_truncation_fails_closed_without_encoding():
    class Encoder:
        def fits_input_window(self, texts):
            return False
        def encode(self, texts):
            raise AssertionError("Overlong input must not be encoded.")
    result = check("Staff obtain annual vacation.", "Employees receive annual leave.", EmbeddingSemanticScorer(Encoder()))
    assert not result.supported and result.reason == "semantic_unavailable"


def test_benchmark_builder_reuses_injected_encoder(monkeypatch):
    from scripts import evaluate_benchmark as cli
    class Encoder:
        def encode(self, texts):
            return np.ones((len(texts), 2), dtype=np.float32)
    encoder = Encoder()
    def forbidden(*args, **kwargs):
        raise AssertionError("A duplicate encoder was loaded.")
    monkeypatch.setattr(cli, "SentenceTransformerEmbeddingModel", forbidden)
    args = cli.parse_args(["--synthetic", "--semantic-threshold", "0.92"])
    retrievers = cli._build_retrievers([evidence("Synthetic text.")[0].chunk], {"dense"}, args, embedding_model=encoder)
    assert retrievers["dense"].embedding_model is encoder


def test_api_ingestion_preserves_atomic_semantic_scorer(tmp_path):
    from app.config import Settings
    from app.ingestion import IngestedDocument
    from app.services.rag_service import RagService, RetrievalState
    source = tmp_path / "source"
    source.mkdir()
    (source / "synthetic.pdf").touch()
    settings = Settings(api_key="synthetic", ollama_base_url="http://localhost:11434", ollama_model="synthetic",
                        source_dir=source, index_dir=tmp_path / "indexes", model_artifacts_dir=tmp_path / "models",
                        semantic_threshold=0.92)
    items = evidence("Employees receive annual leave.")
    class Retriever:
        def search(self, query, *, top_k=5):
            return items
    scorer = FixedScorer()
    generator = Generator("Staff obtain annual vacation.", [[items[0].chunk_id]])
    service = RagService(settings,
        ingestion_runner=lambda paths: [IngestedDocument(source_filename="synthetic.pdf", source_path="synthetic.pdf", chunk_count=1, chunks=[items[0].chunk])],
        index_builder=lambda chunks: RetrievalState(Retriever(), 1, semantic_scorer=scorer),
        generation_service=GroundedGenerationService(generator, generation_mode="freeform", min_semantic_score=0.92))
    service.ingest(["synthetic.pdf"])
    assert service._state.semantic_scorer is scorer
    assert service.query("Leave policy?").status == "answered"


def test_environment_semantic_option_is_explicit_and_validated(monkeypatch):
    from app.config import Settings
    monkeypatch.delenv("RAG_SEMANTIC_THRESHOLD", raising=False)
    assert Settings.from_env().semantic_threshold is None
    monkeypatch.setenv("RAG_SEMANTIC_THRESHOLD", "0.92")
    assert Settings.from_env().semantic_threshold == 0.92
    monkeypatch.setenv("RAG_SEMANTIC_THRESHOLD", "1.1")
    with pytest.raises(ValueError, match="RAG_SEMANTIC_THRESHOLD"):
        Settings.from_env()


@pytest.mark.parametrize("threshold", [0, -1, 1.1, float("nan")])
def test_invalid_threshold_rejected(threshold):
    with pytest.raises(ValueError):
        GroundedGenerationService(None, generation_mode="freeform", min_semantic_score=threshold)


def test_filtered_generation_diagnostic_uses_semantic_service_decision():
    items = evidence("Employees receive annual leave.")
    class Retriever:
        def search(self, query, *, top_k=5):
            return items
    cases = [BenchmarkCase(id="SYN-semantic", category="factual", question="Synthetic question", required_chunk_ids=[items[0].chunk_id])]
    generator = Generator("Staff obtain annual vacation.", [[items[0].chunk_id]])
    [record] = diagnose_cases(cases, [i.chunk for i in items], Retriever(), generation_mode="freeform", generator=generator,
                             semantic_scorer=FixedScorer(), min_semantic_score=0.92)
    assert record["actual_status"] == "answered"
    assert record["generations"][0]["claims"][0]["cited"]["support_path"] == "semantic"
    assert "Synthetic question" not in json.dumps(record)
