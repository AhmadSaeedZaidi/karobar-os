#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/srv/karobar}"
REPO_URL="${REPO_URL:-https://github.com/AhmadSaeedZaidi/karobar-os}"
BRANCH="${BRANCH:-main}"
ENV_FILE="${ENV_FILE:-/etc/karobar/karobar.env}"
STATIC_ARCHIVE="${STATIC_ARCHIVE:-/srv/karobar/deploy/static.tar.gz}"
SERVICE_NAME="${SERVICE_NAME:-karobar-backend}"
APP_USER="${APP_USER:-karobar}"
PYTHON_BIN="${PYTHON_BIN:-python3.12}"
BACKEND_DIR="$APP_DIR/backend"
VENV_DIR="$BACKEND_DIR/.venv"
STATIC_DIR="$BACKEND_DIR/app/static"

log() {
  printf '[karobar] %s\n' "$*"
}

die() {
  printf '[karobar] error: %s\n' "$*" >&2
  exit 1
}

RUN_AS_ROOT=false
SUDO=""
if [ "$(id -u)" -eq 0 ]; then
  RUN_AS_ROOT=true
elif [ "$(id -un)" = "$APP_USER" ]; then
  SUDO="sudo -n"
else
  die "run this script as root or as $APP_USER"
fi

command -v git >/dev/null 2>&1 || die "git is not installed"
command -v systemctl >/dev/null 2>&1 || die "systemctl is not available"
command -v curl >/dev/null 2>&1 || die "curl is needed for the health check"
command -v "$PYTHON_BIN" >/dev/null 2>&1 || die "$PYTHON_BIN is not installed"

if [ ! -d "$APP_DIR/.git" ]; then
  mkdir -p "$APP_DIR"
  git clone --branch "$BRANCH" "$REPO_URL" "$APP_DIR"
  log "cloned $REPO_URL into $APP_DIR"
fi

if [ "$RUN_AS_ROOT" = "true" ]; then
  git config --global --add safe.directory "$APP_DIR" || true
fi

cd "$APP_DIR"
git fetch --prune origin "$BRANCH"
git reset --hard "origin/$BRANCH"
log "the code is at commit $(git rev-parse --short HEAD)"

if [ -f "$STATIC_ARCHIVE" ]; then
  NEXT_DIR="$BACKEND_DIR/app/static.next"
  PREVIOUS_DIR="$BACKEND_DIR/app/static.previous"
  rm -rf "$NEXT_DIR"
  mkdir -p "$NEXT_DIR"
  tar -xzf "$STATIC_ARCHIVE" -C "$NEXT_DIR"
  [ -f "$NEXT_DIR/index.html" ] || die "the archive at $STATIC_ARCHIVE has no index.html, the running build was kept"
  rm -rf "$PREVIOUS_DIR"
  if [ -d "$STATIC_DIR" ]; then
    mv "$STATIC_DIR" "$PREVIOUS_DIR"
  fi
  mv "$NEXT_DIR" "$STATIC_DIR"
  rm -rf "$PREVIOUS_DIR"
  log "installed the frontend build from $STATIC_ARCHIVE"
else
  [ -f "$STATIC_DIR/index.html" ] || die "no frontend build found, copy one into $STATIC_DIR or put an archive at $STATIC_ARCHIVE"
  log "no frontend archive at $STATIC_ARCHIVE, the build in $STATIC_DIR is kept"
fi

if [ ! -x "$VENV_DIR/bin/python" ]; then
  "$PYTHON_BIN" -m venv "$VENV_DIR"
  log "created the virtualenv in $VENV_DIR"
fi

"$VENV_DIR/bin/pip" install --quiet --upgrade pip
"$VENV_DIR/bin/pip" install --quiet -r "$BACKEND_DIR/requirements.txt"

[ -f "$ENV_FILE" ] || die "the environment file $ENV_FILE is missing"
set -a
. "$ENV_FILE"
set +a

mkdir -p "$BACKEND_DIR/media"

cd "$BACKEND_DIR"
"$VENV_DIR/bin/python" -c "from app.db.session import create_all; create_all()"
log "the database tables are in place"

if [ "$RUN_AS_ROOT" = "true" ]; then
  chown -R "$APP_USER":"$APP_USER" "$APP_DIR"
fi

$SUDO systemctl restart "$SERVICE_NAME.service"

healthy=false
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  if curl -fsS http://127.0.0.1:8001/api/v1/health >/dev/null 2>&1; then
    healthy=true
    break
  fi
  sleep 1
done

systemctl is-active --quiet "$SERVICE_NAME.service" || die "the service is not running, read the log with: journalctl -u $SERVICE_NAME.service -n 50"
[ "$healthy" = "true" ] || die "the service is running but does not answer on 127.0.0.1:8001, read the log with: journalctl -u $SERVICE_NAME.service -n 50"

log "$SERVICE_NAME.service is running and answers on 127.0.0.1:8001"
log "the app is served from https://karobaros.duckdns.org"
