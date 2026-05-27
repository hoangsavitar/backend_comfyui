from __future__ import annotations

from app.core.media_executor import MediaExecutor
from app.core.model_registry import ModelRegistry
from app.core.task_store import TaskStore


store = TaskStore()
registry = ModelRegistry()
executor = MediaExecutor(store=store, registry=registry)
