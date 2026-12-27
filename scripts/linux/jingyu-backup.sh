#!/usr/bin/env bash
# Daily private backup for Jingyu on Ubuntu. Contains .env + SQLite + certs: keep private.
set -Eeuo pipefail
umask 077

REPO="${JINGYU_REPO:-/www/wwwroot}"
DEST="${JINGYU_BACKUP_DEST:-/var/backups/jingyu/daily}"
KEEP="${JINGYU_BACKUP_KEEP:-14}"
LOCK_FILE="${JINGYU_BACKUP_LOCK:-/run/jingyu-backup.lock}"
LOG_TS="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
log() { printf '%s %s\n' "$LOG_TS" "$*"; }

mkdir -p "$DEST"
chmod 700 "$DEST" "$(dirname "$DEST")"
exec 8>"$LOCK_FILE"
if ! flock -n 8; then
  log "another backup run holds the lock; skipping"
  exit 0
fi

STAMP="$(date '+%Y%m%d-%H%M%S')"
TMP="$(mktemp -d /var/backups/jingyu/.backup-XXXXXX)"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

mkdir -p "$TMP"
if [ -d "$REPO/data" ]; then
  cp -a "$REPO/data" "$TMP/data"
fi
if [ -f "$REPO/.env" ]; then
  cp -a "$REPO/.env" "$TMP/.env"
  chmod 600 "$TMP/.env"
fi
if [ -d /www/server/panel/vhost/cert/wwwroot ]; then
  cp -a /www/server/panel/vhost/cert/wwwroot "$TMP/cert-wwwroot"
  chmod 700 "$TMP/cert-wwwroot"
  chmod 600 "$TMP/cert-wwwroot/privkey.pem" 2>/dev/null || true
fi
if [ -f /www/server/panel/vhost/nginx/python_wwwroot.conf ]; then
  cp -a /www/server/panel/vhost/nginx/python_wwwroot.conf "$TMP/nginx-python_wwwroot.conf"
fi

ARCHIVE="$DEST/jingyu-${STAMP}.tar.gz"
tar -czf "$ARCHIVE" -C "$TMP" .
chmod 600 "$ARCHIVE"

# Keep the newest $KEEP archives.
ls -1t "$DEST"/jingyu-*.tar.gz 2>/dev/null | tail -n +$((KEEP + 1)) | xargs -r rm -f --
COUNT="$(ls -1 "$DEST"/jingyu-*.tar.gz 2>/dev/null | wc -l | tr -d ' ')"
SIZE="$(du -h "$ARCHIVE" | awk '{print $1}')"
log "backup created: $ARCHIVE ($SIZE); retained=$COUNT; contains data/.env/cert/nginx config (private)"
