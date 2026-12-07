"""LabGPU application entry point."""

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import Settings
from app.core.web import AppError, install_error_handlers
from app.db.session import engine
from app.routers import admin, audit, auth, bookings, gpus


def create_app() -> FastAPI:
    settings = Settings()
    if not settings.session_secret.strip():
        raise ValueError("SESSION_SECRET must be set")

    application = FastAPI(title="LabGPU")
    application.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        session_cookie="labgpu_session",
        same_site="lax",
        https_only=settings.session_secure,
    )
    install_error_handlers(application)
    for module in (auth, gpus, bookings, admin, audit):
        application.include_router(module.router)

    @application.get("/", include_in_schema=False)
    def home(request: Request) -> RedirectResponse:
        try:
            auth.require_user(request)
        except AppError as error:
            if error.code != "authentication_required":
                raise
            return RedirectResponse("/login", status_code=303)
        return RedirectResponse("/gpus", status_code=303)

    @application.get("/healthz")
    def health() -> dict:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError as error:
            raise AppError(503, "database_unavailable", "数据库暂不可用。") from error
        return {"data": {"status": "ok"}}

    return application


app = create_app()
