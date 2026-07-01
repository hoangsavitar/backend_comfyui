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


@pytest.mark.parametrize("reference_count", range(6))
def test_model_registry_resolves_flux2_reference_variant(reference_count):
    model, media_type, workflow_path = ModelRegistry().resolve(
        "image-flux2-reference",
        reference_count,
    )

    assert model.workflow_variants[reference_count].endswith(f"_{reference_count}r.json")
    assert media_type == MediaType.image
    assert workflow_path.name == f"image_flux2_reference_{reference_count}r.json"


def test_regular_model_rejects_reference_images():
    from app.core.model_registry import WorkflowVariantNotFoundError

    with pytest.raises(WorkflowVariantNotFoundError, match="reference_images_not_supported"):
        ModelRegistry().resolve("image-flux", 1)
