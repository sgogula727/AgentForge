from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas import AgentCreate, AgentRead, AgentUpdate


def test_agent_create_accepts_camel_case_workflow() -> None:
    user_id = uuid4()

    agent = AgentCreate.model_validate(
        {
            "userId": str(user_id),
            "name": "Support agent",
            "workflowJson": {"nodes": [], "edges": []},
        }
    )

    assert agent.user_id == user_id
    assert agent.status == "draft"
    assert agent.model_dump(by_alias=True)["workflowJson"] == {
        "nodes": [],
        "edges": [],
    }


@pytest.mark.parametrize(
    "payload",
    [
        {
            "userId": str(uuid4()),
            "name": "   ",
            "workflowJson": {"nodes": [], "edges": []},
        },
        {
            "userId": str(uuid4()),
            "name": "Agent",
            "workflowJson": {"nodes": "invalid", "edges": []},
        },
        {
            "userId": str(uuid4()),
            "name": "Agent",
            "workflowJson": {"nodes": [], "edges": []},
            "status": "unknown",
        },
        {
            "userId": str(uuid4()),
            "name": "Agent",
            "workflowJson": {"nodes": [], "edges": []},
            "unexpected": True,
        },
    ],
)
def test_agent_create_rejects_invalid_payloads(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        AgentCreate.model_validate(payload)


def test_agent_update_requires_at_least_one_field() -> None:
    with pytest.raises(ValidationError):
        AgentUpdate.model_validate({})

    update = AgentUpdate.model_validate({"description": None})

    assert update.model_fields_set == {"description"}


def test_agent_read_serializes_orm_attributes() -> None:
    agent_id = uuid4()
    user_id = uuid4()
    timestamp = datetime.now(UTC)
    source = SimpleNamespace(
        id=agent_id,
        user_id=user_id,
        name="Support agent",
        description=None,
        workflow_json={"nodes": [], "edges": []},
        status="draft",
        created_at=timestamp,
        updated_at=timestamp,
    )

    agent = AgentRead.model_validate(source)
    serialized = agent.model_dump(mode="json", by_alias=True)

    assert serialized["id"] == str(agent_id)
    assert serialized["userId"] == str(user_id)
    assert serialized["workflowJson"] == {"nodes": [], "edges": []}
