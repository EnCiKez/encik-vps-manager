#!/usr/bin/env bash
set -Eeuo pipefail

APP_DIR="/opt/encik-vps-manager"
BRANCH="main"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Uruchom skrypt jako root: sudo bash deploy/deploy.sh"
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

if [[ ! -f "$APP_DIR/frontend/package-lock.json" ]]; then
  echo "Brak frontend/package-lock.json. Wygeneruj i zatwierdź lockfile przed wdrożeniem produkcyjnym."
  exit 1
fi
cd "$APP_DIR/frontend"
npm ci
npm run build

install -d -o encik -g encik "$APP_DIR/data"
chown -R encik:encik "$APP_DIR/data"
systemctl restart encik-vps-manager
systemctl --no-pager --full status encik-vps-manager
curl --fail --silent http://127.0.0.1:8010/api/health
echo
echo "Wdrożenie zakończone."
