"""GPU pages and JSON endpoints for signed-in users and administrators."""

from typing import Annotated, Any, TypeVar

from fastapi import APIRouter, Depends, Path, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, RedirectResponse, Response
from pydantic import ValidationError

from app.core.web import AppError, templates, wants_json
from app.routers.auth import (
    ensure_csrf_token,
    read_action_payload,
    require_admin,
    require_csrf,
    require_user,
)
from app.schemas import GPUCreate, GPUPublic, GPUUpdate
from app.services import gpu_service
from app.services.auth_service import Principal


router = APIRouter(tags=["gpus"])
GPUId = Annotated[int, Path(gt=0)]
GPUInput = TypeVar("GPUInput", bound=GPUCreate)
_NO_STORE = {"Cache-Control": "no-store"}
_STATUS_LABELS = {"active": "启用", "maintenance": "维护中", "inactive": "已停用"}
_GPU_FIELDS = ("name", "hostname", "model", "vram_gb", "status")


def _json_gpu(data: GPUPublic, status_code: int = 200) -> JSONResponse:
    return JSONResponse(
        {"data": data.model_dump(mode="json")},
        status_code=status_code,
        headers=_NO_STORE,
    )


def _list_page(request: Request, principal: Principal, *, management: bool) -> Response:
    resources = gpu_service.list_gpus()
    if wants_json(request):
        return JSONResponse(
            {"data": [gpu.model_dump(mode="json") for gpu in resources]},
            headers=_NO_STORE,
        )
    return templates.TemplateResponse(
        request=request,
        name="gpu/list.html",
        context={
            "principal": principal,
            "csrf_token": ensure_csrf_token(request),
            "gpus": resources,
            "management": management,
            "status_labels": _STATUS_LABELS,
        },
        headers=_NO_STORE,
    )


def _form(
    request: Request,
    principal: Principal,
    *,
    gpu_id: int | None = None,
    values: dict[str, Any] | None = None,
    error: AppError | None = None,
) -> Response:
    if error is not None and wants_json(request):
        raise error
    fields = {"status": "active"}
    if values is not None:
        fields.update({
            field: str(values[field])[:120]
            for field in _GPU_FIELDS
            if isinstance(values.get(field), (str, int))
        })
    return templates.TemplateResponse(
        request=request,
        name="gpu/form.html",
        context={
            "principal": principal,
            "csrf_token": ensure_csrf_token(request),
            "gpu_id": gpu_id,
            "values": fields,
            "status_labels": _STATUS_LABELS,
            "error_message": error.message if error else None,
        },
        status_code=error.status_code if error else 200,
        headers=_NO_STORE,
    )


def _validated(schema: type[GPUInput], raw: dict[str, Any]) -> GPUInput:
    try:
        if isinstance(raw.get("vram_gb"), bool):
            raise ValueError("显存必须为整数")
        payload = schema.model_validate(raw)
        if payload.vram_gb > 2_147_483_647:
            raise ValueError("显存超出数据库整数范围")
    except (ValidationError, ValueError) as error:
        raise AppError(422, "validation_error", "请检查 GPU 字段、显存和状态。") from error
    return payload


def _saved(request: Request, gpu: GPUPublic, *, created: bool = False) -> Response:
    if wants_json(request):
        return _json_gpu(gpu, 201 if created else 200)
    return RedirectResponse("/admin/gpus", status_code=303, headers=_NO_STORE)


@router.get("/gpus", name="gpu_list")
def list_resources(
    request: Request, principal: Annotated[Principal, Depends(require_user)]
) -> Response:
    return _list_page(request, principal, management=False)


@router.get("/gpus/{gpu_id}", name="gpu_detail")
def resource_detail(
    request: Request, gpu_id: GPUId, principal: Annotated[Principal, Depends(require_user)]
) -> Response:
    gpu = gpu_service.get_gpu(gpu_id)
    if wants_json(request):
        return _json_gpu(gpu)
    return templates.TemplateResponse(
        request=request,
        name="gpu/detail.html",
        context={"principal": principal, "gpu": gpu, "status_labels": _STATUS_LABELS},
        headers=_NO_STORE,
    )


@router.get("/admin/gpus", name="admin_gpu_list")
def admin_list(
    request: Request, principal: Annotated[Principal, Depends(require_admin)]
) -> Response:
    return _list_page(request, principal, management=True)


@router.get("/admin/gpus/new", name="admin_gpu_new")
def admin_new(
    request: Request, principal: Annotated[Principal, Depends(require_admin)]
) -> Response:
    return _form(request, principal)


@router.get("/admin/gpus/{gpu_id}/edit", name="admin_gpu_edit")
def admin_edit(
    request: Request, gpu_id: GPUId, principal: Annotated[Principal, Depends(require_admin)]
) -> Response:
    gpu = gpu_service.get_gpu(gpu_id)
    return _form(request, principal, gpu_id=gpu_id, values=gpu.model_dump())


@router.post("/admin/gpus", name="admin_gpu_create")
async def admin_create(
    request: Request,
    principal: Annotated[Principal, Depends(require_admin)],
    _csrf: Annotated[None, Depends(require_csrf)],
) -> Response:
    raw = await read_action_payload(request)
    try:
        payload = _validated(GPUCreate, raw)
        gpu = await run_in_threadpool(gpu_service.create_gpu, principal, payload)
    except AppError as error:
        if error.status_code not in {409, 422}:
            raise
        return _form(request, principal, values=raw, error=error)
    return _saved(request, gpu, created=True)


@router.post("/admin/gpus/{gpu_id}", name="admin_gpu_update")
async def admin_update(
    request: Request,
    gpu_id: GPUId,
    principal: Annotated[Principal, Depends(require_admin)],
    _csrf: Annotated[None, Depends(require_csrf)],
) -> Response:
    raw = await read_action_payload(request)
    try:
        payload = _validated(GPUUpdate, raw)
        gpu = await run_in_threadpool(gpu_service.update_gpu, principal, gpu_id, payload)
    except AppError as error:
        if error.status_code not in {409, 422}:
            raise
        return _form(request, principal, gpu_id=gpu_id, values=raw, error=error)
    return _saved(request, gpu)


@router.post("/admin/gpus/{gpu_id}/deactivate", name="admin_gpu_deactivate")
def admin_deactivate(
    request: Request,
    gpu_id: GPUId,
    principal: Annotated[Principal, Depends(require_admin)],
    _csrf: Annotated[None, Depends(require_csrf)],
) -> Response:
    return _saved(request, gpu_service.deactivate_gpu(principal, gpu_id))
