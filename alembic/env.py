"""Apply schema revisions using the same database configuration as the app."""

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import Settings, postgresql_url
from app.db.base import Base
from app import models  # noqa: F401 - register entities with Base.metadata


def _run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(
        url=postgresql_url(Settings().database_url),
        target_metadata=Base.metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    supplied_connection = context.config.attributes.get("connection")
    if supplied_connection is None:
        engine = create_engine(postgresql_url(Settings().database_url), poolclass=pool.NullPool)
        try:
            with engine.connect() as connection:
                _run_migrations(connection)
        finally:
            engine.dispose()
    else:
        _run_migrations(supplied_connection)
