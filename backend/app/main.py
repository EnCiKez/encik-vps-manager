import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field

from .permissions import AVAILABLE_PERMISSIONS, permissions_for_role

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("ENCiK_DB_PATH", str(BASE_DIR / "data" / "encik.db")))
FILES_ROOT = Path(os.getenv("ENCiK_FILES_ROOT", "/var/www")).resolve()
BACKUP_DIR = Path(os.getenv("ENCiK_BACKUP_DIR", str(BASE_DIR / "data" / "backups")))
COOKIE = "encik_session"
TTL = 28800
SECURE = os.getenv("ENCiK_COOKIE_SECURE", "false").lower() == "true"
ORIGIN = os.getenv("ENCiK_ALLOWED_ORIGIN", "http://localhost:5173")
DOCS_ENABLED = os.getenv("ENCiK_ENABLE_API_DOCS", "true").lower() == "true"

app = FastAPI(
    title="EnCiK VPS Manager API",
    version="0.4.0",
    docs_url="/docs" if DOCS_ENABLED else None,
    redoc_url=None,
    openapi_url="/openapi.json" if DOCS_ENABLED else None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)

@app.middleware("http")
async def enforce_origin_and_security_headers(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != ORIGIN.rstrip("/"):
            return JSONResponse(
                status_code=403,
                content={"detail": "Niedozwolone źródło żądania"},
            )
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


def db_connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=10000")
    return db


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000)
    return salt.hex() + ":" + digest.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest = stored.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000).hex()
        return hmac.compare_digest(actual, digest)
    except (ValueError, TypeError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def audit(db, user_id, action: str, detail: str = ""):
    db.execute(
        "INSERT INTO audit_logs(user_id,action,detail,created_at) VALUES(?,?,?,?)",
        (user_id, action, detail[:500], datetime.now(timezone.utc).isoformat()),
    )


def init_db():
    with db_connect() as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('owner','administrator','operator','observer')),
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS sessions(
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS audit_logs(
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                action TEXT NOT NULL,
                detail TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS login_ip_attempts(
                ip TEXT PRIMARY KEY,
                failures INTEGER NOT NULL DEFAULT 0,
                window_started INTEGER NOT NULL DEFAULT 0,
                locked_until INTEGER NOT NULL DEFAULT 0
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS custom_roles(
                name TEXT PRIMARY KEY COLLATE NOCASE,
                permissions_json TEXT NOT NULL,
                created_by INTEGER NOT NULL REFERENCES users(id),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS user_custom_roles(
                user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                role_name TEXT NOT NULL REFERENCES custom_roles(name) ON DELETE RESTRICT
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS sites(
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                domain TEXT NOT NULL UNIQUE COLLATE NOCASE,
                root_path TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'registered',
                created_at TEXT NOT NULL
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS user_site_access(
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                site_id INTEGER NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
                access_level TEXT NOT NULL CHECK(access_level IN ('read','manage')),
                PRIMARY KEY(user_id,site_id)
            )"""
        )
        db.execute("CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_login_ip_window ON login_ip_attempts(window_started)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at)")
        db.execute("DELETE FROM sessions WHERE expires_at < ?", (int(time.time()),))
        email = os.getenv("ENCiK_OWNER_EMAIL", "").strip().lower()
        password = os.getenv("ENCiK_OWNER_PASSWORD", "")
        if email and password and not db.execute(
            "SELECT id FROM users WHERE email=?", (email,)
        ).fetchone():
            db.execute(
                "INSERT INTO users(email,password_hash,role,active,created_at) VALUES(?,?,?,?,?)",
                (email, hash_password(password), "owner", 1, datetime.now(timezone.utc).isoformat()),
            )


class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)

class PasswordChangeInput(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=14, max_length=200)


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=14, max_length=200)
    role: str = Field(pattern="^(administrator|operator|observer)$")


class CustomRoleInput(BaseModel):
    name: str = Field(min_length=3, max_length=40, pattern="^[a-zA-Z0-9_-]+$")
    permissions: list[str] = Field(min_length=1, max_length=50)


class AssignRoleInput(BaseModel):
    role: str = Field(min_length=3, max_length=40)
class SiteCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    domain: str = Field(min_length=4, max_length=253, pattern=r"^([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}$")
    root_path: str = Field(default="", max_length=255)
class SiteAccessInput(BaseModel):
    site_ids: list[int] = Field(max_length=200)
    access_level: str = Field(default="read", pattern="^(read|manage)$")


def current_user(request: Request):
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "Wymagane logowanie")
    with db_connect() as db:
        row = db.execute(
            """SELECT users.id, users.email,
                      COALESCE(user_custom_roles.role_name, users.role) AS role,
                      users.active
               FROM sessions
               JOIN users ON users.id = sessions.user_id
               LEFT JOIN user_custom_roles ON user_custom_roles.user_id = users.id
               WHERE sessions.token_hash = ? AND sessions.expires_at >= ?""",
            (token_hash(token), int(time.time())),
        ).fetchone()
    if not row or not row["active"]:
        raise HTTPException(401, "Sesja wygasła lub konto jest zablokowane")
    return {"id": row["id"], "email": row["email"], "role": row["role"]}


def user_permissions(user):
    with db_connect() as db:
        row = db.execute(
            """SELECT custom_roles.permissions_json
               FROM user_custom_roles
               JOIN custom_roles ON custom_roles.name = user_custom_roles.role_name
               WHERE user_custom_roles.user_id = ?""",
            (user["id"],),
        ).fetchone()
    if row:
        try:
            return json.loads(row["permissions_json"])
        except (ValueError, TypeError):
            return []
    return permissions_for_role(user["role"])


def require_permission(request: Request, permission: str):
    user = current_user(request)
    permissions = user_permissions(user)
    if "*" not in permissions and permission not in permissions:
        raise HTTPException(403, "Brak uprawnień do wykonania tej operacji")
    return user


def owner_only(request: Request):
    user = require_permission(request, "users.manage")
    if user["role"] != "owner":
        raise HTTPException(403, "Tylko właściciel może wykonać tę operację")
    return user


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def root():
    return {"message": "EnCiK VPS Manager API", "docs": "/docs" if DOCS_ENABLED else None}


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "service": "EnCiK VPS Manager API",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/auth/login")
def login(data: LoginInput, response: Response, request: Request):
    email = data.email.strip().lower()
    now = int(time.time())
    client_ip = request.client.host if request.client else "unknown"
    with db_connect() as db:
        db.execute("DELETE FROM login_ip_attempts WHERE window_started < ?", (now - 900,))
        ip_attempt = db.execute(
            "SELECT failures,window_started,locked_until FROM login_ip_attempts WHERE ip=?",
            (client_ip,),
        ).fetchone()
        if ip_attempt and ip_attempt["locked_until"] > now:
            raise HTTPException(429, "Zbyt wiele prób logowania z tego adresu. Spróbuj ponownie za 15 minut.")
        if ip_attempt and now - ip_attempt["window_started"] >= 900:
            db.execute("DELETE FROM login_ip_attempts WHERE ip=?", (client_ip,))
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if not user or not user["active"] or not verify_password(data.password, user["password_hash"]):
            failures = (
                ip_attempt["failures"]
                if ip_attempt and now - ip_attempt["window_started"] < 900
                else 0
            ) + 1
            window_started = (
                ip_attempt["window_started"]
                if ip_attempt and now - ip_attempt["window_started"] < 900
                else now
            )
            locked_until = now + 900 if failures >= 20 else 0
            db.execute(
                """INSERT INTO login_ip_attempts(ip,failures,window_started,locked_until)
                   VALUES(?,?,?,?)
                   ON CONFLICT(ip) DO UPDATE SET
                   failures=excluded.failures,
                   window_started=excluded.window_started,
                   locked_until=excluded.locked_until""",
                (client_ip, failures, window_started, locked_until),
            )
            db.commit()
            raise HTTPException(401, "Nieprawidłowy e-mail lub hasło")
        db.execute("DELETE FROM login_ip_attempts WHERE ip=?", (client_ip,))
        token = secrets.token_urlsafe(48)
        db.execute(
            "INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)",
            (token_hash(token), user["id"], now + TTL),
        )
        custom_role = db.execute(
            "SELECT role_name FROM user_custom_roles WHERE user_id=?", (user["id"],)
        ).fetchone()
        effective_role = custom_role["role_name"] if custom_role else user["role"]
        audit(db, user["id"], "logowanie", "Poprawne logowanie")
    response.set_cookie(
        COOKIE, token, httponly=True, secure=SECURE, samesite="strict", max_age=TTL, path="/"
    )
    return {"user": {"email": user["email"], "role": effective_role}, "expires_in": TTL}


@app.get("/api/auth/me")
def me(request: Request):
    return {"user": current_user(request)}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(COOKIE)
    if token:
        with db_connect() as db:
            row = db.execute(
                "SELECT user_id FROM sessions WHERE token_hash=?", (token_hash(token),)
            ).fetchone()
            db.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash(token),))
            if row:
                audit(db, row["user_id"], "wylogowanie")
    response.delete_cookie(
        COOKIE, path="/", httponly=True, secure=SECURE, samesite="strict"
    )
    return {"status": "wylogowano"}


@app.post("/api/auth/change-password")
def change_password(data: PasswordChangeInput, request: Request, response: Response):
    user = current_user(request)
    with db_connect() as db:
        row = db.execute("SELECT password_hash FROM users WHERE id=?", (user["id"],)).fetchone()
        if not row or not verify_password(data.current_password, row["password_hash"]):
            raise HTTPException(400, "Obecne hasło jest nieprawidłowe")
        if verify_password(data.new_password, row["password_hash"]):
            raise HTTPException(400, "Nowe hasło musi różnić się od obecnego")
        db.execute(
            "UPDATE users SET password_hash=? WHERE id=?",
            (hash_password(data.new_password), user["id"]),
        )
        # Zmień również token bieżącej sesji i unieważnij wszystkie stare tokeny.
        db.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        new_token = secrets.token_urlsafe(48)
        db.execute(
            "INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)",
            (token_hash(new_token), user["id"], int(time.time()) + TTL),
        )
        audit(db, user["id"], "zmiana_hasla", "Hasło zmienione, stare sesje unieważnione")
    response.set_cookie(
        COOKIE, new_token, httponly=True, secure=SECURE, samesite="strict", max_age=TTL, path="/"
    )
    return {"status": "zaktualizowano", "sessions_revoked": True}


@app.get("/api/auth/permissions")
def auth_permissions(request: Request):
    user = current_user(request)
    return {"role": user["role"], "permissions": user_permissions(user)}





@app.get("/api/system/database")
def database_info(request: Request):
    require_permission(request, "databases.read")
    tables = []
    with db_connect() as db:
        names = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        for row in names:
            table_name = row["name"]
            safe_name = table_name.replace('"', '""')
            count = db.execute(f'SELECT COUNT(*) AS n FROM "{safe_name}"').fetchone()["n"]
            tables.append({"name": table_name, "rows": count})
    try:
        size = DB_PATH.stat().st_size
    except OSError:
        size = 0
    return {
        "engine": "SQLite",
        "database": "EnCiK VPS Manager",
        "size_bytes": size,
        "tables": tables,
        "table_count": len(tables),
    }


@app.get("/api/system/backups")
def list_backups(request: Request):
    require_permission(request, "backups.read")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backups = []
    for path in sorted(BACKUP_DIR.glob("*.db"), key=lambda item: item.stat().st_mtime, reverse=True):
        try:
            stat = path.stat()
            backups.append({
                "name": path.name,
                "size": stat.st_size,
                "created_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
            })
        except OSError:
            continue
    return {"backups": backups}


@app.post("/api/system/backups")
def create_backup(request: Request):
    actor = require_permission(request, "backups.create")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(BACKUP_DIR, 0o700)
    except OSError:
        pass
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"encik-{stamp}-{secrets.token_hex(3)}.db"
    destination = BACKUP_DIR / filename
    temporary = BACKUP_DIR / (filename + ".tmp")
    source_db = None
    target_db = None
    check_db = None
    try:
        source_db = sqlite3.connect(DB_PATH, timeout=10)
        target_db = sqlite3.connect(temporary)
        source_db.backup(target_db)
        target_db.close()
        target_db = None
        check_db = sqlite3.connect(temporary)
        integrity = check_db.execute("PRAGMA integrity_check").fetchone()[0]
        check_db.close()
        check_db = None
        if integrity != "ok":
            raise sqlite3.DatabaseError("Kontrola integralności kopii nie powiodła się")
        os.chmod(temporary, 0o600)
        os.replace(temporary, destination)
    except (sqlite3.Error, OSError) as exc:
        if target_db:
            target_db.close()
        if check_db:
            check_db.close()
        temporary.unlink(missing_ok=True)
        destination.unlink(missing_ok=True)
        raise HTTPException(500, "Nie udało się utworzyć kopii zapasowej") from exc
    finally:
        if source_db:
            source_db.close()
    with db_connect() as db:
        audit(db, actor["id"], "utworzenie_kopii_zapasowej", filename)
    stat = destination.stat()
    return {
        "status": "utworzono",
        "backup": {
            "name": filename,
            "size": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
        },
    }


@app.get("/api/files")
def list_files(request: Request, path: str = "", limit: int = 200):
    require_permission(request, "files.read")
    if limit < 1 or limit > 500:
        raise HTTPException(422, "Limit musi mieścić się w zakresie 1–500")
    try:
        root = FILES_ROOT.resolve()
        target = (root / path).resolve()
        target.relative_to(root)
    except (OSError, ValueError):
        raise HTTPException(403, "Niedozwolona ścieżka")
    if not target.exists() or not target.is_dir():
        raise HTTPException(404, "Katalog nie istnieje")
    entries = []
    try:
        children = sorted(target.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
        for item in children:
            if item.name.startswith("."):
                continue
            try:
                resolved = item.resolve()
                resolved.relative_to(root)
                stat = item.stat()
            except (OSError, ValueError):
                continue
            relative = str(resolved.relative_to(root))
            entries.append({
                "name": item.name,
                "path": relative,
                "is_dir": item.is_dir(),
                "size": stat.st_size if item.is_file() else None,
                "modified_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
            })
            if len(entries) >= limit:
                break
    except PermissionError:
        raise HTTPException(403, "Brak uprawnień systemowych do odczytu katalogu")
    relative_path = target.relative_to(root)
    current_path = "" if relative_path == Path(".") else str(relative_path)
    parent_relative = target.parent.relative_to(root) if target != root else None
    parent_path = "" if parent_relative == Path(".") else str(parent_relative) if parent_relative is not None else None
    return {
        "path": current_path,
        "parent": parent_path,
        "entries": entries,
        "count": len(entries),
    }


@app.get("/api/system/services")
def system_services(request: Request):
    require_permission(request, "services.read")
    try:
        result = subprocess.run(
            ["systemctl", "list-units", "--type=service", "--all", "--no-legend", "--no-pager"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except FileNotFoundError:
        return {"available": False, "services": [], "message": "System nie udostępnia systemctl."}
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Przekroczono czas odczytu usług systemowych")
    if result.returncode not in (0, 1):
        raise HTTPException(503, "Nie udało się odczytać usług systemowych")
    services = []
    for line in result.stdout.splitlines():
        parts = line.split(maxsplit=4)
        if len(parts) >= 4:
            services.append({
                "name": parts[0],
                "load": parts[1],
                "active": parts[2],
                "state": parts[3],
                "description": parts[4] if len(parts) > 4 else "",
            })
    return {"available": True, "services": services, "count": len(services)}


@app.get("/api/system/metrics")
def system_metrics(request: Request):
    require_permission(request, "monitoring.read")
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    net = psutil.net_io_counters()
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.15),
        "memory_percent": memory.percent,
        "memory_used_gb": round(memory.used / 1024**3, 2),
        "memory_total_gb": round(memory.total / 1024**3, 2),
        "disk_percent": disk.percent,
        "disk_used_gb": round(disk.used / 1024**3, 1),
        "disk_total_gb": round(disk.total / 1024**3, 1),
        "uptime_seconds": int(time.time() - psutil.boot_time()),
        "network_sent_mb": round(net.bytes_sent / 1024**2, 1),
        "network_recv_mb": round(net.bytes_recv / 1024**2, 1),
        "hostname": os.uname().nodename,
        "platform": os.uname().sysname,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/admin/summary")
def admin_summary(request: Request):
    user = require_permission(request, "users.read")
    with db_connect() as db:
        count = db.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
    return {"users": count, "role": user["role"]}


@app.get("/api/admin/users")
def list_users(request: Request):
    require_permission(request, "users.read")
    with db_connect() as db:
        rows = db.execute(
            """SELECT users.id, users.email,
                      COALESCE(user_custom_roles.role_name, users.role) AS role,
                      users.active, users.created_at
               FROM users
               LEFT JOIN user_custom_roles ON user_custom_roles.user_id = users.id
               ORDER BY users.id"""
        ).fetchall()
    return {"users": [dict(row) for row in rows]}


@app.post("/api/admin/users")
def create_user(data: UserCreate, request: Request):
    actor = owner_only(request)
    with db_connect() as db:
        if db.execute("SELECT id FROM users WHERE email=?", (str(data.email).lower(),)).fetchone():
            raise HTTPException(409, "Konto z tym adresem już istnieje")
        db.execute(
            "INSERT INTO users(email,password_hash,role,active,created_at) VALUES(?,?,?,?,?)",
            (str(data.email).lower(), hash_password(data.password), data.role, 1, datetime.now(timezone.utc).isoformat()),
        )
        audit(db, actor["id"], "utworzenie_konta", str(data.email) + " / " + data.role)
    return {"status": "utworzono"}


@app.post("/api/admin/users/{user_id}/toggle")
def toggle_user(user_id: int, request: Request):
    actor = owner_only(request)
    with db_connect() as db:
        target = db.execute(
            "SELECT id,email,role,active FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not target:
            raise HTTPException(404, "Nie znaleziono konta")
        if target["role"] == "owner":
            raise HTTPException(403, "Konto właściciela jest chronione")
        if actor["id"] == user_id:
            raise HTTPException(400, "Nie możesz zablokować własnego konta")
        active = 0 if target["active"] else 1
        db.execute("UPDATE users SET active=? WHERE id=?", (active, user_id))
        if not active:
            db.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        audit(
            db, actor["id"], "zmiana_statusu_konta",
            target["email"] + " / " + ("aktywne" if active else "zablokowane"),
        )
    return {"active": bool(active)}


@app.get("/api/admin/audit")
def list_audit(request: Request):
    require_permission(request, "audit.read")
    with db_connect() as db:
        rows = db.execute(
            """SELECT audit_logs.id,audit_logs.action,audit_logs.detail,
                      audit_logs.created_at,users.email
               FROM audit_logs LEFT JOIN users ON users.id=audit_logs.user_id
               ORDER BY audit_logs.id DESC LIMIT 200"""
        ).fetchall()
    return {"events": [dict(row) for row in rows]}


@app.get("/api/admin/roles")
def list_roles(request: Request):
    owner_only(request)
    with db_connect() as db:
        rows = db.execute(
            "SELECT name,permissions_json,created_at,updated_at FROM custom_roles ORDER BY name"
        ).fetchall()
    return {
        "roles": [
            {
                "name": row["name"],
                "permissions": json.loads(row["permissions_json"]),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]
    }


@app.post("/api/admin/roles")
def create_role(data: CustomRoleInput, request: Request):
    actor = owner_only(request)
    name = data.name.strip()
    if name.lower() in {"owner", "administrator", "operator", "observer"}:
        raise HTTPException(400, "Ta nazwa jest zarezerwowana")
    invalid = sorted(set(data.permissions) - set(AVAILABLE_PERMISSIONS))
    if invalid:
        raise HTTPException(422, "Nieznane uprawnienia: " + ", ".join(invalid))
    now = datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        try:
            db.execute(
                "INSERT INTO custom_roles(name,permissions_json,created_by,created_at,updated_at) VALUES(?,?,?,?,?)",
                (name, json.dumps(sorted(set(data.permissions))), actor["id"], now, now),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Rola o tej nazwie już istnieje")
        audit(db, actor["id"], "utworzenie_roli", name)
    return {"status": "utworzono", "name": name}


@app.put("/api/admin/roles/{role_name}")
def update_role(role_name: str, data: CustomRoleInput, request: Request):
    actor = owner_only(request)
    reserved = {"owner", "administrator", "operator", "observer"}
    if role_name.lower() in reserved or data.name.lower() in reserved:
        raise HTTPException(400, "Nie można modyfikować ról systemowych")
    invalid = sorted(set(data.permissions) - set(AVAILABLE_PERMISSIONS))
    if invalid:
        raise HTTPException(422, "Nieznane uprawnienia: " + ", ".join(invalid))
    now = datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        if not db.execute("SELECT name FROM custom_roles WHERE name=?", (role_name,)).fetchone():
            raise HTTPException(404, "Nie znaleziono roli")
        if data.name.lower() != role_name.lower():
            if db.execute("SELECT name FROM custom_roles WHERE name=?", (data.name,)).fetchone():
                raise HTTPException(409, "Rola o tej nazwie już istnieje")
            assigned = db.execute(
                "SELECT COUNT(*) AS n FROM user_custom_roles WHERE role_name=?", (role_name,)
            ).fetchone()["n"]
            if assigned:
                raise HTTPException(409, "Najpierw przypisz użytkownikom inną rolę, a potem zmień nazwę tej roli")
        db.execute(
            "UPDATE custom_roles SET name=?,permissions_json=?,updated_at=? WHERE name=?",
            (data.name, json.dumps(sorted(set(data.permissions))), now, role_name),
        )
        audit(db, actor["id"], "edycja_roli", role_name + " -> " + data.name)
    return {"status": "zaktualizowano", "name": data.name}


@app.delete("/api/admin/roles/{role_name}")
def delete_role(role_name: str, request: Request):
    actor = owner_only(request)
    with db_connect() as db:
        if not db.execute("SELECT name FROM custom_roles WHERE name=?", (role_name,)).fetchone():
            raise HTTPException(404, "Nie znaleziono roli")
        assigned = db.execute(
            "SELECT COUNT(*) AS n FROM user_custom_roles WHERE role_name=?", (role_name,)
        ).fetchone()["n"]
        if assigned:
            raise HTTPException(409, "Nie można usunąć roli przypisanej do użytkowników")
        db.execute("DELETE FROM custom_roles WHERE name=?", (role_name,))
        audit(db, actor["id"], "usuniecie_roli", role_name)
    return {"status": "usunięto"}


@app.put("/api/admin/users/{user_id}/role")
def assign_user_role(user_id: int, data: AssignRoleInput, request: Request):
    actor = owner_only(request)
    with db_connect() as db:
        target = db.execute(
            "SELECT id,email,role FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not target:
            raise HTTPException(404, "Nie znaleziono konta")
        if target["role"] == "owner":
            raise HTTPException(403, "Nie można zmieniać roli właściciela")
        custom = db.execute(
            "SELECT name FROM custom_roles WHERE name=?", (data.role,)
        ).fetchone()
        if custom:
            db.execute(
                """INSERT INTO user_custom_roles(user_id,role_name) VALUES(?,?)
                   ON CONFLICT(user_id) DO UPDATE SET role_name=excluded.role_name""",
                (user_id, data.role),
            )
        elif data.role in {"administrator", "operator", "observer"}:
            db.execute("DELETE FROM user_custom_roles WHERE user_id=?", (user_id,))
            db.execute("UPDATE users SET role=? WHERE id=?", (data.role, user_id))
        else:
            raise HTTPException(404, "Nie znaleziono roli")
        audit(db, actor["id"], "zmiana_roli_uzytkownika", target["email"] + " / " + data.role)
    return {"status": "zaktualizowano", "role": data.role}

@app.get("/api/sites")
def list_sites(request: Request):
    user = require_permission(request, "sites.read")
    with db_connect() as db:
        if user["role"] == "owner":
            rows = db.execute("SELECT id,name,domain,root_path,status,created_at FROM sites ORDER BY name").fetchall()
        else:
            rows = db.execute(
                """SELECT sites.id,sites.name,sites.domain,sites.root_path,sites.status,sites.created_at
                   FROM sites JOIN user_site_access ON user_site_access.site_id=sites.id
                   WHERE user_site_access.user_id=? ORDER BY sites.name""",
                (user["id"],),
            ).fetchall()
    return {"sites": [dict(row) for row in rows]}


@app.get("/api/domains")
def list_domains(request: Request):
    user = require_permission(request, "domains.read")
    with db_connect() as db:
        if user["role"] == "owner":
            rows = db.execute(
                "SELECT id,name,domain,status,created_at FROM sites ORDER BY domain"
            ).fetchall()
        else:
            rows = db.execute(
                """SELECT sites.id,sites.name,sites.domain,sites.status,sites.created_at
                   FROM sites JOIN user_site_access ON user_site_access.site_id=sites.id
                   WHERE user_site_access.user_id=? ORDER BY sites.domain""",
                (user["id"],),
            ).fetchall()
    return {"domains": [dict(row) for row in rows]}


@app.post("/api/sites")
def create_site(data: SiteCreate, request: Request):
    actor = owner_only(request)
    domain = data.domain.strip().lower()
    now = datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        try:
            cursor = db.execute(
                "INSERT INTO sites(name,domain,root_path,status,created_at) VALUES(?,?,?,?,?)",
                (data.name.strip(), domain, data.root_path.strip(), "registered", now),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Ta domena jest już zarejestrowana")
        site_id = cursor.lastrowid
        audit(db, actor["id"], "dodanie_strony", domain)
    return {"status": "utworzono", "site_id": site_id}


@app.get("/api/sites/{site_id}")
def get_site(site_id: int, request: Request):
    user = require_permission(request, "sites.read")
    with db_connect() as db:
        if user["role"] != "owner":
            access = db.execute(
                "SELECT access_level FROM user_site_access WHERE user_id=? AND site_id=?",
                (user["id"], site_id),
            ).fetchone()
            if not access:
                raise HTTPException(404, "Nie znaleziono strony")
        row = db.execute(
            "SELECT id,name,domain,root_path,status,created_at FROM sites WHERE id=?",
            (site_id,),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Nie znaleziono strony")
    return {"site": dict(row)}


@app.get("/api/admin/users/{user_id}/sites")
def get_user_sites(user_id: int, request: Request):
    owner_only(request)
    with db_connect() as db:
        if not db.execute("SELECT id FROM users WHERE id=?", (user_id,)).fetchone():
            raise HTTPException(404, "Nie znaleziono użytkownika")
        rows = db.execute(
            """SELECT sites.id,sites.name,sites.domain,user_site_access.access_level
               FROM user_site_access JOIN sites ON sites.id=user_site_access.site_id
               WHERE user_site_access.user_id=? ORDER BY sites.name""",
            (user_id,),
        ).fetchall()
    return {"sites": [dict(row) for row in rows]}


@app.put("/api/admin/users/{user_id}/sites")
def set_user_sites(user_id: int, data: SiteAccessInput, request: Request):
    actor = owner_only(request)
    if len(set(data.site_ids)) != len(data.site_ids):
        raise HTTPException(422, "Lista stron zawiera powtórzone identyfikatory")
    with db_connect() as db:
        target = db.execute("SELECT id,email,role FROM users WHERE id=?", (user_id,)).fetchone()
        if not target:
            raise HTTPException(404, "Nie znaleziono użytkownika")
        if target["role"] == "owner":
            raise HTTPException(403, "Nie można ograniczać dostępu właściciela")
        if data.site_ids:
            placeholders = ",".join("?" for _ in data.site_ids)
            found = db.execute(
                f"SELECT COUNT(*) AS n FROM sites WHERE id IN ({placeholders})",
                tuple(data.site_ids),
            ).fetchone()["n"]
            if found != len(data.site_ids):
                raise HTTPException(404, "Co najmniej jedna wskazana strona nie istnieje")
        db.execute("DELETE FROM user_site_access WHERE user_id=?", (user_id,))
        db.executemany(
            "INSERT INTO user_site_access(user_id,site_id,access_level) VALUES(?,?,?)",
            [(user_id, site_id, data.access_level) for site_id in data.site_ids],
        )
        audit(
            db, actor["id"], "zmiana_dostepu_do_stron",
            target["email"] + " / " + str(len(data.site_ids)) + " stron / " + data.access_level,
        )
    return {"status": "zaktualizowano", "site_count": len(data.site_ids), "access_level": data.access_level}

