#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="nhpro-ppob"
APP_DIR="/opt/nhpro-ppob"
SERVICE_USER="nhpro"
SERVICE_FILE="/etc/systemd/system/nhpro-ppob.service"
REPO_URL="https://github.com/NH-Production/ppob.git"

if [[ $EUID -ne 0 ]]; then echo "Jalankan dengan sudo: sudo bash install.sh"; exit 1; fi
if ! command -v apt-get >/dev/null; then echo "Installer ini mendukung Ubuntu/Debian berbasis apt."; exit 1; fi

echo "== NHPro PPOB Installer =="
apt-get update
apt-get install -y git rsync python3 python3-venv python3-pip build-essential

if ! id "$SERVICE_USER" >/dev/null 2>&1; then useradd --system --home "$APP_DIR" --shell /usr/sbin/nologin "$SERVICE_USER"; fi
mkdir -p "$APP_DIR" "$APP_DIR/data" "$APP_DIR/backups"
if [[ ! -d "$APP_DIR/.git" ]]; then
  TMP_CLONE="$(mktemp -d)"
  trap 'rm -rf "$TMP_CLONE"' EXIT
  git clone "$REPO_URL" "$TMP_CLONE/source"
  rsync -a --exclude data/ --exclude backups/ --exclude venv/ "$TMP_CLONE/source/" "$APP_DIR/"
  rm -rf "$TMP_CLONE"
  trap - EXIT
else
  echo "Repository sudah ada di $APP_DIR, tidak menimpa source."
fi
chown -R "$SERVICE_USER:$SERVICE_USER" "$APP_DIR"

cd "$APP_DIR"
python3 -m venv venv
"$APP_DIR/venv/bin/pip" install --upgrade pip
"$APP_DIR/venv/bin/pip" install -r requirements.txt

if [[ ! -f "$APP_DIR/.env" ]]; then
  cp .env.example .env
  python3 - <<'PY'
from pathlib import Path
import secrets
p=Path('.env')
s=p.read_text()
s=s.replace('SECRET_KEY=your-secret-key-here', 'SECRET_KEY='+secrets.token_urlsafe(48))
s=s.replace('DATABASE_URL=sqlite:///pulsa_admin.db', 'DATABASE_URL=sqlite:////opt/nhpro-ppob/data/nhpro_ppob.db')
p.write_text(s)
PY
  echo "File .env dibuat. Lengkapi kredensial Digiflazz setelah instalasi."
fi
chown "$SERVICE_USER:$SERVICE_USER" "$APP_DIR/.env"

cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=NHPro PPOB Flask Application
After=network.target

[Service]
User=$SERVICE_USER
Group=$SERVICE_USER
WorkingDirectory=$APP_DIR
EnvironmentFile=$APP_DIR/.env
Environment=HOST=127.0.0.1
Environment=PORT=5000
ExecStart=$APP_DIR/venv/bin/python app.py
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now nhpro-ppob
echo
echo "Instalasi dasar selesai."
echo "Status: systemctl status nhpro-ppob"
echo "Log: journalctl -u nhpro-ppob -f"
echo "Aplikasi berjalan lokal di 127.0.0.1:5000. Pasang reverse proxy HTTPS sebelum membuka akses publik."
