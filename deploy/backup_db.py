#!/usr/bin/env python3
"""Bezpieczna kopia SQLite uruchamiana przez systemd timer."""
import os
import secrets
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

APP_DIR = Path("/opt/encik-vps-manager")
DB_PATH = Path(os.getenv("ENCiK_DB_PATH", str(APP_DIR / "data" / "encik.db")))
BACKUP_DIR = Path(os.getenv("ENCiK_BACKUP_DIR", str(APP_DIR / "data" / "backups")))
RETENTION = 30


def main():
    if not DB_PATH.is_file():
        raise SystemExit(f"Brak pliku bazy danych: {DB_PATH}")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(BACKUP_DIR, 0o700)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"encik-auto-{stamp}-{secrets.token_hex(3)}.db"
    destination = BACKUP_DIR / filename
    temporary = BACKUP_DIR / (filename + ".tmp")
    source = None
    target = None
    check = None

    try:
        source = sqlite3.connect(DB_PATH, timeout=15)
        target = sqlite3.connect(temporary)
        source.backup(target)
        target.close()
        target = None
        check = sqlite3.connect(temporary)
        integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
        check.close()
        check = None
        if integrity != "ok":
            raise sqlite3.DatabaseError("Kontrola integralności kopii nie powiodła się")
        os.chmod(temporary, 0o600)
        os.replace(temporary, destination)
    except (sqlite3.Error, OSError) as exc:
        if target is not None:
            target.close()
        if check is not None:
            check.close()
        temporary.unlink(missing_ok=True)
        destination.unlink(missing_ok=True)
        raise SystemExit(f"Nie udało się utworzyć kopii: {exc}") from exc
    finally:
        if source is not None:
            source.close()

    backups = sorted(
        BACKUP_DIR.glob("encik-auto-*.db"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    for old_backup in backups[RETENTION:]:
        try:
            old_backup.unlink()
        except OSError as exc:
            print(f"Nie udało się usunąć starej kopii {old_backup.name}: {exc}", file=sys.stderr)

    size = destination.stat().st_size
    print(f"Utworzono kopię {filename} ({size} B)")


if __name__ == "__main__":
    main()
