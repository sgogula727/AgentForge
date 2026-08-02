from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_database_session
from app.models import Agent, Execution
from app.schemas import ExecutionRead

router = APIRouter(tags=["executions"])
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]


@router.get("/executions/{execution_id}", response_model=ExecutionRead)
async def get_execution(execution_id: UUID, session: DatabaseSession) -> Execution:
    result = await session.execute(
        select(Execution)
        .options(selectinload(Execution.steps))
        .where(Execution.id == execution_id)
    )
    execution = result.scalar_one_or_none()
    if execution is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found",
        )
    return execution


@router.get("/agents/{agent_id}/executions", response_model=list[ExecutionRead])
async def list_agent_executions(
    agent_id: UUID,
    session: DatabaseSession,
) -> list[Execution]:
    if await session.get(Agent, agent_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    result = await session.scalars(
        select(Execution)
        .options(selectinload(Execution.steps))
        .where(Execution.agent_id == agent_id)
        .order_by(Execution.started_at.desc(), Execution.id.desc())
    )
    return list(result.all())
