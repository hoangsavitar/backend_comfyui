from __future__ import annotations

import asyncio
import base64
import mimetypes
from pathlib import Path

import httpx

from app.core.comfy_client import ComfyClient


class AssetDecodeError(ValueError):
    pass


def _decode_inline(value: str, default_name: str, default_mime: str) -> tuple[bytes, str, str]:
    if value.startswith("data:"):
        header, encoded = value.split(",", 1)
        mime = header.split(";")[0].replace("data:", "") or default_mime
        ext = mimetypes.guess_extension(mime) or Path(default_name).suffix
        return base64.b64decode(encoded), f"{Path(default_name).stem}{ext}", mime
    try:
        return base64.b64decode(value), default_name, default_mime
    except Exception as err:
        raise AssetDecodeError("invalid_inline_asset") from err


async def _download(url: str, default_name: str) -> tuple[bytes, str, str]:
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "application/octet-stream")
        filename = Path(url.split("?", 1)[0]).name or default_name
        return response.content, filename, content_type


class AssetManager:
    def __init__(self, client: ComfyClient):
        self.client = client

    async def prepare_inputs(self, params: dict) -> dict:
        patched = dict(params)
        reference_images = patched.get("reference_images") or []
        if reference_images:
            uploaded = await asyncio.gather(
                *(self._prepare_reference(source, index) for index, source in enumerate(reference_images, start=1))
            )
            for index, filename in enumerate(uploaded, start=1):
                patched[f"input_image_{index}"] = filename
        if patched.get("image_url") or patched.get("image"):
            source = patched.get("image_url") or patched.get("image")
            image_bytes, filename, mime = await self._read_source(source, "remote_input.jpg", "image/jpeg")
            patched["input_image"] = await self.client.upload_image(image_bytes, filename, mime)
        if patched.get("audio_url") or patched.get("audio"):
            source = patched.get("audio_url") or patched.get("audio")
            audio_bytes, filename, mime = await self._read_source(source, "remote_input.wav", "audio/wav")
            patched["input_audio"] = await self.client.upload_file(audio_bytes, filename, mime)
        return patched

    async def _prepare_reference(self, source: str, index: int) -> str:
        image_bytes, filename, mime = await self._read_source(
            source,
            f"reference_{index}.jpg",
            "image/jpeg",
        )
        return await self.client.upload_image(image_bytes, filename, mime)

    async def _read_source(self, source: str, default_name: str, default_mime: str) -> tuple[bytes, str, str]:
        if source.startswith("http://") or source.startswith("https://"):
            return await _download(source, default_name)
        return _decode_inline(source, default_name, default_mime)
