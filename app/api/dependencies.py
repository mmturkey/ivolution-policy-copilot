from fastapi import Request

from app.services import RagService


def get_rag_service(request: Request) -> RagService:
    return request.app.state.rag_service
