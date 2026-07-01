from __future__ import annotations

import pytest

from app.core.model_registry import ModelRegistry
from app.core.workflow_manager import WorkflowManager


@pytest.mark.parametrize("reference_count", range(6))
def test_flux2_workflow_tags_patch_all_runtime_inputs(reference_count):
    _, _, workflow_path = ModelRegistry().resolve("image-flux2-reference", reference_count)
    manager = WorkflowManager()
    workflow = manager.load(workflow_path)
    params = {
        "prompt": "runtime prompt",
        "seed": 123,
        "width": 768,
        "height": 1376,
        "filename_prefix": "image/test",
        **{f"input_image_{index}": f"uploaded_{index}.png" for index in range(1, reference_count + 1)},
    }

    tags = manager.scan_tags(workflow)
    patched = manager.patch_by_tags(workflow, params)

    assert len([tag for tag in tags if tag.param_name.startswith("input_image_")]) == reference_count
    for tag in tags:
        assert patched[tag.node_id]["inputs"][tag.input_name] == params[tag.param_name]
    load_images = [node for node in patched.values() if node.get("class_type") == "LoadImage"]
    assert [node["inputs"]["image"] for node in load_images] == [
        f"uploaded_{index}.png" for index in range(1, reference_count + 1)
    ]
