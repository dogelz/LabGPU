"""Administrator booking views and status transitions."""

import json
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.core.web import AppError, templates, wants_json
from app.routers.auth import require_admin, require_csrf
from app.schemas import BookingDecision, BookingPublic, BookingStatus
from app.services.auth_service import Principal
from app.services.booking_service import get_admin_booking, list_admin_bookings, transition_booking

router = APIRouter(prefix="/admin")
Admin = Annotated[Principal, Depends(require_admin)]
BookingID = Annotated[int, Path(gt=0)]
Csrf = Annotated[None, Depends(require_csrf)]
display_tz = ZoneInfo("Asia/Shanghai")


@router.get("")
def dashboard(request: Request, actor: Admin):
    return templates.TemplateResponse(
        request=request, name="admin/index.html", context={"principal": actor},
    )


@router.get("/bookings")
def bookings(request: Request, actor: Admin, status: BookingStatus = "pending"):
    results = [
        BookingPublic.model_validate(booking)
        for booking in list_admin_bookings(status=status)
    ]
    if wants_json(request):
        return JSONResponse({"data": [booking.model_dump(mode="json") for booking in results]})
    return templates.TemplateResponse(
        request=request,
        name="admin/bookings.html",
        context={
            "principal": actor, "bookings": results, "status": status, "display_tz": display_tz,
        },
    )


@router.get("/bookings/{booking_id}")
def booking_detail(request: Request, booking_id: BookingID, actor: Admin):
    result = get_admin_booking(booking_id)
    if result is None:
        raise AppError(404, "not_found", "找不到该预约。")
    booking = BookingPublic.model_validate(result)
    if wants_json(request):
        return JSONResponse({"data": booking.model_dump(mode="json")})
    return templates.TemplateResponse(
        request=request,
        name="admin/booking_detail.html",
        context={"principal": actor, "booking": booking, "display_tz": display_tz},
    )


async def _read_decision(request: Request) -> BookingDecision:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    try:
        if media_type == "application/json" or media_type.endswith("+json"):
            fields = await request.json() if await request.body() else {}
        else:
            async with request.form() as form:
                reason = form.get("decision_reason")
                if isinstance(reason, str) and not reason.strip():
                    reason = None
                fields = {"decision_reason": reason}
        return BookingDecision.model_validate(fields)
    except (ValidationError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise AppError(422, "validation_error", "审批原因或请求格式无效。") from error


async def _change_booking(
    request: Request, booking_id: int, actor: Principal, target_status: BookingStatus,
):
    decision = await _read_decision(request)
    if target_status in {"rejected", "cancelled"} and decision.decision_reason is None:
        raise AppError(422, "validation_error", "请填写处理原因。")
    result = await run_in_threadpool(
        transition_booking, booking_id, actor=actor, target_status=target_status,
        reason=decision.decision_reason, mode="admin",
    )
    if wants_json(request):
        booking = BookingPublic.model_validate(result)
        return JSONResponse({"data": booking.model_dump(mode="json")})
    return RedirectResponse(f"/admin/bookings/{booking_id}", status_code=303)


@router.post("/bookings/{booking_id}/approve")
async def approve(request: Request, booking_id: BookingID, actor: Admin, _csrf: Csrf):
    return await _change_booking(request, booking_id, actor, "approved")


@router.post("/bookings/{booking_id}/reject")
async def reject(request: Request, booking_id: BookingID, actor: Admin, _csrf: Csrf):
    return await _change_booking(request, booking_id, actor, "rejected")


@router.post("/bookings/{booking_id}/cancel")
async def cancel(request: Request, booking_id: BookingID, actor: Admin, _csrf: Csrf):
    return await _change_booking(request, booking_id, actor, "cancelled")
