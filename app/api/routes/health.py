from fastapi import APIRouter, Depends

from app.api.dependencies import get_rag_service
from app.api.schemas import HealthResponse
from app.services import RagService


router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check local service readiness",
    description="Reports API, local Ollama, model, and retrieval readiness without exposing secrets or paths.",
)
def health(service: RagService = Depends(get_rag_service)) -> dict:
    return service.health()
