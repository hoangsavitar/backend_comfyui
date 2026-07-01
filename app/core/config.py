from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, model_validator


BASE_DIR = Path(__file__).resolve().parents[2]


class ServerConfig(BaseModel):
    public_base_url: str = "http://127.0.0.1:8000"
    provider_api_key: str = ""


class ComfyUIConfig(BaseModel):
    base_url: str = "http://127.0.0.1:8188"
    ws_url: str = "ws://127.0.0.1:8188/ws"


class DatabaseConfig(BaseModel):
    url: str = "sqlite:///./data/tasks.sqlite3"


class ModelConfig(BaseModel):
    media_type: str
    workflow: str | None = None
    workflow_variants: dict[int, str] = Field(default_factory=dict)
    defaults: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_workflow_source(self):
        if bool(self.workflow) == bool(self.workflow_variants):
            raise ValueError("model_requires_exactly_one_workflow_source")
        if any(reference_count < 0 for reference_count in self.workflow_variants):
            raise ValueError("workflow_variant_count_must_be_non_negative")
        return self


class AppConfig(BaseModel):
    server: ServerConfig = Field(default_factory=ServerConfig)
    comfyui: ComfyUIConfig = Field(default_factory=ComfyUIConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    models: dict[str, ModelConfig] = Field(default_factory=dict)


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value == "":
        return {}
    if value in {"true", "True"}:
        return True
    if value in {"false", "False"}:
        return False
    if value in {"null", "None", "~"}:
        return None
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        return value[1:-1]
    try:
        if "." not in value:
            return int(value)
        return float(value)
    except ValueError:
        return value


def _load_yaml_like(path: Path) -> dict[str, Any]:
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
        return loaded or {}
    except ModuleNotFoundError:
        pass

    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if ":" not in line:
            continue
        key, raw_value = line.strip().split(":", 1)
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        value = _parse_scalar(raw_value)
        parent[key] = value
        if isinstance(value, dict):
            stack.append((indent, value))
    return root


def load_config(path: str | Path | None = None) -> AppConfig:
    config_path = Path(path or os.getenv("CONFIG_PATH", BASE_DIR / "config.yaml"))
    if not config_path.is_absolute():
        config_path = BASE_DIR / config_path
    if not config_path.exists():
        config_path = BASE_DIR / "config.example.yaml"
    data = _load_yaml_like(config_path)
    return AppConfig.model_validate(data)


settings = load_config()
