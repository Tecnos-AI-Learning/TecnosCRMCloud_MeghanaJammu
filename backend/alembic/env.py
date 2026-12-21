"""Alembic environment: uses DATABASE_URL from the app settings and the app's models."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.config import ConfigError, get_settings
from app.models import Base  # importing the package registers every table

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> str:
    try:
        return get_settings().database_url
    except ConfigError as exc:
        raise SystemExit(f"Cannot run migrations: {exc}") from None


def run_migrations_offline() -> None:
    """Write the SQL to the screen instead of running it (alembic ... --sql)."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run the migrations against the database."""
    connectable = create_engine(_database_url(), poolclass=pool.NullPool, hide_parameters=True)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
