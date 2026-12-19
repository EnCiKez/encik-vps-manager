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


def test_custom_role_expiry_requires_timezone_and_future_date(client):
    from datetime import datetime, timedelta, timezone

    login(client)
    client.post("/api/admin/roles", json={
        "name": "temporary_webmaster",
        "permissions": ["dashboard.read", "sites.read"],
    })
    client.post("/api/admin/users", json={
        "email": "temporary@example.com",
        "password": "StrongTemporaryPassword!2026",
        "role": "observer",
    })
    user_id = next(
        u["id"] for u in client.get("/api/admin/users").json()["users"]
        if u["email"] == "temporary@example.com"
    )
    naive = client.put(f"/api/admin/users/{user_id}/role", json={
        "role": "temporary_webmaster",
        "expires_at": "2030-01-01T00:00:00",
    })
    assert naive.status_code == 422
    expired = client.put(f"/api/admin/users/{user_id}/role", json={
        "role": "temporary_webmaster",
        "expires_at": "2020-01-01T00:00:00Z",
    })
    assert expired.status_code == 422
    expiry = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    assigned = client.put(f"/api/admin/users/{user_id}/role", json={
        "role": "temporary_webmaster",
        "expires_at": expiry,
    })
    assert assigned.status_code == 200
    assert assigned.json()["expires_at"] is not None
    client.post("/api/auth/logout")
    login(client, "temporary@example.com", "StrongTemporaryPassword!2026")
    assert client.get("/api/auth/permissions").json()["role"] == "temporary_webmaster"
    client.post("/api/auth/logout")
    with main.db_connect() as db:
        db.execute(
            "UPDATE user_custom_roles SET expires_at=? WHERE user_id=?",
            ("2020-01-01T00:00:00+00:00", user_id),
        )
    login(client, "temporary@example.com", "StrongTemporaryPassword!2026")
    assert client.get("/api/auth/permissions").json()["role"] == "observer"


def test_approval_requests_are_audited_and_cannot_be_decided_twice(client):
    login(client)
    client.post("/api/admin/users", json={
        "email": "operator-approval@example.com",
        "password": "StrongApprovalPassword!2026",
        "role": "operator",
    })
    client.post("/api/auth/logout")
    login(client, "operator-approval@example.com", "StrongApprovalPassword!2026")
    created = client.post("/api/approvals", json={
        "title": "Restart usługi nginx",
        "operation": "service.restart",
        "target": "nginx.service",
        "details": "Wymagany restart po aktualizacji konfiguracji.",
    })
    assert created.status_code == 200
    request_id = created.json()["request_id"]
    own = client.get("/api/approvals")
    assert own.status_code == 200
    assert own.json()["requests"][0]["status"] == "pending"
    client.post("/api/auth/logout")
    login(client)
    all_requests = client.get("/api/approvals")
    assert all_requests.status_code == 200
    decision = client.post(f"/api/approvals/{request_id}/decision", json={
        "decision": "approved",
        "note": "Zatwierdzono po weryfikacji.",
    })
    assert decision.status_code == 200
    repeated = client.post(f"/api/approvals/{request_id}/decision", json={
        "decision": "rejected",
        "note": "Próba ponownej decyzji.",
    })
    assert repeated.status_code == 409
    audit = client.get("/api/admin/audit").json()["events"]
    assert any(event["action"] == "wniosek_o_zatwierdzenie" for event in audit)
    assert any(event["action"] == "rozpatrzenie_wniosku" for event in audit)


def test_site_access_can_expire_without_affecting_other_accounts(client):
    from datetime import datetime, timedelta, timezone

    login(client)
    site = client.post("/api/sites", json={
        "name": "Strona czasowa",
        "domain": "czasowa.example",
        "root_path": "/var/www/czasowa",
    }).json()
    client.post("/api/admin/users", json={
        "email": "temporary-site@example.com",
        "password": "StrongTemporarySitePassword!2026",
        "role": "operator",
    })
    user_id = next(
        u["id"] for u in client.get("/api/admin/users").json()["users"]
        if u["email"] == "temporary-site@example.com"
    )
    expiry = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assigned = client.put(f"/api/admin/users/{user_id}/sites", json={
        "site_ids": [site["site_id"]],
        "access_level": "read",
        "expires_at": expiry,
    })
    assert assigned.status_code == 200
    assert assigned.json()["expires_at"] is not None
    client.post("/api/auth/logout")
    login(client, "temporary-site@example.com", "StrongTemporarySitePassword!2026")
    assert len(client.get("/api/sites").json()["sites"]) == 1
    client.post("/api/auth/logout")
    with main.db_connect() as db:
        db.execute(
            "UPDATE user_site_access SET expires_at=? WHERE user_id=?",
            ("2020-01-01T00:00:00+00:00", user_id),
        )
    login(client, "temporary-site@example.com", "StrongTemporarySitePassword!2026")
    assert client.get("/api/sites").json()["sites"] == []
    assert client.get(f"/api/sites/{site['site_id']}").status_code == 404
