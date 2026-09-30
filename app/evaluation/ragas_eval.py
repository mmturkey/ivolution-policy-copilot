from __future__ import annotations

import math
import os
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlparse

from app.retrieval.models import RetrievalResult
from app.retrieval.text import chunk_to_index_text


METRIC_NAMES = ("faithfulness", "context_precision", "context_recall")
ANSWERED_STATUS = "answered"


@dataclass(frozen=True)
class LocalRagasConfig:
    base_url: str = "http://localhost:11434"
    model: str = "llama3:8b-instruct-q4_K_M"
    timeout_seconds: float = 300.0

    def __post_init__(self) -> None:
        parsed = urlparse(self.base_url)
        if parsed.scheme not in {"http", "https"}:
            raise ValueError("Ragas evaluator URL must use HTTP or HTTPS.")
        if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Ragas evaluator must use a localhost Ollama endpoint.")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Ragas evaluator URL must not contain credentials, a query, or a fragment.")
        if not self.model.strip():
            raise ValueError("Ragas evaluator model must not be empty.")
        if self.timeout_seconds <= 0:
            raise ValueError("Ragas evaluator timeout must be positive.")

    def safe_summary(self) -> dict[str, str]:
        return {
            "provider": "Ollama",
            "base_url": self.base_url,
            "model": self.model,
        }


@dataclass(frozen=True)
class RagasEvaluationRecord:
    case_id: str
    question: str
    response: str | None
    reference_answer: str | None
    retrieval_results: tuple[RetrievalResult, ...]
    status: str
    deterministic_grounded: bool | None = None


@dataclass(frozen=True)
class RagasSample:
    case_id: str
    user_input: str
    response: str
    retrieved_contexts: tuple[str, ...]
    reference: str
    deterministic_grounded: bool | None


@dataclass(frozen=True)
class MetricEvaluation:
    scores: dict[str, float] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)


class RagasMetricEvaluator(Protocol):
    config: LocalRagasConfig

    async def evaluate(self, sample: RagasSample) -> MetricEvaluation:
        ...


def to_ragas_sample(record: RagasEvaluationRecord) -> RagasSample | None:
    """Convert one answered application record into a Ragas-compatible sample."""
    if record.status != ANSWERED_STATUS:
        return None
    if not record.response or not record.reference_answer or not record.retrieval_results:
        return None

    contexts = tuple(chunk_to_index_text(result.chunk) for result in record.retrieval_results)
    if not all(context.strip() for context in contexts):
        return None

    return RagasSample(
        case_id=record.case_id,
        user_input=record.question,
        response=record.response,
        retrieved_contexts=contexts,
        reference=record.reference_answer,
        deterministic_grounded=record.deterministic_grounded,
    )


def parse_metric_score(raw_result: Any) -> float:
    """Normalize legacy floats and modern Ragas MetricResult values."""
    value = raw_result
    if hasattr(raw_result, "value"):
        value = raw_result.value
    elif isinstance(raw_result, Mapping):
        if "value" in raw_result:
            value = raw_result["value"]
        elif "score" in raw_result:
            value = raw_result["score"]

    try:
        score = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid Ragas metric result: {raw_result!r}") from exc

    if not math.isfinite(score) or not 0.0 <= score <= 1.0:
        raise ValueError(f"Ragas metric score must be between 0 and 1: {score!r}")
    return score


class LocalRagasEvaluator:
    """Offline evaluator whose only inference endpoint is validated local Ollama."""

    def __init__(self, config: LocalRagasConfig | None = None) -> None:
        self.config = config or LocalRagasConfig()
        self._metrics: dict[str, Any] | None = None

    async def evaluate(self, sample: RagasSample) -> MetricEvaluation:
        metrics = self._metrics or self._build_metrics()
        self._metrics = metrics

        from ragas import SingleTurnSample

        ragas_sample = SingleTurnSample(
            user_input=sample.user_input,
            response=sample.response,
            retrieved_contexts=list(sample.retrieved_contexts),
            reference=sample.reference,
        )
        scores: dict[str, float] = {}
        errors: dict[str, str] = {}

        for name, metric in metrics.items():
            try:
                raw_score = await metric.single_turn_ascore(
                    ragas_sample,
                    timeout=self.config.timeout_seconds,
                )
                scores[name] = parse_metric_score(raw_score)
            except Exception as exc:
                detail = str(exc).strip()
                errors[name] = f"{exc.__class__.__name__}: {detail}" if detail else exc.__class__.__name__

        return MetricEvaluation(scores=scores, errors=errors)

    def _build_metrics(self) -> dict[str, Any]:
        _disable_external_telemetry()

        from langchain_ollama import ChatOllama
        from ragas.llms import LangchainLLMWrapper
        from ragas.metrics import (
            Faithfulness,
            LLMContextPrecisionWithReference,
            LLMContextRecall,
        )
        from ragas.run_config import RunConfig

        chat_model = ChatOllama(
            base_url=self.config.base_url,
            model=self.config.model,
            temperature=0,
        )
        ragas_llm = LangchainLLMWrapper(
            chat_model,
            run_config=RunConfig(timeout=self.config.timeout_seconds, max_retries=1),
            bypass_n=True,
        )
        return {
            "faithfulness": Faithfulness(llm=ragas_llm),
            "context_precision": LLMContextPrecisionWithReference(llm=ragas_llm),
            "context_recall": LLMContextRecall(llm=ragas_llm),
        }


async def evaluate_records(
    records: Sequence[RagasEvaluationRecord],
    evaluator: RagasMetricEvaluator,
    *,
    faithful_threshold: float = 1.0,
) -> dict[str, Any]:
    if not 0.0 <= faithful_threshold <= 1.0:
        raise ValueError("Faithfulness comparison threshold must be between 0 and 1.")

    case_results: list[dict[str, Any]] = []
    metric_values: dict[str, list[float]] = {name: [] for name in METRIC_NAMES}
    evaluated_latencies: list[float] = []

    for record in records:
        sample = to_ragas_sample(record)
        if sample is None:
            case_results.append(
                {
                    "case_id": record.case_id,
                    "included": False,
                    "exclusion_reason": _exclusion_reason(record),
                    "scores": {},
                    "errors": {},
                    "deterministic_grounded": record.deterministic_grounded,
                    "faithfulness_disagreement": None,
                    "latency_seconds": 0.0,
                }
            )
            continue

        started = time.perf_counter()
        metric_result = await evaluator.evaluate(sample)
        latency = time.perf_counter() - started
        evaluated_latencies.append(latency)
        for name, score in metric_result.scores.items():
            if name in metric_values:
                metric_values[name].append(score)

        faithfulness = metric_result.scores.get("faithfulness")
        disagreement = None
        if faithfulness is not None and sample.deterministic_grounded is not None:
            ragas_grounded = faithfulness >= faithful_threshold
            disagreement = ragas_grounded != sample.deterministic_grounded

        case_results.append(
            {
                "case_id": record.case_id,
                "included": True,
                "exclusion_reason": None,
                "scores": metric_result.scores,
                "errors": metric_result.errors,
                "deterministic_grounded": sample.deterministic_grounded,
                "faithfulness_disagreement": disagreement,
                "latency_seconds": round(latency, 4),
            }
        )

    return {
        "configuration": evaluator.config.safe_summary(),
        "metrics": {
            name: _mean(metric_values[name])
            for name in METRIC_NAMES
        },
        "num_records": len(records),
        "num_evaluated": sum(1 for result in case_results if result["included"]),
        "num_excluded": sum(1 for result in case_results if not result["included"]),
        "average_latency_seconds": round(_mean(evaluated_latencies) or 0.0, 4),
        "cases": case_results,
    }


def _disable_external_telemetry() -> None:
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING"] = "false"


def _exclusion_reason(record: RagasEvaluationRecord) -> str:
    if record.status in {"refused", "conflict"}:
        return f"status_{record.status}_has_no_single_supported_answer"
    if not record.response:
        return "missing_response"
    if not record.reference_answer:
        return "missing_reference_answer"
    if not record.retrieval_results:
        return "missing_retrieval_contexts"
    return "invalid_evaluation_record"


def _mean(values: Sequence[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 4)
