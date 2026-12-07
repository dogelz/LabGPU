"""Run the C2 router contract tests before A and B2 are available."""

from dataclasses import dataclass
from importlib.util import find_spec
import os
from pathlib import Path
import sys
from types import ModuleType

from fastapi import Request
import pytest


ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Principal:
    id: int
    username: str
    role: str


def require_admin(request: Request):
    raise AssertionError("The contract test must override the administrator dependency.")


async def require_csrf(request: Request):
    raise AssertionError("The contract test must override the CSRF dependency.")


def no_booking_service(*args, **kwargs):
    raise AssertionError("The contract test must replace the booking service call.")


def install_missing_interface(name: str, **members):
    if find_spec(name) is not None:
        return
    module = ModuleType(name)
    vars(module).update(members)
    sys.modules[name] = module


def main() -> int:
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    from app.core.config import Settings

    settings = Settings()
    if not settings.database_url or not settings.test_database_url:
        print("Set DATABASE_URL and TEST_DATABASE_URL for separate PostgreSQL databases.", file=sys.stderr)
        return 2

    install_missing_interface("app.services.auth_service", Principal=Principal)
    install_missing_interface("app.routers.auth", require_admin=require_admin, require_csrf=require_csrf)
    install_missing_interface(
        "app.services.booking_service",
        list_admin_bookings=no_booking_service,
        get_admin_booking=no_booking_service,
        transition_booking=no_booking_service,
    )
    return pytest.main(["-q", "-p", "no:cacheprovider", "tests/integration/test_admin.py"])


if __name__ == "__main__":
    raise SystemExit(main())
