from typing import Any

import pytest

from app.workflow import WorkflowValidationError, validate_workflow
from app.workflow.schemas import LlmNode


def node(node_id: str, node_type: str, config: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": node_id,
        "type": node_type,
        "position": {"x": 0, "y": 0},
        "config": config,
    }


def edge(
    edge_id: str,
    source: str,
    target: str,
    source_handle: str | None = None,
) -> dict[str, Any]:
    value: dict[str, Any] = {"id": edge_id, "source": source, "target": target}
    if source_handle is not None:
        value["sourceHandle"] = source_handle
    return value


def basic_workflow() -> dict[str, Any]:
    return {
        "nodes": [
            node("input-1", "input", {"variableName": "user_message"}),
            node(
                "prompt-1",
                "prompt",
                {
                    "systemInstructions": "Answer clearly",
                    "promptTemplate": "Question: {user_message}",
                    "templateVariables": ["user_message"],
                },
            ),
            node(
                "llm-1",
                "llm",
                {"model": "configured-model", "temperature": 0.2, "maxTokens": 500},
            ),
            node("output-1", "output", {}),
        ],
        "edges": [
            edge("edge-1", "input-1", "prompt-1"),
            edge("edge-2", "prompt-1", "llm-1"),
            edge("edge-3", "llm-1", "output-1"),
        ],
    }


def test_validates_basic_workflow() -> None:
    workflow = validate_workflow(basic_workflow())

    assert [item.type for item in workflow.nodes] == [
        "input",
        "prompt",
        "llm",
        "output",
    ]
    llm_node = workflow.nodes[2]
    assert isinstance(llm_node, LlmNode)
    assert llm_node.config.max_tokens == 500


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda workflow: workflow["nodes"].pop(0), "exactly one input"),
        (lambda workflow: workflow["nodes"].pop(), "at least one output"),
        (
            lambda workflow: workflow["nodes"][1].update({"type": "unsupported"}),
            "Input tag 'unsupported'",
        ),
        (
            lambda workflow: workflow["nodes"][2]["config"].pop("model"),
            "Field required",
        ),
    ],
)
def test_rejects_required_workflow_errors(change: Any, message: str) -> None:
    workflow = basic_workflow()
    change(workflow)

    with pytest.raises(WorkflowValidationError, match=message):
        validate_workflow(workflow)


def test_rejects_invalid_node_reference() -> None:
    workflow = basic_workflow()
    workflow["edges"][1]["target"] = "missing-node"

    with pytest.raises(WorkflowValidationError, match="references missing target"):
        validate_workflow(workflow)


def test_rejects_unreachable_node() -> None:
    workflow = basic_workflow()
    workflow["nodes"].append(
        node("prompt-2", "prompt", {"promptTemplate": "Unreachable"})
    )

    with pytest.raises(WorkflowValidationError, match="prompt-2 is not reachable"):
        validate_workflow(workflow)


def test_validates_condition_branches_and_tools() -> None:
    workflow = {
        "nodes": [
            node("input-1", "input", {"variableName": "value"}),
            node(
                "calculator-1",
                "tool",
                {"tool": "calculator", "expression": "{value} * 2"},
            ),
            node(
                "http-1",
                "tool",
                {
                    "tool": "http_get",
                    "url": "https://example.com/data",
                    "timeout": 5,
                    "maxResponseSize": 1000,
                },
            ),
            node(
                "condition-1",
                "condition",
                {"operation": "contains", "comparisonValue": "success"},
            ),
            node("output-true", "output", {}),
            node("output-false", "output", {}),
        ],
        "edges": [
            edge("edge-1", "input-1", "calculator-1"),
            edge("edge-2", "calculator-1", "http-1"),
            edge("edge-3", "http-1", "condition-1"),
            edge("edge-4", "condition-1", "output-true", "true"),
            edge("edge-5", "condition-1", "output-false", "false"),
        ],
    }

    validated = validate_workflow(workflow)

    assert len(validated.nodes) == 6


def test_rejects_invalid_condition_branches() -> None:
    workflow = basic_workflow()
    workflow["nodes"].insert(
        -1,
        node(
            "condition-1",
            "condition",
            {"operation": "is_empty"},
        ),
    )
    workflow["edges"] = [
        edge("edge-1", "input-1", "prompt-1"),
        edge("edge-2", "prompt-1", "llm-1"),
        edge("edge-3", "llm-1", "condition-1"),
        edge("edge-4", "condition-1", "output-1", "true"),
    ]

    with pytest.raises(WorkflowValidationError, match="one true and one false"):
        validate_workflow(workflow)


def test_rejects_uncontrolled_cycle() -> None:
    workflow = basic_workflow()
    workflow["edges"].append(edge("edge-4", "llm-1", "prompt-1"))

    with pytest.raises(WorkflowValidationError, match="uncontrolled cycle"):
        validate_workflow(workflow)


def test_rejects_workflow_over_execution_step_limit() -> None:
    nodes = [node("input-1", "input", {"variableName": "message"})]
    edges = []
    previous = "input-1"
    for index in range(19):
        node_id = f"prompt-{index}"
        nodes.append(node(node_id, "prompt", {"promptTemplate": "Continue"}))
        edges.append(edge(f"edge-{index}", previous, node_id))
        previous = node_id
    nodes.append(node("output-1", "output", {}))
    edges.append(edge("edge-output", previous, "output-1"))

    with pytest.raises(WorkflowValidationError, match="cannot exceed 20 nodes"):
        validate_workflow({"nodes": nodes, "edges": edges})
