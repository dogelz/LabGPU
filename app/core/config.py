"""Environment configuration shared by the app and Alembic."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str | None = Field(default=None, repr=False)
    test_database_url: str | None = Field(default=None, repr=False)
    session_secret: str = Field(default="", repr=False)
    session_secure: bool = False
    labgpu_admin_password: str = Field(default="", repr=False)
    labgpu_demo_password: str = Field(default="", repr=False)


def postgresql_url(value: str | None, *, variable: str = "DATABASE_URL") -> URL:
    if not value:
        raise ValueError(f"{variable} must be set to a PostgreSQL database URL")
    url = make_url(value)
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg")
    if url.drivername != "postgresql+psycopg" or not url.database:
        raise ValueError(f"{variable} must select a PostgreSQL database using psycopg")
    return url
