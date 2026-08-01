from sqlalchemy.ext.asyncio import AsyncEngine

from app.database import Base, database_engine, database_session_factory


def test_database_engine_and_session_factory_are_configured() -> None:
    assert isinstance(database_engine, AsyncEngine)
    assert database_engine.url.drivername == "postgresql+psycopg"
    assert database_engine.pool._pre_ping is True
    assert database_session_factory.kw["expire_on_commit"] is False
    assert set(Base.metadata.tables) == {
        "agent_versions",
        "agents",
        "deployments",
        "execution_steps",
        "executions",
        "users",
    }
