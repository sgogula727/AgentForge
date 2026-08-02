from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

DeploymentStatus = Literal["active", "inactive"]


class DeploymentSchema(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class DeploymentRead(DeploymentSchema):
    id: UUID
    agent_id: UUID
    agent_version_id: UUID
    version_number: int
    deployment_key: str
    status: DeploymentStatus
    created_at: datetime


class DeploymentPage(DeploymentSchema):
    items: list[DeploymentRead]
    page: int
    page_size: int
    total: int
    total_pages: int


class DeploymentInvokeRequest(DeploymentSchema):
    input: str = Field(min_length=1)


class DeploymentInvokeResponse(DeploymentSchema):
    execution_id: UUID
    output: str
    status: Literal["completed"]
