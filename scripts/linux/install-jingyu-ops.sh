#!/usr/bin/env bash
# Install/update Jingyu's server-side auto-update + daily backup timers.
# Run as root on the Ubuntu server after the repository contains these files.
set -Eeuo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: run as root (sudo bash scripts/linux/install-jingyu-ops.sh)" >&2
  exit 1
fi

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="${JINGYU_REPO:-/www/wwwroot}"
PYTHON_BIN="${JINGYU_PYTHON:-/www/server/pyporject_evn/versions/3.15.3/bin/python}"

if [ ! -d "$REPO/.git" ]; then
  echo "ERROR: $REPO is not a git repository" >&2
  exit 1
fi

# The repo is owned by www:www while timers run as root.
if ! git config --system --get-all safe.directory 2>/dev/null | grep -qxF "$REPO"; then
  git config --system --add safe.directory "$REPO"
  echo "Added system git safe.directory: $REPO"
fi

install -m 0755 "$SRC/jingyu-auto-update.sh" /usr/local/sbin/jingyu-auto-update
install -m 0755 "$SRC/jingyu-backup.sh" /usr/local/sbin/jingyu-backup
install -m 0644 "$SRC/jingyu.service" /etc/systemd/system/jingyu.service
install -m 0644 "$SRC/jingyu-auto-update.service" /etc/systemd/system/jingyu-auto-update.service
install -m 0644 "$SRC/jingyu-auto-update.timer" /etc/systemd/system/jingyu-auto-update.timer
install -m 0644 "$SRC/jingyu-backup.service" /etc/systemd/system/jingyu-backup.service
install -m 0644 "$SRC/jingyu-backup.timer" /etc/systemd/system/jingyu-backup.timer
install -m 0644 "$SRC/jingyu-ops.logrotate" /etc/logrotate.d/jingyu-ops

mkdir -p /var/lib/jingyu-autodeploy /var/backups/jingyu /var/backups/jingyu/autodeploy /var/backups/jingyu/daily
chmod 700 /var/lib/jingyu-autodeploy /var/backups/jingyu /var/backups/jingyu/autodeploy /var/backups/jingyu/daily
touch /var/log/jingyu-auto-update.log /var/log/jingyu-backup.log
chmod 640 /var/log/jingyu-auto-update.log /var/log/jingyu-backup.log

systemctl daemon-reload

# Migrate the old detached `start.py fg --prod` process (owned by root) to a
# proper systemd service so its lifecycle is independent from this oneshot updater.
if systemctl is-active --quiet jingyu.service; then
  systemctl restart jingyu.service
else
  if [ -x "$PYTHON_BIN" ]; then
    "$PYTHON_BIN" "$REPO/start.py" stop >/dev/null 2>&1 || true
  fi
  systemctl enable --now jingyu.service
fi

systemctl enable --now jingyu-auto-update.timer jingyu-backup.timer
chmod 600 "$REPO/.env" 2>/dev/null || true
systemctl list-timers 'jingyu-*' --no-pager
