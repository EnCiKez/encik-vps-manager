import pytest
from fastapi.testclient import TestClient

from backend.app import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setenv("ENCiK_OWNER_EMAIL", "owner@example.com")
    monkeypatch.setenv("ENCiK_OWNER_PASSWORD", "StrongOwnerPassword!2026")
    main.init_db()
    with TestClient(main.app) as test_client:
        yield test_client


def login(client, email="owner@example.com", password="StrongOwnerPassword!2026"):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response


def test_owner_can_create_user_and_view_audit(client):
    login(client)
    created = client.post("/api/admin/users", json={
        "email": "operator@example.com",
        "password": "StrongOperatorPassword!2026",
        "role": "operator",
    })
    assert created.status_code == 200
    users = client.get("/api/admin/users")
    assert users.status_code == 200
    assert any(u["email"] == "operator@example.com" for u in users.json()["users"])
    audit = client.get("/api/admin/audit")
    assert audit.status_code == 200
    assert any(e["action"] == "utworzenie_konta" for e in audit.json()["events"])


def test_owner_account_cannot_be_disabled(client):
    login(client)
    users = client.get("/api/admin/users").json()["users"]
    owner_id = next(u["id"] for u in users if u["role"] == "owner")
    response = client.post(f"/api/admin/users/{owner_id}/toggle")
    assert response.status_code == 403


def test_operator_cannot_access_admin_endpoints(client):
    login(client)
    created = client.post("/api/admin/users", json={
        "email": "operator@example.com",
        "password": "StrongOperatorPassword!2026",
        "role": "operator",
    })
    assert created.status_code == 200
    client.post("/api/auth/logout")
    login(client, "operator@example.com", "StrongOperatorPassword!2026")
    assert client.get("/api/admin/users").status_code == 403
    assert client.get("/api/admin/audit").status_code == 403


def test_unauthenticated_user_cannot_read_audit(client):
    assert client.get("/api/admin/audit").status_code == 401


def test_role_permissions_endpoint(client):
    login(client)
    owner_permissions = client.get("/api/auth/permissions")
    assert owner_permissions.status_code == 200
    assert "*" in owner_permissions.json()["permissions"]
    client.post("/api/admin/users", json={
        "email": "observer@example.com",
        "password": "StrongObserverPassword!2026",
        "role": "observer",
    })
    client.post("/api/auth/logout")
    login(client, "observer@example.com", "StrongObserverPassword!2026")
    permissions = client.get("/api/auth/permissions").json()["permissions"]
    assert "monitoring.read" in permissions
    assert "services.manage" not in permissions
    assert "*" not in permissions


def test_observer_permissions_are_enforced_by_api(client):
    login(client)
    created = client.post("/api/admin/users", json={
        "email": "observer-api@example.com",
        "password": "StrongObserverPassword!2026",
        "role": "observer",
    })
    assert created.status_code == 200
    client.post("/api/auth/logout")
    login(client, "observer-api@example.com", "StrongObserverPassword!2026")
    assert client.get("/api/system/metrics").status_code == 200
    assert client.get("/api/admin/users").status_code == 403
    assert client.get("/api/admin/audit").status_code == 403
    denied = client.post("/api/admin/users", json={
        "email": "blocked@example.com",
        "password": "StrongBlockedPassword!2026",
        "role": "operator",
    })
    assert denied.status_code == 403


def test_login_is_rate_limited_per_ip_across_different_emails(client):
    # Każda próba używa innego adresu e-mail, więc limit per konto nie zadziała.
    for index in range(20):
        response = client.post("/api/auth/login", json={
            "email": f"unknown-{index}@example.com",
            "password": "WrongPassword!2026",
        })
        assert response.status_code == 401
    blocked = client.post("/api/auth/login", json={
        "email": "another-account@example.com",
        "password": "WrongPassword!2026",
    })
    assert blocked.status_code == 429
    assert "adresu" in blocked.json()["detail"]


def test_owner_can_create_custom_role_and_assign_it(client):
    login(client)
    created_role = client.post('/api/admin/roles', json={
        'name': 'webmaster',
        'permissions': ['dashboard.read', 'sites.read', 'sites.manage'],
    })
    assert created_role.status_code == 200
    created_user = client.post('/api/admin/users', json={
        'email': 'webmaster@example.com',
        'password': 'StrongWebmasterPassword!2026',
        'role': 'observer',
    })
    assert created_user.status_code == 200
    users = client.get('/api/admin/users').json()['users']
    user_id = next(u['id'] for u in users if u['email'] == 'webmaster@example.com')
    assigned = client.put(f'/api/admin/users/{user_id}/role', json={'role': 'webmaster'})
    assert assigned.status_code == 200
    client.post('/api/auth/logout')
    login(client, 'webmaster@example.com', 'StrongWebmasterPassword!2026')
    permissions = client.get('/api/auth/permissions').json()
    assert permissions['role'] == 'webmaster'
    assert permissions['permissions'] == ['dashboard.read', 'sites.manage', 'sites.read']
    assert client.get('/api/system/metrics').status_code == 403
    assert client.get('/api/admin/users').status_code == 403


def test_custom_role_rejects_unknown_permissions_and_protects_assigned_role(client):
    login(client)
    invalid = client.post('/api/admin/roles', json={
        'name': 'bad-role',
        'permissions': ['root.execute'],
    })
    assert invalid.status_code == 422
    reserved = client.post('/api/admin/roles', json={
        'name': 'operator',
        'permissions': ['dashboard.read'],
    })
    assert reserved.status_code == 400
    client.post('/api/admin/roles', json={
        'name': 'designer',
        'permissions': ['dashboard.read'],
    })
    client.post('/api/admin/users', json={
        'email': 'designer@example.com',
        'password': 'StrongDesignerPassword!2026',
        'role': 'observer',
    })
    users = client.get('/api/admin/users').json()['users']
    user_id = next(u['id'] for u in users if u['email'] == 'designer@example.com')
    client.put(f'/api/admin/users/{user_id}/role', json={'role': 'designer'})
    assert client.delete('/api/admin/roles/designer').status_code == 409


def test_failed_attempts_do_not_lock_the_target_account(client):
    for _ in range(5):
        response = client.post('/api/auth/login', json={
            'email': 'owner@example.com',
            'password': 'WrongPassword!2026',
        })
        assert response.status_code == 401
    successful = client.post('/api/auth/login', json={
        'email': 'owner@example.com',
        'password': 'StrongOwnerPassword!2026',
    })
    assert successful.status_code == 200


def test_state_changing_requests_reject_foreign_origins(client):
    response = client.post(
        '/api/auth/login',
        headers={'Origin': 'https://attacker.example'},
        json={'email': 'owner@example.com', 'password': 'WrongPassword!2026'},
    )
    assert response.status_code == 403
    assert response.json()['detail'] == 'Niedozwolone źródło żądania'


def test_services_endpoint_returns_read_only_systemd_status(client, monkeypatch):
    from types import SimpleNamespace
    from backend.app import main

    login(client)
    monkeypatch.setattr(
        main.subprocess,
        'run',
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout='nginx.service loaded active running A high performance web server\nssh.service loaded active running OpenSSH server\n',
            stderr='',
        ),
    )
    response = client.get('/api/system/services')
    assert response.status_code == 200
    data = response.json()
    assert data['available'] is True
    assert data['count'] == 2
    assert data['services'][0]['name'] == 'nginx.service'


def test_site_access_is_restricted_to_assigned_domains(client):
    login(client)
    first = client.post('/api/sites', json={
        'name': 'Strona firmowa',
        'domain': 'firma.example',
        'root_path': '/var/www/firma',
    })
    second = client.post('/api/sites', json={
        'name': 'Sklep',
        'domain': 'sklep.example',
        'root_path': '/var/www/sklep',
    })
    assert first.status_code == 200
    assert second.status_code == 200
    created = client.post('/api/admin/users', json={
        'email': 'webmaster-sites@example.com',
        'password': 'StrongSitesPassword!2026',
        'role': 'operator',
    })
    assert created.status_code == 200
    users = client.get('/api/admin/users').json()['users']
    user_id = next(u['id'] for u in users if u['email'] == 'webmaster-sites@example.com')
    assigned = client.put(f'/api/admin/users/{user_id}/sites', json={
        'site_ids': [first.json()['site_id']],
        'access_level': 'read',
    })
    assert assigned.status_code == 200
    client.post('/api/auth/logout')
    login(client, 'webmaster-sites@example.com', 'StrongSitesPassword!2026')
    visible = client.get('/api/sites').json()['sites']
    assert [site['domain'] for site in visible] == ['firma.example']
    domains = client.get('/api/domains').json()['domains']
    assert [domain['domain'] for domain in domains] == ['firma.example']
    assert client.get(f"/api/sites/{first.json()['site_id']}").status_code == 200
    assert client.get(f"/api/sites/{second.json()['site_id']}").status_code == 404


def test_site_registry_rejects_invalid_domains_and_non_owner_changes(client):
    login(client)
    invalid = client.post('/api/sites', json={
        'name': 'Nieprawidłowa',
        'domain': 'to nie domena',
    })
    assert invalid.status_code == 422
    client.post('/api/admin/users', json={
        'email': 'operator-sites@example.com',
        'password': 'StrongOperatorPassword!2026',
        'role': 'operator',
    })
    client.post('/api/auth/logout')
    login(client, 'operator-sites@example.com', 'StrongOperatorPassword!2026')
    assert client.post('/api/sites', json={
        'name': 'Próba',
        'domain': 'proba.example',
    }).status_code == 403


def test_file_manager_is_read_only_and_blocks_path_traversal(client, tmp_path, monkeypatch):
    from backend.app import main

    root = tmp_path / 'webroot'
    site = root / 'firma'
    site.mkdir(parents=True)
    (site / 'index.html').write_text('<h1>Test</h1>', encoding='utf-8')
    (site / '.secret').write_text('hidden', encoding='utf-8')
    outside = tmp_path / 'outside'
    outside.mkdir()
    (outside / 'secret.txt').write_text('private', encoding='utf-8')
    (root / 'escape').symlink_to(outside, target_is_directory=True)
    monkeypatch.setattr(main, 'FILES_ROOT', root)
    login(client)

    listing = client.get('/api/files', params={'path': 'firma'})
    assert listing.status_code == 200
    assert listing.json()['parent'] == ''
    entries = listing.json()['entries']
    assert [entry['name'] for entry in entries] == ['index.html']
    assert entries[0]['size'] > 0
    assert client.get('/api/files', params={'path': '../../etc'}).status_code == 403
    assert client.get('/api/files', params={'path': 'escape'}).status_code == 403


def test_owner_can_create_private_database_backup(client, tmp_path, monkeypatch):
    from backend.app import main

    backup_dir = tmp_path / 'private-backups'
    monkeypatch.setattr(main, 'BACKUP_DIR', backup_dir)
    login(client)
    created = client.post('/api/system/backups')
    assert created.status_code == 200
    backup = created.json()['backup']
    backup_path = backup_dir / backup['name']
    assert backup_path.exists()
    assert backup_path.stat().st_mode & 0o777 == 0o600
    assert not list(backup_dir.glob('*.tmp'))
    listed = client.get('/api/system/backups')
    assert listed.status_code == 200
    assert listed.json()['backups'][0]['name'] == backup['name']


def test_database_info_exposes_only_safe_metadata(client):
    login(client)
    response = client.get('/api/system/database')
    assert response.status_code == 200
    data = response.json()
    assert data['engine'] == 'SQLite'
    assert data['database'] == 'EnCiK VPS Manager'
    assert data['table_count'] >= 5
    names = {table['name'] for table in data['tables']}
    assert {'users', 'sessions', 'audit_logs'}.issubset(names)
    assert 'path' not in data


def test_scheduled_backup_script_creates_verified_private_copy(client, tmp_path, monkeypatch):
    import os
    import subprocess
    import sys
    from backend.app import main

    backup_dir = tmp_path / 'scheduled-backups'
    env = os.environ.copy()
    env['ENCiK_DB_PATH'] = str(main.DB_PATH)
    env['ENCiK_BACKUP_DIR'] = str(backup_dir)
    result = subprocess.run(
        [sys.executable, 'deploy/backup_db.py'],
        cwd=str(main.BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    backups = list(backup_dir.glob('encik-auto-*.db'))
    assert len(backups) == 1
    assert backups[0].stat().st_mode & 0o777 == 0o600
    with __import__('sqlite3').connect(backups[0]) as backup:
        assert backup.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'


def test_user_can_change_password_and_revoke_all_old_sessions(client):
    from fastapi.testclient import TestClient

    login(client)
    with TestClient(main.app) as other_session:
        login(other_session)
        changed = client.post('/api/auth/change-password', json={
            'current_password': 'StrongOwnerPassword!2026',
            'new_password': 'EvenStrongerOwnerPassword!2027',
        })
        assert changed.status_code == 200
        assert client.get('/api/auth/me').status_code == 200
        assert other_session.get('/api/auth/me').status_code == 401
    client.post('/api/auth/logout')
    old_login = client.post('/api/auth/login', json={
        'email': 'owner@example.com',
        'password': 'StrongOwnerPassword!2026',
    })
    assert old_login.status_code == 401
    new_login = client.post('/api/auth/login', json={
        'email': 'owner@example.com',
        'password': 'EvenStrongerOwnerPassword!2027',
    })
    assert new_login.status_code == 200
