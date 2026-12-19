"""Centralna mapa uprawnień EnCiK VPS Manager.

Uprawnienia są wyliczane po stronie serwera. Frontend może ich używać
do prezentacji interfejsu, ale nigdy nie zastępuje kontroli endpointów.
"""
AVAILABLE_PERMISSIONS = [
    "dashboard.read", "monitoring.read", "sites.read", "sites.manage",
    "services.read", "services.manage", "databases.read", "databases.manage",
    "domains.read", "domains.manage", "files.read", "files.write",
    "backups.read", "backups.create", "audit.read", "users.read", "users.manage",
    "approvals.read", "approvals.request", "approvals.manage",
]

ROLE_PERMISSIONS = {
    "owner": ["*"],
    "administrator": [
        "dashboard.read", "monitoring.read", "sites.read", "sites.manage",
        "services.read", "services.manage", "databases.read", "databases.manage",
        "domains.read", "domains.manage", "files.read", "files.write",
        "backups.read", "backups.create", "audit.read", "users.read",
        "approvals.read", "approvals.request",
    ],
    "operator": [
        "dashboard.read", "monitoring.read", "sites.read", "services.read",
        "databases.read", "domains.read", "files.read", "approvals.read", "approvals.request",
    ],
    "observer": [
        "dashboard.read", "monitoring.read", "sites.read", "services.read",
        "databases.read", "domains.read",
    ],
}


def permissions_for_role(role: str) -> list[str]:
    """Zwraca kopię listy uprawnień przypisanych do roli."""
    return list(ROLE_PERMISSIONS.get(role, []))


def has_permission(role: str, permission: str) -> bool:
    """Sprawdza uprawnienie; właściciel ma pełny dostęp."""
    permissions = ROLE_PERMISSIONS.get(role, [])
    return "*" in permissions or permission in permissions
