# EnCiK VPS Manager

Autorski panel administracyjny VPS. Interfejs po polsku, ciemny styl z neonowymi akcentami, monitoring na żywo i bezpieczna baza pod dalszą automatyzację.

## Stos technologiczny
- React + Vite
- Python + FastAPI
- SQLite w trybie WAL
- psutil do odczytu parametrów systemowych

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

## Aktualny zakres
- Logowanie i sesje HTTP-only
- Ograniczanie prób logowania
- Odczyt CPU, RAM, dysku, czasu pracy i transferu sieciowego
- Konta użytkowników i podstawowe blokowanie kont z poziomu API
- Dziennik audytowy dla logowania i zmian kont
- Automatyczna kontrola składni backendu i budowania frontendu w GitHub Actions

Terminal, agent wykonujący polecenia, kopie zapasowe, wdrożenia i pełny interfejs zarządzania kontami wymagają kolejnych etapów. Nie wystawiaj panelu publicznie przed konfiguracją HTTPS, sekretów, kopii bazy i testów bezpieczeństwa.
