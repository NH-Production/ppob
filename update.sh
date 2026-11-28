#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${APP_DIR:-/opt/nhpro-ppob}"
SERVICE="nhpro-ppob"
if [[ $EUID -ne 0 ]]; then echo "Gunakan sudo bash update.sh"; exit 1; fi
[[ -d "$APP_DIR/.git" ]] || { echo "Repository tidak ditemukan di $APP_DIR"; exit 1; }
"$APP_DIR/scripts/backup.sh"
cd "$APP_DIR"
git fetch origin
git pull --ff-only origin main
"$APP_DIR/venv/bin/pip" install -r requirements.txt
systemctl restart "$SERVICE"
sleep 3
if systemctl is-active --quiet "$SERVICE"; then
 echo "Update berhasil, service aktif."
else
 echo "Service gagal aktif. Periksa: journalctl -u $SERVICE -n 100"
 exit 1
fi
