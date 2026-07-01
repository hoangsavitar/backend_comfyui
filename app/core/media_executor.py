from __future__ import annotations

import asyncio
import random
import uuid
from pathlib import Path
from typing import Any

from app.core.asset_manager import AssetManager
from app.core.comfy_client import ComfyClient
from app.core.config import settings
from app.core.model_registry import ModelRegistry
from app.core.output_extractor import OutputExtractor
from app.core.task_store import TaskStore
from app.core.workflow_manager import WorkflowManager
from app.schemas.media import MediaArtifact, MediaGenerationRequest, MediaType, TaskState


def duration_to_length(duration_seconds: int | float, fps: int) -> int:
    return max(1, int(float(duration_seconds) * int(fps)))


def apply_size(width: int, height: int, size: str | None) -> tuple[int, int]:
    if not size:
        return width, height
    try:
        ratio_w, ratio_h = size.split(":", 1)
        ratio_w = float(ratio_w)
        ratio_h = float(ratio_h)
        if ratio_w <= 0 or ratio_h <= 0:
            return width, height
    except Exception:
        return width, height
    longer = max(width, height)
    ratio = ratio_w / ratio_h
    if ratio >= 1:
        return max(64, longer), max(64, int(round(longer / ratio)))
    return max(64, int(round(longer * ratio))), max(64, longer)


class MediaRequestError(ValueError):
    pass


class MediaExecutor:
    def __init__(
        self,
        store: TaskStore,
        registry: ModelRegistry | None = None,
        workflow_manager: WorkflowManager | None = None,
        output_extractor: OutputExtractor | None = None,
    ):
        self.store = store
        self.registry = registry or ModelRegistry()
        self.workflow_manager = workflow_manager or WorkflowManager()
        self.output_extractor = output_extractor or OutputExtractor()

    async def submit(self, request: MediaGenerationRequest) -> str:
        reference_count = len(request.reference_images)
        model_config, media_type, workflow_path = self.registry.resolve(request.model, reference_count)
        if model_config.workflow_variants and (request.image or request.image_url):
            raise MediaRequestError("use_reference_images_for_workflow_variants")
        params = self._build_params(model_config.defaults, request)
        task_id = str(uuid.uuid4())
        self.store.create(task_id, request.model, media_type, self._request_for_storage(request))
        asyncio.create_task(self._run(task_id, workflow_path, media_type, params))
        return task_id

    @staticmethod
    def _request_for_storage(request: MediaGenerationRequest) -> dict[str, Any]:
        stored = request.model_dump()
        stored["reference_images"] = [
            source if source.startswith(("http://", "https://")) else "[inline_asset]"
            for source in request.reference_images
        ]
        return stored

    def _build_params(self, defaults: dict[str, Any], request: MediaGenerationRequest) -> dict[str, Any]:
        params = dict(defaults)
        body = request.model_dump(exclude_none=True)
        extra = body.pop("extra", {}) or {}
        params.update(body)
        params.update(extra)
        if request.prompt and not params.get("text"):
            params.setdefault("text", request.prompt)
        if request.text and not params.get("prompt"):
            params.setdefault("prompt", request.text)
        fps = int(params.get("fps") or 24)
        duration = params.get("duration") or params.get("duration_seconds")
        if duration and not params.get("length"):
            params["length"] = duration_to_length(duration, fps)
        width = int(params.get("width") or 768)
        height = int(params.get("height") or 1360)
        width, height = apply_size(width, height, params.get("size"))
        params["width"] = width
        params["height"] = height
        seed = params.get("seed")
        if not seed or int(seed) <= 0:
            params["seed"] = random.randint(1, 2147483647)
        params.setdefault("filename_prefix", f"{params.get('model', 'media')}/{uuid.uuid4().hex[:8]}")
        return params

    async def _run(
        self,
        task_id: str,
        workflow_path: Path,
        media_type: MediaType,
        params: dict[str, Any],
    ) -> None:
        self.store.update(task_id, status=TaskState.running, progress=0.01)
        client = ComfyClient(settings.comfyui.base_url, settings.comfyui.ws_url)
        try:
            params = await AssetManager(client).prepare_inputs(params)
            workflow = self.workflow_manager.load(workflow_path)
            patched = self.workflow_manager.patch_by_tags(workflow, params)
            queued = await client.queue_prompt(patched)
            prompt_id = queued.get("prompt_id")
            if not prompt_id:
                raise RuntimeError("prompt_id_missing")
            self.store.update(task_id, prompt_id=prompt_id, progress=0.05)

            async def finalize_from_history() -> list[MediaArtifact]:
                history = await client.get_history(prompt_id)
                return self.output_extractor.extract(history, expected=media_type)

            async def poll_history() -> list[MediaArtifact]:
                for _ in range(120):
                    await asyncio.sleep(5)
                    artifacts = await finalize_from_history()
                    if artifacts:
                        return artifacts
                return []

            poller = asyncio.create_task(poll_history())
            artifacts: list[MediaArtifact] = []
            is_our_turn = False
            async for evt in client.listen_events():
                data = evt.get("data", {})
                evt_prompt_id = data.get("prompt_id") if isinstance(data, dict) else None
                if evt_prompt_id:
                    is_our_turn = evt_prompt_id == prompt_id
                    if not is_our_turn:
                        continue
                if evt.get("type") == "progress" and is_our_turn:
                    value = data.get("value") or 0
                    max_v = data.get("max") or 1
                    self.store.update(task_id, progress=min(0.95, max(0.05, float(value) / float(max_v))))
                if evt.get("type") in {"executed", "status"}:
                    artifacts = await finalize_from_history()
                    if artifacts:
                        break
                if poller.done():
                    artifacts = poller.result()
                    break
            if not artifacts and poller.done():
                artifacts = poller.result()
            if not poller.done():
                poller.cancel()
            if not artifacts:
                artifacts = await finalize_from_history()
            if not artifacts:
                raise RuntimeError("no_output_artifacts")
            self.store.update(task_id, status=TaskState.completed, progress=1.0, artifacts=artifacts)
        except Exception as exc:
            self.store.update(task_id, status=TaskState.failed, error=str(exc))
