from __future__ import annotations

import pytest

from app.core.model_registry import ModelNotFoundError, ModelRegistry
from app.schemas.media import MediaType


def test_model_registry_resolves_chatfire_video():
    model, media_type, workflow_path = ModelRegistry().resolve("chatfire-video-1")

    assert model.workflow.endswith("video_ltx.json")
    assert media_type == MediaType.video
    assert workflow_path.name == "video_ltx.json"


def test_model_registry_unknown_model():
    with pytest.raises(ModelNotFoundError):
        ModelRegistry().resolve("does-not-exist")
