"""Regression coverage for the B1 interfaces used by A and C1."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.web import AppError, install_error_handlers
from app.models import AuditLog, Booking, GPU, User
from app.schemas import BookingCreate, UserPublic


def test_shared_error_handlers_negotiate_html_and_json():
    app = FastAPI()
    install_error_handlers(app)

    @app.get("/private")
    def private():
        raise AppError(401, "authentication_required", "Please sign in")

    @app.get("/bad/{item}")
    def bad(item: int):
        raise AppError(409, "booking_conflict", "<b>occupied</b>")

    @app.get("/healthz")
    def health():
        raise AppError(503, "database_unavailable", "Database not ready")

    with TestClient(app) as client:
        anonymous = client.get("/private", follow_redirects=False)
        assert (anonymous.status_code, anonymous.headers["location"]) == (303, "/login")
        html = client.get("/bad/1", headers={"Accept": "text/html, application/json;q=0.5"})
        assert html.status_code == 409
        assert "&lt;b&gt;occupied&lt;/b&gt;" in html.text
        json_headers = {"Accept": "application/json"}
        auth = client.get("/private", headers=json_headers)
        assert auth.status_code == 401
        assert auth.json()["error"]["code"] == "authentication_required"
        invalid = client.get("/bad/password", headers=json_headers)
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "validation_error"
        assert "password" not in invalid.text
        unavailable = client.get("/healthz", headers={"Accept": "text/html"})
        assert unavailable.status_code == 503
        assert unavailable.json()["error"]["code"] == "database_unavailable"


def test_booking_schema_requires_offsets_and_serializes_in_utc():
    payload = dict(gpu_id=1, start_at="2027-01-01T10:00:00+08:00",
                   end_at="2027-01-01T11:00:00+08:00", purpose="  smoke test  ")
    booking = BookingCreate.model_validate(payload)
    assert booking.start_at == datetime(2027, 1, 1, 2, tzinfo=UTC)
    assert booking.purpose == "smoke test"
    assert booking.model_dump(mode="json")["start_at"] == "2027-01-01T02:00:00Z"
    for start in ("2027-01-01T10:00:00", 1_800_000_000, payload["end_at"]):
        with pytest.raises(ValidationError):
            BookingCreate.model_validate(dict(payload, start_at=start))


def test_migrated_postgresql_models_and_constraints(db_session):
    db = db_session
    user = User(username="b1_synthetic_user", password_hash="synthetic", role="user")
    gpu = GPU(name="b1-synthetic", hostname="b1-synthetic-host", model="fixture", vram_gb=24)
    db.add_all([user, gpu])
    db.flush()
    start = datetime(2027, 1, 1, tzinfo=UTC)
    booking = Booking(user_id=user.id, gpu_id=gpu.id, start_at=start,
                      end_at=start + timedelta(hours=1), purpose="synthetic verification")
    db.add(booking)
    db.flush()
    db.add(AuditLog(actor_id=user.id, action="booking.created", target_type="booking",
                    target_id=booking.id, detail={"result": "success"}))
    db.flush()

    assert user.is_active and user.created_at.utcoffset() is not None
    assert UserPublic.model_validate(user).model_dump() == {
        "id": user.id, "username": "b1_synthetic_user", "role": "user",
    }
    assert gpu.status == "active" and booking.status == "pending"

    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(Booking(user_id=user.id, gpu_id=gpu.id, start_at=start,
                       end_at=start, purpose="invalid range"))
        db.flush()
    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(GPU(name=gpu.name, hostname=gpu.hostname, model="fixture", vram_gb=24))
        db.flush()
    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(AuditLog(actor_id=-1, action="booking.created", target_type="booking",
                        target_id=booking.id, detail={"result": "success"}))
        db.flush()

    assert db.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.actor_id == user.id
    )) == 1
