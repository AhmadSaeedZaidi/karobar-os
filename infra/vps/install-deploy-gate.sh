#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_USER="${APP_USER:-karobar}"

die() {
  printf '[karobar] error: %s\n' "$*" >&2
  exit 1
}

[ "$(id -u)" -eq 0 ] || die "run this script as root"

install -o root -g root -m 755 "$SCRIPT_DIR/deploy.sh" /usr/local/bin/karobar-deploy
install -o root -g root -m 755 "$SCRIPT_DIR/deploy-gate.sh" /usr/local/bin/karobar-deploy-gate
install -d -o "$APP_USER" -g "$APP_USER" -m 750 /srv/karobar/deploy
install -o root -g root -m 440 "$SCRIPT_DIR/sudoers-karobar-deploy" /etc/sudoers.d/karobar-deploy
visudo -cf /etc/sudoers.d/karobar-deploy

printf '[karobar] the deploy gate is installed, add the deploy key with:\n'
printf '[karobar]   command="sudo -n -u %s /usr/local/bin/karobar-deploy-gate",no-port-forwarding,no-agent-forwarding,no-x11-forwarding,no-pty <public key>\n' "$APP_USER"
