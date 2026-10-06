"""Opt-in offline model adapters. No production defaults or generation integration."""
from dataclasses import dataclass
from pathlib import Path
import re
import time
import unicodedata

import numpy as np


CURRENT_DENSE = "sentence-transformers/all-MiniLM-L6-v2"
CURRENT_RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"
MULTILINGUAL_DENSE = "BAAI/bge-m3"
MULTILINGUAL_RERANKER = "BAAI/bge-reranker-v2-m3"


@dataclass(frozen=True)
class RetrievalConfiguration:
    dense_model: str
    reranker_model: str


CONFIGURATIONS = {
    "A": RetrievalConfiguration(CURRENT_DENSE, CURRENT_RERANKER),
    "B": RetrievalConfiguration(MULTILINGUAL_DENSE, CURRENT_RERANKER),
    "C": RetrievalConfiguration(CURRENT_DENSE, MULTILINGUAL_RERANKER),
    "D": RetrievalConfiguration(MULTILINGUAL_DENSE, MULTILINGUAL_RERANKER),
}


class ExperimentError(RuntimeError):
    """Controlled reason only; never expose the underlying input or exception."""


def detect_query_language(text):
    arabic = any(unicodedata.category(char).startswith("L") and "ARABIC" in unicodedata.name(char, "") for char in text)
    latin = bool(re.search(r"[A-Za-z]", text))
    return "mixed" if arabic and latin else "ar" if arabic else "en" if latin else "unknown"


def primary_language(text):
    detected = detect_query_language(text)
    # Arabic prose often contains Latin product/protocol names; no translation.
    return "ar" if detected == "mixed" else detected


def normalize_arabic_query(text):
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]", "", text)
    return text.translate(str.maketrans({char: "\u0627" for char in "\u0623\u0625\u0622\u0671"}))


def _offline_snapshot(model_name, cache_dir=None):
    from huggingface_hub import snapshot_download
    try:
        snapshot = Path(snapshot_download(model_name, cache_dir=cache_dir, local_files_only=True))
        if not (snapshot / "config.json").is_file() or not any(
            (snapshot / name).is_file() for name in ("model.safetensors", "pytorch_model.bin")
        ):
            raise ExperimentError("model_unavailable_offline")
        return snapshot
    except Exception:
        raise ExperimentError("model_unavailable_offline") from None


def load_offline_model(model_name, *, kind, multilingual_cache, device="cpu"):
    cache = multilingual_cache if model_name in {MULTILINGUAL_DENSE, MULTILINGUAL_RERANKER} else None
    local = Path(multilingual_cache).parent / model_name.split("/")[-1]
    if cache is not None and local.is_dir():
        if not (local / "config.json").is_file() or not any((local / name).is_file()
                for name in ("model.safetensors", "pytorch_model.bin")):
            raise ExperimentError("model_unavailable_offline")
        snapshot = local
    else:
        snapshot = _offline_snapshot(model_name, cache)
    try:
        if kind == "dense":
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(str(snapshot), device=device, local_files_only=True, trust_remote_code=False)
        elif kind == "reranker":
            from sentence_transformers import CrossEncoder
            from torch.nn import Identity
            model = CrossEncoder(str(snapshot), device=device, max_length=512,
                                 activation_fn=Identity(), local_files_only=True, trust_remote_code=False)
        else:
            raise ExperimentError("invalid_model_kind")
        return model
    except ExperimentError:
        raise
    except Exception:
        raise ExperimentError("model_load_failed") from None


def model_tensor_bytes(model):
    module = getattr(model, "model", model)
    if not hasattr(module, "parameters"):
        return None
    return sum(tensor.numel() * tensor.element_size() for tensor in module.parameters())


class MeasuredEmbeddingModel:
    def __init__(self, model, *, batch_size=4):
        self.model, self.batch_size = model, batch_size
        self.seconds = 0.0
        self.calls = 0

    def encode(self, texts):
        started = time.perf_counter()
        try:
            values = np.asarray(self.model.encode(list(texts), batch_size=self.batch_size,
                convert_to_numpy=True, normalize_embeddings=False, show_progress_bar=False), dtype=np.float32)
            if values.ndim != 2 or values.shape[0] != len(texts) or not np.isfinite(values).all():
                raise ExperimentError("invalid_embedding_output")
            return values
        finally:
            self.seconds += time.perf_counter() - started
            self.calls += 1


class MeasuredRerankerModel:
    def __init__(self, model, *, batch_size=4):
        self.model, self.batch_size = model, batch_size
        self.seconds = 0.0
        self.calls = 0

    def predict(self, pairs):
        started = time.perf_counter()
        try:
            values = np.asarray(self.model.predict(list(pairs), batch_size=self.batch_size,
                                                   show_progress_bar=False), dtype=np.float32)
            if values.ndim == 2 and values.shape[1] == 1:
                values = values[:, 0]
            if values.ndim != 1 or len(values) != len(pairs) or not np.isfinite(values).all():
                raise ExperimentError("invalid_reranker_output")
            return values
        finally:
            self.seconds += time.perf_counter() - started
            self.calls += 1
