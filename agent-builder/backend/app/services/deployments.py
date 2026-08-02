import secrets
from copy import deepcopy
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, AgentVersion, Deployment
from app.workflow import validate_workflow


class DeploymentService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, agent: Agent) -> tuple[Deployment, int]:
        definition = validate_workflow(agent.workflow_json)
        version_number = await self._next_version(agent.id)
        version = AgentVersion(
            agent_id=agent.id,
            version_number=version_number,
            workflow_json=deepcopy(definition.model_dump(mode="json", by_alias=True)),
        )
        deployment = Deployment(
            agent_id=agent.id,
            agent_version=version,
            deployment_key=f"dep_{secrets.token_urlsafe(24)}",
            status="active",
        )
        self._session.add(deployment)
        await self._session.commit()
        await self._session.refresh(deployment)
        return deployment, version_number

    async def _next_version(self, agent_id: UUID) -> int:
        current = await self._session.scalar(
            select(func.max(AgentVersion.version_number)).where(
                AgentVersion.agent_id == agent_id
            )
        )
        return (current or 0) + 1
