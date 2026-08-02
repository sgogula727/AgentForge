from datetime import datetime
from typing import Any, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

AgentStatus = Literal["draft", "active", "archived"]


class SchemaModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class WorkflowDocument(SchemaModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


class AgentCreate(SchemaModel):
    user_id: UUID
    name: str = Field(min_length=1, max_length=255, pattern=r".*\S.*")
    description: str | None = None
    workflow_json: WorkflowDocument
    status: AgentStatus = "draft"


class AgentUpdate(SchemaModel):
    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
        pattern=r".*\S.*",
    )
    description: str | None = None
    workflow_json: WorkflowDocument | None = None
    status: AgentStatus | None = None

    @model_validator(mode="after")
    def require_update(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        return self


class AgentRead(SchemaModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
        from_attributes=True,
    )

    id: UUID
    user_id: UUID
    name: str
    description: str | None
    workflow_json: WorkflowDocument
    status: AgentStatus
    created_at: datetime
    updated_at: datetime
