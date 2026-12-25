"""Runs Alembic from inside the app: the database is only readable once unlocked."""

from pathlib import Path

import click
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine

MIGRATIONS = Path(__file__).parent / "migrations"


def _config(connection: Connection) -> Config:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS).replace("%", "%%"))
    config.set_main_option("path_separator", "os")
    config.attributes["connection"] = connection
    return config


def upgrade(engine: Engine) -> None:
    with engine.begin() as connection:
        command.upgrade(_config(connection), "head")


@click.command("migration")
@click.argument("message")
def migration_command(message: str) -> None:
    """Generate a migration from changes in models.py."""
    # Compares with an empty database in memory, so no password is needed.
    engine = create_engine("sqlite://")
    upgrade(engine)
    with engine.connect() as connection:
        command.revision(_config(connection), message=message, autogenerate=True)
