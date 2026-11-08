from __future__ import annotations

import os
import math
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from urllib.parse import urlparse


@dataclass(frozen=True)
class Settings:
    api_key: str
    ollama_base_url: str
    ollama_model: str
    source_dir: Path
    index_dir: Path
    model_artifacts_dir: Path
    retrieval_top_k: int = 20
    rerank_top_k: int = 5
    max_question_chars: int = 2000
    ollama_timeout_seconds: float = 60.0
    health_timeout_seconds: float = 2.0
    ocr_backend: str = "tesseract_cli"
    semantic_threshold: float | None = None
    generation_candidate_depth: int = 12
    evidence_max_statements: int = 6
    generation_mode: str = "extractive"
    neighbor_expansion_enabled: bool = False
    neighbor_chunks_before: int = 1
    neighbor_chunks_after: int = 1
    max_neighbor_search_distance: int = 2
    max_expanded_chunks_total: int = 24
    neighbor_seed_count: int = 4
    neighbor_non_seed_count: int = 8
    arabic_query_translation_enabled: bool = True
    arabic_translation_model: str = ""
    arabic_translation_timeout_seconds: float = 30.0

    def __post_init__(self) -> None:
        if not math.isfinite(self.arabic_translation_timeout_seconds) or self.arabic_translation_timeout_seconds <= 0:
            raise ValueError("ARABIC_TRANSLATION_TIMEOUT_SECONDS must be finite and positive.")
        from app.retrieval.neighbors import NeighborExpansionConfig
        NeighborExpansionConfig(enabled=self.neighbor_expansion_enabled,
                                chunks_before=self.neighbor_chunks_before,
                                chunks_after=self.neighbor_chunks_after,
                                max_search_distance=self.max_neighbor_search_distance,
                                max_expanded_chunks_total=self.max_expanded_chunks_total,
                                neighbor_seed_count=self.neighbor_seed_count,
                                neighbor_non_seed_count=self.neighbor_non_seed_count)
        if self.generation_mode not in {"extractive", "freeform"}:
            raise ValueError("RAG_GENERATION_MODE must be extractive or freeform.")
        if self.semantic_threshold is not None and not 0 < self.semantic_threshold <= 1:
            raise ValueError("RAG_SEMANTIC_THRESHOLD must be in (0, 1].")
        _validate_loopback_url(self.ollama_base_url)
        _validate_local_directory(self.source_dir, "RAG_SOURCE_DIR")
        _validate_local_directory(self.index_dir, "RAG_INDEX_DIR")
        _validate_local_directory(self.model_artifacts_dir, "RAG_MODEL_DIR")
        if self.retrieval_top_k <= 0 or self.rerank_top_k <= 0:
            raise ValueError("Retrieval depths must be positive.")
        if self.retrieval_top_k < self.rerank_top_k:
            raise ValueError("RAG_RETRIEVAL_TOP_K must be at least RAG_RERANK_TOP_K.")
        if self.generation_candidate_depth <= 0 or not 1 <= self.evidence_max_statements <= 8:
            raise ValueError("Invalid generation evidence limits.")
        if self.max_question_chars <= 0:
            raise ValueError("RAG_MAX_QUESTION_CHARS must be positive.")
        if self.ollama_timeout_seconds <= 0 or self.health_timeout_seconds <= 0:
            raise ValueError("Ollama timeouts must be positive.")
        if self.ocr_backend not in {"tesseract_cli", "easyocr", "rapidocr"}:
            raise ValueError("RAG_OCR_BACKEND is not supported.")

    @classmethod
    def from_env(cls) -> "Settings":
        project_root = Path(__file__).resolve().parents[1]
        return cls(
            api_key=os.getenv("RAG_API_KEY", ""),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "llama3:8b-instruct-q4_K_M"),
            source_dir=_env_path("RAG_SOURCE_DIR", project_root / "data" / "source"),
            index_dir=_env_path("RAG_INDEX_DIR", project_root / "artifacts" / "indexes"),
            model_artifacts_dir=_env_path("RAG_MODEL_DIR", project_root / "models"),
            retrieval_top_k=_env_int("RAG_RETRIEVAL_TOP_K", 20),
            rerank_top_k=_env_int("RAG_RERANK_TOP_K", 5),
            max_question_chars=_env_int("RAG_MAX_QUESTION_CHARS", 2000),
            ollama_timeout_seconds=_env_float("OLLAMA_TIMEOUT_SECONDS", 60.0),
            health_timeout_seconds=_env_float("RAG_HEALTH_TIMEOUT_SECONDS", 2.0),
            ocr_backend=os.getenv("RAG_OCR_BACKEND", "tesseract_cli"),
            semantic_threshold=_env_float("RAG_SEMANTIC_THRESHOLD", 0.92) if os.getenv("RAG_SEMANTIC_THRESHOLD") else None,
            generation_candidate_depth=_env_int("RAG_GENERATION_CANDIDATE_DEPTH", 12),
            evidence_max_statements=_env_int("RAG_EVIDENCE_MAX_STATEMENTS", 6),
            generation_mode=os.getenv("RAG_GENERATION_MODE", "extractive"),
            neighbor_expansion_enabled=os.getenv("RAG_NEIGHBOR_EXPANSION_ENABLED", "false").lower() in {"1", "true", "yes"},
            neighbor_chunks_before=_env_int("RAG_NEIGHBOR_CHUNKS_BEFORE", 1),
            neighbor_chunks_after=_env_int("RAG_NEIGHBOR_CHUNKS_AFTER", 1),
            max_neighbor_search_distance=_env_int("RAG_MAX_NEIGHBOR_SEARCH_DISTANCE", 2),
            max_expanded_chunks_total=_env_int("RAG_MAX_EXPANDED_CHUNKS_TOTAL", 24),
            neighbor_seed_count=_env_int("RAG_NEIGHBOR_SEED_COUNT", 4),
            neighbor_non_seed_count=_env_int("RAG_NEIGHBOR_NON_SEED_COUNT", 8),
            arabic_query_translation_enabled=os.getenv("ARABIC_QUERY_TRANSLATION_ENABLED", "true").lower() in {"1", "true", "yes"},
            arabic_translation_model=os.getenv("ARABIC_TRANSLATION_MODEL", "").strip(),
            arabic_translation_timeout_seconds=_env_float("ARABIC_TRANSLATION_TIMEOUT_SECONDS", 30.0),
        )


def _env_path(name: str, default: Path) -> Path:
    return Path(os.getenv(name, str(default))).expanduser().resolve()


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} must be a number.") from exc


def _validate_loopback_url(value: str) -> None:
    parsed = urlparse(value)
    allowed_hosts = {
        "localhost",
        "127.0.0.1",
        "::1",
        "ollama",
    }
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in allowed_hosts:
        raise ValueError(
            "OLLAMA_BASE_URL must point to a loopback address or the local Compose ollama service."
        )
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("OLLAMA_BASE_URL must not contain credentials, a query, or a fragment.")


def _validate_local_directory(path: Path, name: str) -> None:
    value = str(path)
    if "://" in value or value.startswith("\\\\") or PureWindowsPath(value).drive.startswith("\\"):
        raise ValueError(f"{name} must be a local filesystem directory.")
