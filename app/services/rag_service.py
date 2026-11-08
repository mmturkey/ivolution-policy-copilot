from __future__ import annotations

import json
import logging
import threading
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any, Protocol

from app.config import Settings
from app.services.query_translation import (
    QueryTranslationError, QueryTranslationService, TranslationDiagnostics, contains_arabic_script,
)
from app.generation.authority import DocumentAuthorityCatalog
from app.generation.models import GroundedAnswer
from app.generation.ollama import GenerationError, OllamaConfig, OllamaGenerator
from app.generation.service import GroundedGenerationService
from app.generation.semantic import EmbeddingSemanticScorer, SemanticSupportScorer
from app.generation.evidence import StatementEvidenceSelector, selector_for_retriever
from app.ingestion import (
    DocumentChunk,
    IngestedDocument,
    build_docling_pdf_converter,
    build_hybrid_chunker,
    ingest_pdfs,
)
from app.retrieval import (
    BM25Retriever,
    CrossEncoderReranker,
    DenseRetriever,
    ReciprocalRankFusionRetriever,
    RerankingRetriever,
)
from app.retrieval.neighbors import ContextualNeighborExpander, NeighborExpansionConfig


class Searcher(Protocol):
    def search(self, query: str, *, top_k: int = 5) -> list[Any]:
        ...


class HealthChecker(Protocol):
    def check(self) -> tuple[bool, bool]:
        ...


class RagServiceError(RuntimeError):
    status_code = 500
    public_message = "The request could not be completed."


class IngestionValidationError(RagServiceError):
    status_code = 422
    public_message = "The ingestion request contains an invalid local PDF path."


class IngestionFailedError(RagServiceError):
    status_code = 422
    public_message = "Document ingestion failed; the active index was not changed."


class RetrievalNotReadyError(RagServiceError):
    status_code = 503
    public_message = "Retrieval is not ready. Ingest documents before querying."


class QueryValidationError(RagServiceError):
    status_code = 422
    public_message = "The question is empty or exceeds the configured length limit."


class ModelServiceError(RagServiceError):
    status_code = 503
    public_message = "The local generation service is unavailable."


class QueryTranslationServiceError(RagServiceError):
    status_code = 503
    public_message = "The query translation service could not produce a usable English query."


@dataclass(frozen=True)
class IngestionSummary:
    status: str
    documents_processed: int
    chunks_created: int
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RetrievalState:
    retriever: Searcher
    chunk_count: int
    authority_catalog: DocumentAuthorityCatalog | None = None
    semantic_scorer: SemanticSupportScorer | None = None
    evidence_selector: StatementEvidenceSelector | None = None
    neighbor_expander: ContextualNeighborExpander | None = None


MODEL_FAILURE_REASONS = {
    "ollama_timeout",
    "ollama_unavailable",
    "ollama_invalid_response_json",
    "ollama_empty_response",
    "malformed_model_output",
    "local_timeout",
}
PUBLIC_REASONS = {
    "empty_answer",
    "explicit_supersession",
    "insufficient_evidence",
    "invalid_citation",
    "model_refused",
    "model_reported_conflict",
    "supported",
    "unsupported_answer",
    "unresolved_conflict",
    "invalid_evidence_selection",
    "irrelevant_evidence_selection",
    "evidence_selection_required",
    "evidence_selection_failed",
    "generation_failed",
}


class OllamaHealthChecker:
    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
        self.timeout_seconds = settings.health_timeout_seconds

    def check(self) -> tuple[bool, bool]:
        request = urllib.request.Request(f"{self.base_url}/api/tags", method="GET")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, json.JSONDecodeError, TimeoutError):
            return False, False

        model_names = {
            str(model.get(key, ""))
            for model in payload.get("models", [])
            if isinstance(model, dict)
            for key in ("name", "model")
        }
        return True, self.model in model_names


class RagService:
    def __init__(
        self,
        settings: Settings,
        *,
        ingestion_runner: Callable[[Sequence[Path]], list[IngestedDocument]] | None = None,
        index_builder: Callable[[Sequence[DocumentChunk]], RetrievalState] | None = None,
        generation_service: GroundedGenerationService | None = None,
        health_checker: HealthChecker | None = None,
    ) -> None:
        self.settings = settings
        self._ingestion_runner = ingestion_runner or self._ingest_documents
        self._index_builder = index_builder or self._build_index
        self._generation_service = generation_service or GroundedGenerationService(
            OllamaGenerator(
                OllamaConfig(
                    base_url=settings.ollama_base_url,
                    model=settings.ollama_model,
                    timeout_seconds=settings.ollama_timeout_seconds,
                ),
                generation_mode=settings.generation_mode,
            ),
            min_semantic_score=settings.semantic_threshold,
            generation_mode=settings.generation_mode,
        )
        self._health_checker = health_checker or OllamaHealthChecker(settings)
        self._translation_service = QueryTranslationService(settings) if settings.arabic_query_translation_enabled else None
        self._state: RetrievalState | None = None
        self._state_lock = threading.Lock()
        self._ingest_lock = threading.Lock()

    def ingest(self, requested_files: Sequence[str]) -> IngestionSummary:
        paths = self.resolve_ingest_paths(requested_files)
        with self._ingest_lock:
            try:
                documents = self._ingestion_runner(paths)
                chunks = [chunk for document in documents for chunk in document.chunks]
                if not chunks:
                    raise IngestionFailedError()
                replacement = self._index_builder(chunks)
                replacement = RetrievalState(
                    retriever=replacement.retriever,
                    chunk_count=replacement.chunk_count,
                    authority_catalog=DocumentAuthorityCatalog(chunks),
                    semantic_scorer=replacement.semantic_scorer,
                    evidence_selector=replacement.evidence_selector,
                    neighbor_expander=(ContextualNeighborExpander(chunks, config=NeighborExpansionConfig(
                        enabled=True, chunks_before=self.settings.neighbor_chunks_before,
                        chunks_after=self.settings.neighbor_chunks_after,
                        max_search_distance=self.settings.max_neighbor_search_distance,
                        max_expanded_chunks_total=self.settings.max_expanded_chunks_total,
                        neighbor_seed_count=self.settings.neighbor_seed_count,
                        neighbor_non_seed_count=self.settings.neighbor_non_seed_count,
                    )) if self.settings.neighbor_expansion_enabled else None),
                )
            except RagServiceError:
                raise
            except Exception as exc:
                raise IngestionFailedError() from exc

            with self._state_lock:
                self._state = replacement

        return IngestionSummary(
            status="completed",
            documents_processed=len(documents),
            chunks_created=len(chunks),
        )

    def query(self, question: str, *, translation_diagnostics: TranslationDiagnostics | None = None) -> GroundedAnswer:
        normalized = question.strip()
        if not normalized or len(normalized) > self.settings.max_question_chars:
            raise QueryValidationError()

        with self._state_lock:
            state = self._state
        if state is None:
            raise RetrievalNotReadyError()

        # Keep the original question in request context; only the working query changes.
        trace = TranslationDiagnostics(arabic_script_present=contains_arabic_script(normalized))
        try:
            if self._translation_service is not None and trace.arabic_script_present:
                normalized = self._translation_service.translate(normalized, diagnostics=trace)
            elif self._translation_service is None:
                trace.translation_status = "disabled"
        except QueryTranslationError as exc:
            raise QueryTranslationServiceError() from exc
        finally:
            fields = asdict(trace)
            if translation_diagnostics is not None:
                for name, value in fields.items():
                    setattr(translation_diagnostics, name, value)
            logging.getLogger(__name__).info("query_translation", extra=fields)

        depth = self.settings.generation_candidate_depth if state.evidence_selector else self.settings.rerank_top_k
        evidence = state.retriever.search(normalized, top_k=depth)
        try:
            if state.authority_catalog is not None and isinstance(self._generation_service, GroundedGenerationService):
                answer = self._generation_service.answer(
                    normalized, evidence, authority_catalog=state.authority_catalog,
                    semantic_scorer=state.semantic_scorer,
                    evidence_selector=state.evidence_selector,
                    neighbor_expander=state.neighbor_expander,
                )
            else:
                answer = self._generation_service.answer(normalized, evidence)
        except GenerationError as exc:
            raise ModelServiceError() from exc
        if answer.status == "refused" and answer.reason in MODEL_FAILURE_REASONS:
            raise ModelServiceError()
        return answer.model_copy(update={"reason": _public_reason(answer)})

    def health(self) -> dict[str, Any]:
        try:
            ollama_ok, model_available = self._health_checker.check()
        except Exception:
            ollama_ok, model_available = False, False

        with self._state_lock:
            retrieval_ready = self._state is not None
        return {
            "status": "ok" if ollama_ok and model_available else "degraded",
            "api": "ok",
            "ollama": "ok" if ollama_ok else "unavailable",
            "model": "available" if model_available else "missing" if ollama_ok else "unavailable",
            "retrieval_ready": retrieval_ready,
        }

    def resolve_ingest_paths(self, requested_files: Sequence[str]) -> list[Path]:
        if not requested_files:
            raise IngestionValidationError()
        source_root = self.settings.source_dir.resolve()
        paths: list[Path] = []

        for requested_file in requested_files:
            value = requested_file.strip()
            windows_path = PureWindowsPath(value)
            if (
                not value
                or "://" in value
                or value.startswith(("\\\\", "//"))
                or windows_path.is_absolute()
                or windows_path.drive
                or Path(value).is_absolute()
            ):
                raise IngestionValidationError()

            candidate = (source_root / value).resolve()
            try:
                candidate.relative_to(source_root)
            except ValueError as exc:
                raise IngestionValidationError() from exc
            if candidate.suffix.lower() != ".pdf" or not candidate.is_file():
                raise IngestionValidationError()
            paths.append(candidate)

        return paths

    def _ingest_documents(self, paths: Sequence[Path]) -> list[IngestedDocument]:
        artifacts_path = self.settings.model_artifacts_dir
        converter = build_docling_pdf_converter(
            ocr_backend=self.settings.ocr_backend,
            artifacts_path=artifacts_path if artifacts_path.is_dir() else None,
        )
        chunker = build_hybrid_chunker()
        return ingest_pdfs(paths, converter=converter, chunker=chunker)

    def _build_index(self, chunks: Sequence[DocumentChunk]) -> RetrievalState:
        bm25 = BM25Retriever(chunks)
        dense = DenseRetriever(chunks)
        fused = ReciprocalRankFusionRetriever(
            [bm25, dense],
            retrieval_depth=self.settings.retrieval_top_k,
            rrf_k=60,
        )
        retriever = RerankingRetriever(
            fused,
            CrossEncoderReranker(),
            candidate_depth=self.settings.retrieval_top_k,
        )
        return RetrievalState(
            retriever=retriever, chunk_count=len(chunks),
            semantic_scorer=EmbeddingSemanticScorer(dense.embedding_model),
            evidence_selector=selector_for_retriever(retriever, max_statements=self.settings.evidence_max_statements),
        )


def _public_reason(answer: GroundedAnswer) -> str:
    reason = answer.reason
    if reason.startswith("unknown_citation:"):
        return "invalid_citation"
    if reason.startswith("unresolved_conflict:"):
        return "unresolved_conflict"
    if reason in PUBLIC_REASONS:
        return reason
    if answer.status == "conflict":
        return "model_reported_conflict"
    if answer.status == "refused":
        return "model_refused"
    return "supported"
