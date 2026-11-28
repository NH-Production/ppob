#!/usr/bin/env bash
set -Eeuo pipefail
if [[ $EUID -ne 0 ]]; then echo "Gunakan sudo bash uninstall.sh"; exit 1; fi
APP_DIR="/opt/nhpro-ppob"
echo "Ini akan menghapus service dan source NHPro PPOB, data/backups akan dipertahankan."
read -r -p "Ketik REMOVE untuk melanjutkan: " confirm
[[ "$confirm" == "REMOVE" ]] || { echo "Dibatalkan."; exit 0; }
systemctl disable --now nhpro-ppob 2>/dev/null || true
rm -f /etc/systemd/system/nhpro-ppob.service
systemctl daemon-reload
rm -rf "$APP_DIR/venv" "$APP_DIR"/*.py "$APP_DIR/templates" "$APP_DIR/static" "$APP_DIR/scripts" "$APP_DIR/installer"
echo "Service dan source dihapus. Data dan folder backup (jika masih ada) dipertahankan."
