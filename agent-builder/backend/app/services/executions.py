import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, Execution, ExecutionStep
from app.providers import ModelProvider
from app.schemas import AgentRunResponse
from app.workflow import (
    NodeExecutionResult,
    WorkflowExecutionError,
    WorkflowExecutionResult,
    WorkflowExecutor,
    WorkflowValidationError,
)

EXECUTION_STATUS_TTL_SECONDS = 3600


class TemporaryStateUnavailable(RuntimeError):
    pass


class ExecutionRunFailed(RuntimeError):
    def __init__(self, execution_id: UUID, message: str) -> None:
        self.execution_id = execution_id
        super().__init__(message)


class ExecutionService:
    def __init__(
        self,
        session: AsyncSession,
        redis: Redis,
        provider: ModelProvider,
    ) -> None:
        self._session = session
        self._redis = redis
        self._executor = WorkflowExecutor(provider)

    async def run(
        self,
        agent: Agent,
        input_value: str,
        deployment_id: UUID | None = None,
        workflow_json: dict[str, object] | None = None,
    ) -> AgentRunResponse:
        execution = Execution(
            id=uuid4(),
            agent_id=agent.id,
            deployment_id=deployment_id,
            status="running",
            input_json={"input": input_value},
            output_json=None,
            error_message=None,
            model_name=None,
            input_tokens=None,
            output_tokens=None,
            total_tokens=None,
            started_at=datetime.now(UTC),
            completed_at=None,
        )
        await self._set_temporary_status(execution.id, "running")
        self._session.add(execution)
        await self._session.commit()

        try:
            result = await self._executor.execute(
                workflow_json or agent.workflow_json,
                input_value,
            )
        except (WorkflowExecutionError, WorkflowValidationError) as error:
            await self._record_failure(execution, error)
            raise ExecutionRunFailed(execution.id, str(error)) from error

        await self._record_success(execution, result)
        return AgentRunResponse(
            execution_id=execution.id,
            output=result.output,
            status="completed",
            model_name=result.model_name,
            usage=result.usage,
            duration_ms=result.duration_ms,
            steps=result.steps,
        )

    async def _record_success(
        self,
        execution: Execution,
        result: WorkflowExecutionResult,
    ) -> None:
        execution.status = "completed"
        execution.output_json = {"output": result.output}
        execution.model_name = result.model_name
        execution.completed_at = datetime.now(UTC)
        if result.usage is not None:
            execution.input_tokens = result.usage["input_tokens"]
            execution.output_tokens = result.usage["output_tokens"]
            execution.total_tokens = result.usage["total_tokens"]
        self._session.add_all(
            [self._create_step(execution.id, step) for step in result.steps]
        )
        await self._session.commit()
        await self._set_temporary_status(execution.id, "completed")

    async def _record_failure(
        self,
        execution: Execution,
        error: WorkflowExecutionError | WorkflowValidationError,
    ) -> None:
        execution.status = "failed"
        execution.error_message = str(error)
        execution.completed_at = datetime.now(UTC)
        steps = error.steps if isinstance(error, WorkflowExecutionError) else []
        self._session.add_all([self._create_step(execution.id, step) for step in steps])
        await self._session.commit()
        await self._set_temporary_status(execution.id, "failed")

    @staticmethod
    def _create_step(execution_id: UUID, step: NodeExecutionResult) -> ExecutionStep:
        return ExecutionStep(
            id=uuid4(),
            execution_id=execution_id,
            node_id=step.node_id,
            node_type=step.node_type,
            status=step.status,
            input_json={"value": step.input},
            output_json={"value": step.output} if step.output is not None else None,
            error_message=step.error_message,
            duration_ms=step.duration_ms,
            created_at=datetime.now(UTC),
        )

    async def _set_temporary_status(self, execution_id: UUID, status: str) -> None:
        value = json.dumps({"executionId": str(execution_id), "status": status})
        try:
            await self._redis.set(
                f"execution:{execution_id}:status",
                value,
                ex=EXECUTION_STATUS_TTL_SECONDS,
            )
        except RedisError as error:
            raise TemporaryStateUnavailable(
                "Redis is required for workflow execution and is unavailable"
            ) from error
