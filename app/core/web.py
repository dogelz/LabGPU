"""Shared template environment and response handling."""

from collections.abc import Mapping
from http import HTTPStatus
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException

templates = Jinja2Templates(directory=Path(__file__).resolve().parents[1] / "templates")

_STATUS_CODES = {
    401: "authentication_required",
    403: "forbidden",
    404: "not_found",
    422: "validation_error",
    503: "database_unavailable",
}


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def _is_json(media_type: str) -> bool:
    return media_type == "application/json" or media_type.endswith("+json")


def wants_json(request: Request) -> bool:
    if request.url.path == "/healthz":
        return True

    json_quality = html_quality = 0.0
    representations = set()
    for entry in request.headers.get("accept", "").lower().split(","):
        media_type, *parameters = (part.strip() for part in entry.split(";"))
        quality = 1.0
        for parameter in parameters:
            key, _, value = parameter.partition("=")
            if key.strip() == "q":
                try:
                    quality = float(value)
                except ValueError:
                    quality = 0.0
                if not 0 <= quality <= 1:
                    quality = 0.0
        if _is_json(media_type):
            representations.add("json")
            json_quality = max(json_quality, quality)
        elif media_type in {"text/html", "application/xhtml+xml"}:
            representations.add("html")
            html_quality = max(html_quality, quality)

    if representations:
        return json_quality > 0 and json_quality >= html_quality
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    return _is_json(content_type)


def _error_response(
    request: Request, error: AppError, headers: Mapping[str, str] | None = None
) -> Response:
    if wants_json(request):
        return JSONResponse(
            {"error": {"code": error.code, "message": error.message}},
            status_code=error.status_code,
            headers=headers,
        )
    if (
        error.status_code == 401
        and error.code == "authentication_required"
        and request.method in {"GET", "HEAD"}
    ):
        return RedirectResponse("/login", status_code=303, headers=headers)
    return templates.TemplateResponse(
        request=request,
        name="errors/http_error.html",
        context={"status_code": error.status_code, "message": error.message},
        status_code=error.status_code,
        headers=headers,
    )


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, error: AppError) -> Response:
        return _error_response(request, error)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, _: RequestValidationError) -> Response:
        return _error_response(request, AppError(422, "validation_error", "请求参数有误。"))

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, error: HTTPException) -> Response:
        code = _STATUS_CODES.get(error.status_code, "http_error")
        message = error.detail
        if not isinstance(message, str):
            try:
                message = HTTPStatus(error.status_code).phrase
            except ValueError:
                message = "请求失败。"
        return _error_response(request, AppError(error.status_code, code, message), error.headers)
