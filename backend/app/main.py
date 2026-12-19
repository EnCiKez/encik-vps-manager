import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("ENCiK_DB_PATH", str(BASE_DIR / "data" / "encik.db")))
COOKIE_NAME = "encik_session"
SESSION_TTL = 60 * 60 * 8
COOKIE_SECURE = os.getenv("ENCiK_COOKIE_SECURE", "false").lower() == "true"
ALLOWED_ORIGIN = os.getenv("ENCiK_ALLOWED_ORIGIN", "http://localhost:5173")

app = FastAPI(title="EnCiK VPS Manager API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def connect_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return salt.hex() + ":" + digest.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split(":", 1)
        calculated = password_hash(password, bytes.fromhex(salt_hex)).split(":", 1)[1]
        return hmac.compare_digest(calculated, digest_hex)
    except (ValueError, TypeError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def init_db():
    with connect_db() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('owner','administrator','operator','observer')),
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires_at INTEGER NOT NULL
        )""")
        db.execute("CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at)")
        db.execute("DELETE FROM sessions WHERE expires_at < ?", (int(time.time()),))
        owner_email = os.getenv("ENCiK_OWNER_EMAIL", "").strip().lower()
        owner_password = os.getenv("ENCiK_OWNER_PASSWORD", "")
        if owner_email and owner_password:
            existing = db.execute("SELECT id FROM users WHERE email = ?", (owner_email,)).fetchone()
            if not existing:
                db.execute(
                    "INSERT INTO users(email,password_hash,role,active,created_at) VALUES(?,?,?,?,?)",
                    (owner_email, password_hash(owner_password), "owner", 1, datetime.now(timezone.utc).isoformat()),
                )


class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)


def current_user(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Wymagane logowanie")
    with connect_db() as db:
        row = db.execute(
            """SELECT users.id, users.email, users.role, users.active
               FROM sessions JOIN users ON users.id = sessions.user_id
               WHERE sessions.token_hash = ? AND sessions.expires_at >= ?""",
            (token_hash(token), int(time.time())),
        ).fetchone()
    if not row or not row["active"]:
        raise HTTPException(status_code=401, detail="Sesja wygasła lub konto jest zablokowane")
    return {"id": row["id"], "email": row["email"], "role": row["role"]}


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def root():
    return {"message": "EnCiK VPS Manager API", "docs": "/docs"}


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "service": "EnCiK VPS Manager API",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/auth/login")
def login(data: LoginInput, response: Response):
    email = data.email.strip().lower()
    with connect_db() as db:
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not user["active"] or not verify_password(data.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Nieprawidłowy e-mail lub hasło")
        token = secrets.token_urlsafe(48)
        expires = int(time.time()) + SESSION_TTL
        db.execute("INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)",
                   (token_hash(token), user["id"], expires))
    response.set_cookie(
        COOKIE_NAME, token, httponly=True, secure=COOKIE_SECURE,
        samesite="strict", max_age=SESSION_TTL, path="/",
    )
    return {"user": {"email": user["email"], "role": user["role"]}, "expires_in": SESSION_TTL}


@app.get("/api/auth/me")
def me(request: Request):
    return {"user": current_user(request)}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        with connect_db() as db:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(token),))
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite="strict")
    return {"status": "wylogowano"}


@app.get("/api/admin/summary")
def admin_summary(request: Request):
    user = current_user(request)
    if user["role"] not in ("owner", "administrator"):
        raise HTTPException(status_code=403, detail="Brak uprawnień")
    with connect_db() as db:
        users = db.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
    return {"users": users, "role": user["role"]}
