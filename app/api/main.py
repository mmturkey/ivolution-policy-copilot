from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import health_router, ingest_router, query_router
from app.config import Settings
from app.services import RagService, RagServiceError


def create_app(
    *,
    settings: Settings | None = None,
    rag_service: RagService | None = None,
) -> FastAPI:
    configured_settings = settings or Settings.from_env()
    application = FastAPI(
        title="iVolution Local RAG API",
        version="0.1.0",
        description="Local-only ingestion and grounded question answering with structured citations.",
    )
    application.state.settings = configured_settings
    application.state.rag_service = rag_service or RagService(configured_settings)

    application.include_router(health_router)
    application.include_router(ingest_router)
    application.include_router(query_router)

    @application.exception_handler(RagServiceError)
    async def handle_service_error(_request: Request, exc: RagServiceError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.public_message})

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"location": list(error["loc"]), "type": error["type"]} for error in exc.errors()]
        return JSONResponse(
            status_code=422,
            content={"detail": "Request validation failed.", "errors": errors},
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": "Internal server error."})

    return application


app = create_app()
