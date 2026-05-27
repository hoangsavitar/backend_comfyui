from __future__ import annotations

from pathlib import Path

from app.core.config import BASE_DIR, AppConfig, settings
from app.schemas.media import MediaType


class ModelNotFoundError(ValueError):
    pass


class ModelRegistry:
    def __init__(self, config: AppConfig = settings):
        self.config = config

    def resolve(self, model_name: str):
        model = self.config.models.get(model_name)
        if not model:
            raise ModelNotFoundError("model_not_found")
        media_type = MediaType(model.media_type)
        workflow_path = Path(model.workflow)
        if not workflow_path.is_absolute():
            workflow_path = BASE_DIR / workflow_path
        return model, media_type, workflow_path

    def list_models(self) -> list[dict[str, str]]:
        return [
            {"id": name, "media_type": model.media_type, "workflow": model.workflow}
            for name, model in sorted(self.config.models.items())
        ]
