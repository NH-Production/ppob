#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${APP_DIR:-/opt/nhpro-ppob}"
DATA_DIR="$APP_DIR/data"
BACKUP_DIR="$APP_DIR/backups"
mkdir -p "$BACKUP_DIR"
STAMP="$(date +%Y%m%d_%H%M%S)"
DB="$DATA_DIR/nhpro_ppob.db"
[[ -f "$DB" ]] || { echo "Database tidak ditemukan: $DB"; exit 1; }
cp -a "$DB" "$BACKUP_DIR/nhpro_ppob_$STAMP.db"
cp -a "$APP_DIR/.env" "$BACKUP_DIR/env_$STAMP.bak" 2>/dev/null || true
find "$BACKUP_DIR" -type f -name 'nhpro_ppob_*.db' -mtime +30 -delete
echo "Backup dibuat: $BACKUP_DIR/nhpro_ppob_$STAMP.db"
