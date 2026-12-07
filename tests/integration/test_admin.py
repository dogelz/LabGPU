"""Contract tests for the C2 administrator routers."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.core.web import AppError, install_error_handlers
from app.db.session import get_db
from app.models import AuditLog, User
from app.routers import admin, audit
from app.routers.auth import require_admin, require_csrf
from app.services.auth_service import Principal


def json_as(role="admin", *, csrf=False):
    headers = {"Accept": "application/json", "X-Test-Role": role}
    if csrf:
        headers["X-CSRF-Token"] = "test-token"
    return headers


@pytest.fixture
def admin_app():
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(admin.router)
    app.include_router(audit.router)

    def test_admin(request: Request) -> Principal:
        role = request.headers.get("X-Test-Role")
        if role is None:
            raise AppError(401, "authentication_required", "请先登录。")
        if role != "admin":
            raise AppError(403, "forbidden", "仅限管理员。")
        request.scope["session"] = {"csrf_token": "test-token"}
        return Principal(id=7, username="test-admin", role="admin")

    async def test_csrf(request: Request) -> None:
        token = request.headers.get("X-CSRF-Token")
        if request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
            token = (await request.form()).get("csrf_token")
        if not token or token != request.session.get("csrf_token"):
            raise AppError(403, "csrf_invalid", "请求令牌无效。")

    app.dependency_overrides[require_admin] = test_admin
    app.dependency_overrides[require_csrf] = test_csrf
    return app


@pytest.fixture
def booking_data():
    start_at = datetime(2027, 1, 1, 2, tzinfo=UTC)
    return {
        "id": 3,
        "user_id": 8,
        "gpu_id": 5,
        "start_at": start_at,
        "end_at": start_at + timedelta(hours=1),
        "purpose": "测试 <标签>",
        "status": "pending",
        "created_at": start_at - timedelta(days=1),
        "reviewed_by": None,
        "reviewed_at": None,
        "decision_reason": None,
    }


def test_booking_queries_and_detail(admin_app, monkeypatch, booking_data):
    def list_bookings(*, status):
        return [booking_data] if status == "pending" else []

    monkeypatch.setattr(admin, "list_admin_bookings", list_bookings)
    monkeypatch.setattr(admin, "get_admin_booking", lambda booking_id: booking_data if booking_id == 3 else None)
    with TestClient(admin_app) as client:
        denied = client.get("/admin/bookings", headers=json_as("user"))
        assert denied.status_code == 403
        response = client.get("/admin/bookings", headers=json_as())
        assert response.json()["data"][0]["start_at"] == "2027-01-01T02:00:00Z"
        approved = client.get("/admin/bookings?status=approved", headers=json_as())
        assert approved.json() == {"data": []}
        details = client.get("/admin/bookings/3", headers={"X-Test-Role": "admin"})
        assert details.status_code == 200
        assert "&lt;标签&gt;" in details.text
        assert "2027-01-01 10:00" in details.text
        assert 'name="csrf_token" value="test-token"' in details.text
        assert '/admin/bookings/3/approve' in details.text
        missing = client.get("/admin/bookings/99", headers=json_as())
        assert missing.status_code == 404 and missing.json()["error"]["code"] == "not_found"


def test_booking_actions_use_admin_service(admin_app, monkeypatch, booking_data):
    calls = []

    def transition(booking_id, *, actor, target_status, reason, mode):
        assert booking_id == 3 and actor.id == 7 and mode == "admin"
        calls.append((target_status, reason))
        if target_status == "rejected":
            raise AppError(409, "invalid_transition", "该预约已处理。")
        return {**booking_data, "status": target_status}

    monkeypatch.setattr(admin, "transition_booking", transition)
    with TestClient(admin_app) as client:
        endpoint = "/admin/bookings/3"
        denied = client.post(endpoint + "/approve", headers=json_as("user"))
        assert denied.status_code == 403 and denied.json()["error"]["code"] == "forbidden"
        invalid_csrf = client.post(endpoint + "/approve", headers=json_as())
        assert invalid_csrf.status_code == 403 and invalid_csrf.json()["error"]["code"] == "csrf_invalid"
        for action in ("reject", "cancel"):
            missing_reason = client.post(
                endpoint + f"/{action}", headers=json_as(csrf=True), json={"decision_reason": "  "},
            )
            assert missing_reason.status_code == 422
        assert calls == []
        approved = client.post(
            endpoint + "/approve", headers={"X-Test-Role": "admin"},
            data={"decision_reason": "", "csrf_token": "test-token"}, follow_redirects=False,
        )
        assert (approved.status_code, approved.headers["location"]) == (303, endpoint)
        cancelled = client.post(
            endpoint + "/cancel", headers=json_as(csrf=True), json={"decision_reason": "  临时维护  "},
        )
        assert cancelled.json()["data"]["status"] == "cancelled"
        assert calls == [("approved", None), ("cancelled", "临时维护")]
        conflict = client.post(
            endpoint + "/reject", headers=json_as(csrf=True), json={"decision_reason": "已取消"},
        )
        assert conflict.status_code == 409 and conflict.json()["error"]["code"] == "invalid_transition"


def test_audit_filters_pagination_and_redaction(admin_app, db_session):
    admin_app.dependency_overrides[get_db] = lambda: db_session
    user = User(username="audit-admin", password_hash="synthetic", role="admin")
    db_session.add(user)
    db_session.flush()
    db_session.add_all([
        AuditLog(
            actor_id=user.id, action="gpu.created", target_type="gpu", target_id=4,
            detail={"result": "success"},
        ),
        AuditLog(
            actor_id=user.id, action="booking.cancelled", target_type="booking", target_id=3,
            detail={"result": "success", "context": {"csrf_token": "never-visible", "reason": "合成数据"}},
        ),
    ])
    db_session.flush()
    with TestClient(admin_app) as client:
        denied = client.get("/admin/audit-logs", headers=json_as("user"))
        assert denied.status_code == 403
        first = client.get("/admin/audit-logs?limit=1", headers=json_as()).json()["data"]
        second = client.get("/admin/audit-logs?limit=1&offset=1", headers=json_as()).json()["data"]
        assert first[0]["action"] == "booking.cancelled" and second[0]["action"] == "gpu.created"
        found = client.get("/admin/audit-logs?target_type=booking&target_id=3", headers=json_as())
        assert len(found.json()["data"]) == 1
        assert found.json()["data"][0]["detail"]["context"] == {"reason": "合成数据"}
        assert client.get("/admin/audit-logs?limit=101", headers=json_as()).status_code == 422
        page = client.get(
            "/admin/audit-logs?action=&target_type=&target_id=&limit=1",
            headers={"X-Test-Role": "admin"},
        )
        assert page.status_code == 200
        assert "audit-admin" in page.text and "下一页" in page.text
        assert "never-visible" not in page.text
