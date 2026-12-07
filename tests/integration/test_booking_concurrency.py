"""Real PostgreSQL contention through independent clients and transactions."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from importlib.util import find_spec
from queue import Queue
from threading import Barrier, Event
from time import monotonic, sleep
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, text
from sqlalchemy.orm import sessionmaker
from starlette.middleware.sessions import SessionMiddleware

from app.core.web import AppError, install_error_handlers
from app.models import GPU, AuditLog, Booking, User
from app.routers import auth, bookings, gpus
from app.schemas import GPUUpdate
from app.services import auth_service, booking_service, gpu_service
from app.services.auth_service import Principal


JSON = {"Accept": "application/json"}
PASSWORD = "labgpu-synthetic-concurrency-test"


@pytest.fixture(scope="module")
def password_hash():
    return auth_service.hash_password(PASSWORD)


@pytest.fixture
def scenario(test_engine, monkeypatch, password_hash):
    sessions = sessionmaker(bind=test_engine, expire_on_commit=False)
    tag = uuid4().hex
    with sessions.begin() as db:
        resources = [
            GPU(name=name, hostname=tag, model="synthetic", vram_gb=24)
            for name in ("gpu-a", "gpu-b")
        ]
        accounts = [
            User(username=f"{tag}-{index}", password_hash=password_hash, role="user")
            for index in range(20)
        ]
        admin = User(username=f"{tag}-admin", password_hash=password_hash, role="admin")
        db.add_all([*resources, *accounts, admin])
    actor_ids = [account.id for account in [*accounts, admin]]
    gpu_ids = [gpu.id for gpu in resources]
    for module in (auth_service, booking_service, gpu_service):
        monkeypatch.setattr(module, "SessionLocal", sessions)
    try:
        yield sessions, accounts, admin, gpu_ids
    finally:
        with sessions.begin() as db:
            db.execute(delete(AuditLog).where(AuditLog.actor_id.in_(actor_ids)))
            db.execute(delete(Booking).where(Booking.gpu_id.in_(gpu_ids)))
            db.execute(delete(GPU).where(GPU.id.in_(gpu_ids)))
            db.execute(delete(User).where(User.id.in_(actor_ids)))


@pytest.fixture
def booking_app(monkeypatch):
    secret = "synthetic-booking-test-secret"
    if find_spec("app.main") is not None:
        monkeypatch.setenv("SESSION_SECRET", secret)
        monkeypatch.setenv("SESSION_SECURE", "false")
        from app.main import create_app

        return create_app()
    app = FastAPI()
    app.add_middleware(SessionMiddleware, secret_key=secret, session_cookie="labgpu_session")
    install_error_handlers(app)
    for module in (auth, gpus, bookings):
        app.include_router(module.router)
    return app


def _login(client, username):
    initial = client.get("/login", headers=JSON)
    assert initial.status_code == 200, initial.text
    csrf = initial.json()["data"]["csrf_token"]
    response = client.post(
        "/login", headers={**JSON, "X-CSRF-Token": csrf},
        json={"username": username, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return {**JSON, "X-CSRF-Token": response.json()["data"]["csrf_token"]}


def _fields(gpu_id):
    start = datetime.now(UTC).replace(microsecond=0) + timedelta(days=1)
    return {
        "gpu_id": gpu_id, "start_at": start, "end_at": start + timedelta(hours=1),
        "purpose": "合成预约 <GPU>",
    }


def _payload(fields):
    return {
        **fields, "start_at": fields["start_at"].isoformat(), "end_at": fields["end_at"].isoformat(),
    }


def _principal(user):
    return Principal(user.id, user.username, user.role)


def test_twenty_users_one_booking_and_one_audit_row(booking_app, scenario):
    sessions, accounts, _, (gpu_id, _) = scenario
    payload = _payload(_fields(gpu_id))
    barrier = Barrier(21)

    def submit(client, headers):
        barrier.wait(timeout=15)
        return client.post("/bookings", headers=headers, json=payload)

    with ExitStack() as stack, ThreadPoolExecutor(max_workers=20) as executor:
        clients = [stack.enter_context(TestClient(booking_app)) for _ in accounts]
        headers = [_login(client, user.username) for client, user in zip(clients, accounts)]
        pending = [executor.submit(submit, client, header) for client, header in zip(clients, headers)]
        barrier.wait(timeout=15)
        responses = [result.result(timeout=30) for result in pending]

    counts = Counter(response.status_code for response in responses)
    assert counts == {201: 1, 409: 19}, [(response.status_code, response.text) for response in responses]
    assert {
        response.json()["error"]["code"] for response in responses if response.status_code == 409
    } == {"booking_conflict"}
    created, = [response.json()["data"] for response in responses if response.status_code == 201]
    with sessions() as db:
        saved = db.scalars(select(Booking).where(Booking.gpu_id == gpu_id)).one()
        audit = db.scalars(select(AuditLog).where(
            AuditLog.target_type == "booking", AuditLog.target_id == saved.id,
        )).one()
        assert saved.id == created["id"] and saved.status == "pending"
        assert (audit.action, audit.actor_id) == ("booking.created", saved.user_id)
    print(f"NFR-01: {counts[201]} HTTP 201, {counts[409]} HTTP 409 booking_conflict; 1 booking, 1 audit row")


def test_booking_html_json_ownership_and_availability(booking_app, scenario):
    _, accounts, _, (gpu_id, another_gpu) = scenario
    fields = _fields(gpu_id)
    payload = _payload(fields)
    with TestClient(booking_app) as owner, TestClient(booking_app) as stranger:
        assert owner.get("/bookings", headers=JSON).status_code == 401
        headers = _login(owner, accounts[0].username)
        other_headers = _login(stranger, accounts[1].username)
        form = owner.get(f"/bookings/new?gpu_id={gpu_id}")
        assert form.status_code == 200 and f'value="{gpu_id}" selected' in form.text
        assert owner.post("/bookings", headers=JSON, json=payload).status_code == 403
        response = owner.post(
            "/bookings",
            data={**payload, "csrf_token": headers["X-CSRF-Token"]},
            follow_redirects=False,
        )
        assert response.status_code == 303, response.text
        url = response.headers["location"]
        details = owner.get(url)
        assert "合成预约 &lt;GPU&gt;" in details.text
        data = owner.get(url, headers=JSON).json()["data"]
        assert data["start_at"].endswith("Z")
        assert owner.get("/bookings", headers=JSON).json()["data"] == [data]
        assert stranger.get("/bookings", headers=JSON).json()["data"] == []
        assert stranger.get(url, headers=JSON).status_code == 404
        assert stranger.post(url + "/cancel", headers=other_headers, json={}).status_code == 404

        availability = f"/gpus/{gpu_id}/availability"
        query = {
            "start_at": (fields["start_at"] + timedelta(minutes=30)).isoformat(),
            "end_at": (fields["end_at"] + timedelta(minutes=30)).isoformat(),
        }
        response = owner.get(availability, params=query, headers=JSON)
        assert response.status_code == 200, response.text
        assert response.json()["data"] == [{"start_at": data["start_at"], "end_at": data["end_at"]}]
        assert owner.get(availability, params=query).status_code == 200
        assert owner.get(availability, params=query | {"start_at": "2027-01-01T12:00"}, headers=JSON).status_code == 422
        assert owner.get("/gpus/2147483647/availability", params=query, headers=JSON).status_code == 404

        assert owner.post("/bookings", headers=headers, json=payload | {"gpu_id": another_gpu}).status_code == 201
        adjacent = _payload(fields | {
            "start_at": fields["end_at"], "end_at": fields["end_at"] + timedelta(hours=1),
        })
        assert owner.post("/bookings", headers=headers, json=adjacent).status_code == 201
        assert owner.post(url + "/cancel", headers=headers, json={}).json()["data"]["status"] == "cancelled"
        assert owner.post(url + "/cancel", headers=headers, json={}).json()["error"]["code"] == "invalid_transition"
        assert owner.post("/bookings", headers=headers, json=payload).status_code == 201


def _race(sessions, monkeypatch, audit_module, first, second):
    at_audit, release = Event(), Event()
    contenders = Queue()
    real_record = audit_module.record_event
    real_lock = booking_service._locked_gpu

    def hold_commit(db, **event_data):
        real_record(db, **event_data)
        at_audit.set()
        assert release.wait(timeout=15), "timed out holding the GPU row lock"

    def report_pid(db, gpu_id):
        if at_audit.is_set():
            contenders.put(db.scalar(text("SELECT pg_backend_pid()")))
        return real_lock(db, gpu_id)

    monkeypatch.setattr(audit_module, "record_event", hold_commit)
    monkeypatch.setattr(booking_service, "_locked_gpu", report_pid)
    with ThreadPoolExecutor(max_workers=2) as executor:
        winner = executor.submit(first)
        try:
            assert at_audit.wait(timeout=10), "first transaction did not acquire the GPU lock"
            challenger = executor.submit(second)
            pid = contenders.get(timeout=10)
            deadline = monotonic() + 5
            with sessions() as probe:
                while not probe.scalar(text("SELECT cardinality(pg_blocking_pids(:pid))"), {"pid": pid}):
                    assert monotonic() < deadline, "PostgreSQL did not report a blocked transaction"
                    sleep(0.025)
        finally:
            release.set()
        winner.result(timeout=20)
        with pytest.raises(AppError) as error:
            challenger.result(timeout=20)
    return error.value


def test_cancellation_and_approval_serialize(scenario, monkeypatch):
    sessions, accounts, admin, (gpu_id, _) = scenario
    owner = _principal(accounts[0])
    booking = booking_service.create_booking(actor=owner, **_fields(gpu_id))
    error = _race(
        sessions, monkeypatch, booking_service,
        lambda: booking_service.transition_booking(booking.id, actor=owner, target_status="cancelled"),
        lambda: booking_service.transition_booking(
            booking.id, actor=_principal(admin), mode="admin", target_status="approved",
        ),
    )
    assert (error.status_code, error.code) == (409, "invalid_transition")
    with sessions() as db:
        saved = db.get(Booking, booking.id)
        assert saved.status == "cancelled" and saved.reviewed_by is None
        actions = db.scalars(select(AuditLog.action).where(
            AuditLog.target_type == "booking", AuditLog.target_id == booking.id,
        )).all()
        assert Counter(actions) == {"booking.created": 1, "booking.cancelled": 1}


def test_maintenance_and_booking_share_the_gpu_lock(scenario, monkeypatch):
    sessions, accounts, admin, (gpu_id, _) = scenario
    maintenance = GPUUpdate(
        name="gpu-a", hostname=accounts[0].username.rsplit("-", 1)[0],
        model="synthetic", vram_gb=24, status="maintenance",
    )
    error = _race(
        sessions, monkeypatch, gpu_service,
        lambda: gpu_service.update_gpu(_principal(admin), gpu_id, maintenance),
        lambda: booking_service.create_booking(actor=_principal(accounts[0]), **_fields(gpu_id)),
    )
    assert (error.status_code, error.code) == (409, "gpu_unavailable")
    with sessions() as db:
        assert db.get(GPU, gpu_id).status == "maintenance"
        assert db.scalars(select(Booking).where(Booking.gpu_id == gpu_id)).first() is None


def test_audit_failure_rolls_back_create_and_transition_then_can_retry(scenario, monkeypatch):
    sessions, accounts, admin, (gpu_id, _) = scenario
    owner, manager = _principal(accounts[0]), _principal(admin)
    fields = _fields(gpu_id)
    real_record = booking_service.record_event

    def fail_after_flush(db, **event_data):
        real_record(db, **event_data)
        db.flush()
        raise RuntimeError("synthetic audit failure")

    with monkeypatch.context() as patch:
        patch.setattr(booking_service, "record_event", fail_after_flush)
        with pytest.raises(RuntimeError, match="synthetic audit failure"):
            booking_service.create_booking(actor=owner, **fields)
    with sessions() as db:
        assert db.scalars(select(Booking).where(Booking.gpu_id == gpu_id)).first() is None
        assert db.scalars(select(AuditLog).where(AuditLog.actor_id == owner.id)).first() is None

    booking = booking_service.create_booking(actor=owner, **fields)
    with monkeypatch.context() as patch:
        patch.setattr(booking_service, "record_event", fail_after_flush)
        with pytest.raises(RuntimeError, match="synthetic audit failure"):
            booking_service.transition_booking(
                booking.id, actor=manager, target_status="approved", mode="admin",
            )
    with sessions() as db:
        saved = db.get(Booking, booking.id)
        assert saved.status == "pending" and saved.reviewed_by is None
        assert db.scalars(select(AuditLog).where(AuditLog.actor_id == manager.id)).first() is None
    assert booking_service.transition_booking(
        booking.id, actor=manager, target_status="approved", mode="admin",
    ).status == "approved"
