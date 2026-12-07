"""Booking reads and audited writes serialized by the target GPU row."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Literal

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.orm import Session

from app.core.web import AppError
from app.db.session import SessionLocal
from app.models import GPU, Booking
from app.schemas import AvailabilitySlot, BookingCreate, BookingDecision, BookingPublic, BookingStatus
from app.services.audit_service import record_event
from app.services.auth_service import Principal


_OCCUPIED = ("pending", "approved")


@contextmanager
def _database_errors() -> Iterator[None]:
    try:
        yield
    except (OperationalError, InterfaceError) as error:
        raise AppError(503, "database_unavailable", "暂时无法访问预约数据。") from error


def _not_found() -> AppError:
    return AppError(404, "not_found", "未找到该预约。")


def _locked_gpu(db: Session, gpu_id: int) -> GPU:
    gpu = db.scalar(select(GPU).where(GPU.id == gpu_id).with_for_update())
    if gpu is None:
        raise AppError(404, "not_found", "未找到该 GPU。")
    return gpu


def _require_active(gpu: GPU) -> None:
    if gpu.status != "active":
        raise AppError(409, "gpu_unavailable", "该 GPU 当前无法预约。")


def _occupied_in(gpu_id: int, start_at: datetime, end_at: datetime):
    return (
        Booking.gpu_id == gpu_id,
        Booking.status.in_(_OCCUPIED),
        Booking.start_at < end_at,
        Booking.end_at > start_at,
    )


def _check_conflict(
    db: Session, gpu_id: int, start_at: datetime, end_at: datetime,
    *, exclude_id: int | None = None,
) -> None:
    query = select(Booking.id).where(*_occupied_in(gpu_id, start_at, end_at))
    if exclude_id is not None:
        query = query.where(Booking.id != exclude_id)
    if db.scalar(query.limit(1)) is not None:
        raise AppError(409, "booking_conflict", "该时段已有预约。")


def _audit(
    db: Session, actor: Principal, booking: Booking,
    old_status: str | None, *, reason: str | None = None,
) -> None:
    action = "created" if old_status is None else booking.status
    record_event(
        db,
        actor_id=actor.id,
        action=f"booking.{action}",
        target_type="booking",
        target_id=booking.id,
        detail={
            "result": "success",
            "old_status": old_status,
            "new_status": booking.status,
            "reason": reason,
        },
    )


def create_booking(
    *, actor: Principal, gpu_id: int, start_at: datetime, end_at: datetime, purpose: str,
) -> BookingPublic:
    try:
        fields = BookingCreate(
            gpu_id=gpu_id, start_at=start_at, end_at=end_at, purpose=purpose,
        )
        if isinstance(gpu_id, bool) or fields.gpu_id > 2_147_483_647:
            raise ValueError("GPU ID is outside the database integer range")
    except ValueError as error:
        raise AppError(422, "validation_error", "请检查 GPU、预约时间和用途。") from error

    with _database_errors(), SessionLocal.begin() as db:
        gpu = _locked_gpu(db, fields.gpu_id)
        if fields.start_at < datetime.now(UTC):
            raise AppError(422, "validation_error", "预约开始时间不能早于当前时间。")
        _require_active(gpu)
        _check_conflict(db, gpu.id, fields.start_at, fields.end_at)
        booking = Booking(**fields.model_dump(), user_id=actor.id, status="pending")
        db.add(booking)
        db.flush()
        _audit(db, actor, booking, None)
        return BookingPublic.model_validate(booking)


def transition_booking(
    booking_id: int, *, actor: Principal, target_status: BookingStatus,
    reason: str | None = None, mode: Literal["self", "admin"] = "self",
) -> BookingPublic:
    if mode == "admin":
        if actor.role != "admin":
            raise AppError(403, "forbidden", "此操作需要管理员权限。")
    elif mode != "self" or target_status != "cancelled":
        raise AppError(403, "forbidden", "无权执行此预约操作。")

    with _database_errors(), SessionLocal.begin() as db:
        lookup = select(Booking.gpu_id).where(Booking.id == booking_id)
        if mode == "self":
            lookup = lookup.where(Booking.user_id == actor.id)
        gpu_id = db.scalar(lookup)
        if gpu_id is None:
            raise _not_found()

        # A's GPU writes use this same lock. Read the booking again after waiting.
        gpu = _locked_gpu(db, gpu_id)
        booking = db.get(Booking, booking_id)
        if booking is None or (mode == "self" and booking.user_id != actor.id):
            raise _not_found()

        old_status = booking.status
        allowed_from = {
            "approved": ("pending",),
            "rejected": ("pending",),
            "cancelled": _OCCUPIED,
        }
        if old_status not in allowed_from.get(target_status, ()):
            raise AppError(409, "invalid_transition", "该预约当前状态不允许此操作。")

        try:
            reason = BookingDecision(decision_reason=reason).decision_reason
        except ValidationError as error:
            raise AppError(422, "validation_error", "处理原因须为 1 至 500 字符。") from error
        if mode == "admin" and target_status in {"rejected", "cancelled"} and reason is None:
            raise AppError(422, "validation_error", "请填写处理原因。")
        if target_status == "approved":
            _require_active(gpu)
            _check_conflict(
                db, gpu.id, booking.start_at, booking.end_at, exclude_id=booking.id,
            )
        if target_status in {"approved", "rejected"}:
            booking.reviewed_by = actor.id
            booking.reviewed_at = datetime.now(UTC)
            booking.decision_reason = reason
        booking.status = target_status
        _audit(db, actor, booking, old_status, reason=reason)
        return BookingPublic.model_validate(booking)


def list_own_bookings(*, actor: Principal) -> list[BookingPublic]:
    with _database_errors(), SessionLocal() as db:
        query = select(Booking).where(Booking.user_id == actor.id)
        query = query.order_by(Booking.created_at.desc(), Booking.id.desc())
        return [BookingPublic.model_validate(booking) for booking in db.scalars(query)]


def get_own_booking(booking_id: int, *, actor: Principal) -> BookingPublic:
    with _database_errors(), SessionLocal() as db:
        booking = db.scalar(
            select(Booking).where(Booking.id == booking_id, Booking.user_id == actor.id)
        )
        if booking is None:
            raise _not_found()
        return BookingPublic.model_validate(booking)


def list_admin_bookings(*, status: BookingStatus = "pending") -> list[BookingPublic]:
    with _database_errors(), SessionLocal() as db:
        query = select(Booking).where(Booking.status == status)
        query = query.order_by(Booking.created_at.desc(), Booking.id.desc())
        return [BookingPublic.model_validate(booking) for booking in db.scalars(query)]


def get_admin_booking(booking_id: int) -> BookingPublic | None:
    with _database_errors(), SessionLocal() as db:
        booking = db.get(Booking, booking_id)
        return BookingPublic.model_validate(booking) if booking is not None else None


def get_availability(
    gpu_id: int, *, start_at: datetime, end_at: datetime,
) -> list[AvailabilitySlot]:
    if start_at >= end_at:
        raise AppError(422, "validation_error", "结束时间须晚于开始时间。")
    with _database_errors(), SessionLocal() as db:
        if db.get(GPU, gpu_id) is None:
            raise AppError(404, "not_found", "未找到该 GPU。")
        query = (
            select(Booking.start_at, Booking.end_at)
            .where(*_occupied_in(gpu_id, start_at, end_at))
            .order_by(Booking.start_at, Booking.id)
        )
        return [AvailabilitySlot.model_validate(row) for row in db.execute(query)]
