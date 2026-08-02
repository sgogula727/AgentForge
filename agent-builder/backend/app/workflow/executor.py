from time import perf_counter
from typing import Any, TypedDict, cast

from langgraph.graph import END, START, StateGraph

from app.providers import ModelProvider, ProviderResult, TokenUsage
from app.workflow.results import NodeExecutionResult, WorkflowExecutionResult
from app.workflow.schemas import (
    InputNode,
    LlmNode,
    OutputNode,
    PromptNode,
    WorkflowDefinition,
    WorkflowNode,
)
from app.workflow.validation import MAX_EXECUTION_STEPS, validate_workflow


class ExecutionState(TypedDict):
    input_value: str
    variables: dict[str, str]
    messages: list[dict[str, str]]
    node_outputs: dict[str, Any]
    steps: list[NodeExecutionResult]
    execution_count: int
    final_output: str | None
    model_name: str | None
    usage: TokenUsage | None


class WorkflowExecutionError(RuntimeError):
    def __init__(
        self,
        message: str,
        node_id: str | None = None,
        steps: list[NodeExecutionResult] | None = None,
    ) -> None:
        self.node_id = node_id
        self.steps = steps or []
        super().__init__(message)


class WorkflowExecutor:
    def __init__(self, provider: ModelProvider) -> None:
        self._provider = provider

    async def execute(
        self,
        workflow: WorkflowDefinition | dict[str, Any],
        input_value: str,
    ) -> WorkflowExecutionResult:
        definition = validate_workflow(workflow)
        ordered_nodes = self._ordered_basic_nodes(definition)
        graph = self._build_graph(definition, ordered_nodes)
        started_at = perf_counter()
        initial_state: ExecutionState = {
            "input_value": input_value,
            "variables": {},
            "messages": [],
            "node_outputs": {},
            "steps": [],
            "execution_count": 0,
            "final_output": None,
            "model_name": None,
            "usage": None,
        }
        try:
            result = cast(ExecutionState, await graph.ainvoke(initial_state))
        except WorkflowExecutionError:
            raise
        except Exception as error:
            raise WorkflowExecutionError("Workflow execution failed") from error

        output = result["final_output"]
        if output is None:
            raise WorkflowExecutionError(
                "Workflow completed without an output",
                steps=result["steps"],
            )
        return WorkflowExecutionResult(
            output=output,
            steps=result["steps"],
            model_name=result["model_name"],
            usage=result["usage"],
            duration_ms=round((perf_counter() - started_at) * 1000),
        )

    def _build_graph(
        self,
        workflow: WorkflowDefinition,
        ordered_nodes: list[WorkflowNode],
    ) -> Any:
        builder = StateGraph(ExecutionState)
        for node in ordered_nodes:
            builder.add_node(node.id, self._create_node_action(node))
        builder.add_edge(START, ordered_nodes[0].id)
        for edge in workflow.edges:
            builder.add_edge(edge.source, edge.target)
        builder.add_edge(ordered_nodes[-1].id, END)
        return builder.compile()

    def _create_node_action(self, node: WorkflowNode) -> Any:
        async def action(state: ExecutionState) -> ExecutionState:
            count = state["execution_count"] + 1
            if count > MAX_EXECUTION_STEPS:
                raise WorkflowExecutionError(
                    f"Workflow exceeded {MAX_EXECUTION_STEPS} execution steps",
                    node_id=node.id,
                    steps=state["steps"],
                )

            node_input = self._node_input(node, state)
            started_at = perf_counter()
            try:
                output, updates = await self._execute_node(node, state)
            except Exception as error:
                failed_step = NodeExecutionResult(
                    node_id=node.id,
                    node_type=node.type,
                    status="failed",
                    input=node_input,
                    error_message=str(error),
                    duration_ms=round((perf_counter() - started_at) * 1000),
                )
                raise WorkflowExecutionError(
                    str(error),
                    node_id=node.id,
                    steps=[*state["steps"], failed_step],
                ) from error

            completed_step = NodeExecutionResult(
                node_id=node.id,
                node_type=node.type,
                status="completed",
                input=node_input,
                output=output,
                duration_ms=round((perf_counter() - started_at) * 1000),
            )
            node_outputs = {**state["node_outputs"], node.id: output}
            updated_state: dict[str, Any] = dict(state)
            updated_state.update(updates)
            updated_state["node_outputs"] = node_outputs
            updated_state["steps"] = [*state["steps"], completed_step]
            updated_state["execution_count"] = count
            return cast(ExecutionState, updated_state)

        return action

    async def _execute_node(
        self,
        node: WorkflowNode,
        state: ExecutionState,
    ) -> tuple[Any, dict[str, Any]]:
        if isinstance(node, InputNode):
            variables = {
                **state["variables"],
                node.config.variable_name: state["input_value"],
            }
            return state["input_value"], {"variables": variables}
        if isinstance(node, PromptNode):
            prompt = self._render_prompt(node, state["variables"])
            messages = []
            if node.config.system_instructions:
                messages.append(
                    {"role": "system", "content": node.config.system_instructions}
                )
            messages.append({"role": "user", "content": prompt})
            return prompt, {"messages": messages}
        if isinstance(node, LlmNode):
            messages = list(state["messages"])
            if node.config.system_prompt:
                messages.insert(
                    0,
                    {"role": "system", "content": node.config.system_prompt},
                )
            result = await self._provider.generate(
                messages,
                node.config.model_dump(mode="json", by_alias=True),
            )
            return result["content"], self._provider_updates(result)
        if isinstance(node, OutputNode):
            output = str(self._previous_output(node, state))
            return output, {"final_output": output}
        raise WorkflowExecutionError(f"Node type {node.type} is not supported")

    @staticmethod
    def _render_prompt(node: PromptNode, variables: dict[str, str]) -> str:
        rendered = node.config.prompt_template
        for variable in node.config.template_variables:
            if variable not in variables:
                raise WorkflowExecutionError(f"Prompt variable {variable} is missing")
            rendered = rendered.replace(f"{{{variable}}}", variables[variable])
        return rendered

    @staticmethod
    def _provider_updates(result: ProviderResult) -> dict[str, Any]:
        return {
            "model_name": result["model"],
            "usage": result["usage"],
        }

    @staticmethod
    def _node_input(node: WorkflowNode, state: ExecutionState) -> Any:
        if isinstance(node, InputNode):
            return state["input_value"]
        if isinstance(node, LlmNode):
            return state["messages"]
        return WorkflowExecutor._previous_output(node, state)

    @staticmethod
    def _previous_output(node: WorkflowNode, state: ExecutionState) -> Any:
        outputs = state["node_outputs"]
        if not outputs:
            return None
        return next(reversed(outputs.values()))

    @staticmethod
    def _ordered_basic_nodes(workflow: WorkflowDefinition) -> list[WorkflowNode]:
        nodes_by_id = {node.id: node for node in workflow.nodes}
        outgoing = {edge.source: edge.target for edge in workflow.edges}
        input_node = next(node for node in workflow.nodes if node.type == "input")
        ordered: list[WorkflowNode] = [input_node]
        while ordered[-1].id in outgoing:
            ordered.append(nodes_by_id[outgoing[ordered[-1].id]])

        expected_types = ["input", "prompt", "llm", "output"]
        if [node.type for node in ordered] != expected_types:
            raise WorkflowExecutionError(
                "Basic executor requires Input → Prompt → LLM → Output"
            )
        if len(workflow.edges) != 3:
            raise WorkflowExecutionError(
                "Basic executor requires a linear four-node workflow"
            )
        return ordered
