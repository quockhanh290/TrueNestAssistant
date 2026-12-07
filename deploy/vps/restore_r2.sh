#!/usr/bin/env bash
# restore_r2.sh <env> [--latest | --date YYYYMMDD | --photos | --secrets] [--into DIR] [--target DIR] [--keep-files]
# Tai ban sao luu, giai ma, giai nen vao thu muc TAM (mac dinh), chay verify (integrity + so hang moi bang
# khop manifest luc sao luu). KHONG bao gio ghi de DB dang chay. Dung lam "thu khoi phuc hang thang".
# --into DIR   : giai vao DIR (phai rong/chua co; tu choi thu muc chua DB song); giu lai tep.
# --target DIR : doc tu thu muc cuc bo thay R2 (kiem thu).
# --keep-files : giu thu muc tam sau khi verify.
# Ghi <var>/<env>/logs/restore_r2.last_ok khi verify dat. (Anh: goi photos-*.tar.zst.enc giai tay bang cung khoa.)
set -euo pipefail
set +x
. "$(dirname "${BASH_SOURCE[0]}")/r2_lib.sh"

ENVN="${1:-}"
[ -n "$ENVN" ] || { echo "dung: restore_r2.sh <env> [--latest|--date YYYYMMDD] [--into DIR] [--target DIR]" >&2; exit 2; }
shift; valid_env "$ENVN"
DATE=""; INTO=""; TARGET=""; KEEPF=0; MODE="db"
while [ $# -gt 0 ]; do
  case "$1" in
    --latest) DATE=""; MODE="db" ;;
    --date) DATE="${2:?}"; [[ "$DATE" =~ ^[0-9]{8}$ ]] || die "--date phai la YYYYMMDD"; shift ;;
    --photos) MODE="photos" ;;
    --secrets) MODE="secrets" ;;
    --into) INTO="${2:?}"; shift ;;
    --target) TARGET="${2:?}"; shift ;;
    --keep-files) KEEPF=1 ;;
    *) echo "tham so la: $1" >&2; exit 2 ;;
  esac
  shift
done

VAR="$TN_VAR/$ENVN"
LOGDIR="${TRUENEST_LOG_DIR:-$VAR/logs}"
mkdir -p "$LOGDIR" 2>/dev/null || true
LOGFILE="$LOGDIR/restore_r2.log"
TOOL_T=()
[ -z "$TARGET" ] || TOOL_T=(--target "$TARGET")
tool() { "$PY" "$R2_TOOL" "${TOOL_T[@]}" "$@"; }

check_key
if [ -z "$TARGET" ]; then load_r2_env "${TN_R2_ENV:-$TN_ETC/r2.env}"; fi

if [ "$MODE" = secrets ] && [ "$ENVN" != host ]; then die "--secrets chi dung voi host"; fi
if [ "$MODE" != db ] && [ -z "$INTO" ]; then die "--photos/--secrets bat buoc co --into DIR"; fi

LIVE="${BOT_DB_PATH:-$VAR/broker_bot.db}"
BASE="$VAR/backups"
{ [ -d "$BASE" ] && [ -w "$BASE" ]; } || BASE=""
mk() { if [ -n "$BASE" ]; then mktemp -d "$BASE/$1.XXXXXX"; else mktemp -d; fi; }

OUT=""; WORK=""
cleanup() { [ -z "$WORK" ] || rm -rf "$WORK"; if [ "$KEEPF" != 1 ] && [ -n "$OUT" ]; then rm -rf "$OUT"; fi; }
trap cleanup EXIT

if [ -n "$INTO" ]; then
  mkdir -p "$INTO"
  [ -z "$(ls -A "$INTO")" ] || die "--into $INTO khong rong"
  [ "$(realpath "$INTO")" != "$(realpath -m "$(dirname "$LIVE")")" ] || die "--into trung thu muc DB dang chay"
  OUT="$INTO"; KEEPF=1
else
  OUT="$(mk .restore)"
fi
WORK="$(mk .restoretmp)"

if [ "$MODE" = secrets ]; then chmod 700 "$OUT"; fi

if [ "$MODE" = photos ]; then
  mapfile -t KEYS < <(tool list --prefix "$ENVN/photos/" | cut -f1 | sort)
  [ "${#KEYS[@]}" -gt 0 ] || die "khong tim thay goi anh cho $ENVN"
  i=0
  for KEY in "${KEYS[@]}"; do
    i=$((i + 1))
    tool get --key "$KEY" --file "$WORK/photos-$i.enc" || die "tai goi anh"
    dec "$WORK/photos-$i.enc" "$WORK/photos-$i.tar.zst" || die "giai ma goi anh"
    zstd -dq "$WORK/photos-$i.tar.zst" -o "$WORK/photos-$i.tar" || die "giai nen goi anh"
    tar -C "$OUT" -xf "$WORK/photos-$i.tar" || die "giai tar goi anh"
  done
  log INFO "restore_r2 photos env=$ENVN goi=$i vao=$OUT"
  exit 0
fi

if [ "$MODE" = secrets ]; then
  KEY="$(tool list --prefix host/ | cut -f1 | grep -E '^host/etc-truenest-[0-9]{8}-[0-9]{6}\.tar\.zst\.enc$' | sort | tail -n 1)"
  [ -n "$KEY" ] || die "khong tim thay ban bi mat"
  tool get --key "$KEY" --file "$WORK/secrets.enc" || die "tai bi mat"
  dec "$WORK/secrets.enc" "$WORK/secrets.tar.zst" || die "giai ma bi mat"
  zstd -dq "$WORK/secrets.tar.zst" -o "$WORK/secrets.tar" || die "giai nen bi mat"
  tar -C "$OUT" -xf "$WORK/secrets.tar" || die "giai tar bi mat"
  chmod 700 "$OUT"
  log INFO "restore_r2 secrets vao=$OUT"
  exit 0
fi

KEY="$(tool pick --env "$ENVN" ${DATE:+--date "$DATE"})" || die "khong tim thay ban sao luu ${DATE:-moi nhat} cho $ENVN"
log INFO "restore_r2 env=$ENVN ban=$KEY vao=$OUT"
tool get --key "$KEY" --file "$WORK/db.enc" || die "tai ve"
dec "$WORK/db.enc" "$WORK/db.tar.zst" || die "giai ma (sai khoa hoac tep hong)"
zstd -dq "$WORK/db.tar.zst" -o "$WORK/db.tar" || die "giai nen (sai khoa hoac tep hong)"
tar -C "$OUT" -xf "$WORK/db.tar" || die "tar"
if tool verify --dir "$OUT"; then
  log INFO "restore_r2 verify DAT: $KEY (tep o $OUT, giu lai=$KEEPF)"
  printf '%s\n%s\n' "$(TZ=Asia/Ho_Chi_Minh date +%Y-%m-%d)" "$KEY" >"$LOGDIR/restore_r2.last_ok" 2>/dev/null || true
else
  die "restore_r2 verify KHONG DAT: $KEY"
fi
