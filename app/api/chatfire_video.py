from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import Response

from app.api.helpers import first_artifact, video_file_url
from app.core.auth import require_api_key
from app.core.comfy_client import ComfyClient
from app.core.config import settings
from app.core.model_registry import ModelNotFoundError
from app.core.runtime import executor, registry, store
from app.schemas.media import ChatfireVideoGenerationRequest, MediaGenerationRequest, MediaType, TaskState

router = APIRouter()


@router.post("/v1/video/generations")
@router.post("/video/generations")
@router.post("/v1/videos/generations")
@router.post("/v1/videos")
async def video_generations(
    body: ChatfireVideoGenerationRequest,
    authorization: Annotated[str | None, Header()] = None,
):
    require_api_key(authorization)
    model_name = body.model
    try:
        registry.resolve(model_name)
    except ModelNotFoundError:
        model_name = "chatfire-video-1"

    request = MediaGenerationRequest(
        model=model_name,
        prompt=body.prompt,
        image=body.image,
        image_url=body.image_url,
        duration=body.duration,
        duration_seconds=body.duration_seconds,
        size=body.size,
        fps=body.fps,
        width=body.width,
        height=body.height,
        seed=body.seed,
        filename_prefix="video/LTX_2.3_i2v",
    )
    try:
        task_id = await executor.submit(request)
    except ModelNotFoundError as exc:
        raise HTTPException(status_code=404, detail="model_not_found") from exc
    return {"id": task_id, "task_id": task_id, "status": "queued"}


@router.get("/v1/video/task/{task_id}")
@router.get("/video/task/{task_id}")
@router.get("/v1/videos/{task_id}")
@router.get("/v1/videos/task/{task_id}")
async def get_video_task(
    task_id: str,
    authorization: Annotated[str | None, Header()] = None,
):
    require_api_key(authorization)
    task = store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="task_not_found")
    response = {"id": task_id, "task_id": task_id, "status": task.status.value}
    if task.status == TaskState.completed:
        try:
            first_artifact(task, MediaType.video)
            response["video_url"] = video_file_url(task_id)
        except HTTPException:
            pass
    if task.status == TaskState.failed:
        response["error"] = task.error
    return response


@router.get("/v1/video/file/{task_id}")
async def get_video_file(task_id: str):
    task = store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="task_not_found")
    artifact = first_artifact(task, MediaType.video)
    client = ComfyClient(settings.comfyui.base_url, settings.comfyui.ws_url)
    try:
        content = await client.fetch_view(artifact.filename, artifact.subfolder, artifact.folder_type)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="cannot_fetch_video_from_comfy") from exc
    return Response(content=content, media_type=artifact.mime_type)
