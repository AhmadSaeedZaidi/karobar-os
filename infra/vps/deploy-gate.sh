#!/usr/bin/env bash
set -euo pipefail

ARCHIVE_DIR="${ARCHIVE_DIR:-/srv/karobar/deploy}"
ARCHIVE="$ARCHIVE_DIR/static.tar.gz"
DEPLOY_SCRIPT="${DEPLOY_SCRIPT:-/usr/local/bin/karobar-deploy}"
APP_USER="${APP_USER:-karobar}"

log() {
  printf '[karobar] %s\n' "$*"
}

die() {
  printf '[karobar] error: %s\n' "$*" >&2
  exit 1
}

[ "$(id -un)" = "$APP_USER" ] || die "the gate runs as $APP_USER"

mkdir -p "$ARCHIVE_DIR"
cat > "$ARCHIVE.incoming"
[ -s "$ARCHIVE.incoming" ] || die "no bundle was received on standard input"
mv "$ARCHIVE.incoming" "$ARCHIVE"
log "received a bundle of $(stat -c %s "$ARCHIVE") bytes"

export HOME=/srv/karobar
export PIP_CACHE_DIR="$ARCHIVE_DIR/pip-cache"
STATIC_ARCHIVE="$ARCHIVE" exec "$DEPLOY_SCRIPT" </dev/null
