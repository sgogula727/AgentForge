from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_database_session
from app.models import Agent, User
from app.schemas import AgentCreate, AgentRead

router = APIRouter(prefix="/agents", tags=["agents"])
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]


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
