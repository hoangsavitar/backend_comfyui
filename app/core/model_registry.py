from __future__ import annotations

from pathlib import Path

from app.core.config import BASE_DIR, AppConfig, settings
from app.schemas.media import MediaType


class ModelNotFoundError(ValueError):
    pass


class WorkflowVariantNotFoundError(ValueError):
    pass


class ModelRegistry:
    def __init__(self, config: AppConfig = settings):
        self.config = config

    def resolve(self, model_name: str, workflow_variant: int | None = None):
        model = self.config.models.get(model_name)
        if not model:
            raise ModelNotFoundError("model_not_found")
        media_type = MediaType(model.media_type)
        if model.workflow_variants:
            variant = 0 if workflow_variant is None else workflow_variant
            workflow = model.workflow_variants.get(variant)
            if not workflow:
                raise WorkflowVariantNotFoundError("unsupported_reference_count")
        else:
            if workflow_variant not in {None, 0}:
                raise WorkflowVariantNotFoundError("reference_images_not_supported")
            workflow = model.workflow
        if not workflow:
            raise WorkflowVariantNotFoundError("workflow_not_configured")
        workflow_path = Path(workflow)
        if not workflow_path.is_absolute():
            workflow_path = BASE_DIR / workflow_path
        return model, media_type, workflow_path

    def list_models(self) -> list[dict]:
        result = []
        for name, model in sorted(self.config.models.items()):
            item = {"id": name, "media_type": model.media_type}
            if model.workflow_variants:
                item["workflow_variants"] = model.workflow_variants
                item["supported_reference_counts"] = sorted(model.workflow_variants)
            else:
                item["workflow"] = model.workflow
            result.append(item)
        return result
