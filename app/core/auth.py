from __future__ import annotations

from fastapi import HTTPException

from app.core.config import settings


def require_api_key(authorization: str | None) -> None:
    expected = settings.server.provider_api_key
    if not expected:
        return
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.replace("Bearer ", "", 1).strip()
    if token != expected:
        raise HTTPException(status_code=401, detail="Invalid API key")
