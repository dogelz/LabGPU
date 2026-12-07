"""HTTP tests for login, logout, permission checks and CSRF."""

import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from starlette.middleware.sessions import SessionMiddleware

from app.core.web import install_error_handlers
from app.models import User
from app.routers.auth import router as auth_router
from app.routers.gpus import router as gpu_router
from app.services import auth_service, gpu_service


JSON = {"Accept": "application/json"}
PASSWORD = "labgpu-auth-test-password"


@pytest.fixture(scope="module")
def password_hash():
    return auth_service.hash_password(PASSWORD)


@pytest.fixture
def client(db_session, monkeypatch, password_hash):
    db_session.add_all([
        User(username="A-user", password_hash=password_hash, role="user", is_active=True),
        User(username="A-admin", password_hash=password_hash, role="admin", is_active=True),
        User(username="A-inactive", password_hash=password_hash, role="admin", is_active=False),
    ])
    db_session.flush()
    sessions = sessionmaker(
        bind=db_session.connection(),
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    monkeypatch.setattr(auth_service, "SessionLocal", sessions)
    monkeypatch.setattr(gpu_service, "SessionLocal", sessions)
    app = FastAPI()
    app.add_middleware(SessionMiddleware, secret_key="labgpu-test-secret", session_cookie="labgpu_session")
    install_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(gpu_router)
    with TestClient(app) as test_client:
        yield test_client


def _start(client):
    response = client.get("/login", headers=JSON)
    assert response.status_code == 200
    assert "httponly" in response.headers["set-cookie"].lower()
    assert "samesite=lax" in response.headers["set-cookie"].lower()
    return response.json()["data"]["csrf_token"]


def _login(client, username, token, password=PASSWORD):
    return client.post(
        "/login",
        headers={**JSON, "X-CSRF-Token": token},
        json={"username": username, "password": password},
    )


def test_password_verification_rejects_bad_password_and_hash(password_hash):
    assert password_hash.startswith("$argon2id$")
    assert auth_service.verify_password(PASSWORD, password_hash)
    assert not auth_service.verify_password("wrong", password_hash)
    assert not auth_service.verify_password(PASSWORD, "malformed")


def test_login_rotates_token_and_logout_clears_session(client):
    original = _start(client)
    response = _login(client, " A-user ", original)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["user"] == {"id": data["user"]["id"], "username": "A-user", "role": "user"}
    assert data["csrf_token"] != original
    assert client.get("/gpus", headers=JSON).status_code == 200
    for headers in (JSON, {**JSON, "X-CSRF-Token": original}):
        failure = client.post("/logout", headers=headers)
        assert failure.status_code == 403
        assert failure.json()["error"]["code"] == "csrf_invalid"
    logout = client.post("/logout", headers={**JSON, "X-CSRF-Token": data["csrf_token"]})
    assert logout.status_code == 200
    assert logout.json() == {"data": None}
    assert client.get("/gpus", headers=JSON).status_code == 401


@pytest.mark.parametrize("username,password", [
    ("A-user", "wrong"),
    ("a-user", PASSWORD),
    ("A-inactive", PASSWORD),
])
def test_credentials_fail_uniformly(client, username, password):
    response = _login(client, username, _start(client), password=password)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    assert client.get("/gpus", headers=JSON).status_code == 401


def test_login_requires_matching_csrf(client):
    _start(client)
    response = client.post("/login", headers=JSON, json={"username": "A-user", "password": PASSWORD})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_invalid"
    failure = _login(client, "A-user", "invalid")
    assert failure.status_code == 403
    assert failure.json()["error"]["code"] == "csrf_invalid"


def test_html_redirects_and_does_not_echo_password(client):
    gate = client.get("/gpus", follow_redirects=False)
    assert gate.status_code == 303
    assert gate.headers["location"] == "/login"
    login_html = client.get("/login")
    token = re.search(r'name="csrf_token" value="([^"]+)"', login_html.text).group(1)
    failed = client.post("/login", data={
        "username": "A-user", "password": "sentinel-wrong-password", "csrf_token": token,
    })
    assert failed.status_code == 401
    assert "sentinel-wrong-password" not in failed.text
    login = client.post("/login", data={
        "username": "A-user", "password": PASSWORD, "csrf_token": token,
    }, follow_redirects=False)
    assert login.status_code == 303
    assert login.headers["location"] == "/gpus"
    gpu_html = client.get("/gpus")
    current = re.search(r'name="csrf_token" value="([^"]+)"', gpu_html.text).group(1)
    logout = client.post("/logout", data={"csrf_token": current}, follow_redirects=False)
    assert logout.status_code == 303
    assert logout.headers["location"] == "/login"


@pytest.mark.parametrize("method,url", [
    ("GET", "/admin/gpus"),
    ("GET", "/admin/gpus/new"),
    ("GET", "/admin/gpus/1/edit"),
    ("POST", "/admin/gpus"),
    ("POST", "/admin/gpus/1"),
    ("POST", "/admin/gpus/1/deactivate"),
])
def test_ordinary_user_is_denied_before_csrf_or_business(client, method, url):
    assert _login(client, "A-user", _start(client)).status_code == 200
    response = client.request(method, url, headers=JSON)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_role_and_active_status_are_reloaded(client, db_session):
    login = _login(client, "A-admin", _start(client))
    assert login.status_code == 200
    assert client.get("/admin/gpus", headers=JSON).status_code == 200
    user = db_session.get(User, login.json()["data"]["user"]["id"])
    user.role = "user"
    db_session.flush()
    assert client.get("/admin/gpus", headers=JSON).status_code == 403
    user.is_active = False
    db_session.flush()
    assert client.get("/gpus", headers=JSON).status_code == 401
