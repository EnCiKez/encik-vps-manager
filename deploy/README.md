# Wdrożenie na VPS

Pliki są szablonami dla osobnej aplikacji `control.encik.pl`. Nie zmieniają konfiguracji istniejącej witryny `encik.pl`.

## Wymagania

- Debian/Ubuntu, Nginx, Certbot, Python 3, Node.js LTS i Git.
- Prywatny klucz wdrożeniowy SSH na serwerze z dostępem tylko do odczytu repozytorium `EnCiKez/encik-vps-manager`.
- Rekord DNS `control.encik.pl` wskazujący na IP VPS.
- Użytkownik systemowy `encik`.

## Ważne przed produkcją

Nie wystawiaj panelu publicznie przed zakończeniem testów bezpieczeństwa, konfiguracją HTTPS i ustawieniem sekretów. Plik środowiskowy musi być poza repozytorium i mieć uprawnienia `0600`.

## Konfiguracja

1. Utwórz użytkownika systemowego `encik` i katalog `/opt/encik-vps-manager`.
2. Dodaj klucz SSH jako deploy key repozytorium z uprawnieniami tylko do odczytu.
3. Sklonuj repozytorium do `/opt/encik-vps-manager`.
4. Utwórz `/etc/encik-vps-manager.env` na podstawie `.env.example`. Ustaw silne, unikalne hasło właściciela, `ENCiK_COOKIE_SECURE=true`, `ENCiK_ENABLE_API_DOCS=false`, `ENCiK_ALLOWED_ORIGIN=https://control.encik.pl` oraz ścieżkę bazy danych i katalogu plików (domyślnie `/var/www`). Ogranicz dostęp: `chmod 600 /etc/encik-vps-manager.env`.
5. Zainstaluj zależności systemowe: Python venv, Node.js LTS, Nginx oraz Certbot z wtyczką Nginx.
6. Zainstaluj `encik-vps-manager.service`, `encik-vps-backup.service` i `encik-vps-backup.timer` do `/etc/systemd/system/`. Skopiuj konfigurację Nginx z `control.encik.pl.nginx.conf` do `/etc/nginx/sites-available/`. Włącz konfigurację i sprawdź `nginx -t`.
7. Wydaj certyfikat TLS: `sudo certbot --nginx -d control.encik.pl`. Sprawdź, czy Certbot skonfigurował przekierowanie HTTP na HTTPS.
8. Dopiero po sprawdzeniu HTTPS włącz usługę i uruchom `sudo bash deploy/deploy.sh`.\n9. Włącz codzienny harmonogram kopii: `sudo systemctl daemon-reload && sudo systemctl enable --now encik-vps-backup.timer`. Kopia jest tworzona codziennie około 03:00, a skrypt zachowuje 30 najnowszych kopii automatycznych.\n10. Sprawdź harmonogram poleceniem `systemctl list-timers encik-vps-backup.timer`. Testową kopię uruchom przez `sudo systemctl start encik-vps-backup.service`.

Przy `ENCiK_COOKIE_SECURE=true` panel musi być otwierany przez HTTPS.

Skrypt wdrożeniowy aktualizuje tylko katalog projektu, buduje frontend i restartuje usługę na porcie 8010. Nie dotyka konfiguracji `encik.pl`.
