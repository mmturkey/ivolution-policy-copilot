from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.auth import require_api_key
from app.api.dependencies import get_rag_service
from app.api.schemas import QueryRequest
from app.api.streaming import stream_grounded_answer
from app.services import RagService


router = APIRouter(tags=["query"])


@router.post(
    "/query",
    dependencies=[Depends(require_api_key)],
    response_class=StreamingResponse,
    summary="Query the grounded local RAG pipeline",
    description="Completes retrieval, reranking, generation, citation validation, and grounding before streaming SSE.",
    responses={200: {"content": {"text/event-stream": {}}}},
)
def query(request: QueryRequest, service: RagService = Depends(get_rag_service)) -> StreamingResponse:
    answer = service.query(request.question)
    return StreamingResponse(
        stream_grounded_answer(answer),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
