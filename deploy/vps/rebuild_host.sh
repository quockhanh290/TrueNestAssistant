#!/usr/bin/env bash
# Dung lai VPS trong: rebuild_host.sh --env staging|prod [--dry-run]
set -euo pipefail
set +x

ENVN=""; DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --env) ENVN="${2:?--env can gia tri}"; shift ;;
    --dry-run) DRY=1 ;;
    *) echo "dung: rebuild_host.sh --env staging|prod [--dry-run]" >&2; exit 2 ;;
  esac
  shift
done
case "$ENVN" in staging|prod) ;; *) echo "--env chi nhan staging hoac prod" >&2; exit 2 ;; esac

TN_ETC="${TN_ETC:-/etc/truenest}"
TN_VAR="${TN_VAR:-/var/lib/truenest}"
TN_ROOT="${TN_ROOT:-/opt/truenest}"
TN_REBUILD_DIR="${TN_REBUILD_DIR:-/root/rebuild}"
REPO_URL="${TN_REPO_URL:-https://github.com/quockhanh290/TrueNestAssistant.git}"
APP="$TN_ROOT/app"

if [ "$DRY" = 1 ]; then
  cat <<PLAN
[ok] dry-run: dung lai may cho $ENVN, khong ghi tep va khong goi lenh doi may
[ok] tao user truenest va cac thu muc $TN_ROOT, $TN_ETC, $TN_VAR/$ENVN
[ok] cai goi he thong: git curl ca-certificates openssl zstd util-linux python3
[ok] cai Python 3.12 bang uv
[ok] git clone ma nguon vao $APP
[ok] doc backup.key va r2.env tu $TN_REBUILD_DIR; khoi phuc bi mat
[ok] chay deploy/vps/install.sh
[ok] khoi phuc DB va anh cho $ENVN
[ok] chay deploy/vps/deploy.sh <hash-main> $ENVN
[ok] viec tay: cloudflared token ham; quet QR Zalo; kiem Menu bot
PLAN
  exit 0
fi

[ "$(id -u)" -eq 0 ] || { echo "[LOI] can chay bang root" >&2; exit 1; }
trap 'echo "[LOI] buoc dung lai may that bai (dong $LINENO)" >&2' ERR
[ -s "$TN_REBUILD_DIR/backup.key" ] || { echo "[LOI] thieu backup.key trong TN_REBUILD_DIR" >&2; exit 1; }
[ -s "$TN_REBUILD_DIR/r2.env" ] || { echo "[LOI] thieu r2.env trong TN_REBUILD_DIR" >&2; exit 1; }

step() { printf '[ok] %s\n' "$1"; }
id truenest >/dev/null 2>&1 || useradd --system --create-home --shell /usr/sbin/nologin truenest
install -d -o truenest -g truenest -m 0750 "$TN_ROOT" "$TN_VAR/$ENVN" "$TN_VAR/$ENVN/backups" "$TN_VAR/$ENVN/photos"
install -d -o root -g truenest -m 0750 "$TN_ETC"
step "tao user va thu muc"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y git curl ca-certificates openssl zstd util-linux python3
step "cai goi he thong"
command -v uv >/dev/null 2>&1 || curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh
uv python install 3.12
step "cai Python 3.12 bang uv"

[ ! -e "$APP/.git" ] || { echo "[LOI] $APP da ton tai" >&2; exit 1; }
git clone "$REPO_URL" "$APP"
step "git clone"

install -o truenest -g truenest -m 0600 "$TN_REBUILD_DIR/backup.key" "$TN_ETC/backup.key"
install -o root -g truenest -m 0640 "$TN_REBUILD_DIR/r2.env" "$TN_ETC/r2.env"
SECRET_TMP="$(mktemp -d)"; trap 'rm -rf "$SECRET_TMP"' EXIT
TN_ETC="$TN_ETC" TN_VAR="$TN_VAR" TN_ROOT="$TN_ROOT" "$APP/deploy/vps/restore_r2.sh" host --secrets --into "$SECRET_TMP"
find "$SECRET_TMP" -maxdepth 1 -type f ! -name backup.key ! -name '*.bak*' -exec install -o root -g truenest -m 0640 {} "$TN_ETC/" \;
step "khoi phuc bi mat"

bash "$APP/deploy/vps/install.sh"
step "install.sh"
TN_ETC="$TN_ETC" TN_VAR="$TN_VAR" TN_ROOT="$TN_ROOT" "$TN_ROOT/bin/restore_r2.sh" "$ENVN" --latest --into "$TN_VAR/$ENVN/.restore-db"
TN_ETC="$TN_ETC" TN_VAR="$TN_VAR" TN_ROOT="$TN_ROOT" "$TN_ROOT/bin/restore_r2.sh" "$ENVN" --photos --into "$TN_VAR/$ENVN/photos"
install -o truenest -g truenest -m 0640 "$TN_VAR/$ENVN/.restore-db/broker_bot.db" "$TN_VAR/$ENVN/broker_bot.db"
step "khoi phuc DB va anh"

HASH="$(git -C "$APP" rev-parse origin/main)"
runuser -u truenest -- "$TN_ROOT/bin/deploy.sh" "$HASH" "$ENVN"
step "deploy.sh"
printf '%s\n' '[ok] viec tay con lai: cloudflared token ham; quet QR Zalo; kiem Menu bot'
