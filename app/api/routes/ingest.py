from fastapi import APIRouter, Depends

from app.api.auth import require_api_key
from app.api.dependencies import get_rag_service
from app.api.schemas import IngestRequest, IngestResponse
from app.services import RagService


router = APIRouter(tags=["ingestion"])


@router.post(
    "/ingest",
    response_model=IngestResponse,
    dependencies=[Depends(require_api_key)],
    summary="Ingest configured local PDF files",
    description="Ingests relative PDF paths confined to the configured local source directory.",
)
def ingest(request: IngestRequest, service: RagService = Depends(get_rag_service)) -> IngestResponse:
    summary = service.ingest(request.files)
    return IngestResponse(
        status="completed",
        documents_processed=summary.documents_processed,
        chunks_created=summary.chunks_created,
        warnings=summary.warnings,
    )
