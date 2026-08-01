from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_alembic_configuration_has_initial_revision() -> None:
    backend_root = Path(__file__).parents[1]
    config = Config(backend_root / "alembic.ini")
    scripts = ScriptDirectory.from_config(config)

    assert scripts.dir == str(backend_root / "migrations")
    assert scripts.get_heads() == ["0001_users_agents"]
