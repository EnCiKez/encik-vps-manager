import hashlib, hmac, json, os, secrets, sqlite3, time
from datetime import datetime, timezone
from pathlib import Path
import psutil
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr
from .permissions import permissions_for_role, has_permission, AVAILABLE_PERMISSIONS

BASE_DIR=Path(__file__).resolve().parents[2]
DB_PATH=Path(os.getenv('ENCiK_DB_PATH',str(BASE_DIR/'data'/'encik.db')))
COOKIE='encik_session'; TTL=28800
SECURE=os.getenv('ENCiK_COOKIE_SECURE','false').lower()=='true'
ORIGIN=os.getenv('ENCiK_ALLOWED_ORIGIN','http://localhost:5173')
app=FastAPI(title='EnCiK VPS Manager API',version='0.3.0')
app.add_middleware(CORSMiddleware,allow_origins=[ORIGIN],allow_credentials=True,allow_methods=['GET','POST'],allow_headers=['Content-Type'])

def db_connect():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(DB_PATH,timeout=10); db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON'); db.execute('PRAGMA journal_mode=WAL'); db.execute('PRAGMA busy_timeout=10000')
    return db
def hash_password(password,salt=None):
    salt=salt or secrets.token_bytes(16)
    return salt.hex()+':'+hashlib.pbkdf2_hmac('sha256',password.encode(),salt,310000).hex()
def verify_password(password,stored):
    try:
        salt,digest=stored.split(':',1)
        return hmac.compare_digest(hash_password(password,bytes.fromhex(salt)).split(':',1)[1],digest)
    except (ValueError,TypeError): return False
def token_hash(token): return hashlib.sha256(token.encode()).hexdigest()
def audit(db,user_id,action,detail=''):
    db.execute('INSERT INTO audit_logs(user_id,action,detail,created_at) VALUES(?,?,?,?)',(user_id,action,detail[:500],datetime.now(timezone.utc).isoformat()))
def init_db():
    with db_connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT NOT NULL UNIQUE COLLATE NOCASE,password_hash TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('owner','administrator','operator','observer')),active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL)")
        db.execute('CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires_at INTEGER NOT NULL)')
        db.execute("CREATE TABLE IF NOT EXISTS audit_logs(id INTEGER PRIMARY KEY,user_id INTEGER,action TEXT NOT NULL,detail TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL)")
        db.execute('CREATE TABLE IF NOT EXISTS login_attempts(email TEXT PRIMARY KEY,failures INTEGER NOT NULL DEFAULT 0,locked_until INTEGER NOT NULL DEFAULT 0)')
        db.execute('CREATE TABLE IF NOT EXISTS login_ip_attempts(ip TEXT PRIMARY KEY,failures INTEGER NOT NULL DEFAULT 0,window_started INTEGER NOT NULL DEFAULT 0,locked_until INTEGER NOT NULL DEFAULT 0)')
        db.execute('CREATE TABLE IF NOT EXISTS custom_roles(name TEXT PRIMARY KEY COLLATE NOCASE,permissions_json TEXT NOT NULL,created_by INTEGER NOT NULL REFERENCES users(id),created_at TEXT NOT NULL,updated_at TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS user_custom_roles(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,role_name TEXT NOT NULL REFERENCES custom_roles(name) ON DELETE RESTRICT)')
        db.execute('CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at)')
        db.execute('CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at)')
        db.execute('DELETE FROM sessions WHERE expires_at < ?',(int(time.time()),))
        email=os.getenv('ENCiK_OWNER_EMAIL','').strip().lower(); password=os.getenv('ENCiK_OWNER_PASSWORD','')
        if email and password and not db.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone():
            db.execute('INSERT INTO users(email,password_hash,role,active,created_at) VALUES(?,?,?,?,?)',(email,hash_password(password),'owner',1,datetime.now(timezone.utc).isoformat()))
class LoginInput(BaseModel):
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=1,max_length=200)
class UserCreate(BaseModel):
    email:EmailStr
    password:str=Field(min_length=14,max_length=200)
    role:str=Field(pattern='^(administrator|operator|observer)
def current_user(request):
    token=request.cookies.get(COOKIE)
    if not token: raise HTTPException(401,'Wymagane logowanie')
    with db_connect() as db:
        row=db.execute('SELECT users.id,users.email,COALESCE(user_custom_roles.role_name,users.role) AS role,users.active FROM sessions JOIN users ON users.id=sessions.user_id LEFT JOIN user_custom_roles ON user_custom_roles.user_id=users.id WHERE sessions.token_hash=? AND sessions.expires_at>=?',(token_hash(token),int(time.time()))).fetchone()
    if not row or not row['active']: raise HTTPException(401,'Sesja wygasła lub konto jest zablokowane')
    return {'id':row['id'],'email':row['email'],'role':row['role']}
def user_permissions(user):
    with db_connect() as db:
        row=db.execute('SELECT custom_roles.permissions_json FROM user_custom_roles JOIN custom_roles ON custom_roles.name=user_custom_roles.role_name WHERE user_custom_roles.user_id=?',(user['id'],)).fetchone()
    if row:
        try: return json.loads(row['permissions_json'])
        except (ValueError,TypeError): return []
    return permissions_for_role(user['role'])
def require_permission(request, permission):
    user=current_user(request)
    permissions=user_permissions(user)
    if '*' not in permissions and permission not in permissions:
        raise HTTPException(403,'Brak uprawnień do wykonania tej operacji')
    return user

def admin_user(request):
    return require_permission(request, 'users.read')
@app.on_event('startup')
def startup(): init_db()
@app.get('/')
def root(): return {'message':'EnCiK VPS Manager API','docs':'/docs'}
@app.get('/api/health')
def health(): return {'status':'online','service':'EnCiK VPS Manager API','timestamp':datetime.now(timezone.utc).isoformat()}
@app.post('/api/auth/login')
def login(data:LoginInput,response:Response,request:Request):
    email=data.email.strip().lower(); now=int(time.time())
    # Adres pobieramy z połączenia TCP. Nie ufamy nagłówkom X-Forwarded-For,
    # dopóki aplikacja nie działa za jawnie skonfigurowanym zaufanym proxy.
    client_ip=request.client.host if request.client else 'unknown'
    with db_connect() as db:
        ip_attempt=db.execute('SELECT failures,window_started,locked_until FROM login_ip_attempts WHERE ip=?',(client_ip,)).fetchone()
        if ip_attempt and ip_attempt['locked_until']>now:
            raise HTTPException(429,'Zbyt wiele prób logowania z tego adresu. Spróbuj ponownie za 15 minut.')
        if ip_attempt and now-ip_attempt['window_started']>=900:
            db.execute('DELETE FROM login_ip_attempts WHERE ip=?',(client_ip,))
        attempt=db.execute('SELECT failures,locked_until FROM login_attempts WHERE email=?',(email,)).fetchone()
        if attempt and attempt['locked_until']>now: raise HTTPException(429,'Za dużo prób logowania. Spróbuj ponownie za 15 minut.')
        user=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
        if not user or not user['active'] or not verify_password(data.password,user['password_hash']):
            failures=(attempt['failures'] if attempt else 0)+1; locked=now+900 if failures>=5 else 0
            db.execute('INSERT INTO login_attempts(email,failures,locked_until) VALUES(?,?,?) ON CONFLICT(email) DO UPDATE SET failures=excluded.failures,locked_until=excluded.locked_until',(email,failures,locked))
            ip_failures=(ip_attempt['failures'] if ip_attempt and now-ip_attempt['window_started']<900 else 0)+1
            window_started=ip_attempt['window_started'] if ip_attempt and now-ip_attempt['window_started']<900 else now
            ip_locked=now+900 if ip_failures>=20 else 0
            db.execute('INSERT INTO login_ip_attempts(ip,failures,window_started,locked_until) VALUES(?,?,?,?) ON CONFLICT(ip) DO UPDATE SET failures=excluded.failures,window_started=excluded.window_started,locked_until=excluded.locked_until',(client_ip,ip_failures,window_started,ip_locked))
            db.commit()  # Zachowaj licznik błędnych prób przed zwróceniem błędu.
            raise HTTPException(401,'Nieprawidłowy e-mail lub hasło')
        db.execute('DELETE FROM login_attempts WHERE email=?',(email,))
        db.execute('DELETE FROM login_ip_attempts WHERE ip=?',(client_ip,))
        token=secrets.token_urlsafe(48); db.execute('INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)',(token_hash(token),user['id'],now+TTL))
        audit(db,user['id'],'logowanie','Poprawne logowanie')
    response.set_cookie(COOKIE,token,httponly=True,secure=SECURE,samesite='strict',max_age=TTL,path='/')
    return {'user':{'email':user['email'],'role':db.execute('SELECT role_name FROM user_custom_roles WHERE user_id=?',(user['id'],)).fetchone()['role_name'] if db.execute('SELECT role_name FROM user_custom_roles WHERE user_id=?',(user['id'],)).fetchone() else user['role']},'expires_in':TTL}
@app.get('/api/auth/me')
def me(request:Request): return {'user':current_user(request)}
@app.post('/api/auth/logout')
def logout(request:Request,response:Response):
    token=request.cookies.get(COOKIE)
    if token:
        with db_connect() as db:
            row=db.execute('SELECT user_id FROM sessions WHERE token_hash=?',(token_hash(token),)).fetchone()
            db.execute('DELETE FROM sessions WHERE token_hash=?',(token_hash(token),))
            if row: audit(db,row['user_id'],'wylogowanie')
    response.delete_cookie(COOKIE,path='/',httponly=True,secure=SECURE,samesite='strict')
    return {'status':'wylogowano'}
@app.get('/api/system/metrics')
def system_metrics(request:Request):
    require_permission(request, 'monitoring.read'); memory=psutil.virtual_memory(); disk=psutil.disk_usage('/'); net=psutil.net_io_counters()
    return {'cpu_percent':psutil.cpu_percent(interval=0.15),'memory_percent':memory.percent,'memory_used_gb':round(memory.used/1024**3,2),'memory_total_gb':round(memory.total/1024**3,2),'disk_percent':disk.percent,'disk_used_gb':round(disk.used/1024**3,1),'disk_total_gb':round(disk.total/1024**3,1),'uptime_seconds':int(time.time()-psutil.boot_time()),'network_sent_mb':round(net.bytes_sent/1024**2,1),'network_recv_mb':round(net.bytes_recv/1024**2,1),'hostname':os.uname().nodename,'platform':os.uname().sysname,'timestamp':datetime.now(timezone.utc).isoformat()}
@app.get('/api/admin/summary')
def admin_summary(request:Request):
    user=require_permission(request, 'users.read')
    with db_connect() as db: count=db.execute('SELECT COUNT(*) AS n FROM users').fetchone()['n']
    return {'users':count,'role':user['role']}
@app.get('/api/admin/users')
def list_users(request:Request):
    admin_user(request)
    with db_connect() as db: rows=db.execute('SELECT users.id,users.email,COALESCE(user_custom_roles.role_name,users.role) AS role,users.active,users.created_at FROM users LEFT JOIN user_custom_roles ON user_custom_roles.user_id=users.id ORDER BY users.id').fetchall()
    return {'users':[dict(row) for row in rows]}
@app.post('/api/admin/users')
def create_user(data:UserCreate,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może dodawać konta')
    with db_connect() as db:
        if db.execute('SELECT id FROM users WHERE email=?',(str(data.email).lower(),)).fetchone(): raise HTTPException(409,'Konto z tym adresem już istnieje')
        db.execute('INSERT INTO users(email,password_hash,role,active,created_at) VALUES(?,?,?,?,?)',(str(data.email).lower(),hash_password(data.password),data.role,1,datetime.now(timezone.utc).isoformat()))
        audit(db,actor['id'],'utworzenie_konta',str(data.email)+' / '+data.role)
    return {'status':'utworzono'}
@app.post('/api/admin/users/{user_id}/toggle')
def toggle_user(user_id:int,request:Request):
    actor=require_permission(request, 'users.manage')
    with db_connect() as db:
        target=db.execute('SELECT id,email,role,active FROM users WHERE id=?',(user_id,)).fetchone()
        if not target: raise HTTPException(404,'Nie znaleziono konta')
        if target['role']=='owner': raise HTTPException(403,'Konto właściciela jest chronione')
        if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może blokować konta')
        if actor['id']==user_id: raise HTTPException(400,'Nie możesz zablokować własnego konta')
        active=0 if target['active'] else 1; db.execute('UPDATE users SET active=? WHERE id=?',(active,user_id))
        if not active: db.execute('DELETE FROM sessions WHERE user_id=?',(user_id,))
        audit(db,actor['id'],'zmiana_statusu_konta',target['email']+' / '+('aktywne' if active else 'zablokowane'))
    return {'active':bool(active)}


@app.get('/api/admin/audit')
def list_audit(request:Request):
    require_permission(request, 'audit.read')
    with db_connect() as db:
        rows=db.execute("""SELECT audit_logs.id,audit_logs.action,audit_logs.detail,audit_logs.created_at,users.email
            FROM audit_logs LEFT JOIN users ON users.id=audit_logs.user_id
            ORDER BY audit_logs.id DESC LIMIT 200""").fetchall()
    return {'events':[dict(row) for row in rows]}


@app.get('/api/auth/permissions')
def auth_permissions(request:Request):
    """Uprawnienia bieżącego konta; źródłem prawdy pozostaje backend."""
    user=current_user(request)
    return {'role':user['role'],'permissions':user_permissions(user)}


@app.get('/api/admin/roles')
def list_roles(request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    with db_connect() as db:
        rows=db.execute('SELECT name,permissions_json,created_at,updated_at FROM custom_roles ORDER BY name').fetchall()
    return {'roles':[{'name':row['name'],'permissions':json.loads(row['permissions_json']),'created_at':row['created_at'],'updated_at':row['updated_at']} for row in rows]}


@app.post('/api/admin/roles')
def create_role(data:CustomRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    name=data.name.strip()
    if name.lower() in {'owner','administrator','operator','observer'}:
        raise HTTPException(400,'Ta nazwa jest zarezerwowana')
    invalid=sorted(set(data.permissions)-set(AVAILABLE_PERMISSIONS))
    if invalid: raise HTTPException(422,'Nieznane uprawnienia: '+', '.join(invalid))
    now=datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        try:
            db.execute('INSERT INTO custom_roles(name,permissions_json,created_by,created_at,updated_at) VALUES(?,?,?,?,?)',(name,json.dumps(sorted(set(data.permissions))),actor['id'],now,now))
        except sqlite3.IntegrityError:
            raise HTTPException(409,'Rola o tej nazwie już istnieje')
        audit(db,actor['id'],'utworzenie_roli',name)
    return {'status':'utworzono','name':name}


@app.put('/api/admin/roles/{role_name}')
def update_role(role_name:str,data:CustomRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    if role_name.lower() in {'owner','administrator','operator','observer'} or data.name.lower() in {'owner','administrator','operator','observer'}:
        raise HTTPException(400,'Nie można modyfikować ról systemowych')
    invalid=sorted(set(data.permissions)-set(AVAILABLE_PERMISSIONS))
    if invalid: raise HTTPException(422,'Nieznane uprawnienia: '+', '.join(invalid))
    now=datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        if not db.execute('SELECT name FROM custom_roles WHERE name=?',(role_name,)).fetchone():
            raise HTTPException(404,'Nie znaleziono roli')
        if data.name.lower()!=role_name.lower():
            if db.execute('SELECT name FROM custom_roles WHERE name=?',(data.name,)).fetchone():
                raise HTTPException(409,'Rola o tej nazwie już istnieje')
            assigned=db.execute('SELECT COUNT(*) AS n FROM user_custom_roles WHERE role_name=?',(role_name,)).fetchone()['n']
            if assigned:
                raise HTTPException(409,'Najpierw przypisz użytkownikom inną rolę, a potem zmień nazwę tej roli')
        db.execute('UPDATE custom_roles SET name=?,permissions_json=?,updated_at=? WHERE name=?',(data.name,json.dumps(sorted(set(data.permissions))),now,role_name))
        audit(db,actor['id'],'edycja_roli',role_name+' -> '+data.name)
    return {'status':'zaktualizowano','name':data.name}


@app.delete('/api/admin/roles/{role_name}')
def delete_role(role_name:str,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    with db_connect() as db:
        if not db.execute('SELECT name FROM custom_roles WHERE name=?',(role_name,)).fetchone():
            raise HTTPException(404,'Nie znaleziono roli')
        assigned=db.execute('SELECT COUNT(*) AS n FROM user_custom_roles WHERE role_name=?',(role_name,)).fetchone()['n']
        if assigned: raise HTTPException(409,'Nie można usunąć roli przypisanej do użytkowników')
        db.execute('DELETE FROM custom_roles WHERE name=?',(role_name,))
        audit(db,actor['id'],'usuniecie_roli',role_name)
    return {'status':'usunięto'}


@app.put('/api/admin/users/{user_id}/role')
def assign_user_role(user_id:int,data:AssignRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może przypisywać role')
    with db_connect() as db:
        target=db.execute('SELECT id,email,role FROM users WHERE id=?',(user_id,)).fetchone()
        if not target: raise HTTPException(404,'Nie znaleziono konta')
        if target['role']=='owner': raise HTTPException(403,'Nie można zmieniać roli właściciela')
        custom=db.execute('SELECT name FROM custom_roles WHERE name=?',(data.role,)).fetchone()
        if custom:
            db.execute('INSERT INTO user_custom_roles(user_id,role_name) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET role_name=excluded.role_name',(user_id,data.role))
        elif data.role in {'administrator','operator','observer'}:
            db.execute('DELETE FROM user_custom_roles WHERE user_id=?',(user_id,))
            db.execute('UPDATE users SET role=? WHERE id=?',(data.role,user_id))
        else:
            raise HTTPException(404,'Nie znaleziono roli')
        audit(db,actor['id'],'zmiana_roli_uzytkownika',target['email']+' / '+data.role)
    return {'status':'zaktualizowano','role':data.role}
)
class CustomRoleInput(BaseModel):
    name:str=Field(min_length=3,max_length=40,pattern='^[a-zA-Z0-9_-]+
def current_user(request):
    token=request.cookies.get(COOKIE)
    if not token: raise HTTPException(401,'Wymagane logowanie')
    with db_connect() as db:
        row=db.execute('SELECT users.id,users.email,COALESCE(user_custom_roles.role_name,users.role) AS role,users.active FROM sessions JOIN users ON users.id=sessions.user_id LEFT JOIN user_custom_roles ON user_custom_roles.user_id=users.id WHERE sessions.token_hash=? AND sessions.expires_at>=?',(token_hash(token),int(time.time()))).fetchone()
    if not row or not row['active']: raise HTTPException(401,'Sesja wygasła lub konto jest zablokowane')
    return {'id':row['id'],'email':row['email'],'role':row['role']}
def user_permissions(user):
    with db_connect() as db:
        row=db.execute('SELECT custom_roles.permissions_json FROM user_custom_roles JOIN custom_roles ON custom_roles.name=user_custom_roles.role_name WHERE user_custom_roles.user_id=?',(user['id'],)).fetchone()
    if row:
        try: return json.loads(row['permissions_json'])
        except (ValueError,TypeError): return []
    return permissions_for_role(user['role'])
def require_permission(request, permission):
    user=current_user(request)
    permissions=user_permissions(user)
    if '*' not in permissions and permission not in permissions:
        raise HTTPException(403,'Brak uprawnień do wykonania tej operacji')
    return user

def admin_user(request):
    return require_permission(request, 'users.read')
@app.on_event('startup')
def startup(): init_db()
@app.get('/')
def root(): return {'message':'EnCiK VPS Manager API','docs':'/docs'}
@app.get('/api/health')
def health(): return {'status':'online','service':'EnCiK VPS Manager API','timestamp':datetime.now(timezone.utc).isoformat()}
@app.post('/api/auth/login')
def login(data:LoginInput,response:Response,request:Request):
    email=data.email.strip().lower(); now=int(time.time())
    # Adres pobieramy z połączenia TCP. Nie ufamy nagłówkom X-Forwarded-For,
    # dopóki aplikacja nie działa za jawnie skonfigurowanym zaufanym proxy.
    client_ip=request.client.host if request.client else 'unknown'
    with db_connect() as db:
        ip_attempt=db.execute('SELECT failures,window_started,locked_until FROM login_ip_attempts WHERE ip=?',(client_ip,)).fetchone()
        if ip_attempt and ip_attempt['locked_until']>now:
            raise HTTPException(429,'Zbyt wiele prób logowania z tego adresu. Spróbuj ponownie za 15 minut.')
        if ip_attempt and now-ip_attempt['window_started']>=900:
            db.execute('DELETE FROM login_ip_attempts WHERE ip=?',(client_ip,))
        attempt=db.execute('SELECT failures,locked_until FROM login_attempts WHERE email=?',(email,)).fetchone()
        if attempt and attempt['locked_until']>now: raise HTTPException(429,'Za dużo prób logowania. Spróbuj ponownie za 15 minut.')
        user=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
        if not user or not user['active'] or not verify_password(data.password,user['password_hash']):
            failures=(attempt['failures'] if attempt else 0)+1; locked=now+900 if failures>=5 else 0
            db.execute('INSERT INTO login_attempts(email,failures,locked_until) VALUES(?,?,?) ON CONFLICT(email) DO UPDATE SET failures=excluded.failures,locked_until=excluded.locked_until',(email,failures,locked))
            ip_failures=(ip_attempt['failures'] if ip_attempt and now-ip_attempt['window_started']<900 else 0)+1
            window_started=ip_attempt['window_started'] if ip_attempt and now-ip_attempt['window_started']<900 else now
            ip_locked=now+900 if ip_failures>=20 else 0
            db.execute('INSERT INTO login_ip_attempts(ip,failures,window_started,locked_until) VALUES(?,?,?,?) ON CONFLICT(ip) DO UPDATE SET failures=excluded.failures,window_started=excluded.window_started,locked_until=excluded.locked_until',(client_ip,ip_failures,window_started,ip_locked))
            db.commit()  # Zachowaj licznik błędnych prób przed zwróceniem błędu.
            raise HTTPException(401,'Nieprawidłowy e-mail lub hasło')
        db.execute('DELETE FROM login_attempts WHERE email=?',(email,))
        db.execute('DELETE FROM login_ip_attempts WHERE ip=?',(client_ip,))
        token=secrets.token_urlsafe(48); db.execute('INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)',(token_hash(token),user['id'],now+TTL))
        audit(db,user['id'],'logowanie','Poprawne logowanie')
    response.set_cookie(COOKIE,token,httponly=True,secure=SECURE,samesite='strict',max_age=TTL,path='/')
    return {'user':{'email':user['email'],'role':user['role']},'expires_in':TTL}
@app.get('/api/auth/me')
def me(request:Request): return {'user':current_user(request)}
@app.post('/api/auth/logout')
def logout(request:Request,response:Response):
    token=request.cookies.get(COOKIE)
    if token:
        with db_connect() as db:
            row=db.execute('SELECT user_id FROM sessions WHERE token_hash=?',(token_hash(token),)).fetchone()
            db.execute('DELETE FROM sessions WHERE token_hash=?',(token_hash(token),))
            if row: audit(db,row['user_id'],'wylogowanie')
    response.delete_cookie(COOKIE,path='/',httponly=True,secure=SECURE,samesite='strict')
    return {'status':'wylogowano'}
@app.get('/api/system/metrics')
def system_metrics(request:Request):
    require_permission(request, 'monitoring.read'); memory=psutil.virtual_memory(); disk=psutil.disk_usage('/'); net=psutil.net_io_counters()
    return {'cpu_percent':psutil.cpu_percent(interval=0.15),'memory_percent':memory.percent,'memory_used_gb':round(memory.used/1024**3,2),'memory_total_gb':round(memory.total/1024**3,2),'disk_percent':disk.percent,'disk_used_gb':round(disk.used/1024**3,1),'disk_total_gb':round(disk.total/1024**3,1),'uptime_seconds':int(time.time()-psutil.boot_time()),'network_sent_mb':round(net.bytes_sent/1024**2,1),'network_recv_mb':round(net.bytes_recv/1024**2,1),'hostname':os.uname().nodename,'platform':os.uname().sysname,'timestamp':datetime.now(timezone.utc).isoformat()}
@app.get('/api/admin/summary')
def admin_summary(request:Request):
    user=require_permission(request, 'users.read')
    with db_connect() as db: count=db.execute('SELECT COUNT(*) AS n FROM users').fetchone()['n']
    return {'users':count,'role':user['role']}
@app.get('/api/admin/users')
def list_users(request:Request):
    admin_user(request)
    with db_connect() as db: rows=db.execute('SELECT users.id,users.email,COALESCE(user_custom_roles.role_name,users.role) AS role,users.active,users.created_at FROM users LEFT JOIN user_custom_roles ON user_custom_roles.user_id=users.id ORDER BY users.id').fetchall()
    return {'users':[dict(row) for row in rows]}
@app.post('/api/admin/users')
def create_user(data:UserCreate,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może dodawać konta')
    with db_connect() as db:
        if db.execute('SELECT id FROM users WHERE email=?',(str(data.email).lower(),)).fetchone(): raise HTTPException(409,'Konto z tym adresem już istnieje')
        db.execute('INSERT INTO users(email,password_hash,role,active,created_at) VALUES(?,?,?,?,?)',(str(data.email).lower(),hash_password(data.password),data.role,1,datetime.now(timezone.utc).isoformat()))
        audit(db,actor['id'],'utworzenie_konta',str(data.email)+' / '+data.role)
    return {'status':'utworzono'}
@app.post('/api/admin/users/{user_id}/toggle')
def toggle_user(user_id:int,request:Request):
    actor=require_permission(request, 'users.manage')
    with db_connect() as db:
        target=db.execute('SELECT id,email,role,active FROM users WHERE id=?',(user_id,)).fetchone()
        if not target: raise HTTPException(404,'Nie znaleziono konta')
        if target['role']=='owner': raise HTTPException(403,'Konto właściciela jest chronione')
        if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może blokować konta')
        if actor['id']==user_id: raise HTTPException(400,'Nie możesz zablokować własnego konta')
        active=0 if target['active'] else 1; db.execute('UPDATE users SET active=? WHERE id=?',(active,user_id))
        if not active: db.execute('DELETE FROM sessions WHERE user_id=?',(user_id,))
        audit(db,actor['id'],'zmiana_statusu_konta',target['email']+' / '+('aktywne' if active else 'zablokowane'))
    return {'active':bool(active)}


@app.get('/api/admin/audit')
def list_audit(request:Request):
    require_permission(request, 'audit.read')
    with db_connect() as db:
        rows=db.execute("""SELECT audit_logs.id,audit_logs.action,audit_logs.detail,audit_logs.created_at,users.email
            FROM audit_logs LEFT JOIN users ON users.id=audit_logs.user_id
            ORDER BY audit_logs.id DESC LIMIT 200""").fetchall()
    return {'events':[dict(row) for row in rows]}


@app.get('/api/auth/permissions')
def auth_permissions(request:Request):
    """Uprawnienia bieżącego konta; źródłem prawdy pozostaje backend."""
    user=current_user(request)
    return {'role':user['role'],'permissions':user_permissions(user)}


@app.get('/api/admin/roles')
def list_roles(request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    with db_connect() as db:
        rows=db.execute('SELECT name,permissions_json,created_at,updated_at FROM custom_roles ORDER BY name').fetchall()
    return {'roles':[{'name':row['name'],'permissions':json.loads(row['permissions_json']),'created_at':row['created_at'],'updated_at':row['updated_at']} for row in rows]}


@app.post('/api/admin/roles')
def create_role(data:CustomRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    name=data.name.strip()
    if name.lower() in {'owner','administrator','operator','observer'}:
        raise HTTPException(400,'Ta nazwa jest zarezerwowana')
    invalid=sorted(set(data.permissions)-set(AVAILABLE_PERMISSIONS))
    if invalid: raise HTTPException(422,'Nieznane uprawnienia: '+', '.join(invalid))
    now=datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        try:
            db.execute('INSERT INTO custom_roles(name,permissions_json,created_by,created_at,updated_at) VALUES(?,?,?,?,?)',(name,json.dumps(sorted(set(data.permissions))),actor['id'],now,now))
        except sqlite3.IntegrityError:
            raise HTTPException(409,'Rola o tej nazwie już istnieje')
        audit(db,actor['id'],'utworzenie_roli',name)
    return {'status':'utworzono','name':name}


@app.put('/api/admin/roles/{role_name}')
def update_role(role_name:str,data:CustomRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    if role_name.lower() in {'owner','administrator','operator','observer'} or data.name.lower() in {'owner','administrator','operator','observer'}:
        raise HTTPException(400,'Nie można modyfikować ról systemowych')
    invalid=sorted(set(data.permissions)-set(AVAILABLE_PERMISSIONS))
    if invalid: raise HTTPException(422,'Nieznane uprawnienia: '+', '.join(invalid))
    now=datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        if not db.execute('SELECT name FROM custom_roles WHERE name=?',(role_name,)).fetchone():
            raise HTTPException(404,'Nie znaleziono roli')
        if data.name.lower()!=role_name.lower():
            if db.execute('SELECT name FROM custom_roles WHERE name=?',(data.name,)).fetchone():
                raise HTTPException(409,'Rola o tej nazwie już istnieje')
            assigned=db.execute('SELECT COUNT(*) AS n FROM user_custom_roles WHERE role_name=?',(role_name,)).fetchone()['n']
            if assigned:
                raise HTTPException(409,'Najpierw przypisz użytkownikom inną rolę, a potem zmień nazwę tej roli')
        db.execute('UPDATE custom_roles SET name=?,permissions_json=?,updated_at=? WHERE name=?',(data.name,json.dumps(sorted(set(data.permissions))),now,role_name))
        audit(db,actor['id'],'edycja_roli',role_name+' -> '+data.name)
    return {'status':'zaktualizowano','name':data.name}


@app.delete('/api/admin/roles/{role_name}')
def delete_role(role_name:str,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    with db_connect() as db:
        if not db.execute('SELECT name FROM custom_roles WHERE name=?',(role_name,)).fetchone():
            raise HTTPException(404,'Nie znaleziono roli')
        assigned=db.execute('SELECT COUNT(*) AS n FROM user_custom_roles WHERE role_name=?',(role_name,)).fetchone()['n']
        if assigned: raise HTTPException(409,'Nie można usunąć roli przypisanej do użytkowników')
        db.execute('DELETE FROM custom_roles WHERE name=?',(role_name,))
        audit(db,actor['id'],'usuniecie_roli',role_name)
    return {'status':'usunięto'}


@app.put('/api/admin/users/{user_id}/role')
def assign_user_role(user_id:int,data:AssignRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może przypisywać role')
    with db_connect() as db:
        target=db.execute('SELECT id,email,role FROM users WHERE id=?',(user_id,)).fetchone()
        if not target: raise HTTPException(404,'Nie znaleziono konta')
        if target['role']=='owner': raise HTTPException(403,'Nie można zmieniać roli właściciela')
        custom=db.execute('SELECT name FROM custom_roles WHERE name=?',(data.role,)).fetchone()
        if custom:
            db.execute('INSERT INTO user_custom_roles(user_id,role_name) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET role_name=excluded.role_name',(user_id,data.role))
        elif data.role in {'administrator','operator','observer'}:
            db.execute('DELETE FROM user_custom_roles WHERE user_id=?',(user_id,))
            db.execute('UPDATE users SET role=? WHERE id=?',(data.role,user_id))
        else:
            raise HTTPException(404,'Nie znaleziono roli')
        audit(db,actor['id'],'zmiana_roli_uzytkownika',target['email']+' / '+data.role)
    return {'status':'zaktualizowano','role':data.role}
)
    permissions:list[str]=Field(min_length=1,max_length=50)
class AssignRoleInput(BaseModel):
    role:str=Field(min_length=3,max_length=40)
def current_user(request):
    token=request.cookies.get(COOKIE)
    if not token: raise HTTPException(401,'Wymagane logowanie')
    with db_connect() as db:
        row=db.execute('SELECT users.id,users.email,COALESCE(user_custom_roles.role_name,users.role) AS role,users.active FROM sessions JOIN users ON users.id=sessions.user_id LEFT JOIN user_custom_roles ON user_custom_roles.user_id=users.id WHERE sessions.token_hash=? AND sessions.expires_at>=?',(token_hash(token),int(time.time()))).fetchone()
    if not row or not row['active']: raise HTTPException(401,'Sesja wygasła lub konto jest zablokowane')
    return {'id':row['id'],'email':row['email'],'role':row['role']}
def user_permissions(user):
    with db_connect() as db:
        row=db.execute('SELECT custom_roles.permissions_json FROM user_custom_roles JOIN custom_roles ON custom_roles.name=user_custom_roles.role_name WHERE user_custom_roles.user_id=?',(user['id'],)).fetchone()
    if row:
        try: return json.loads(row['permissions_json'])
        except (ValueError,TypeError): return []
    return permissions_for_role(user['role'])
def require_permission(request, permission):
    user=current_user(request)
    permissions=user_permissions(user)
    if '*' not in permissions and permission not in permissions:
        raise HTTPException(403,'Brak uprawnień do wykonania tej operacji')
    return user

def admin_user(request):
    return require_permission(request, 'users.read')
@app.on_event('startup')
def startup(): init_db()
@app.get('/')
def root(): return {'message':'EnCiK VPS Manager API','docs':'/docs'}
@app.get('/api/health')
def health(): return {'status':'online','service':'EnCiK VPS Manager API','timestamp':datetime.now(timezone.utc).isoformat()}
@app.post('/api/auth/login')
def login(data:LoginInput,response:Response,request:Request):
    email=data.email.strip().lower(); now=int(time.time())
    # Adres pobieramy z połączenia TCP. Nie ufamy nagłówkom X-Forwarded-For,
    # dopóki aplikacja nie działa za jawnie skonfigurowanym zaufanym proxy.
    client_ip=request.client.host if request.client else 'unknown'
    with db_connect() as db:
        ip_attempt=db.execute('SELECT failures,window_started,locked_until FROM login_ip_attempts WHERE ip=?',(client_ip,)).fetchone()
        if ip_attempt and ip_attempt['locked_until']>now:
            raise HTTPException(429,'Zbyt wiele prób logowania z tego adresu. Spróbuj ponownie za 15 minut.')
        if ip_attempt and now-ip_attempt['window_started']>=900:
            db.execute('DELETE FROM login_ip_attempts WHERE ip=?',(client_ip,))
        attempt=db.execute('SELECT failures,locked_until FROM login_attempts WHERE email=?',(email,)).fetchone()
        if attempt and attempt['locked_until']>now: raise HTTPException(429,'Za dużo prób logowania. Spróbuj ponownie za 15 minut.')
        user=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
        if not user or not user['active'] or not verify_password(data.password,user['password_hash']):
            failures=(attempt['failures'] if attempt else 0)+1; locked=now+900 if failures>=5 else 0
            db.execute('INSERT INTO login_attempts(email,failures,locked_until) VALUES(?,?,?) ON CONFLICT(email) DO UPDATE SET failures=excluded.failures,locked_until=excluded.locked_until',(email,failures,locked))
            ip_failures=(ip_attempt['failures'] if ip_attempt and now-ip_attempt['window_started']<900 else 0)+1
            window_started=ip_attempt['window_started'] if ip_attempt and now-ip_attempt['window_started']<900 else now
            ip_locked=now+900 if ip_failures>=20 else 0
            db.execute('INSERT INTO login_ip_attempts(ip,failures,window_started,locked_until) VALUES(?,?,?,?) ON CONFLICT(ip) DO UPDATE SET failures=excluded.failures,window_started=excluded.window_started,locked_until=excluded.locked_until',(client_ip,ip_failures,window_started,ip_locked))
            db.commit()  # Zachowaj licznik błędnych prób przed zwróceniem błędu.
            raise HTTPException(401,'Nieprawidłowy e-mail lub hasło')
        db.execute('DELETE FROM login_attempts WHERE email=?',(email,))
        db.execute('DELETE FROM login_ip_attempts WHERE ip=?',(client_ip,))
        token=secrets.token_urlsafe(48); db.execute('INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)',(token_hash(token),user['id'],now+TTL))
        audit(db,user['id'],'logowanie','Poprawne logowanie')
    response.set_cookie(COOKIE,token,httponly=True,secure=SECURE,samesite='strict',max_age=TTL,path='/')
    return {'user':{'email':user['email'],'role':user['role']},'expires_in':TTL}
@app.get('/api/auth/me')
def me(request:Request): return {'user':current_user(request)}
@app.post('/api/auth/logout')
def logout(request:Request,response:Response):
    token=request.cookies.get(COOKIE)
    if token:
        with db_connect() as db:
            row=db.execute('SELECT user_id FROM sessions WHERE token_hash=?',(token_hash(token),)).fetchone()
            db.execute('DELETE FROM sessions WHERE token_hash=?',(token_hash(token),))
            if row: audit(db,row['user_id'],'wylogowanie')
    response.delete_cookie(COOKIE,path='/',httponly=True,secure=SECURE,samesite='strict')
    return {'status':'wylogowano'}
@app.get('/api/system/metrics')
def system_metrics(request:Request):
    require_permission(request, 'monitoring.read'); memory=psutil.virtual_memory(); disk=psutil.disk_usage('/'); net=psutil.net_io_counters()
    return {'cpu_percent':psutil.cpu_percent(interval=0.15),'memory_percent':memory.percent,'memory_used_gb':round(memory.used/1024**3,2),'memory_total_gb':round(memory.total/1024**3,2),'disk_percent':disk.percent,'disk_used_gb':round(disk.used/1024**3,1),'disk_total_gb':round(disk.total/1024**3,1),'uptime_seconds':int(time.time()-psutil.boot_time()),'network_sent_mb':round(net.bytes_sent/1024**2,1),'network_recv_mb':round(net.bytes_recv/1024**2,1),'hostname':os.uname().nodename,'platform':os.uname().sysname,'timestamp':datetime.now(timezone.utc).isoformat()}
@app.get('/api/admin/summary')
def admin_summary(request:Request):
    user=require_permission(request, 'users.read')
    with db_connect() as db: count=db.execute('SELECT COUNT(*) AS n FROM users').fetchone()['n']
    return {'users':count,'role':user['role']}
@app.get('/api/admin/users')
def list_users(request:Request):
    admin_user(request)
    with db_connect() as db: rows=db.execute('SELECT users.id,users.email,COALESCE(user_custom_roles.role_name,users.role) AS role,users.active,users.created_at FROM users LEFT JOIN user_custom_roles ON user_custom_roles.user_id=users.id ORDER BY users.id').fetchall()
    return {'users':[dict(row) for row in rows]}
@app.post('/api/admin/users')
def create_user(data:UserCreate,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może dodawać konta')
    with db_connect() as db:
        if db.execute('SELECT id FROM users WHERE email=?',(str(data.email).lower(),)).fetchone(): raise HTTPException(409,'Konto z tym adresem już istnieje')
        db.execute('INSERT INTO users(email,password_hash,role,active,created_at) VALUES(?,?,?,?,?)',(str(data.email).lower(),hash_password(data.password),data.role,1,datetime.now(timezone.utc).isoformat()))
        audit(db,actor['id'],'utworzenie_konta',str(data.email)+' / '+data.role)
    return {'status':'utworzono'}
@app.post('/api/admin/users/{user_id}/toggle')
def toggle_user(user_id:int,request:Request):
    actor=require_permission(request, 'users.manage')
    with db_connect() as db:
        target=db.execute('SELECT id,email,role,active FROM users WHERE id=?',(user_id,)).fetchone()
        if not target: raise HTTPException(404,'Nie znaleziono konta')
        if target['role']=='owner': raise HTTPException(403,'Konto właściciela jest chronione')
        if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może blokować konta')
        if actor['id']==user_id: raise HTTPException(400,'Nie możesz zablokować własnego konta')
        active=0 if target['active'] else 1; db.execute('UPDATE users SET active=? WHERE id=?',(active,user_id))
        if not active: db.execute('DELETE FROM sessions WHERE user_id=?',(user_id,))
        audit(db,actor['id'],'zmiana_statusu_konta',target['email']+' / '+('aktywne' if active else 'zablokowane'))
    return {'active':bool(active)}


@app.get('/api/admin/audit')
def list_audit(request:Request):
    require_permission(request, 'audit.read')
    with db_connect() as db:
        rows=db.execute("""SELECT audit_logs.id,audit_logs.action,audit_logs.detail,audit_logs.created_at,users.email
            FROM audit_logs LEFT JOIN users ON users.id=audit_logs.user_id
            ORDER BY audit_logs.id DESC LIMIT 200""").fetchall()
    return {'events':[dict(row) for row in rows]}


@app.get('/api/auth/permissions')
def auth_permissions(request:Request):
    """Uprawnienia bieżącego konta; źródłem prawdy pozostaje backend."""
    user=current_user(request)
    return {'role':user['role'],'permissions':user_permissions(user)}


@app.get('/api/admin/roles')
def list_roles(request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    with db_connect() as db:
        rows=db.execute('SELECT name,permissions_json,created_at,updated_at FROM custom_roles ORDER BY name').fetchall()
    return {'roles':[{'name':row['name'],'permissions':json.loads(row['permissions_json']),'created_at':row['created_at'],'updated_at':row['updated_at']} for row in rows]}


@app.post('/api/admin/roles')
def create_role(data:CustomRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    name=data.name.strip()
    if name.lower() in {'owner','administrator','operator','observer'}:
        raise HTTPException(400,'Ta nazwa jest zarezerwowana')
    invalid=sorted(set(data.permissions)-set(AVAILABLE_PERMISSIONS))
    if invalid: raise HTTPException(422,'Nieznane uprawnienia: '+', '.join(invalid))
    now=datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        try:
            db.execute('INSERT INTO custom_roles(name,permissions_json,created_by,created_at,updated_at) VALUES(?,?,?,?,?)',(name,json.dumps(sorted(set(data.permissions))),actor['id'],now,now))
        except sqlite3.IntegrityError:
            raise HTTPException(409,'Rola o tej nazwie już istnieje')
        audit(db,actor['id'],'utworzenie_roli',name)
    return {'status':'utworzono','name':name}


@app.put('/api/admin/roles/{role_name}')
def update_role(role_name:str,data:CustomRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    if role_name.lower() in {'owner','administrator','operator','observer'} or data.name.lower() in {'owner','administrator','operator','observer'}:
        raise HTTPException(400,'Nie można modyfikować ról systemowych')
    invalid=sorted(set(data.permissions)-set(AVAILABLE_PERMISSIONS))
    if invalid: raise HTTPException(422,'Nieznane uprawnienia: '+', '.join(invalid))
    now=datetime.now(timezone.utc).isoformat()
    with db_connect() as db:
        if not db.execute('SELECT name FROM custom_roles WHERE name=?',(role_name,)).fetchone():
            raise HTTPException(404,'Nie znaleziono roli')
        if data.name.lower()!=role_name.lower():
            if db.execute('SELECT name FROM custom_roles WHERE name=?',(data.name,)).fetchone():
                raise HTTPException(409,'Rola o tej nazwie już istnieje')
            assigned=db.execute('SELECT COUNT(*) AS n FROM user_custom_roles WHERE role_name=?',(role_name,)).fetchone()['n']
            if assigned:
                raise HTTPException(409,'Najpierw przypisz użytkownikom inną rolę, a potem zmień nazwę tej roli')
        db.execute('UPDATE custom_roles SET name=?,permissions_json=?,updated_at=? WHERE name=?',(data.name,json.dumps(sorted(set(data.permissions))),now,role_name))
        audit(db,actor['id'],'edycja_roli',role_name+' -> '+data.name)
    return {'status':'zaktualizowano','name':data.name}


@app.delete('/api/admin/roles/{role_name}')
def delete_role(role_name:str,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może zarządzać rolami')
    with db_connect() as db:
        if not db.execute('SELECT name FROM custom_roles WHERE name=?',(role_name,)).fetchone():
            raise HTTPException(404,'Nie znaleziono roli')
        assigned=db.execute('SELECT COUNT(*) AS n FROM user_custom_roles WHERE role_name=?',(role_name,)).fetchone()['n']
        if assigned: raise HTTPException(409,'Nie można usunąć roli przypisanej do użytkowników')
        db.execute('DELETE FROM custom_roles WHERE name=?',(role_name,))
        audit(db,actor['id'],'usuniecie_roli',role_name)
    return {'status':'usunięto'}


@app.put('/api/admin/users/{user_id}/role')
def assign_user_role(user_id:int,data:AssignRoleInput,request:Request):
    actor=require_permission(request, 'users.manage')
    if actor['role']!='owner': raise HTTPException(403,'Tylko właściciel może przypisywać role')
    with db_connect() as db:
        target=db.execute('SELECT id,email,role FROM users WHERE id=?',(user_id,)).fetchone()
        if not target: raise HTTPException(404,'Nie znaleziono konta')
        if target['role']=='owner': raise HTTPException(403,'Nie można zmieniać roli właściciela')
        custom=db.execute('SELECT name FROM custom_roles WHERE name=?',(data.role,)).fetchone()
        if custom:
            db.execute('INSERT INTO user_custom_roles(user_id,role_name) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET role_name=excluded.role_name',(user_id,data.role))
        elif data.role in {'administrator','operator','observer'}:
            db.execute('DELETE FROM user_custom_roles WHERE user_id=?',(user_id,))
            db.execute('UPDATE users SET role=? WHERE id=?',(data.role,user_id))
        else:
            raise HTTPException(404,'Nie znaleziono roli')
        audit(db,actor['id'],'zmiana_roli_uzytkownika',target['email']+' / '+data.role)
    return {'status':'zaktualizowano','role':data.role}
