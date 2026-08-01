from typing import cast

from sqlalchemy import Table
from sqlalchemy.dialects.postgresql import JSONB

from app.models import (
    Agent,
    AgentVersion,
    Deployment,
    Execution,
    ExecutionStep,
    User,
    metadata,
)


def test_user_and_agent_metadata() -> None:
    assert set(metadata.tables) == {
        "agent_versions",
        "agents",
        "deployments",
        "execution_steps",
        "executions",
        "users",
    }
    assert set(User.__table__.columns.keys()) == {"id", "email", "created_at"}
    assert set(Agent.__table__.columns.keys()) == {
        "id",
        "user_id",
        "name",
        "description",
        "workflow_json",
        "status",
        "created_at",
        "updated_at",
    }
    assert isinstance(Agent.__table__.c.workflow_json.type, JSONB)
    foreign_key = next(iter(Agent.__table__.c.user_id.foreign_keys))
    assert foreign_key.target_fullname == "users.id"
    assert foreign_key.ondelete == "CASCADE"


def test_deployment_metadata() -> None:
    assert isinstance(AgentVersion.__table__.c.workflow_json.type, JSONB)
    assert Deployment.__table__.c.deployment_key.unique is True
    version_table = cast(Table, AgentVersion.__table__)
    constraint_names = {constraint.name for constraint in version_table.constraints}
    assert "uq_agent_versions_number" in constraint_names
    version_foreign_key = next(
        iter(Deployment.__table__.c.agent_version_id.foreign_keys)
    )
    assert version_foreign_key.target_fullname == "agent_versions.id"
    assert version_foreign_key.ondelete == "CASCADE"


def test_execution_metadata() -> None:
    assert isinstance(Execution.__table__.c.input_json.type, JSONB)
    assert isinstance(Execution.__table__.c.output_json.type, JSONB)
    assert Execution.__table__.c.deployment_id.nullable is True
    deployment_foreign_key = next(
        iter(Execution.__table__.c.deployment_id.foreign_keys)
    )
    assert deployment_foreign_key.ondelete == "SET NULL"
    step_foreign_key = next(iter(ExecutionStep.__table__.c.execution_id.foreign_keys))
    assert step_foreign_key.target_fullname == "executions.id"
    assert step_foreign_key.ondelete == "CASCADE"
