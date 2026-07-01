from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import Response

from app.api.helpers import first_artifact, task_payload
from app.core.auth import require_api_key
from app.core.comfy_client import ComfyClient
from app.core.config import settings
from app.core.media_executor import MediaRequestError
from app.core.model_registry import ModelNotFoundError, WorkflowVariantNotFoundError
from app.core.runtime import executor, store
from app.schemas.media import MediaGenerationRequest

router = APIRouter()


@router.post("/v1/media/generations")
async def media_generations(
    body: MediaGenerationRequest,
    authorization: Annotated[str | None, Header()] = None,
):
    require_api_key(authorization)
    try:
        task_id = await executor.submit(body)
    except ModelNotFoundError as exc:
        raise HTTPException(status_code=404, detail="model_not_found") from exc
    except WorkflowVariantNotFoundError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except MediaRequestError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"id": task_id, "task_id": task_id, "status": "queued"}


@router.get("/v1/media/task/{task_id}")
async def get_media_task(
    task_id: str,
    authorization: Annotated[str | None, Header()] = None,
):
    require_api_key(authorization)
    task = store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="task_not_found")
    return task_payload(task)


@router.get("/v1/media/file/{task_id}/{artifact_id}")
async def get_media_file(task_id: str, artifact_id: str):
    task = store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="task_not_found")
    artifact = next((item for item in task.artifacts if item.id == artifact_id), None)
    if not artifact:
        raise HTTPException(status_code=404, detail="artifact_not_found")
    client = ComfyClient(settings.comfyui.base_url, settings.comfyui.ws_url)
    try:
        content = await client.fetch_view(artifact.filename, artifact.subfolder, artifact.folder_type)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="cannot_fetch_file_from_comfy") from exc
    return Response(content=content, media_type=artifact.mime_type)
