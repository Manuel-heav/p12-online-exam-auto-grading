"""Authentication component: registration, login, signed tokens and role verification."""
import base64
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import time

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, EmailStr, Field

from shared.core import connect

app = FastAPI(title="P12 Authentication", version="1.0.0")

LOGIN_ATTEMPT_LIMIT = 5
LOGIN_WINDOW_SECONDS = 300
UNKNOWN_USER_SALT = "00" * 16


class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=8)


class Register(Credentials):
    name: str = Field(min_length=2, max_length=80)


def setup():
    with connect("auth") as db:
        db.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('student','instructor')))")
        db.execute("CREATE TABLE IF NOT EXISTS login_attempts (id INTEGER PRIMARY KEY, email TEXT NOT NULL, attempted_at REAL NOT NULL)")
        email = os.getenv("DEMO_INSTRUCTOR_EMAIL", "instructor@example.test").lower()
        if not db.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            salt, digest = hash_password(os.getenv("DEMO_INSTRUCTOR_PASSWORD", "Teacher123!"))
            db.execute("INSERT INTO users(name,email,salt,password_hash,role) VALUES(?,?,?,?,?)",
                       ("Demo Instructor", email, salt, digest, "instructor"))


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 260000)
    return salt, digest.hex()


def sign(payload):
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).rstrip(b"=")
    signature = hmac.new(os.getenv("TOKEN_SECRET", "local-dev-token-secret").encode(), raw, hashlib.sha256).digest()
    return raw.decode() + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode()


def verify(token):
    try:
        raw, supplied = token.split(".")
        expected = hmac.new(os.getenv("TOKEN_SECRET", "local-dev-token-secret").encode(), raw.encode(), hashlib.sha256).digest()
        actual = base64.urlsafe_b64decode(supplied + "=" * (-len(supplied) % 4))
        if not hmac.compare_digest(expected, actual):
            raise ValueError()
        payload = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
        if payload["exp"] < time.time():
            raise ValueError()
        return payload
    except (ValueError, KeyError, TypeError):
        raise HTTPException(401, "Invalid or expired token")


@app.on_event("startup")
def startup():
    setup()


def validate_registration(data: Register):
    name = " ".join(data.name.split())
    email = data.email.strip().lower()
    if len(name) < 2:
        raise HTTPException(422, "Enter a full name")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(422, "Enter a valid email address")
    if len(data.password) > 128:
        raise HTTPException(422, "Password must be at most 128 characters")
    return name, email


@app.post("/register", status_code=201)
def register(data: Register):
    name, email = validate_registration(data)
    salt, digest = hash_password(data.password)
    with connect("auth") as db:
        try:
            cursor = db.execute("INSERT INTO users(name,email,salt,password_hash,role) VALUES(?,?,?,?,?)",
                                (name, email, salt, digest, "student"))
        except Exception as exc:
            if "UNIQUE" in str(exc):
                raise HTTPException(409, "Email already registered")
            raise
        return {"id": cursor.lastrowid, "email": email, "role": "student"}


def reserve_login_attempt(email):
    """Count this attempt before checking the password, or reject it with 429."""
    now = time.time()
    with connect("auth") as db:
        # Take the write lock first so parallel requests cannot all pass the count.
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM login_attempts WHERE attempted_at <= ?", (now - LOGIN_WINDOW_SECONDS,))
        recent = db.execute("SELECT attempted_at FROM login_attempts WHERE email=? ORDER BY attempted_at",
                            (email,)).fetchall()
        if len(recent) < LOGIN_ATTEMPT_LIMIT:
            db.execute("INSERT INTO login_attempts(email,attempted_at) VALUES(?,?)", (email, now))
            return
    wait = max(1, math.ceil(recent[0]["attempted_at"] + LOGIN_WINDOW_SECONDS - now))
    raise HTTPException(429, f"Too many failed sign-in attempts. Try again in {wait} seconds.",
                        headers={"Retry-After": str(wait)})


@app.post("/login", responses={429: {"description": "Too many failed sign-in attempts"}})
def login(data: Credentials):
    email = data.email.strip().lower()
    reserve_login_attempt(email)
    with connect("auth") as db:
        row = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    # Hash even for unknown emails so response time does not reveal who is registered.
    digest = hash_password(data.password, row["salt"] if row else UNKNOWN_USER_SALT)[1]
    if not row or not hmac.compare_digest(digest, row["password_hash"]):
        raise HTTPException(401, "Invalid credentials")
    with connect("auth") as db:
        db.execute("DELETE FROM login_attempts WHERE email=?", (email,))
    user = {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}
    return {"access_token": sign({**user, "exp": int(time.time()) + 28800}), "user": user}


@app.get("/verify")
def verify_endpoint(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")
    payload = verify(authorization[7:])
    with connect("auth") as db:
        row = db.execute("SELECT id,name,email,role FROM users WHERE id=?", (payload["id"],)).fetchone()
    if not row or row["email"] != payload["email"] or row["role"] != payload["role"]:
        raise HTTPException(401, "Invalid or expired token")
    return dict(row)
