from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import CurrentUser
from app.database import get_database_session
from app.models import Agent, Execution
from app.schemas import ExecutionPage, ExecutionRead
from app.schemas.execution import ExecutionStatus

router = APIRouter(tags=["executions"])
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]


@router.get("/executions/{execution_id}", response_model=ExecutionRead)
async def get_execution(
    execution_id: UUID, session: DatabaseSession, user: CurrentUser
) -> Execution:
    result = await session.execute(
        select(Execution)
        .join(Agent, Execution.agent_id == Agent.id)
        .options(selectinload(Execution.steps))
        .where(Execution.id == execution_id, Agent.user_id == user.id)
    )
    execution = result.scalar_one_or_none()
    if execution is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found",
        )
    return execution


@router.get("/agents/{agent_id}/executions", response_model=ExecutionPage)
async def list_agent_executions(
    agent_id: UUID,
    session: DatabaseSession,
    user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=50)] = 10,
    execution_status: Annotated[ExecutionStatus | None, Query(alias="status")] = None,
) -> ExecutionPage:
    agent = await session.get(Agent, agent_id)
    if agent is None or agent.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    filters = [Execution.agent_id == agent_id]
    if execution_status is not None:
        filters.append(Execution.status == execution_status)
    total = await session.scalar(
        select(func.count()).select_from(Execution).where(*filters)
    )
    result = await session.scalars(
        select(Execution)
        .options(selectinload(Execution.steps))
        .where(*filters)
        .order_by(Execution.started_at.desc(), Execution.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    count = total or 0
    return ExecutionPage(
        items=[ExecutionRead.model_validate(execution) for execution in result.all()],
        page=page,
        page_size=page_size,
        total=count,
        total_pages=(count + page_size - 1) // page_size,
    )
