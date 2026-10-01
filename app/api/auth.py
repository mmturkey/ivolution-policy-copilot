from __future__ import annotations

import secrets

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyHeader

from app.config import Settings


api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
PLACEHOLDER_API_KEYS = {"replace-with-generated-key", "replace-with-a-long-random-local-key"}


def require_api_key(
    request: Request,
    supplied_key: str | None = Depends(api_key_header),
) -> None:
    settings: Settings = request.app.state.settings
    if not settings.api_key or settings.api_key in PLACEHOLDER_API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API authentication is not configured.",
        )
    if supplied_key is None or not secrets.compare_digest(supplied_key, settings.api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
