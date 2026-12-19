#!/usr/bin/env bash
set -Eeuo pipefail

APP_DIR="/opt/encik-vps-manager"
BRANCH="main"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Uruchom skrypt jako root: sudo bash deploy/deploy.sh"
  exit 1
fi

if ! id encik >/dev/null 2>&1; then
  echo "Brak użytkownika systemowego encik. Utwórz go przed wdrożeniem."
  exit 1
fi

if [[ ! -f /etc/encik-vps-manager.env ]]; then
  echo "Brak /etc/encik-vps-manager.env. Skonfiguruj sekrety przed wdrożeniem."
  exit 1
fi
chown root:root /etc/encik-vps-manager.env
chmod 600 /etc/encik-vps-manager.env

if [[ ! -f /etc/systemd/system/encik-vps-manager.service ]]; then
  echo "Brak usługi systemd. Zainstaluj deploy/encik-vps-manager.service."
  exit 1
fi

if [[ ! -d "$APP_DIR/.git" ]]; then
  echo "Brak repozytorium w $APP_DIR. Najpierw skonfiguruj klucz wdrożeniowy SSH i sklonuj repo."
  exit 1
fi

cd "$APP_DIR"
git fetch origin "$BRANCH"
git checkout "$BRANCH"
git pull --ff-only origin "$BRANCH"

python3 -m venv "$APP_DIR/backend/.venv"
"$APP_DIR/backend/.venv/bin/pip" install --upgrade pip
"$APP_DIR/backend/.venv/bin/pip" install -r "$APP_DIR/backend/requirements.txt"

cd "$APP_DIR/frontend"
if [[ -f package-lock.json ]]; then
  npm ci
else
  echo "Pierwsze wdrożenie: generowanie pliku blokady zależności."
  npm install
fi
npm run build

install -d -o encik -g encik "$APP_DIR/data"
chown -R encik:encik "$APP_DIR/data"
systemctl daemon-reload
systemctl restart encik-vps-manager
systemctl --no-pager --full status encik-vps-manager
curl --fail --silent http://127.0.0.1:8010/api/health
echo
echo "Wdrożenie zakończone."
