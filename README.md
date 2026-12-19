# EnCiK VPS Manager

Polski panel administracyjny do zarządzania VPS-em, stronami WWW i usługami. Projekt rozwijany etapami, z naciskiem na bezpieczeństwo.

## Technologie
- Frontend: React + Vite
- Backend: Python + FastAPI
- Baza danych i logowanie: do wdrożenia w kolejnych etapach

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

## Stan projektu
Pierwszy etap zawiera polski interfejs demonstracyjny i podstawowe API statusu. Terminal, agent VPS, logowanie i operacje administracyjne zostaną dodane po zaprojektowaniu kontroli dostępu i audytu.

## Bezpieczeństwo
Nie wystawiaj panelu publicznie bez HTTPS, uwierzytelniania, autoryzacji po stronie backendu i ograniczenia dostępu do operacji administracyjnych. Nie przechowuj haseł ani kluczy w repozytorium.
