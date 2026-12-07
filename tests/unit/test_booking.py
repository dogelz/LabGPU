"""Booking rules and transactional audit behavior on the PostgreSQL test fixture."""

from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.web import AppError
from app.models import GPU, AuditLog, Booking, User
from app.services import booking_service as service
from app.services.auth_service import Principal


@pytest.fixture
def scenario(db_session, monkeypatch):
    owner = User(username="test-booking-owner", password_hash="synthetic", role="user")
    admin = User(username="test-booking-admin", password_hash="synthetic", role="admin")
    gpu = GPU(name="bookable", hostname="rule-tests", model="synthetic", vram_gb=24)
    db_session.add_all([owner, admin, gpu])
    db_session.flush()
    monkeypatch.setattr(
        service, "SessionLocal",
        sessionmaker(
            bind=db_session.connection(), join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        ),
    )
    start = datetime.now(UTC).replace(microsecond=0) + timedelta(days=1)
    return (
        Principal(owner.id, owner.username, "user"),
        Principal(admin.id, admin.username, "admin"),
        {
            "gpu_id": gpu.id, "start_at": start,
            "end_at": start + timedelta(hours=1), "purpose": " 合成预约 ",
        },
    )


@pytest.mark.parametrize(
    "invalid",
    ["naive", "past", "reversed", "empty_purpose", "boolean_id", "overflow_id"],
)
def test_invalid_create_is_rejected(scenario, invalid):
    owner, _, fields = scenario
    invalid_fields = {
        "naive": {"start_at": fields["start_at"].replace(tzinfo=None)},
        "past": {"start_at": datetime.now(UTC) - timedelta(hours=1)},
        "reversed": {"end_at": fields["start_at"]},
        "empty_purpose": {"purpose": "   "},
        "boolean_id": {"gpu_id": True},
        "overflow_id": {"gpu_id": 2_147_483_648},
    }
    with pytest.raises(AppError) as blocked:
        service.create_booking(actor=owner, **(fields | invalid_fields[invalid]))
    assert (blocked.value.status_code, blocked.value.code) == (422, "validation_error")


def test_availability_preserves_original_bounds_and_own_reads_are_scoped(scenario, db_session):
    owner, admin, fields = scenario
    offset = timezone(timedelta(hours=8))
    booking = service.create_booking(
        actor=owner,
        **(fields | {
            "start_at": fields["start_at"].astimezone(offset),
            "end_at": fields["end_at"].astimezone(offset),
        }),
    )
    assert booking.start_at.tzinfo is UTC and booking.start_at == fields["start_at"]
    assert booking.status == "pending" and booking.purpose == "合成预约"
    slots = service.get_availability(
        booking.gpu_id,
        start_at=booking.start_at + timedelta(minutes=30),
        end_at=booking.end_at + timedelta(minutes=30),
    )
    assert [slot.model_dump() for slot in slots] == [
        {"start_at": booking.start_at, "end_at": booking.end_at},
    ]
    assert service.list_own_bookings(actor=owner) == [booking]
    assert service.list_own_bookings(actor=admin) == []
    with pytest.raises(AppError) as denied:
        service.get_own_booking(booking.id, actor=admin)
    assert denied.value.status_code == 404
    with pytest.raises(AppError) as denied:
        service.transition_booking(booking.id, actor=admin, target_status="cancelled")
    assert denied.value.status_code == 404
    log = db_session.scalars(select(AuditLog).where(AuditLog.target_id == booking.id)).one()
    assert log.action == "booking.created" and log.detail["new_status"] == "pending"


def test_admin_reads_transitions_and_rebooking(scenario, db_session):
    owner, admin, fields = scenario
    booking = service.create_booking(actor=owner, **fields)
    assert booking in service.list_admin_bookings()
    assert service.get_admin_booking(booking.id) == booking
    assert service.get_admin_booking(2_147_483_647) is None

    with pytest.raises(AppError) as denied:
        service.transition_booking(booking.id, actor=owner, target_status="approved", mode="admin")
    assert denied.value.status_code == 403
    with pytest.raises(AppError) as missing_reason:
        service.transition_booking(booking.id, actor=admin, target_status="rejected", mode="admin")
    assert missing_reason.value.status_code == 422

    rejected = service.transition_booking(
        booking.id, actor=admin, target_status="rejected", mode="admin", reason=" 队列调整 ",
    )
    assert (rejected.reviewed_by, rejected.decision_reason) == (admin.id, "队列调整")
    assert rejected.reviewed_at is not None
    assert rejected in service.list_admin_bookings(status="rejected")
    replacement = service.create_booking(actor=owner, **fields)
    approved = service.transition_booking(
        replacement.id, actor=admin, target_status="approved", mode="admin",
    )
    cancelled = service.transition_booking(
        replacement.id, actor=admin, target_status="cancelled", mode="admin", reason="临时维护",
    )
    assert (cancelled.reviewed_by, cancelled.reviewed_at, cancelled.decision_reason) == (
        approved.reviewed_by, approved.reviewed_at, approved.decision_reason,
    )
    log = db_session.scalars(
        select(AuditLog).where(
            AuditLog.action == "booking.cancelled", AuditLog.target_id == replacement.id,
        )
    ).one()
    assert log.detail == {
        "result": "success", "old_status": "approved", "new_status": "cancelled", "reason": "临时维护",
    }
    assert service.create_booking(actor=owner, **fields).id != replacement.id


def test_approval_excludes_itself_but_checks_other_bookings(scenario, db_session):
    owner, admin, fields = scenario
    booking = service.create_booking(actor=owner, **fields)
    overlap = Booking(**fields, user_id=owner.id, status="approved")
    db_session.add(overlap)
    db_session.flush()
    with pytest.raises(AppError) as blocked:
        service.transition_booking(booking.id, actor=admin, target_status="approved", mode="admin")
    assert blocked.value.code == "booking_conflict"
    db_session.delete(overlap)
    db_session.flush()
    assert service.transition_booking(
        booking.id, actor=admin, target_status="approved", mode="admin",
    ).status == "approved"
