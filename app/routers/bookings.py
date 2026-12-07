"""Member booking pages, writes and GPU availability."""

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, RedirectResponse, Response

from app.core.web import AppError, templates, wants_json
from app.routers.auth import ensure_csrf_token, read_action_payload, require_csrf, require_user
from app.schemas import BookingPublic, UtcDateTime
from app.services import booking_service, gpu_service
from app.services.auth_service import Principal


router = APIRouter(tags=["bookings"])
Member = Annotated[Principal, Depends(require_user)]
Csrf = Annotated[None, Depends(require_csrf)]
ResourceID = Annotated[int, Path(gt=0, le=2_147_483_647)]
_NO_STORE = {"Cache-Control": "no-store"}
_DISPLAY_TZ = ZoneInfo("Asia/Shanghai")
_STATUS_LABELS = {
    "pending": "待审批", "approved": "已批准", "rejected": "已拒绝", "cancelled": "已取消",
}


def _page(
    request: Request, principal: Principal, name: str, *, status_code: int = 200, **context,
) -> Response:
    return templates.TemplateResponse(
        request=request,
        name=f"booking/{name}.html",
        context={
            "principal": principal,
            "csrf_token": ensure_csrf_token(request),
            "display_tz": _DISPLAY_TZ,
            "status_labels": _STATUS_LABELS,
            **context,
        },
        status_code=status_code,
        headers=_NO_STORE,
    )


def _form(
    request: Request, principal: Principal, *, values: dict, error: AppError | None = None,
) -> Response:
    active_gpus = [gpu for gpu in gpu_service.list_gpus() if gpu.status == "active"]
    return _page(
        request, principal, "form", values=values, gpus=active_gpus,
        error_message=error.message if error else None,
        status_code=error.status_code if error else 200,
    )


def _saved(request: Request, booking: BookingPublic, *, created: bool = False) -> Response:
    if wants_json(request):
        return JSONResponse(
            {"data": booking.model_dump(mode="json")},
            status_code=201 if created else 200, headers=_NO_STORE,
        )
    return RedirectResponse(f"/bookings/{booking.id}", status_code=303, headers=_NO_STORE)


@router.get("/bookings")
def list_bookings(request: Request, principal: Member) -> Response:
    bookings = booking_service.list_own_bookings(actor=principal)
    if wants_json(request):
        return JSONResponse(
            {"data": [booking.model_dump(mode="json") for booking in bookings]}, headers=_NO_STORE,
        )
    return _page(request, principal, "list", bookings=bookings)


@router.get("/bookings/new")
def new_booking(
    request: Request, principal: Member,
    gpu_id: Annotated[int | None, Query(gt=0, le=2_147_483_647)] = None,
) -> Response:
    if gpu_id is not None and gpu_service.get_gpu(gpu_id).status != "active":
        raise AppError(409, "gpu_unavailable", "该 GPU 当前无法预约。")
    return _form(request, principal, values={"gpu_id": str(gpu_id or "")})


@router.get("/bookings/{booking_id}")
def booking_detail(request: Request, booking_id: ResourceID, principal: Member) -> Response:
    booking = booking_service.get_own_booking(booking_id, actor=principal)
    if wants_json(request):
        return JSONResponse({"data": booking.model_dump(mode="json")}, headers=_NO_STORE)
    return _page(request, principal, "detail", booking=booking)


@router.post("/bookings", status_code=201)
async def create_booking(request: Request, principal: Member, _csrf: Csrf) -> Response:
    raw = await read_action_payload(request)
    try:
        booking = await run_in_threadpool(
            booking_service.create_booking, actor=principal, gpu_id=raw.get("gpu_id"),
            start_at=raw.get("start_at"), end_at=raw.get("end_at"), purpose=raw.get("purpose"),
        )
    except AppError as error:
        if wants_json(request) or error.status_code not in {409, 422}:
            raise
        values = {
            field: str(raw[field])[:500]
            for field in ("gpu_id", "start_at", "end_at", "purpose")
            if isinstance(raw.get(field), (str, int))
        }
        return await run_in_threadpool(_form, request, principal, values=values, error=error)
    return _saved(request, booking, created=True)


@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(
    request: Request, booking_id: ResourceID, principal: Member, _csrf: Csrf,
) -> Response:
    booking = booking_service.transition_booking(
        booking_id, actor=principal, target_status="cancelled",
    )
    return _saved(request, booking)


@router.get("/gpus/{gpu_id}/availability")
def availability(
    request: Request, gpu_id: ResourceID, principal: Member,
    start_at: Annotated[UtcDateTime, Query()], end_at: Annotated[UtcDateTime, Query()],
) -> Response:
    slots = booking_service.get_availability(gpu_id, start_at=start_at, end_at=end_at)
    if wants_json(request):
        return JSONResponse(
            {"data": [slot.model_dump(mode="json") for slot in slots]}, headers=_NO_STORE,
        )
    return _page(request, principal, "availability", gpu_id=gpu_id, slots=slots)
