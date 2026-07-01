from __future__ import annotations

from app.core.media_executor import MediaExecutor
from app.schemas.media import MediaGenerationRequest


def test_reference_image_inline_data_is_redacted_before_task_storage():
    request = MediaGenerationRequest(
        model="image-flux2-reference",
        prompt="test",
        reference_images=[
            "https://example.com/reference.png",
            "data:image/png;base64,aW1hZ2U=",
            "aW1hZ2U=",
        ],
    )

    stored = MediaExecutor._request_for_storage(request)

    assert stored["reference_images"] == [
        "https://example.com/reference.png",
        "[inline_asset]",
        "[inline_asset]",
    ]
