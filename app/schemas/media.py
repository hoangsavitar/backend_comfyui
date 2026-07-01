from __future__ import annotations

from enum import Enum
from typing import Annotated, Any

from pydantic import BaseModel, Field


class MediaType(str, Enum):
    image = "image"
    video = "video"
    audio = "audio"


class TaskState(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class MediaArtifact(BaseModel):
    id: str
    type: MediaType
    filename: str
    subfolder: str = ""
    folder_type: str = Field(default="output", alias="type_in_comfy")
    mime_type: str
    url: str | None = None

    model_config = {"populate_by_name": True}


class MediaGenerationRequest(BaseModel):
    model: str = Field(min_length=1)
    prompt: str | None = None
    text: str | None = None
    image: str | None = None
    image_url: str | None = None
    reference_images: list[Annotated[str, Field(min_length=1)]] = Field(default_factory=list, max_length=5)
    audio: str | None = None
    audio_url: str | None = None
    video: str | None = None
    video_url: str | None = None
    duration: int | float | None = None
    duration_seconds: int | float | None = None
    size: str | None = None
    fps: int | None = None
    width: int | None = None
    height: int | None = None
    seed: int | None = None
    voice: str | None = None
    speed: float | None = None
    filename_prefix: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class ChatfireVideoGenerationRequest(BaseModel):
    model: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    image: str | None = None
    image_url: str | None = None
    duration: int | None = None
    duration_seconds: int | None = None
    size: str | None = None
    fps: int | None = None
    width: int | None = None
    height: int | None = None
    seed: int | None = None


class TaskRecord(BaseModel):
    id: str
    status: TaskState
    model: str | None = None
    media_type: MediaType | None = None
    prompt_id: str | None = None
    progress: float = 0.0
    artifacts: list[MediaArtifact] = Field(default_factory=list)
    error: str | None = None
    request: dict[str, Any] = Field(default_factory=dict)
