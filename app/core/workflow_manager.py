from __future__ import annotations

import copy
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TAG_PATTERN = re.compile(r"^\$(?P<param>[A-Za-z0-9_]+)\.(?P<input>[A-Za-z0-9_.-]+)(?P<required>!)?$")


class WorkflowTagError(ValueError):
    pass


@dataclass(frozen=True)
class WorkflowTag:
    node_id: str
    param_name: str
    input_name: str
    required: bool
    title: str


class WorkflowManager:
    def load(self, path: str | Path) -> dict[str, Any]:
        workflow_path = Path(path)
        if not workflow_path.exists():
            raise FileNotFoundError(f"workflow_not_found: {workflow_path}")
        return json.loads(workflow_path.read_text(encoding="utf-8-sig"))

    def scan_tags(self, workflow: dict[str, Any]) -> list[WorkflowTag]:
        tags: list[WorkflowTag] = []
        for node_id, node in workflow.items():
            title = str(node.get("_meta", {}).get("title", ""))
            if not title.startswith("$"):
                continue
            for raw_tag in title.split("|"):
                tag_title = raw_tag.strip()
                match = TAG_PATTERN.match(tag_title)
                if not match:
                    raise WorkflowTagError(f"invalid_workflow_tag:{tag_title}")
                tags.append(
                    WorkflowTag(
                        node_id=str(node_id),
                        param_name=match.group("param"),
                        input_name=match.group("input"),
                        required=bool(match.group("required")),
                        title=tag_title,
                    )
                )
        return tags

    def patch_by_tags(self, workflow: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
        patched = copy.deepcopy(workflow)
        missing: list[str] = []
        for tag in self.scan_tags(patched):
            value = params.get(tag.param_name)
            if value is None:
                if tag.required:
                    missing.append(tag.param_name)
                continue
            node = patched.get(tag.node_id)
            if not isinstance(node, dict) or "inputs" not in node:
                raise WorkflowTagError(f"tagged_node_has_no_inputs:{tag.title}")
            node["inputs"][tag.input_name] = value
        if missing:
            unique = ",".join(sorted(set(missing)))
            raise WorkflowTagError(f"missing_required_workflow_param:{unique}")
        return patched
