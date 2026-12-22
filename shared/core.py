"""Small shared transport and persistence helpers; services own their own data."""
import os
import sqlite3
from contextlib import contextmanager

import httpx
from fastapi import Header, HTTPException


def db_path(service: str) -> str:
    os.makedirs(os.getenv("DATA_DIR", "data"), exist_ok=True)
    return os.path.join(os.getenv("DATA_DIR", "data"), f"{service}.db")


@contextmanager
def connect(service: str):
    db = sqlite3.connect(db_path(service))
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
        db.commit()
    finally:
        db.close()


def require_internal(x_service_key: str = Header(default="")):
    if x_service_key != os.getenv("SERVICE_KEY", "local-dev-service-key"):
        raise HTTPException(403, "Internal service key required")


def service_call(service: str, path: str, method="GET", payload=None):
    url = os.getenv(f"{service.upper()}_URL", f"http://localhost:{PORTS[service]}")
    try:
        with httpx.Client(timeout=5) as client:
            response = client.request(method, f"{url}{path}", json=payload,
                headers={"X-Service-Key": os.getenv("SERVICE_KEY", "local-dev-service-key")})
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.json().get("detail", "Service rejected request")
        raise HTTPException(exc.response.status_code, detail)
    except httpx.RequestError:
        raise HTTPException(503, f"{service} service unavailable")


PORTS = {"auth": 8001, "bank": 8002, "exam": 8003, "grading": 8004,
         "notifications": 8005, "reports": 8006}


def current_user(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")
    url = os.getenv("AUTH_URL", "http://localhost:8001")
    try:
        response = httpx.get(f"{url}/verify", headers={"Authorization": authorization}, timeout=5)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        # Only a real 401 means a bad token; an auth fault must not sign users out.
        if exc.response.status_code == 401:
            raise HTTPException(401, "Invalid or expired token")
        raise HTTPException(503, "Authentication service unavailable")
    except httpx.RequestError:
        raise HTTPException(503, "Authentication service unavailable")


def instructor(user):
    if user["role"] != "instructor":
        raise HTTPException(403, "Instructor role required")


def utc_now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)
