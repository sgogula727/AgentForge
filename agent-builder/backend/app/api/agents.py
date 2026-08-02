from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import CurrentUser
from app.database import get_database_session
from app.models import Agent
from app.providers import ModelProvider
from app.providers.dependencies import get_model_provider
from app.rate_limit import enforce_workflow_rate_limit
from app.redis import get_redis_client
from app.schemas import (
    AgentCreate,
    AgentRead,
    AgentRunRequest,
    AgentRunResponse,
    AgentUpdate,
)
from app.services import ExecutionRunFailed, ExecutionService, TemporaryStateUnavailable

router = APIRouter(prefix="/agents", tags=["agents"])
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]
RedisClient = Annotated[Redis, Depends(get_redis_client)]
ModelProviderDependency = Annotated[ModelProvider, Depends(get_model_provider)]


async def get_agent_or_404(
    agent_id: UUID, session: AsyncSession, user_id: UUID
) -> Agent:
    agent = await session.get(Agent, agent_id)
    if agent is None or agent.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    return agent


@router.post("", response_model=AgentRead, status_code=status.HTTP_201_CREATED)
async def create_agent(
    payload: AgentCreate, session: DatabaseSession, user: CurrentUser
) -> Agent:
    agent = Agent(
        user_id=user.id,
        name=payload.name,
        description=payload.description,
        workflow_json=payload.workflow_json.model_dump(mode="json", by_alias=True),
        status=payload.status,
    )
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return agent


@router.get("", response_model=list[AgentRead])
async def list_agents(session: DatabaseSession, user: CurrentUser) -> list[Agent]:
    result = await session.scalars(
        select(Agent)
        .where(Agent.user_id == user.id)
        .order_by(Agent.created_at.desc(), Agent.id.desc())
    )
    return list(result.all())


@router.post("/{agent_id}/run", response_model=AgentRunResponse)
async def run_agent(
    agent_id: UUID,
    payload: AgentRunRequest,
    session: DatabaseSession,
    redis: RedisClient,
    provider: ModelProviderDependency,
    user: CurrentUser,
    _: Annotated[None, Depends(enforce_workflow_rate_limit)],
) -> AgentRunResponse:
    agent = await get_agent_or_404(agent_id, session, user.id)
    service = ExecutionService(session, redis, provider)
    try:
        return await service.run(agent, payload.input)
    except TemporaryStateUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    except ExecutionRunFailed as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "executionId": str(error.execution_id),
                "status": "failed",
                "error": str(error),
            },
        ) from error


@router.get("/{agent_id}", response_model=AgentRead)
async def get_agent(
    agent_id: UUID, session: DatabaseSession, user: CurrentUser
) -> Agent:
    return await get_agent_or_404(agent_id, session, user.id)


@router.put("/{agent_id}", response_model=AgentRead)
async def update_agent(
    agent_id: UUID,
    payload: AgentUpdate,
    session: DatabaseSession,
    user: CurrentUser,
) -> Agent:
    agent = await get_agent_or_404(agent_id, session, user.id)
    update_values = payload.model_dump(exclude_unset=True)
    for field_name, value in update_values.items():
        setattr(agent, field_name, value)
    await session.commit()
    await session.refresh(agent)
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: UUID, session: DatabaseSession, user: CurrentUser
) -> None:
    agent = await get_agent_or_404(agent_id, session, user.id)
    await session.delete(agent)
    await session.commit()
