from __future__ import annotations

import asyncio
import base64

from app.core import asset_manager as asset_manager_module
from app.core.asset_manager import AssetManager


class FakeComfyClient:
    def __init__(self):
        self.uploads = []

    async def upload_image(self, file_bytes: bytes, filename: str, content_type: str) -> str:
        self.uploads.append((file_bytes, filename, content_type))
        return f"uploaded/{filename}"


def test_prepare_reference_images_supports_mixed_sources_in_order(monkeypatch):
    async def fake_download(url: str, default_name: str):
        assert url == "https://example.com/reference.png"
        return b"url-image", "reference.png", "image/png"

    monkeypatch.setattr(asset_manager_module, "_download", fake_download)
    client = FakeComfyClient()
    manager = AssetManager(client)  # type: ignore[arg-type]
    data_uri = "data:image/png;base64," + base64.b64encode(b"data-image").decode()
    raw_base64 = base64.b64encode(b"raw-image").decode()

    patched = asyncio.run(
        manager.prepare_inputs(
            {
                "reference_images": [
                    "https://example.com/reference.png",
                    data_uri,
                    raw_base64,
                ]
            }
        )
    )

    assert patched["input_image_1"] == "uploaded/reference.png"
    assert patched["input_image_2"] == "uploaded/reference_2.png"
    assert patched["input_image_3"] == "uploaded/reference_3.jpg"
    assert [item[0] for item in client.uploads] == [b"url-image", b"data-image", b"raw-image"]
