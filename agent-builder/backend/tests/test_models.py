from sqlalchemy.dialects.postgresql import JSONB

from app.models import Agent, User, metadata


def test_user_and_agent_metadata() -> None:
    assert set(metadata.tables) == {"agents", "users"}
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
