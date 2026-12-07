"""Login, logout and dependencies shared by protected routes."""

from dataclasses import asdict
from json import JSONDecodeError
from secrets import compare_digest, token_urlsafe
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, RedirectResponse, Response
from pydantic import ValidationError

from app.core.web import AppError, templates, wants_json
from app.schemas import LoginInput
from app.services.auth_service import Principal, authenticate, load_principal


router = APIRouter(tags=["auth"])
_NO_STORE = {"Cache-Control": "no-store"}
_FORM_TYPES = {"application/x-www-form-urlencoded", "multipart/form-data"}


def _media_type(request: Request) -> str:
    return request.headers.get("content-type", "").partition(";")[0].strip().lower()


async def read_action_payload(request: Request) -> dict[str, Any]:
    media_type = _media_type(request)
    if media_type in _FORM_TYPES:
        return dict(await request.form())
    if media_type == "application/json" or media_type.endswith("+json"):
        try:
            data = await request.json()
        except (JSONDecodeError, UnicodeDecodeError) as error:
            raise AppError(422, "validation_error", "请求参数有误。") from error
        if isinstance(data, dict):
            return data
    raise AppError(422, "validation_error", "请提交有效的表单或 JSON 对象。")


def ensure_csrf_token(request: Request) -> str:
    token = request.session.get("csrf_token")
    if not isinstance(token, str) or not token:
        token = token_urlsafe(32)
        request.session["csrf_token"] = token
    return token


async def require_csrf(request: Request) -> None:
    expected = request.session.get("csrf_token")
    if _media_type(request) in _FORM_TYPES:
        submitted = (await request.form()).get("csrf_token")
    else:
        submitted = request.headers.get("x-csrf-token")
    if (
        not isinstance(expected, str)
        or not expected
        or not isinstance(submitted, str)
        or not compare_digest(expected.encode("utf-8"), submitted.encode("utf-8"))
    ):
        raise AppError(403, "csrf_invalid", "请求校验失败，请刷新页面后重试。")


def require_user(request: Request) -> Principal:
    user_id = request.session.get("user_id")
    if type(user_id) is int and user_id > 0:
        principal = load_principal(user_id)
        if principal is not None:
            return principal
        request.session.clear()
    raise AppError(401, "authentication_required", "请先登录。")


def require_admin(request: Request) -> Principal:
    principal = require_user(request)
    if principal.role != "admin":
        raise AppError(403, "forbidden", "此操作需要管理员权限。")
    return principal


def _login_page(
    request: Request, *, username: str = "", error: AppError | None = None
) -> Response:
    if error is not None and wants_json(request):
        raise error
    return templates.TemplateResponse(
        request=request,
        name="auth/login.html",
        context={
            "csrf_token": ensure_csrf_token(request),
            "username": username,
            "error_message": error.message if error else None,
        },
        status_code=error.status_code if error else 200,
        headers=_NO_STORE,
    )


@router.get("/login", name="login_page")
def login_page(request: Request) -> Response:
    if wants_json(request):
        return JSONResponse(
            {"data": {"csrf_token": ensure_csrf_token(request)}},
            headers=_NO_STORE,
        )
    return _login_page(request)


@router.post("/login", name="login")
async def login(
    request: Request, _csrf: Annotated[None, Depends(require_csrf)]
) -> Response:
    raw = await read_action_payload(request)
    username = raw.get("username")
    displayed_username = username[:80] if isinstance(username, str) else ""
    try:
        credentials = LoginInput.model_validate(raw)
    except ValidationError:
        return _login_page(
            request,
            username=displayed_username,
            error=AppError(422, "validation_error", "请输入有效的用户名和密码。"),
        )
    principal = await run_in_threadpool(
        authenticate, credentials.username, credentials.password
    )
    if principal is None:
        return _login_page(
            request,
            username=displayed_username,
            error=AppError(401, "invalid_credentials", "用户名或密码错误。"),
        )
    request.session.clear()
    request.session["user_id"] = principal.id
    csrf_token = ensure_csrf_token(request)
    if wants_json(request):
        return JSONResponse(
            {"data": {"user": asdict(principal), "csrf_token": csrf_token}},
            headers=_NO_STORE,
        )
    return RedirectResponse("/gpus", status_code=303, headers=_NO_STORE)


@router.post("/logout", name="logout")
def logout(
    request: Request,
    _principal: Annotated[Principal, Depends(require_user)],
    _csrf: Annotated[None, Depends(require_csrf)],
) -> Response:
    request.session.clear()
    if wants_json(request):
        return JSONResponse({"data": None}, headers=_NO_STORE)
    return RedirectResponse("/login", status_code=303, headers=_NO_STORE)
