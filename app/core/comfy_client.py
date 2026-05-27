from __future__ import annotations

import json
import uuid
from typing import Any, AsyncIterator

import httpx
import websockets


class ComfyClient:
    def __init__(self, base_url: str, ws_url: str):
        self.base_url = base_url.rstrip("/")
        self.ws_url = ws_url
        self.client_id = str(uuid.uuid4())

    async def upload_image(self, file_bytes: bytes, filename: str, content_type: str) -> str:
        return await self._upload("/upload/image", "image", file_bytes, filename, content_type)

    async def upload_file(self, file_bytes: bytes, filename: str, content_type: str) -> str:
        return await self._upload("/upload/image", "image", file_bytes, filename, content_type)

    async def _upload(self, path: str, field: str, file_bytes: bytes, filename: str, content_type: str) -> str:
        async with httpx.AsyncClient(timeout=120) as client:
            files = {field: (filename, file_bytes, content_type)}
            response = await client.post(f"{self.base_url}{path}", files=files)
            response.raise_for_status()
            data = response.json()
            return data.get("name") or data.get("filename") or filename

    async def queue_prompt(self, workflow: dict[str, Any]) -> dict[str, Any]:
        payload = {"prompt": workflow, "client_id": self.client_id}
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(f"{self.base_url}/prompt", json=payload)
            response.raise_for_status()
            return response.json()

    async def get_history(self, prompt_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.get(f"{self.base_url}/history/{prompt_id}")
            response.raise_for_status()
            return response.json()

    async def fetch_view(self, filename: str, subfolder: str, folder_type: str) -> bytes:
        params = {"filename": filename, "subfolder": subfolder, "type": folder_type}
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.get(f"{self.base_url}/view", params=params)
            response.raise_for_status()
            return response.content

    async def listen_events(self) -> AsyncIterator[dict[str, Any]]:
        ws = f"{self.ws_url}?clientId={self.client_id}"
        async with websockets.connect(ws, max_size=2**22) as socket:
            async for message in socket:
                if isinstance(message, bytes):
                    continue
                try:
                    yield json.loads(message)
                except json.JSONDecodeError:
                    continue
