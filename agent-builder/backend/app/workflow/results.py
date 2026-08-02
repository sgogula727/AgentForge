from typing import Any, Literal

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from app.providers import TokenUsage


class ExecutionResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class NodeExecutionResult(ExecutionResultModel):
    node_id: str
    node_type: str
    status: Literal["completed", "failed", "skipped"]
    input: Any
    output: Any | None = None
    error_message: str | None = None
    duration_ms: int


class WorkflowExecutionResult(ExecutionResultModel):
    output: str
    steps: list[NodeExecutionResult]
    model_name: str | None = None
    usage: TokenUsage | None = None
    duration_ms: int
