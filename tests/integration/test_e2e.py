"""End-to-end HTTP checks using the final routers and PostgreSQL services."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db import session as database
from app.models import GPU, User
from app.services import auth_service, booking_service, gpu_service


JSON = {"Accept": "application/json"}
PASSWORD = "labgpu-e2e-synthetic-password"


@pytest.fixture(scope="module")
def password_hash():
    return auth_service.hash_password(PASSWORD)


@pytest.fixture
def scenario(db_session, monkeypatch, password_hash):
    monkeypatch.setenv("SESSION_SECRET", "labgpu-e2e-synthetic-session-secret")
    monkeypatch.setenv("SESSION_SECURE", "false")
    from app import main

    gpu = GPU(name="e2e-gpu", hostname="e2e-host", model="synthetic", vram_gb=24, status="active")
    admin = User(username="e2e-admin", password_hash=password_hash, role="admin")
    db_session.add_all([
        gpu, admin,
        User(username="e2e-owner", password_hash=password_hash, role="user"),
        User(username="e2e-other", password_hash=password_hash, role="user"),
    ])
    db_session.flush()

    # Services use their own sessions and commit into savepoints. The fixture rolls back the outer transaction.
    sessions = sessionmaker(
        bind=db_session.connection(), expire_on_commit=False, join_transaction_mode="create_savepoint",
    )
    for module in (database, auth_service, booking_service, gpu_service):
        monkeypatch.setattr(module, "SessionLocal", sessions, raising=False)
    monkeypatch.setattr(main, "engine", db_session.get_bind().engine)

    start = datetime.now(UTC).replace(microsecond=0) + timedelta(days=1)
    payload = {
        "gpu_id": gpu.id, "start_at": start.isoformat(),
        "end_at": (start + timedelta(hours=1)).isoformat(), "purpose": "合成端到端预约",
    }
    app = main.create_app()
    with TestClient(app) as owner, TestClient(app) as manager, TestClient(app) as other:
        yield owner, manager, other, payload, admin.id


def login(client, username):
    initial = client.get("/login", headers=JSON)
    assert initial.status_code == 200, initial.text
    csrf = initial.json()["data"]["csrf_token"]
    result = client.post(
        "/login", headers={**JSON, "X-CSRF-Token": csrf},
        json={"username": username, "password": PASSWORD},
    )
    assert result.status_code == 200, result.text
    return {**JSON, "X-CSRF-Token": result.json()["data"]["csrf_token"]}


def create_booking(client, headers, payload):
    response = client.post("/bookings", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    booking = response.json()["data"]
    assert booking["status"] == "pending"
    return booking["id"]


def test_login_list_book_approve_and_audit(scenario):
    owner, manager, other, payload, admin_id = scenario
    assert owner.get("/healthz").json() == {"data": {"status": "ok"}}
    assert owner.get("/", follow_redirects=False).headers["location"] == "/login"
    owner_headers = login(owner, "e2e-owner")
    manager_headers = login(manager, "e2e-admin")
    other_headers = login(other, "e2e-other")
    assert owner.get("/", follow_redirects=False).headers["location"] == "/gpus"
    resources = owner.get("/gpus", headers=JSON)
    assert resources.status_code == 200, resources.text
    assert payload["gpu_id"] in {gpu["id"] for gpu in resources.json()["data"]}
    booking_id = create_booking(owner, owner_headers, payload)
    assert other.get(f"/bookings/{booking_id}", headers=other_headers).status_code == 404
    pending = manager.get("/admin/bookings", headers=JSON)
    assert pending.status_code == 200, pending.text
    assert booking_id in {booking["id"] for booking in pending.json()["data"]}

    booking_url = f"/admin/bookings/{booking_id}"
    assert owner.post(booking_url + "/approve", headers=owner_headers).status_code == 403
    no_token = manager.post(booking_url + "/approve", headers=JSON)
    assert no_token.status_code == 403 and no_token.json()["error"]["code"] == "csrf_invalid"
    approved = manager.post(
        booking_url + "/approve", headers=manager_headers, json={"decision_reason": "准许本次预约"},
    )
    assert approved.status_code == 200, approved.text
    assert manager.post(booking_url + "/approve", headers=manager_headers, json={}).status_code == 409
    booking = owner.get(f"/bookings/{booking_id}", headers=JSON).json()["data"]
    assert booking["status"] == "approved"
    assert booking["reviewed_by"] == admin_id and booking["reviewed_at"]
    assert booking["decision_reason"] == "准许本次预约"

    audit_url = f"/admin/audit-logs?action=booking.approved&target_type=booking&target_id={booking_id}"
    events = manager.get(audit_url, headers=JSON)
    assert events.status_code == 200, events.text
    event, = events.json()["data"]
    assert event["actor_id"] == admin_id and event["detail"]["result"] == "success"
    assert owner.get(audit_url, headers=JSON).status_code == 403


def test_admin_cancel_preserves_approval_and_user_can_rebook(scenario):
    owner, manager, _, payload, _ = scenario
    owner_headers = login(owner, "e2e-owner")
    manager_headers = login(manager, "e2e-admin")
    booking_id = create_booking(owner, owner_headers, payload)
    approval = manager.post(
        f"/admin/bookings/{booking_id}/approve", headers=manager_headers,
        json={"decision_reason": "首次审批"},
    )
    assert approval.status_code == 200, approval.text
    before = approval.json()["data"]

    cancel_url = f"/admin/bookings/{booking_id}/cancel"
    assert manager.post(cancel_url, headers=manager_headers, json={}).status_code == 422
    cancelled = manager.post(cancel_url, headers=manager_headers, json={"decision_reason": "联系用户后取消"})
    assert cancelled.status_code == 200, cancelled.text
    after = cancelled.json()["data"]
    assert after["status"] == "cancelled"
    for field in ("reviewed_by", "reviewed_at", "decision_reason"):
        assert after[field] == before[field]

    replacement = create_booking(owner, owner_headers, payload)
    result = owner.post(f"/bookings/{replacement}/cancel", headers=owner_headers, json={})
    assert result.status_code == 200, result.text
    assert result.json()["data"]["status"] == "cancelled"
    assert create_booking(owner, owner_headers, payload) not in {booking_id, replacement}
