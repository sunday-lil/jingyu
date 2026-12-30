#!/usr/bin/env bash
# Jingyu automatic deployment for Ubuntu / BT Python project.
# Triggered by jingyu-auto-update.timer every 8 hours (v2.7.9).
# Only updates when: origin/main moved AND GitHub Actions "ci" succeeded for target SHA.
# Deploy order (v2.7.10): update code -> stop service -> rebuild frontend -> start service.
# Keeps backups; on build/start/health failure rolls back code + dist and restarts old version.
set -Eeuo pipefail

export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export GIT_TERMINAL_PROMPT=0
export LANG=C.UTF-8

REPO="${JINGYU_REPO:-/www/wwwroot}"
BRANCH="${JINGYU_BRANCH:-main}"
GITHUB_SLUG="${JINGYU_GITHUB:-sunday-lil/jingyu}"
NPM_BIN="${JINGYU_NPM:-/usr/bin/npm}"
NODE_OPTIONS="${NODE_OPTIONS:---max-old-space-size=1536}"
STATE_DIR="${JINGYU_STATE_DIR:-/var/lib/jingyu-autodeploy}"
BACKUP_ROOT="${JINGYU_BACKUP_ROOT:-/var/backups/jingyu/autodeploy}"
LOCK_FILE="${JINGYU_LOCK:-/run/jingyu-auto-update.lock}"
BT_ENV_SCRIPT="${JINGYU_BT_ENV:-/www/server/python_project/btpyprojectenv.sh}"
BT_PROJECT_ENV="${JINGYU_BT_PROJECT_ENV:-/www/server/python_project/vhost/env/wwwroot.env}"
DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1

log() { printf '%s [%s] %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$(date '+%Z')" "$*"; }

mkdir -p "$STATE_DIR" "$BACKUP_ROOT"
chmod 700 "$STATE_DIR" "$BACKUP_ROOT"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  log "another auto-update run holds the lock; skipping"
  exit 0
fi

cd "$REPO"
if [ ! -d .git ]; then
  log "ERROR: $REPO is not a git repository"
  exit 1
fi
# Follow the documented server procedure: load the BT project Python environment
# and the project env before running git/pip/npm/python start.py.
set +u
unset _BT_PROJECT_ENV
source "$BT_ENV_SCRIPT" wwwroot
source "$BT_PROJECT_ENV"
set -u
PYTHON_BIN="$(command -v python || true)"
if [ -z "$PYTHON_BIN" ] || [ ! -x "$PYTHON_BIN" ]; then
  log "ERROR: BT Python environment activation failed (python not found)"
  exit 1
fi
# systemd runs as root while the repo is owned by www:www; trust only this path.
if ! git config --system --get-all safe.directory 2>/dev/null | grep -qxF "$REPO"; then
  git config --system --add safe.directory "$REPO" 2>/dev/null || true
fi
if [ ! -x "$PYTHON_BIN" ]; then
  log "ERROR: Python runtime not found at $PYTHON_BIN"
  exit 1
fi
if [ ! -x "$NPM_BIN" ]; then
  log "ERROR: npm not found at $NPM_BIN"
  exit 1
fi

if ! timeout 90 git fetch --all --quiet; then
  log "ERROR: git fetch failed; keeping current deployment"
  exit 1
fi
CURRENT="$(git rev-parse HEAD)"
TARGET="$(git rev-parse "origin/$BRANCH")"
if [ "$CURRENT" = "$TARGET" ]; then
  log "up-to-date at ${CURRENT:0:7}"
  exit 0
fi
log "new commit detected: ${CURRENT:0:7} -> ${TARGET:0:7}"

# Wait for / require successful GitHub Actions "ci" workflow for the target commit.
if CI_RESULT="$(python3 - "$GITHUB_SLUG" "$TARGET" <<'PY'
import json, sys, urllib.request
slug, sha = sys.argv[1], sys.argv[2]
url = f"https://api.github.com/repos/{slug}/actions/runs?head_sha={sha}&per_page=30"
req = urllib.request.Request(url, headers={
    "User-Agent": "jingyu-auto-update",
    "Accept": "application/vnd.github+json",
})
try:
    with urllib.request.urlopen(req, timeout=25) as r:
        data = json.load(r)
except Exception as exc:
    print(f"api-error: {exc}", file=sys.stderr)
    sys.exit(4)
runs = [x for x in data.get("workflow_runs", []) if x.get("head_sha") == sha and x.get("name") == "ci"]
if not runs:
    print("waiting: no ci run yet")
    sys.exit(2)
if any(x.get("status") == "completed" and x.get("conclusion") == "success" for x in runs):
    print("success")
    sys.exit(0)
if all(x.get("status") == "completed" for x in runs):
    print("failed: ci did not succeed")
    sys.exit(3)
print("waiting: ci still running")
sys.exit(2)
PY
)"; then
  log "CI gate passed for ${TARGET:0:7}"
else
  rc=$?
  log "CI gate blocks update for ${TARGET:0:7} (rc=$rc, ${CI_RESULT:-no output}); keeping current version"
  exit 0
fi

if [ "$DRY_RUN" = 1 ]; then
  log "DRY RUN: would deploy ${TARGET:0:7}"
  exit 0
fi

STAMP="$(date -u '+%Y%m%dT%H%M%SZ')"
SHORT="${TARGET:0:7}"
BK="$BACKUP_ROOT/${STAMP}-${SHORT}"
mkdir -p "$BK"
chmod 700 "$BK"
log "backup -> $BK"
[ -f data/healing.db ] && cp -a data/healing.db "$BK/healing.db"
[ -f .env ] && cp -a .env "$BK/.env" && chmod 600 "$BK/.env"
[ -d static/dist ] && cp -a static/dist "$BK/dist"

CHANGED="$(git diff --name-only "$CURRENT" "$TARGET")"
FRONTEND_CHANGED=0
BACKEND_CHANGED=0
DEPS_CHANGED=0
if printf '%s\n' "$CHANGED" | grep -q '^frontend/'; then FRONTEND_CHANGED=1; fi
if printf '%s\n' "$CHANGED" | grep -qE '^(requirements\.txt|start\.py|app/|templates/|static/)'; then BACKEND_CHANGED=1; fi
if printf '%s\n' "$CHANGED" | grep -qE '^requirements\.txt$'; then DEPS_CHANGED=1; fi
log "changed flags: frontend=$FRONTEND_CHANGED backend=$BACKEND_CHANGED deps=$DEPS_CHANGED"

wait_health() {
  local i
  for i in $(seq 1 40); do
    if curl -fsS --max-time 4 http://127.0.0.1:5000/api/music >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  return 1
}

rollback() {
  local rc=$?
  trap - ERR
  set +e
  log "ERROR: update failed (exit $rc); rolling back ${TARGET:0:7} -> ${CURRENT:0:7}"
  cd "$REPO"
  git reset --hard "$CURRENT" >/dev/null 2>&1
  if [ -d "$BK/dist" ]; then
    rm -rf "$REPO/static/dist"
    cp -a "$BK/dist" "$REPO/static/dist"
  fi
  # Never restore DB automatically: it may contain live writes after the backup.
  # The backup is preserved at $BK for manual recovery.
  chown -R www:www "$REPO" >/dev/null 2>&1
  chmod 600 "$REPO/.env" >/dev/null 2>&1
  "$PYTHON_BIN" "$REPO/start.py" restart >/dev/null 2>&1
  "$PYTHON_BIN" "$REPO/start.py" status >/dev/null 2>&1 || true
  if wait_health; then
    log "ROLLBACK OK: service healthy on ${CURRENT:0:7}; inspect backup $BK"
  else
    log "CRITICAL: rollback health check failed; manual intervention required. Backup: $BK"
  fi
  exit 1
}
trap rollback ERR

log "deploying ${CURRENT:0:7} -> ${TARGET:0:7}"
# Follow the documented server update procedure (backup was taken above).
git reset --hard "origin/$BRANCH"
chown -R www:www "$REPO"
chmod 600 "$REPO/.env" 2>/dev/null || true

# 1) 停止服务：编译期间旧进程不再占用静态产物/数据库连接。
log "stopping service (python start.py stop)"
if ! "$PYTHON_BIN" "$REPO/start.py" stop; then
  log "ERROR: failed to stop service; aborting deploy"
  false
fi

# 2) 重新编译：依赖变化才重装，前端每次部署都重新构建到 static/dist。
if [ "$DEPS_CHANGED" = 1 ]; then
  log "installing Python requirements"
  "$PYTHON_BIN" -m pip install -r "$REPO/requirements.txt" --disable-pip-version-check --quiet
fi

if [ "$FRONTEND_CHANGED" = 1 ]; then
  log "npm ci (official registry)"
  (cd "$REPO/frontend" && NODE_OPTIONS="$NODE_OPTIONS" "$NPM_BIN" ci --registry=https://registry.npmjs.org --no-audit --no-fund)
fi
log "frontend build"
(cd "$REPO/frontend" && NODE_OPTIONS="$NODE_OPTIONS" "$NPM_BIN" run build)
chown -R www:www "$REPO"
chmod 600 "$REPO/.env" 2>/dev/null || true

# 3) 启动服务：前面已 stop，无论变更类型都必须重新启动。
log "starting service (python start.py start)"
"$PYTHON_BIN" "$REPO/start.py" start
"$PYTHON_BIN" "$REPO/start.py" status || true
if ! wait_health; then
  log "ERROR: local API health check failed after start"
  false
fi

if ! wait_health; then
  log "ERROR: final health check failed"
  false
fi
trap - ERR
printf '%s\n' "$TARGET" > "$STATE_DIR/last-success"
log "SUCCESS: deployed ${TARGET:0:7}; backup kept at $BK"
