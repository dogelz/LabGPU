"""PostgreSQL fixtures scoped to the dedicated LabGPU test database."""

from pathlib import Path

import pytest
from alembic.command import upgrade
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.core.config import Settings, postgresql_url


@pytest.fixture(scope="session")
def test_engine():
    settings = Settings()
    if not settings.test_database_url:
        pytest.skip("TEST_DATABASE_URL is required for PostgreSQL fixture tests")
    test_url = postgresql_url(settings.test_database_url, variable="TEST_DATABASE_URL")
    if not test_url.database.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must identify a dedicated database with a _test suffix")
    if settings.database_url and test_url.database == postgresql_url(settings.database_url).database:
        pytest.fail("TEST_DATABASE_URL and DATABASE_URL must select different database names")

    engine = create_engine(test_url, poolclass=NullPool, isolation_level="READ COMMITTED")
    try:
        with engine.connect() as connection:
            actual_name = connection.scalar(text("SELECT current_database()"))
            if actual_name != test_url.database:
                pytest.fail("The connection reached a database other than the configured test database")
            connection.rollback()
            config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
            config.attributes["connection"] = connection
            upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session(test_engine):
    with test_engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
                yield session
        finally:
            transaction.rollback()
