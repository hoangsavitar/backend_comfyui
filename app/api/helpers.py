from __future__ import annotations

from fastapi import HTTPException

from app.core.config import settings
from app.schemas.media import MediaArtifact, MediaType, TaskRecord


def artifact_url(task_id: str, artifact_id: str) -> str:
    base = settings.server.public_base_url.rstrip("/")
    return f"{base}/v1/media/file/{task_id}/{artifact_id}"


def video_file_url(task_id: str) -> str:
    base = settings.server.public_base_url.rstrip("/")
    return f"{base}/v1/video/file/{task_id}"


def with_urls(task: TaskRecord) -> TaskRecord:
    artifacts = []
    for artifact in task.artifacts:
        updated = artifact.model_copy(update={"url": artifact_url(task.id, artifact.id)})
        artifacts.append(updated)
    return task.model_copy(update={"artifacts": artifacts})


def first_artifact(task: TaskRecord, media_type: MediaType | None = None) -> MediaArtifact:
    for artifact in task.artifacts:
        if media_type is None or artifact.type == media_type:
            return artifact
    raise HTTPException(status_code=404, detail="artifact_not_found")


def task_payload(task: TaskRecord) -> dict:
    task = with_urls(task)
    payload = task.model_dump(mode="json", by_alias=True)
    for artifact in task.artifacts:
        if artifact.type == MediaType.image and "image_url" not in payload:
            payload["image_url"] = artifact.url
        if artifact.type == MediaType.video and "video_url" not in payload:
            payload["video_url"] = artifact.url
        if artifact.type == MediaType.audio and "audio_url" not in payload:
            payload["audio_url"] = artifact.url
    return payload
