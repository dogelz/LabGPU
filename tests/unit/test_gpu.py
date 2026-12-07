"""GPU routes, PostgreSQL constraints and audit transaction tests."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from starlette.middleware.sessions import SessionMiddleware

from app.core.web import install_error_handlers
from app.models import AuditLog, Booking, GPU, User
from app.routers.auth import ensure_csrf_token, require_admin, require_user
from app.routers.gpus import router
from app.schemas import GPUCreate
from app.services import gpu_service
from app.services.auth_service import Principal


JSON = {"Accept": "application/json"}
RESOURCE = {"name": "GPU-A", "hostname": "node-a", "model": "RTX 4090", "vram_gb": 24}


@pytest.fixture
def gpu_client(db_session, monkeypatch):
    user = User(username="gpu-test-admin", password_hash="unused", role="admin", is_active=True)
    db_session.add(user)
    db_session.flush()
    actor = Principal(user.id, user.username, "admin")
    sessions = sessionmaker(
        bind=db_session.connection(),
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    monkeypatch.setattr(gpu_service, "SessionLocal", sessions)
    app = FastAPI()
    app.add_middleware(SessionMiddleware, secret_key="labgpu-test-secret", session_cookie="labgpu_session")
    install_error_handlers(app)
    app.include_router(router)
    app.dependency_overrides[require_admin] = lambda: actor
    app.dependency_overrides[require_user] = lambda: actor

    @app.get("/_test/csrf", include_in_schema=False)
    def token_for_test(request: Request):
        return {"token": ensure_csrf_token(request)}

    with TestClient(app) as client:
        token = client.get("/_test/csrf").json()["token"]
        yield client, {**JSON, "X-CSRF-Token": token}, actor


def _events(db_session, target_id):
    return list(db_session.scalars(
        select(AuditLog).where(AuditLog.target_type == "gpu", AuditLog.target_id == target_id)
        .order_by(AuditLog.id)
    ))


def test_gpu_list_detail_and_html(gpu_client):
    client, headers, _ = gpu_client
    assert client.get("/gpus", headers=JSON).json() == {"data": []}
    rows = [
        client.post("/admin/gpus", json={**RESOURCE, "name": f"GPU-{status}", "status": status}, headers=headers)
        for status in ("active", "maintenance", "inactive")
    ]
    assert [r.status_code for r in rows] == [201, 201, 201]
    payloads = client.get("/gpus", headers=JSON).json()["data"]
    assert [gpu["status"] for gpu in payloads] == ["active", "maintenance", "inactive"]
    assert payloads[0]["created_at"].endswith("Z")
    for gpu in payloads:
        assert client.get(f"/gpus/{gpu['id']}", headers=JSON).json() == {"data": gpu}
    assert client.get("/gpus/2147483647", headers=JSON).status_code == 404
    assert "GPU-active" in client.get("/gpus").text
    assert "/bookings/new?" in client.get(f"/gpus/{payloads[0]['id']}").text
    assert "/bookings/new?" not in client.get(f"/gpus/{payloads[1]['id']}").text


def test_gpu_mutations_audit_and_preserve_booking(gpu_client, db_session):
    client, headers, actor = gpu_client
    created = client.post("/admin/gpus", json=RESOURCE, headers=headers)
    assert created.status_code == 201
    gpu_id = created.json()["data"]["id"]
    start_at = datetime.now(UTC) + timedelta(days=1)
    booking = Booking(
        user_id=actor.id, gpu_id=gpu_id, start_at=start_at,
        end_at=start_at + timedelta(hours=1), purpose="test booking", status="approved",
        reviewed_by=actor.id, reviewed_at=datetime.now(UTC),
    )
    db_session.add(booking)
    db_session.flush()
    updated = client.post(f"/admin/gpus/{gpu_id}", json={
        **RESOURCE, "model": "RTX 6000 Ada", "vram_gb": 48, "status": "maintenance",
    }, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["data"]["status"] == "maintenance"
    for _ in range(2):
        result = client.post(f"/admin/gpus/{gpu_id}/deactivate", headers=headers)
        assert result.status_code == 200
        assert result.json()["data"]["status"] == "inactive"
    events = _events(db_session, gpu_id)
    assert [event.action for event in events] == ["gpu.created", "gpu.updated", "gpu.deactivated"]
    assert events[-1].actor_id == actor.id
    assert events[-1].detail["old_status"] == "maintenance"
    assert events[-1].detail["new_status"] == "inactive"
    assert events[-1].detail["result"] == "success"
    assert db_session.get(Booking, booking.id).status == "approved"


def test_gpu_status_edit_uses_deactivation_event(gpu_client, db_session):
    client, headers, _ = gpu_client
    gpu_id = client.post("/admin/gpus", json=RESOURCE, headers=headers).json()["data"]["id"]
    response = client.post(f"/admin/gpus/{gpu_id}", json={**RESOURCE, "status": "inactive"}, headers=headers)
    assert response.status_code == 200
    assert [event.action for event in _events(db_session, gpu_id)] == ["gpu.created", "gpu.deactivated"]


@pytest.mark.parametrize("overrides", [
    {"status": "unknown"}, {"vram_gb": 0}, {"vram_gb": True},
    {"vram_gb": 2147483648}, {"hostname": "  "},
])
def test_gpu_rejects_invalid_fields(gpu_client, overrides):
    client, headers, _ = gpu_client
    response = client.post("/admin/gpus", json={**RESOURCE, **overrides}, headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_duplicate_gpu_rolls_back_and_other_resources_remain_usable(gpu_client, db_session):
    client, headers, _ = gpu_client
    gpu_id = client.post("/admin/gpus", json=RESOURCE, headers=headers).json()["data"]["id"]
    duplicate = client.post("/admin/gpus", json=RESOURCE, headers=headers)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "gpu_duplicate"
    too = client.post("/admin/gpus", json={**RESOURCE, "name": "GPU-B"}, headers=headers)
    assert too.status_code == 201
    update = client.post(
        f"/admin/gpus/{too.json()['data']['id']}", json={**RESOURCE, "status": "active"}, headers=headers,
    )
    assert update.status_code == 409
    assert len(_events(db_session, gpu_id)) == 1
    assert len(client.get("/gpus", headers=JSON).json()["data"]) == 2


def test_gpu_admin_csrf_and_html_forms(gpu_client):
    client, headers, _ = gpu_client
    assert client.get("/admin/gpus/new").status_code == 200
    failure = client.post("/admin/gpus", json=RESOURCE, headers=JSON)
    assert failure.status_code == 403
    assert failure.json()["error"]["code"] == "csrf_invalid"
    form = {**RESOURCE, "csrf_token": headers["X-CSRF-Token"]}
    response = client.post("/admin/gpus", data=form, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/admin/gpus"
    gpu_id = client.get("/admin/gpus", headers=JSON).json()["data"][0]["id"]
    assert client.get(f"/admin/gpus/{gpu_id}/edit").status_code == 200
    invalid = client.post(f"/admin/gpus/{gpu_id}", data={**form, "model": "retained", "vram_gb": 0})
    assert invalid.status_code == 422
    assert 'value="retained"' in invalid.text
    assert client.post(f"/admin/gpus/{gpu_id}", data={**form, "status": "maintenance"},
                       follow_redirects=False).status_code == 303
    assert client.post(f"/admin/gpus/{gpu_id}/deactivate", data=form,
                       follow_redirects=False).status_code == 303


def test_audit_failure_rolls_back_create_and_update(gpu_client, db_session, monkeypatch):
    _, _, actor = gpu_client
    existing = gpu_service.create_gpu(actor, GPUCreate.model_validate(RESOURCE))

    def fail_audit(*args, **kwargs):
        raise RuntimeError("audit write failed")

    monkeypatch.setattr(gpu_service, "record_event", fail_audit)
    with pytest.raises(RuntimeError, match="audit write failed"):
        gpu_service.create_gpu(actor, GPUCreate.model_validate({**RESOURCE, "name": "GPU-B"}))
    with pytest.raises(RuntimeError, match="audit write failed"):
        gpu_service.deactivate_gpu(actor, existing.id)
    db_session.expire_all()
    assert db_session.scalars(select(GPU.name)).all() == [RESOURCE["name"]]
    assert db_session.get(GPU, existing.id).status == "active"
    assert [event.action for event in _events(db_session, existing.id)] == ["gpu.created"]
