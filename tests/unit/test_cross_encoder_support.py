"""Synthetic contract tests; no downloads, model loading, corpus reads or Ollama."""
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from app.evaluation.cross_encoder_pairs import PAIRS
from app.evaluation.cross_encoder_support import CrossEncoderSupportScorer, assess_cross_encoder_support
from app.generation.authority import DocumentAuthorityCatalog
from app.generation.grounding import assess_grounding
from app.generation.repair import plan_repair, rewrite_preserves_coverage
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.rerank import CrossEncoderReranker
from scripts.calibrate_cross_encoder_grounding import confusion_metrics, measure_experiment, render_report


def evidence(*texts):
    return [RetrievalResult(rank=i, score=1, chunk_id=f"synthetic-ce-{i}", chunk=DocumentChunk(
        chunk_id=f"synthetic-ce-{i}", text=text, source_filename="synthetic.pdf", source_path="synthetic.pdf",
    )) for i, text in enumerate(texts, 1)]


class FixedModel:
    def __init__(self, value=8.0):
        self.value, self.calls = value, 0

    def predict(self, pairs):
        self.calls += 1
        return [self.value] * len(pairs)


def check(claim, source, value=8.0):
    items = evidence(source)
    return assess_cross_encoder_support(claim, [items[0].chunk_id], items,
        question="Current synthetic policy?", scorer=CrossEncoderSupportScorer(FixedModel(value)), threshold=5.0)


def test_valid_paraphrase_can_use_explicit_experimental_fallback():
    items = evidence("Employees receive annual leave.")
    claim = "Staff obtain annual vacation."
    assert not assess_grounding(claim, [items[0].chunk_id], items).supported
    result = check(claim, items[0].chunk.text)
    assert result.supported and result.claims[0].support_path == "cross_encoder"
    assert result.claims[0].supporting_chunk_ids == (items[0].chunk_id,)
    assert not check(claim, items[0].chunk.text, 4.9).supported


@pytest.mark.parametrize(("claim", "source"), [
    ("Finance approves expense claims.", "Finance reviews expense claims."),
    ("Managers receive annual leave.", "Employees receive annual leave."),
    ("Staff never obtain annual vacation.", "Employees receive annual leave."),
    ("Staff obtain 25 days of leave.", "Employees receive 18 days of leave."),
    ("The rate is 15%.", "The rate is 5%."),
    ("Training lasts 24 hours.", "Training lasts 12 hours."),
    ("The limit is 12 hours.", "The limit is 12 days."),
    ("The allowance is 18 EUR.", "The allowance is 18 USD."),
    ("Meal limit is 20 EUR and hotel limit is 30 USD.", "Meal limit is 20 USD and hotel limit is 30 EUR."),
    ("Start is 2031-01-02.", "Start is 2031-02-01."),
    ("Staff may work remotely.", "Staff may work remotely with approval."),
    ("Staff may claim meals if travel is personal.", "Staff may claim meals if travel is business."),
    ("Receipts are required except for meals.", "Receipts are required."),
])
def test_high_score_cannot_override_hard_checks(claim, source):
    result = check(claim, source, value=1000.0)
    assert not result.supported and not result.repairable
    assert result.reason == "hard_gate_failure"


def test_strong_lexical_hard_failure_does_not_invoke_scorer():
    model = FixedModel()
    items = evidence("Employees receive 18 days of leave.")
    result = assess_cross_encoder_support("Employees receive 25 days of leave.", [items[0].chunk_id], items,
        question="Current policy?", scorer=CrossEncoderSupportScorer(model), threshold=5)
    assert not result.supported and model.calls == 0


def test_fallback_has_no_default_and_production_configuration_is_unchanged():
    model = FixedModel()
    items = evidence("Employees receive annual leave.")
    result = assess_cross_encoder_support("Staff obtain annual vacation.", [items[0].chunk_id], items,
        question="Current policy?", scorer=CrossEncoderSupportScorer(model))
    assert not result.supported and model.calls == 0
    service = GroundedGenerationService(None, generation_mode="freeform")
    assert service.min_token_overlap == .65
    assert service.semantic_scorer is None and service.min_semantic_score is None


@pytest.mark.parametrize("mode", ["invalid_citation", "obsolete"])
def test_invalid_or_obsolete_citation_fails_before_model_scoring(mode):
    items = evidence("Employees receive annual leave.")
    model = FixedModel()
    ids = [items[0].chunk_id]
    if mode == "obsolete":
        items[0].chunk.source_filename = "SYN-policy_superseded.pdf"
    else:
        ids = ["synthetic-missing"]
    result = assess_cross_encoder_support("Staff obtain annual vacation.", ids, items,
        question="Current policy?", scorer=CrossEncoderSupportScorer(model), threshold=5)
    assert not result.supported and not result.repairable and model.calls == 0
    assert result.reason == ("authority_excluded" if mode == "obsolete" else "invalid_citation")


def test_unresolved_metadata_conflict_prevents_scoring():
    chunks = [DocumentChunk(chunk_id=f"synthetic-{i}",
        text=f"Document: Synthetic Policy\nVersion: {version}\nEffective: {date}\nRule needs approval.",
        source_filename=f"synthetic-{i}.pdf", source_path=f"synthetic-{i}.pdf")
        for i, version, date in [(1, 2, "2024-01-01"), (2, 1, "2025-01-01")]]
    items = [RetrievalResult(rank=i, score=1, chunk_id=c.chunk_id, chunk=c) for i, c in enumerate(chunks, 1)]
    model = FixedModel()
    result = assess_cross_encoder_support("Synthetic rule.", [chunks[0].chunk_id], items,
        question="Current policy?", catalog=DocumentAuthorityCatalog(chunks),
        scorer=CrossEncoderSupportScorer(model), threshold=5)
    assert result.reason == "authority_conflict" and not result.supported and model.calls == 0


def test_current_version_selection_removes_obsolete_body_and_metadata_from_scoring():
    chunks = []
    for source, version, effective, body in [
        ("SYN-101_Benefits", 2, "2025-01-01", "Equipment inspections require approval."),
        ("SYN-202_Benefits_superseded", 1, "2024-01-01", "Employees receive annual leave."),
    ]:
        for suffix, text in [("meta", f"Document: Synthetic Benefits\nVersion: {version}\nEffective: {effective}"), ("body", body)]:
            chunks.append(DocumentChunk(chunk_id=f"{source}-{suffix}", text=text,
                source_filename=f"{source}.pdf", source_path=f"{source}.pdf"))
    items = [RetrievalResult(rank=i, score=1, chunk_id=c.chunk_id, chunk=c) for i, c in enumerate((chunks[1], chunks[3]), 1)]
    class Recorder(FixedModel):
        def __init__(self):
            super().__init__(-8)
            self.seen = []
        def predict(self, pairs):
            self.seen.extend(text for _, text in pairs)
            return super().predict(pairs)
    model = Recorder()
    result = assess_cross_encoder_support("Staff obtain annual vacation.", [items[0].chunk_id], items,
        question="Current benefits?", catalog=DocumentAuthorityCatalog(chunks),
        scorer=CrossEncoderSupportScorer(model), threshold=5)
    assert not result.supported and model.seen
    assert all("annual leave" not in text and "version:" not in text for text in model.seen)


def test_uncited_high_support_only_enables_existing_citation_repair():
    items = evidence("Equipment inspections require supervisor approval.", "Employees receive annual leave.")
    class SelectiveModel:
        def predict(self, pairs):
            return [8.0 if "annual leave" in statement else -8.0 for _, statement in pairs]
    scorer = CrossEncoderSupportScorer(SelectiveModel())
    claim = "Staff obtain annual vacation."
    result = assess_cross_encoder_support(claim, [items[0].chunk_id], items,
        question="Current policy?", scorer=scorer, threshold=5)
    assert not result.supported and result.repairable and result.reason == "missing_citation_support"
    assert result.claims[0].supporting_chunk_ids == (items[1].chunk_id,)
    repair = plan_repair(claim, items, result)
    assert repair.repair_type == "citation"
    final = assess_cross_encoder_support(claim, [items[1].chunk_id], items,
        question="Current policy?", scorer=scorer, threshold=5)
    assert final.supported and rewrite_preserves_coverage(claim, claim, repair, final)


def test_every_claim_needs_its_own_cited_support():
    items = evidence("Employees receive annual leave.", "Personal travel is not reimbursed.")
    class SelectiveModel:
        def predict(self, pairs):
            return [8.0 if "vacation" in claim and "annual leave" in text else -8.0 for claim, text in pairs]
    scorer = CrossEncoderSupportScorer(SelectiveModel())
    claim = "Staff obtain annual vacation. Personal travel is not reimbursed."
    both = assess_cross_encoder_support(claim, [item.chunk_id for item in items], items,
        question="Current policy?", scorer=scorer, threshold=5)
    assert both.supported and len(both.claims) == 2
    assert both.claims[0].supporting_chunk_ids == (items[0].chunk_id,)
    assert both.claims[1].supporting_chunk_ids == (items[1].chunk_id,)
    partial = assess_cross_encoder_support(claim, [items[0].chunk_id], items,
        question="Current policy?", scorer=scorer, threshold=5)
    assert not partial.supported and partial.repairable
    unsafe = assess_cross_encoder_support(claim + " Dental care is free.", [item.chunk_id for item in items], items,
        question="Current policy?", scorer=scorer, threshold=5)
    assert not unsafe.supported and not unsafe.repairable


def test_contradictory_top_score_tie_fails_closed():
    items = evidence("Employees receive annual leave.", "Employees do not receive annual leave.")
    result = assess_cross_encoder_support("Staff obtain annual vacation.", [item.chunk_id for item in items], items,
        question="Current policy?", scorer=CrossEncoderSupportScorer(FixedModel()), threshold=5)
    assert not result.supported


def test_adapter_reuses_reranker_model_and_retains_raw_score_scale():
    model = FixedModel(value=-4.5)
    reranker = CrossEncoderReranker(model)
    scorer = CrossEncoderSupportScorer(reranker.scoring_model)
    assert scorer.model is model
    assert scorer.score("Synthetic claim", ["Synthetic evidence"]) == [-4.5]
    assert scorer.score("Synthetic claim", []) == [] and model.calls == 1


@pytest.mark.parametrize("scores", [[float("nan")], [float("inf")], [], [1, 2]])
def test_invalid_scores_fail_closed_without_error_content(scores):
    class Model:
        def predict(self, pairs):
            return scores
    items = evidence("Employees receive annual leave.")
    result = assess_cross_encoder_support("Staff obtain annual vacation.", [items[0].chunk_id], items,
        question="Current policy?", scorer=CrossEncoderSupportScorer(Model()), threshold=5)
    assert not result.supported and result.reason == "cross_encoder_unavailable"


def test_scorer_exception_is_sanitized():
    class Model:
        def predict(self, pairs):
            raise RuntimeError("SYNTHETIC-SECRET-ERROR")
    items = evidence("Employees receive annual leave.")
    result = assess_cross_encoder_support("Staff obtain annual vacation.", [items[0].chunk_id], items,
        question="Current policy?", scorer=CrossEncoderSupportScorer(Model()), threshold=5)
    assert result.reason == "cross_encoder_unavailable" and "SECRET" not in repr(result)


def test_truncation_is_rejected_before_inference():
    model = FixedModel()
    model._model = SimpleNamespace(max_length=4,
        tokenizer=lambda *args, **kwargs: {"input_ids": [[1, 2, 3, 4, 5]]})
    with pytest.raises(ValueError, match="model window"):
        CrossEncoderSupportScorer(model).score("Synthetic", ["Evidence"])
    assert model.calls == 0


def test_fixture_balance_labels_and_required_adversarial_categories():
    assert len(PAIRS) == 60
    assert len({(pair.claim, pair.evidence) for pair in PAIRS}) == 60
    assert sum(pair.supported for pair in PAIRS) == 24
    assert sum(pair.split == "calibration" for pair in PAIRS) == 40
    assert {"wrong_rule", "wrong_actor", "polarity", "number", "percentage", "duration", "unit",
            "date", "missing_condition", "changed_condition", "added_exception", "partial",
            "obsolete", "shared_vocabulary", "value_binding", "unrelated"} <= {pair.category for pair in PAIRS}


def test_metrics_count_false_positives_and_false_negatives():
    metrics = confusion_metrics([True, True, False, False], [True, False, True, False])
    assert metrics == dict(tp=1, fp=1, fn=1, tn=1, precision=.5, recall=.5, f1=.5)
    assert confusion_metrics([True, False], [False, False])["precision"] == 0


def test_calibration_is_deterministic_text_free_and_validation_cannot_choose_threshold():
    scorer = CrossEncoderSupportScorer(FixedModel())
    result = measure_experiment(scorer)
    assert result == measure_experiment(scorer)
    relabeled = tuple(replace(pair, supported=not pair.supported) if pair.split == "validation" else pair for pair in PAIRS)
    alternate = measure_experiment(scorer, relabeled)
    assert result["best_calibration_f1"]["threshold"] == alternate["best_calibration_f1"]["threshold"]
    assert result["production_enabled"] is False
    for split in ("calibration", "validation"):
        exploratory = result["best_calibration_zero_fp"] or result["best_calibration_f1"]
        assert result["incremental"][split]["added_tp"] == exploratory[split]["tp"] - result["guarded_lexical"][split]["tp"]
        assert result["incremental"][split]["added_fp"] == exploratory[split]["fp"] - result["guarded_lexical"][split]["fp"]
    serialized = json.dumps(result) + render_report(result)
    assert all(pair.claim not in serialized and pair.evidence not in serialized for pair in PAIRS)
    assert all(key not in serialized for key in ("source_filename", "source_path", "chunk_id", "api_key"))
