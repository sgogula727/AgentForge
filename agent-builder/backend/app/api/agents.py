from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_database_session
from app.models import Agent, User
from app.schemas import AgentCreate, AgentRead, AgentUpdate

router = APIRouter(prefix="/agents", tags=["agents"])
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]


async def get_agent_or_404(agent_id: UUID, session: AsyncSession) -> Agent:
    agent = await session.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    return agent


@router.post("", response_model=AgentRead, status_code=status.HTTP_201_CREATED)
async def create_agent(payload: AgentCreate, session: DatabaseSession) -> Agent:
    user = await session.get(User, payload.user_id)
    if user is None:
        user = User(id=payload.user_id, email=f"{payload.user_id}@mvp.local")
        session.add(user)

    agent = Agent(
        user_id=payload.user_id,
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
async def list_agents(session: DatabaseSession) -> list[Agent]:
    result = await session.scalars(
        select(Agent).order_by(Agent.created_at.desc(), Agent.id.desc())
    )
    return list(result.all())


@router.get("/{agent_id}", response_model=AgentRead)
async def get_agent(agent_id: UUID, session: DatabaseSession) -> Agent:
    return await get_agent_or_404(agent_id, session)


@router.put("/{agent_id}", response_model=AgentRead)
async def update_agent(
    agent_id: UUID,
    payload: AgentUpdate,
    session: DatabaseSession,
) -> Agent:
    agent = await get_agent_or_404(agent_id, session)
    update_values = payload.model_dump(exclude_unset=True)
    for field_name, value in update_values.items():
        setattr(agent, field_name, value)
    await session.commit()
    await session.refresh(agent)
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(agent_id: UUID, session: DatabaseSession) -> None:
    agent = await get_agent_or_404(agent_id, session)
    await session.delete(agent)
    await session.commit()
