# EnCiK VPS Manager

Autorski panel administracyjny VPS. Interfejs po polsku, ciemny styl z neonowymi akcentami, monitoring na żywo i kontrola dostępu RBAC.

## Stos technologiczny
- React + Vite
- Python + FastAPI
- SQLite w trybie WAL
- psutil do odczytu parametrów systemowych
- GitHub Actions do kontroli jakości

## Funkcje dostępne w aktualnej gałęzi
- Logowanie z sesją HTTP-only, haszowaniem haseł i ograniczaniem prób logowania.
- Monitoring CPU, RAM, dysku, czasu pracy i transferu sieciowego.
- Podgląd usług systemd w trybie tylko do odczytu.
- Konta użytkowników i ochrona konta właściciela.
- Własne role i uprawnienia sprawdzane po stronie backendu.
- Wygasanie przypisanych ról własnych.
- Rejestrowanie stron/domen oraz ograniczanie dostępu użytkowników do wskazanych stron.
- Wygasanie dostępu do poszczególnych stron.
- Dziennik audytowy.
- Kolejka wniosków o zatwierdzenie operacji z decyzją i audytem.
- Polski interfejs do zarządzania rolami i wnioskami o zatwierdzenie.

## Moduły wymagające dalszej implementacji
Terminal, menedżer plików, kopie zapasowe, zarządzanie bazami danych, pełne zarządzanie DNS/TLS, wdrożenia stron WWW, integracja AI oraz wykonywanie zatwierdzonych operacji wymagają osobnych modułów i testów. Wnioski w kolejce zatwierdzeń są obecnie rejestrowane i rozpatrywane, ale samo zatwierdzenie nie wykonuje operacji.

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
Ustaw na serwerze zmienne środowiskowe `ENCiK_OWNER_EMAIL` i `ENCiK_OWNER_PASSWORD` przed pierwszym uruchomieniem backendu. Hasło musi być długie i unikalne. Konto właściciela jest tworzone tylko wtedy, gdy podany e-mail nie istnieje w bazie.

## Konfiguracja produkcyjna
Skopiuj `.env.example` do prywatnego pliku środowiskowego poza repozytorium. Ustaw `ENCiK_COOKIE_SECURE=true` i `ENCiK_ALLOWED_ORIGIN` na docelowy adres HTTPS. Nie commituj pliku `.env`.

Przed wystawieniem panelu publicznie wymagane są: testy CI, HTTPS, silne sekrety, kopia bazy danych, ograniczony dostęp do serwera i testy bezpieczeństwa.
