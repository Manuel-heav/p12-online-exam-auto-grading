"""Authentication component: registration, login, signed tokens and role verification."""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, EmailStr, Field

from shared.core import connect

app = FastAPI(title="P12 Authentication", version="1.0.0")


class Credentials(BaseModel):
    email: str
    password: str = Field(min_length=8)


class Register(Credentials):
    name: str = Field(min_length=2, max_length=80)


def setup():
    with connect("auth") as db:
        db.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('student','instructor')))")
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


@app.post("/login")
def login(data: Credentials):
    with connect("auth") as db:
        row = db.execute("SELECT * FROM users WHERE email=?", (data.email.strip().lower(),)).fetchone()
    if not row or not hmac.compare_digest(hash_password(data.password, row["salt"])[1], row["password_hash"]):
        raise HTTPException(401, "Invalid credentials")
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
