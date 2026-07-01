from __future__ import annotations

import pytest

from app.core.workflow_manager import WorkflowManager, WorkflowTagError


def test_scan_tags_supports_required_suffix():
    workflow = {
        "99": {
            "inputs": {"value": "old"},
            "_meta": {"title": "$prompt.value!"},
        }
    }

    tags = WorkflowManager().scan_tags(workflow)

    assert tags[0].node_id == "99"
    assert tags[0].param_name == "prompt"
    assert tags[0].input_name == "value"
    assert tags[0].required is True


def test_patch_workflow_by_tags_does_not_depend_on_node_id():
    workflow = {
        "random-node": {
            "inputs": {"value": "old"},
            "_meta": {"title": "$prompt.value!"},
        },
        "42": {
            "inputs": {"value": 512},
            "_meta": {"title": "$width.value"},
        },
    }

    patched = WorkflowManager().patch_by_tags(workflow, {"prompt": "dragon", "width": 1024})

    assert patched["random-node"]["inputs"]["value"] == "dragon"
    assert patched["42"]["inputs"]["value"] == 1024
    assert workflow["random-node"]["inputs"]["value"] == "old"


def test_patch_workflow_supports_multiple_tags_on_one_node():
    workflow = {
        "size-node": {
            "inputs": {"width": 512, "height": 512},
            "_meta": {"title": "$width.width|$height.height"},
        }
    }

    patched = WorkflowManager().patch_by_tags(workflow, {"width": 768, "height": 1376})

    assert patched["size-node"]["inputs"] == {"width": 768, "height": 1376}
    assert [tag.param_name for tag in WorkflowManager().scan_tags(workflow)] == ["width", "height"]


def test_missing_required_param_fails_clearly():
    workflow = {
        "1": {
            "inputs": {"value": "old"},
            "_meta": {"title": "$prompt.value!"},
        }
    }

    with pytest.raises(WorkflowTagError, match="missing_required_workflow_param:prompt"):
        WorkflowManager().patch_by_tags(workflow, {})
