from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.chatfire_video import executor as chatfire_executor
from app.api.media import executor as media_executor
from app.core.runtime import store
from app.main import app
from app.schemas.media import MediaArtifact, MediaType, TaskState


def test_chatfire_create_generation_returns_queued(monkeypatch):
    async def fake_submit(_request):
        return "task-api-video"

    monkeypatch.setattr(chatfire_executor, "submit", fake_submit)
    client = TestClient(app)

    response = client.post(
        "/v1/video/generations",
        json={"model": "chatfire-video-1", "prompt": "hero with sword", "duration": 2},
    )

    assert response.status_code == 200
    assert response.json() == {"id": "task-api-video", "task_id": "task-api-video", "status": "queued"}


def test_chatfire_unknown_model_falls_back_to_default_video_model(monkeypatch):
    captured = {}

    async def fake_submit(request):
        captured["model"] = request.model
        return "task-api-video-fallback"

    monkeypatch.setattr(chatfire_executor, "submit", fake_submit)
    client = TestClient(app)

    response = client.post(
        "/v1/video/generations",
        json={"model": "custom-client-model-name", "prompt": "hero with sword"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == "task-api-video-fallback"
    assert captured["model"] == "chatfire-video-1"


def test_media_create_generation_returns_queued(monkeypatch):
    async def fake_submit(_request):
        return "task-api-media"

    monkeypatch.setattr(media_executor, "submit", fake_submit)
    client = TestClient(app)

    response = client.post(
        "/v1/media/generations",
        json={"model": "image-flux", "prompt": "a cat"},
    )

    assert response.status_code == 200
    assert response.json() == {"id": "task-api-media", "task_id": "task-api-media", "status": "queued"}


def test_media_rejects_more_than_five_reference_images():
    client = TestClient(app)

    response = client.post(
        "/v1/media/generations",
        json={
            "model": "image-flux2-reference",
            "prompt": "a cat",
            "reference_images": ["a"] * 6,
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize("reference_count", range(6))
def test_media_accepts_zero_to_five_reference_images(monkeypatch, reference_count):
    captured = {}

    async def fake_submit(request):
        captured["reference_count"] = len(request.reference_images)
        return f"task-{reference_count}r"

    monkeypatch.setattr(media_executor, "submit", fake_submit)
    client = TestClient(app)

    response = client.post(
        "/v1/media/generations",
        json={
            "model": "image-flux2-reference",
            "prompt": "a cat",
            "reference_images": ["aW1hZ2U="] * reference_count,
        },
    )

    assert response.status_code == 200
    assert response.json()["id"] == f"task-{reference_count}r"
    assert captured["reference_count"] == reference_count


def test_flux2_variant_rejects_legacy_single_image_field():
    client = TestClient(app)

    response = client.post(
        "/v1/media/generations",
        json={
            "model": "image-flux2-reference",
            "prompt": "a cat",
            "image_url": "https://example.com/cat.png",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "use_reference_images_for_workflow_variants"


def test_get_chatfire_completed_task_returns_video_url():
    task_id = "task-completed-video"
    if not store.get(task_id):
        store.create(task_id, "chatfire-video-1", MediaType.video, {})
    store.update(
        task_id,
        status=TaskState.completed,
        artifacts=[
            MediaArtifact(
                id="artifact_0",
                type=MediaType.video,
                filename="x.mp4",
                subfolder="video",
                type_in_comfy="output",
                mime_type="video/mp4",
            )
        ],
    )
    client = TestClient(app)

    response = client.get(f"/v1/video/task/{task_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["video_url"].endswith(f"/v1/video/file/{task_id}")


def test_get_media_completed_task_returns_image_url():
    task_id = "task-completed-image"
    if not store.get(task_id):
        store.create(task_id, "image-flux", MediaType.image, {})
    store.update(
        task_id,
        status=TaskState.completed,
        artifacts=[
            MediaArtifact(
                id="artifact_0",
                type=MediaType.image,
                filename="x.png",
                subfolder="",
                type_in_comfy="output",
                mime_type="image/png",
            )
        ],
    )
    client = TestClient(app)

    response = client.get(f"/v1/media/task/{task_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["image_url"].endswith(f"/v1/media/file/{task_id}/artifact_0")
