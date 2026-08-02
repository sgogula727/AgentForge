from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from app.providers import TokenUsage
from app.workflow import NodeExecutionResult

ExecutionStatus = Literal["pending", "running", "completed", "failed"]


class ExecutionSchema(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class AgentRunRequest(ExecutionSchema):
    input: str = Field(min_length=1)


class AgentRunResponse(ExecutionSchema):
    execution_id: UUID
    output: str
    status: Literal["completed"]
    model_name: str | None = None
    usage: TokenUsage | None = None
    duration_ms: int
    steps: list[NodeExecutionResult]


class ExecutionStepRead(ExecutionSchema):
    id: UUID
    node_id: str
    node_type: str
    status: str
    input_json: dict[str, Any] | None
    output_json: dict[str, Any] | None
    error_message: str | None
    duration_ms: int | None
    created_at: datetime


class ExecutionRead(ExecutionSchema):
    id: UUID
    agent_id: UUID
    deployment_id: UUID | None
    status: ExecutionStatus
    input_json: dict[str, Any]
    output_json: dict[str, Any] | None
    error_message: str | None
    model_name: str | None
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    started_at: datetime
    completed_at: datetime | None
    steps: list[ExecutionStepRead] = Field(default_factory=list)


class ExecutionPage(ExecutionSchema):
    items: list[ExecutionRead]
    page: int
    page_size: int
    total: int
    total_pages: int
