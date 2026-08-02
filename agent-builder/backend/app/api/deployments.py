from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from redis.asyncio import Redis
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.elements import ColumnElement

from app.auth import CurrentUser
from app.database import get_database_session
from app.models import Agent, Deployment
from app.providers import ModelProvider
from app.providers.dependencies import get_model_provider
from app.rate_limit import enforce_workflow_rate_limit
from app.redis import get_redis_client
from app.schemas import (
    DeploymentInvokeRequest,
    DeploymentInvokeResponse,
    DeploymentPage,
    DeploymentRead,
)
from app.schemas.deployment import DeploymentStatus
from app.services import (
    DeploymentService,
    ExecutionRunFailed,
    ExecutionService,
    TemporaryStateUnavailable,
)
from app.workflow import WorkflowValidationError

router = APIRouter(tags=["deployments"])
DatabaseSession = Annotated[AsyncSession, Depends(get_database_session)]
RedisClient = Annotated[Redis, Depends(get_redis_client)]
ModelProviderDependency = Annotated[ModelProvider, Depends(get_model_provider)]


@router.post("/agents/{agent_id}/deploy", response_model=DeploymentRead)
async def deploy_agent(
    agent_id: UUID, session: DatabaseSession, user: CurrentUser
) -> DeploymentRead:
    agent = await session.get(Agent, agent_id)
    if agent is None or agent.user_id != user.id:
        raise HTTPException(status_code=404, detail="Agent not found")
    try:
        deployment, version_number = await DeploymentService(session).create(agent)
    except WorkflowValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "Workflow validation failed", "issues": error.errors},
        ) from error
    return deployment_response(deployment, version_number)


@router.get("/deployments/{deployment_id}", response_model=DeploymentRead)
async def get_deployment(
    deployment_id: UUID,
    session: DatabaseSession,
    user: CurrentUser,
) -> DeploymentRead:
    deployment = await load_deployment(session, Deployment.id == deployment_id)
    if deployment is None or deployment.agent.user_id != user.id:
        raise HTTPException(status_code=404, detail="Deployment not found")
    return deployment_response(deployment, deployment.agent_version.version_number)


@router.get("/agents/{agent_id}/deployments", response_model=DeploymentPage)
async def list_agent_deployments(
    agent_id: UUID,
    session: DatabaseSession,
    user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=50)] = 10,
    deployment_status: Annotated[DeploymentStatus | None, Query(alias="status")] = None,
) -> DeploymentPage:
    agent = await session.get(Agent, agent_id)
    if agent is None or agent.user_id != user.id:
        raise HTTPException(status_code=404, detail="Agent not found")
    filters = [Deployment.agent_id == agent_id]
    if deployment_status is not None:
        filters.append(Deployment.status == deployment_status)
    total = await session.scalar(
        select(func.count()).select_from(Deployment).where(*filters)
    )
    result = await session.scalars(
        select(Deployment)
        .options(selectinload(Deployment.agent_version))
        .where(*filters)
        .order_by(Deployment.created_at.desc(), Deployment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    count = total or 0
    return DeploymentPage(
        items=[
            deployment_response(item, item.agent_version.version_number)
            for item in result.all()
        ],
        page=page,
        page_size=page_size,
        total=count,
        total_pages=(count + page_size - 1) // page_size,
    )


@router.post("/deployments/{deployment_id}/deactivate", response_model=DeploymentRead)
async def deactivate_deployment(
    deployment_id: UUID,
    session: DatabaseSession,
    user: CurrentUser,
) -> DeploymentRead:
    deployment = await load_deployment(session, Deployment.id == deployment_id)
    if deployment is None or deployment.agent.user_id != user.id:
        raise HTTPException(status_code=404, detail="Deployment not found")
    if deployment.status == "active":
        deployment.status = "inactive"
        await session.commit()
        await session.refresh(deployment)
    return deployment_response(deployment, deployment.agent_version.version_number)


@router.post(
    "/deployments/{deployment_key}/invoke",
    response_model=DeploymentInvokeResponse,
)
async def invoke_deployment(
    deployment_key: str,
    payload: DeploymentInvokeRequest,
    session: DatabaseSession,
    redis: RedisClient,
    provider: ModelProviderDependency,
    _: Annotated[None, Depends(enforce_workflow_rate_limit)],
) -> DeploymentInvokeResponse:
    deployment = await load_deployment(
        session,
        Deployment.deployment_key == deployment_key,
    )
    if deployment is None:
        raise HTTPException(status_code=404, detail="Deployment not found")
    if deployment.status != "active":
        raise HTTPException(status_code=409, detail="Deployment is not active")
    service = ExecutionService(session, redis, provider)
    try:
        result = await service.run(
            deployment.agent,
            payload.input,
            deployment_id=deployment.id,
            workflow_json=deployment.agent_version.workflow_json,
        )
    except TemporaryStateUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ExecutionRunFailed as error:
        raise HTTPException(
            status_code=422,
            detail={
                "executionId": str(error.execution_id),
                "status": "failed",
                "error": str(error),
            },
        ) from error
    return DeploymentInvokeResponse(
        execution_id=result.execution_id,
        output=result.output,
        status="completed",
    )


async def load_deployment(
    session: AsyncSession,
    condition: ColumnElement[bool],
) -> Deployment | None:
    result = await session.execute(
        select(Deployment)
        .options(
            selectinload(Deployment.agent),
            selectinload(Deployment.agent_version),
        )
        .where(condition)
    )
    return result.scalar_one_or_none()


def deployment_response(
    deployment: Deployment,
    version_number: int,
) -> DeploymentRead:
    return DeploymentRead(
        id=deployment.id,
        agent_id=deployment.agent_id,
        agent_version_id=deployment.agent_version_id,
        version_number=version_number,
        deployment_key=deployment.deployment_key,
        status=cast(DeploymentStatus, deployment.status),
        created_at=deployment.created_at,
    )
