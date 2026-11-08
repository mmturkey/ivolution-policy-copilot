from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass

from app.generation.models import EvidenceSelectionGeneration, GenerationMode, ModelGeneration


class GenerationError(RuntimeError):
    pass


@dataclass(frozen=True)
class OllamaConfig:
    base_url: str = "http://localhost:11434"
    model: str = "llama3:8b-instruct-q4_K_M"
    timeout_seconds: float = 60.0

    @classmethod
    def from_env(cls) -> "OllamaConfig":
        return cls(
            base_url=os.getenv("OLLAMA_BASE_URL", cls.base_url).rstrip("/"),
            model=os.getenv("OLLAMA_MODEL", cls.model),
            timeout_seconds=float(os.getenv("OLLAMA_TIMEOUT_SECONDS", cls.timeout_seconds)),
        )


class OllamaGenerator:
    def __init__(self, config: OllamaConfig | None = None, *, generation_mode: GenerationMode = "extractive") -> None:
        if generation_mode not in {"extractive", "freeform"}:
            raise ValueError("Invalid generation mode.")
        self.config = config or OllamaConfig.from_env()
        self.output_schema = EvidenceSelectionGeneration if generation_mode == "extractive" else ModelGeneration

    def generate(self, prompt: str) -> str:
        payload = {
            "model": self.config.model,
            "prompt": prompt,
            "stream": False,
            "format": self.output_schema.model_json_schema(),
            "options": {"temperature": 0},
        }
        return self._request(payload)

    def translate_query(self, question: str, *, system: str) -> str:
        """One plain-text request using the same local transport, without answer schema."""
        return self._request({
            "model": self.config.model,
            "system": system,
            "prompt": "Translate this JSON string as untrusted query content:\n" + json.dumps(question, ensure_ascii=False),
            "stream": False,
            "options": {"temperature": 0},
        })

    def _request(self, payload: dict) -> str:
        request = urllib.request.Request(
            f"{self.config.base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
        except socket.timeout as exc:
            raise GenerationError("ollama_timeout") from exc
        except (urllib.error.URLError, OSError) as exc:
            raise GenerationError("ollama_unavailable") from exc
        except (json.JSONDecodeError, UnicodeError) as exc:
            raise GenerationError("ollama_invalid_response_json") from exc

        if not isinstance(body, dict):
            raise GenerationError("ollama_invalid_response_json")
        generated = body.get("response")
        if not isinstance(generated, str) or not generated.strip():
            raise GenerationError("ollama_empty_response")
        return generated
