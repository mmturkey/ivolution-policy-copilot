from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_compose_uses_internal_ollama_and_read_only_document_mount():
    compose = (PROJECT_ROOT / "docker-compose.yml").read_text(encoding="utf-8")

    assert "OLLAMA_BASE_URL: http://ollama:11434" in compose
    assert "./local_documents:/app/data/source:ro" in compose
    assert "condition: service_healthy" in compose
    assert ".:/app" not in compose
    assert "/var/run/docker.sock" not in compose


def test_compose_uses_project_specific_model_volumes_without_host_ollama_port():
    compose = (PROJECT_ROOT / "docker-compose.yml").read_text(encoding="utf-8")

    assert "name: ivolution_ollama_models" in compose
    assert "name: ivolution_rag_model_cache" in compose
    assert '"11434:11434"' not in compose


def test_api_image_is_non_root_and_contains_runtime_code_only():
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert "COPY requirements.txt ./" in dockerfile
    assert "COPY --chown=rag:rag app ./app" in dockerfile
    assert "requirements-dev.txt" not in dockerfile
    assert "USER rag" in dockerfile
    assert "--reload" not in dockerfile
    assert "pip check" in dockerfile


def test_docker_context_excludes_sensitive_and_generated_directories():
    ignored = (PROJECT_ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()

    for required in {".git", ".venv", ".env", "data", "local_documents", "artifacts", "models"}:
        assert required in ignored
