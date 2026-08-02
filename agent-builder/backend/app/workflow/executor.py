from time import perf_counter
from typing import Any, TypedDict, cast

from langgraph.graph import END, START, StateGraph

from app.providers import ModelProvider, ProviderResult, TokenUsage
from app.tools import calculate, http_get
from app.workflow.results import NodeExecutionResult, WorkflowExecutionResult
from app.workflow.schemas import (
    CalculatorToolConfig,
    ConditionNode,
    HttpGetToolConfig,
    InputNode,
    LlmNode,
    OutputNode,
    PromptNode,
    ToolNode,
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
    condition_results: dict[str, bool]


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
        graph = self._build_graph(definition)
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
            "condition_results": {},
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
        completed_steps = {step.node_id: step for step in result["steps"]}
        ordered_steps = [
            completed_steps.get(node.id)
            or NodeExecutionResult(
                node_id=node.id,
                node_type=node.type,
                status="skipped",
                input=None,
                duration_ms=0,
            )
            for node in definition.nodes
        ]
        return WorkflowExecutionResult(
            output=output,
            steps=ordered_steps,
            model_name=result["model_name"],
            usage=result["usage"],
            duration_ms=round((perf_counter() - started_at) * 1000),
        )

    def _build_graph(
        self,
        workflow: WorkflowDefinition,
    ) -> Any:
        builder = StateGraph(ExecutionState)
        incoming: dict[str, list[str]] = {node.id: [] for node in workflow.nodes}
        for edge in workflow.edges:
            incoming[edge.target].append(edge.source)
        for node in workflow.nodes:
            builder.add_node(node.id, self._create_node_action(node, incoming[node.id]))
        input_node = next(
            node for node in workflow.nodes if isinstance(node, InputNode)
        )
        builder.add_edge(START, input_node.id)
        for node in workflow.nodes:
            outgoing = [edge for edge in workflow.edges if edge.source == node.id]
            if isinstance(node, ConditionNode):
                branches = {
                    edge.source_handle: edge.target
                    for edge in outgoing
                    if edge.source_handle is not None
                }
                builder.add_conditional_edges(
                    node.id,
                    self._condition_route(node.id),
                    {"true": branches["true"], "false": branches["false"]},
                )
            elif isinstance(node, OutputNode):
                builder.add_edge(node.id, END)
            else:
                builder.add_edge(node.id, outgoing[0].target)
        return builder.compile()

    def _create_node_action(
        self,
        node: WorkflowNode,
        incoming_node_ids: list[str],
    ) -> Any:
        async def action(state: ExecutionState) -> ExecutionState:
            count = state["execution_count"] + 1
            if count > MAX_EXECUTION_STEPS:
                raise WorkflowExecutionError(
                    f"Workflow exceeded {MAX_EXECUTION_STEPS} execution steps",
                    node_id=node.id,
                    steps=state["steps"],
                )

            node_input = self._node_input(node, state, incoming_node_ids)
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

    @staticmethod
    def _condition_route(node_id: str) -> Any:
        def route(state: ExecutionState) -> str:
            return "true" if state["condition_results"][node_id] else "false"

        return route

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
        if isinstance(node, ToolNode):
            if isinstance(node.config, CalculatorToolConfig):
                expression = self._render_expression(
                    node.config.expression,
                    state["variables"],
                    self._previous_output(state),
                )
                return calculate(expression), {}
            if isinstance(node.config, HttpGetToolConfig):
                response_text = await http_get(
                    str(node.config.url),
                    node.config.query_parameters,
                    node.config.headers,
                    node.config.timeout,
                    node.config.max_response_size,
                )
                return response_text, {}
        if isinstance(node, ConditionNode):
            value = self._previous_output(state)
            matched = self._evaluate_condition(
                value,
                node.config.operation,
                node.config.comparison_value,
            )
            condition_results = {**state["condition_results"], node.id: matched}
            return value, {"condition_results": condition_results}
        if isinstance(node, OutputNode):
            output = str(self._previous_output(state))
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
    def _node_input(
        node: WorkflowNode,
        state: ExecutionState,
        incoming_node_ids: list[str],
    ) -> Any:
        if isinstance(node, InputNode):
            return state["input_value"]
        if isinstance(node, LlmNode):
            return state["messages"]
        for node_id in incoming_node_ids:
            if node_id in state["node_outputs"]:
                return state["node_outputs"][node_id]
        return None

    @staticmethod
    def _previous_output(state: ExecutionState) -> Any:
        outputs = state["node_outputs"]
        if not outputs:
            return None
        return next(reversed(outputs.values()))

    @staticmethod
    def _render_expression(
        expression: str,
        variables: dict[str, str],
        previous_output: Any,
    ) -> str:
        values: dict[str, Any] = {**variables, "value": previous_output}
        try:
            return expression.format_map(values)
        except (KeyError, ValueError) as error:
            raise WorkflowExecutionError(
                "Calculator expression contains an unknown variable"
            ) from error

    @staticmethod
    def _evaluate_condition(
        value: Any,
        operation: str,
        comparison_value: str | None,
    ) -> bool:
        text = "" if value is None else str(value)
        if operation == "equals":
            return text == comparison_value
        if operation == "does_not_equal":
            return text != comparison_value
        if operation == "contains":
            return comparison_value is not None and comparison_value in text
        if operation == "does_not_contain":
            return comparison_value is not None and comparison_value not in text
        if operation == "is_empty":
            return text == ""
        if operation == "is_not_empty":
            return text != ""
        raise WorkflowExecutionError("Condition operation is not supported")
