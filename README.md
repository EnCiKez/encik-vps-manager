# EnCiK VPS Manager

Autorski panel administracyjny VPS. Interfejs po polsku, ciemny styl z neonowymi akcentami, monitoring na żywo i kontrola dostępu oparta na rolach.

## Stos technologiczny

- React + Vite
- Python + FastAPI
- SQLite w trybie WAL
- psutil do odczytu parametrów systemowych
- Nginx + systemd na serwerze produkcyjnym

## Funkcje dostępne w obecnym etapie

- Logowanie, sesje HTTP-only, hashowanie haseł PBKDF2, limit prób logowania według adresu IP oraz zmiana hasła z unieważnieniem pozostałych sesji.
- Kontrola Origin dla żądań zmieniających dane oraz nagłówki bezpieczeństwa.
- Role systemowe i własne role z indywidualnymi uprawnieniami sprawdzanymi na backendzie.
- Konta użytkowników, blokowanie kont i dziennik audytowy.
- Rejestr witryn i ograniczanie widoczności domen do przypisanych użytkownikowi stron.
- Monitoring CPU, RAM, dysku, czasu pracy i transferu sieciowego.
- Odczyt usług systemowych bez możliwości ich uruchamiania lub zatrzymywania.
- Menedżer plików tylko do odczytu z ograniczeniem katalogu i ochroną przed path traversal oraz symlinkami poza katalogiem.
- Podgląd metadanych wewnętrznej bazy SQLite.
- Ręczne i codzienne automatyczne kopie bazy danych, zapisywane poza katalogiem publicznym z uprawnieniami 0600; automatyczna retencja obejmuje 30 najnowszych kopii.
- Konfiguracja wdrożeniowa Nginx i systemd oraz kontrola plików wdrożeniowych w CI.

## Moduły wymagające dalszych prac

- Dwuetapowe uwierzytelnianie, zaproszenia e-mail i reset hasła.
- Integracja z zewnętrznymi bazami danych.
- Odczyt DNS, kontrola certyfikatów TLS i dostępności domen.
- Operacje zapisu w menedżerze plików oraz zarządzanie usługami.
- Przywracanie kopii zapasowych oraz pobieranie plików kopii z poziomu panelu.
- Bezpieczny agent VPS, terminal i asystent AI. Te funkcje pozostają zablokowane do czasu wdrożenia izolacji, zatwierdzania operacji i pełnego audytu.

## Uruchomienie lokalne

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Frontend korzysta z proxy Vite do API pod adresem 127.0.0.1:8000.

## Pierwsze konto właściciela

Ustaw zmienne środowiskowe `ENCiK_OWNER_EMAIL` i `ENCiK_OWNER_PASSWORD` przed pierwszym uruchomieniem backendu. Hasło musi być długie i unikalne. Konto właściciela jest tworzone tylko wtedy, gdy podany e-mail nie istnieje w bazie.

## Wdrożenie na VPS

Szczegółowa instrukcja znajduje się w [deploy/README.md](deploy/README.md). Panel działa pod osobną subdomeną `control.encik.pl` i nie zmienia konfiguracji istniejącej witryny `encik.pl`.

W środowisku produkcyjnym ustaw co najmniej:

- `ENCiK_COOKIE_SECURE=true`
- `ENCiK_ENABLE_API_DOCS=false`
- `ENCiK_ALLOWED_ORIGIN=https://control.encik.pl`
- `ENCiK_FILES_ROOT=/var/www`
- `ENCiK_BACKUP_DIR=/opt/encik-vps-manager/data/backups`

Nie wystawiaj panelu publicznie przed konfiguracją HTTPS, sekretów i uprawnień systemowych.

## Kontrola jakości

GitHub Actions sprawdza składnię backendu, testy API, budowanie produkcyjne frontendu oraz podstawową poprawność plików wdrożeniowych.
