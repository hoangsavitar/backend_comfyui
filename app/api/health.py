from __future__ import annotations

from fastapi import APIRouter

from app.core.runtime import registry

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/v1/models")
async def list_models() -> dict:
    return {"data": registry.list_models()}
