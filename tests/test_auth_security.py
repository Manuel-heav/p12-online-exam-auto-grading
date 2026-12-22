"""Sign-in limits, account privacy and authentication failure handling."""
from concurrent.futures import ThreadPoolExecutor

from fastapi import HTTPException
from fastapi.testclient import TestClient
import httpx
import pytest

from services import auth
from shared import core

EMAIL = "student@example.test"
PASSWORD = "password123"


@pytest.fixture
def clock(monkeypatch):
    now = {"value": 1_800_000_000.0}
    monkeypatch.setattr(auth.time, "time", lambda: now["value"])
    return now


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("TOKEN_SECRET", "test-token-secret")
    with TestClient(auth.app) as value:
        value.post("/register", json={"name": "Test Student", "email": EMAIL, "password": PASSWORD})
        yield value


def sign_in(client, password=PASSWORD, email=EMAIL):
    return client.post("/login", json={"email": email, "password": password})


def test_repeated_failures_are_limited_then_expire(clock, client):
    for _ in range(auth.LOGIN_ATTEMPT_LIMIT):
        assert sign_in(client, "wrongpassword").status_code == 401
    clock["value"] += 100
    # Changing case or spacing must not give an attacker a fresh allowance.
    blocked = sign_in(client, email=" STUDENT@example.test ")
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "200"
    assert "200 seconds" in blocked.json()["detail"]
    clock["value"] += 200
    assert sign_in(client).status_code == 200


def test_successful_sign_in_resets_the_count(clock, client):
    for _ in range(2):
        for _ in range(auth.LOGIN_ATTEMPT_LIMIT - 1):
            assert sign_in(client, "wrongpassword").status_code == 401
        assert sign_in(client).status_code == 200


def test_limit_does_not_affect_other_accounts_or_open_sessions(clock, client):
    token = sign_in(client).json()["access_token"]
    for _ in range(auth.LOGIN_ATTEMPT_LIMIT + 1):
        sign_in(client, "wrongpassword")
    assert sign_in(client).status_code == 429
    assert client.get("/verify", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    client.post("/register", json={"name": "Second Student", "email": "second@example.test", "password": PASSWORD})
    assert sign_in(client, email="second@example.test").status_code == 200


def test_unknown_email_behaves_like_a_wrong_password(monkeypatch, clock, client):
    hashed = []
    original = auth.hash_password
    monkeypatch.setattr(auth, "hash_password", lambda *args: hashed.append(args) or original(*args))
    for _ in range(auth.LOGIN_ATTEMPT_LIMIT):
        known = sign_in(client, "wrongpassword")
        unknown = sign_in(client, "wrongpassword", "nobody@example.test")
        assert (known.status_code, known.json()) == (unknown.status_code, unknown.json())
    assert len(hashed) == 2 * auth.LOGIN_ATTEMPT_LIMIT
    assert sign_in(client, "wrongpassword").status_code == 429
    assert sign_in(client, "wrongpassword", "nobody@example.test").status_code == 429


def test_parallel_guesses_cannot_exceed_the_limit(clock, client):
    with ThreadPoolExecutor(max_workers=12) as pool:
        codes = list(pool.map(lambda _: sign_in(client, "wrongpassword").status_code, range(12)))
    assert codes.count(401) == auth.LOGIN_ATTEMPT_LIMIT
    assert codes.count(429) == 12 - auth.LOGIN_ATTEMPT_LIMIT


def test_oversized_email_is_rejected(client):
    assert sign_in(client, email="a" * 250 + "@example.test").status_code == 422


@pytest.mark.parametrize(("auth_status", "expected"), [(401, 401), (500, 503), (502, 503)])
def test_auth_fault_is_not_reported_as_an_expired_session(monkeypatch, auth_status, expected):
    request = httpx.Request("GET", "http://auth/verify")
    monkeypatch.setattr(core.httpx, "get", lambda *_, **__: httpx.Response(auth_status, request=request))
    with pytest.raises(HTTPException) as error:
        core.current_user("Bearer token")
    assert error.value.status_code == expected
