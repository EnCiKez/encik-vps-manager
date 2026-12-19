# Wdrożenie na VPS

Pliki są szablonami dla osobnej aplikacji `control.encik.pl`. Nie zmieniają konfiguracji istniejącej witryny `encik.pl`.

## Wymagania

- Debian/Ubuntu, Nginx, Python 3, Node.js LTS, Git.
- Prywatny klucz wdrożeniowy SSH na serwerze z dostępem tylko do odczytu repozytorium `EnCiKez/encik-vps-manager`.
- Rekord DNS `control.encik.pl` wskazujący na IP VPS.
- Użytkownik systemowy `encik`.

## Ważne przed produkcją

Obecny backend jest w trakcie rozbudowy. Nie wystawiaj go publicznie przed zakończeniem testów bezpieczeństwa, konfiguracją HTTPS, ograniczeniem dostępu do dokumentacji API oraz ustawieniem sekretów. Plik środowiskowy musi być poza repozytorium i mieć uprawnienia `0600`.

## Konfiguracja

1. Utwórz użytkownika systemowego `encik` i katalog `/opt/encik-vps-manager`.
2. Dodaj klucz SSH jako deploy key repozytorium z uprawnieniami tylko do odczytu.
3. Sklonuj repozytorium do `/opt/encik-vps-manager`.
4. Utwórz `/etc/encik-vps-manager.env` na podstawie `.env.example`. Ustaw silne, unikalne hasło właściciela, `ENCiK_COOKIE_SECURE=true`, `ENCiK_ALLOWED_ORIGIN=https://control.encik.pl` oraz ścieżkę bazy danych. Ogranicz dostęp: `chmod 600 /etc/encik-vps-manager.env`.
5. Zainstaluj zależności systemowe: Python venv, Node.js LTS i Nginx.
6. Zainstaluj usługę z `encik-vps-manager.service` do `/etc/systemd/system/`, a konfigurację Nginx z `control.encik.pl.nginx.conf` do `/etc/nginx/sites-available/`. Włącz konfigurację, sprawdź `nginx -t`.
7. Upewnij się, że certyfikat TLS dla subdomeny jest skonfigurowany. Dopiero wtedy włącz usługę i uruchom `sudo bash deploy/deploy.sh`.

Skrypt wdrożeniowy aktualizuje tylko katalog projektu, buduje frontend i restartuje usługę na porcie 8010. Nie dotyka konfiguracji `encik.pl`.
