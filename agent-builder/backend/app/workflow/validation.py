from collections import Counter, defaultdict, deque
from typing import Any

from pydantic import ValidationError

from app.workflow.schemas import WorkflowDefinition, WorkflowEdge

MAX_EXECUTION_STEPS = 20


class WorkflowValidationError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_workflow(
    workflow: WorkflowDefinition | dict[str, Any],
) -> WorkflowDefinition:
    try:
        definition = (
            workflow
            if isinstance(workflow, WorkflowDefinition)
            else WorkflowDefinition.model_validate(workflow)
        )
    except ValidationError as error:
        messages = [item["msg"] for item in error.errors()]
        raise WorkflowValidationError(messages) from error

    errors = collect_graph_errors(definition)
    if errors:
        raise WorkflowValidationError(errors)
    return definition


def collect_graph_errors(workflow: WorkflowDefinition) -> list[str]:
    errors: list[str] = []
    node_ids = [node.id for node in workflow.nodes]
    edge_ids = [edge.id for edge in workflow.edges]
    nodes_by_id = {node.id: node for node in workflow.nodes}

    errors.extend(duplicate_errors(node_ids, "node"))
    errors.extend(duplicate_errors(edge_ids, "edge"))

    input_nodes = [node for node in workflow.nodes if node.type == "input"]
    output_nodes = [node for node in workflow.nodes if node.type == "output"]
    if len(input_nodes) != 1:
        errors.append("Workflow must contain exactly one input node")
    if not output_nodes:
        errors.append("Workflow must contain at least one output node")
    if len(workflow.nodes) > MAX_EXECUTION_STEPS:
        errors.append(f"Workflow cannot exceed {MAX_EXECUTION_STEPS} nodes")

    valid_edges: list[WorkflowEdge] = []
    for edge in workflow.edges:
        if edge.source not in nodes_by_id:
            errors.append(f"Edge {edge.id} references missing source {edge.source}")
        if edge.target not in nodes_by_id:
            errors.append(f"Edge {edge.id} references missing target {edge.target}")
        if edge.source in nodes_by_id and edge.target in nodes_by_id:
            valid_edges.append(edge)

    incoming = Counter(edge.target for edge in valid_edges)
    outgoing = Counter(edge.source for edge in valid_edges)
    for node in workflow.nodes:
        if node.type == "input" and incoming[node.id]:
            errors.append("Input node cannot have incoming edges")
        if node.type == "output" and outgoing[node.id]:
            errors.append(f"Output node {node.id} cannot have outgoing edges")
        if node.type not in {"condition", "output"} and outgoing[node.id] != 1:
            errors.append(f"Node {node.id} must have exactly one outgoing edge")
        if node.type != "input" and incoming[node.id] == 0:
            errors.append(f"Node {node.id} must have at least one incoming edge")

    errors.extend(condition_branch_errors(workflow))

    if len(input_nodes) == 1:
        reachable = reachable_nodes(input_nodes[0].id, valid_edges)
        for node_id in node_ids:
            if node_id not in reachable:
                errors.append(f"Node {node_id} is not reachable from the input node")

    if contains_cycle(node_ids, valid_edges):
        errors.append("Workflow contains an uncontrolled cycle")
    return errors


def duplicate_errors(values: list[str], label: str) -> list[str]:
    return [
        f"Duplicate {label} id {value}"
        for value, count in Counter(values).items()
        if count > 1
    ]


def condition_branch_errors(
    workflow: WorkflowDefinition,
) -> list[str]:
    errors: list[str] = []
    outgoing_edges: defaultdict[str, list[WorkflowEdge]] = defaultdict(list)
    for edge in workflow.edges:
        outgoing_edges[edge.source].append(edge)

    for node in workflow.nodes:
        edges = outgoing_edges[node.id]
        if node.type == "condition":
            handles = [edge.source_handle for edge in edges]
            if len(edges) != 2 or Counter(handles) != Counter(["true", "false"]):
                errors.append(
                    f"Condition node {node.id} must have one true and one false branch"
                )
        elif any(edge.source_handle is not None for edge in edges):
            errors.append(f"Node {node.id} cannot use condition branch handles")

    return errors


def reachable_nodes(start: str, edges: list[WorkflowEdge]) -> set[str]:
    adjacency: defaultdict[str, list[str]] = defaultdict(list)
    for edge in edges:
        adjacency[edge.source].append(edge.target)

    reachable: set[str] = set()
    pending = [start]
    while pending:
        node_id = pending.pop()
        if node_id in reachable:
            continue
        reachable.add(node_id)
        pending.extend(adjacency[node_id])
    return reachable


def contains_cycle(node_ids: list[str], edges: list[WorkflowEdge]) -> bool:
    adjacency: defaultdict[str, list[str]] = defaultdict(list)
    indegree = Counter({node_id: 0 for node_id in node_ids})
    for edge in edges:
        adjacency[edge.source].append(edge.target)
        indegree[edge.target] += 1

    pending = deque(node_id for node_id in node_ids if indegree[node_id] == 0)
    visited = 0
    while pending:
        node_id = pending.popleft()
        visited += 1
        for target in adjacency[node_id]:
            indegree[target] -= 1
            if indegree[target] == 0:
                pending.append(target)
    return visited != len(node_ids)
