#!/usr/bin/env bash
# backup_r2.sh <env> [--hourly] [--dry-run] [--target DIR] [--keep N] [--own-snapshot]
# Sao luu DB (+ anh tang dan) len Cloudflare R2: nen zstd -> ma hoa AES-256 -> S3 API, giu N ban (mac dinh 30).
# --target DIR : day vao thu muc cuc bo thay R2 (kiem thu, khong can khoa R2)
# --dry-run    : chi in ke hoach, khong snapshot, khong ghi kho, khong ghi last_ok
# Doc /etc/truenest/r2.env (R2_ACCOUNT_ID, R2_BUCKET, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY) va /etc/truenest/backup.key (600).
# KHONG bao gio dua vao ban sao luu: thu muc bridge/ (phien dang nhap Zalo/WhatsApp), *.env, khoa.
# (chi lay broker_bot.db, market_cells.db va tep trong photos/ — khong quet ca thu muc cha.)
# Dau ra: <var>/<env>/logs/backup_r2.log  +  <var>/<env>/logs/backup_r2.last_ok (dong 1 = ngay YYYY-MM-DD gio VN).
set -euo pipefail
set +x
# shellcheck source=r2_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/r2_lib.sh"

ENVN="${1:-}"
[ -n "$ENVN" ] || { echo "dung: backup_r2.sh <env> [--dry-run] [--target DIR] [--keep N]" >&2; exit 2; }
shift; valid_env "$ENVN"
DRY=0; TARGET=""; KEEP=""; OWN=""; HOURLY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --hourly) HOURLY=1 ;;
    --dry-run) DRY=1 ;;
    --target) TARGET="${2:?--target can thu muc}"; shift ;;
    --keep) KEEP="${2:?}"; shift ;;
    --own-snapshot) OWN="--own" ;;
    *) echo "tham so la: $1" >&2; exit 2 ;;
  esac
  shift
done
if [ -z "$KEEP" ]; then
  if [ "$HOURLY" = 1 ]; then KEEP=48; else KEEP=30; fi
fi
{ [[ "$KEEP" =~ ^[0-9]+$ ]] && [ "$KEEP" -ge 1 ]; } || die "--keep phai la so >= 1"

VAR="$TN_VAR/$ENVN"
DB="${BOT_DB_PATH:-$VAR/broker_bot.db}"
PHOTOS="$(dirname "$DB")/photos"
LOGDIR="${TRUENEST_LOG_DIR:-$VAR/logs}"
mkdir -p "$LOGDIR" 2>/dev/null || true
LOGFILE="$LOGDIR/backup_r2.log"
STATE="$(dirname "$DB")/backups/.r2_photos_sent"
SECRET_STATE="$(dirname "$DB")/backups/.r2_secrets_sha256"
TOOL_T=()
[ -z "$TARGET" ] || TOOL_T=(--target "$TARGET")
tool() { "$PY" "$R2_TOOL" "${TOOL_T[@]}" "$@"; }

fail() { log ERROR "backup_r2 THAT BAI ($ENVN): $*"; exit 1; }
[ -f "$DB" ] || fail "khong thay DB $DB"

if [ "$DRY" = 1 ]; then
  nphoto=0
  [ ! -d "$PHOTOS" ] || nphoto="$(find "$PHOTOS" -maxdepth 1 -type f | wc -l)"
  haskey=CHUA; [ ! -f "$KEYFILE" ] || haskey=co
  echo "[dry-run] env=$ENVN db=$DB ($(stat -c %s "$DB") byte) anh=$PHOTOS ($nphoto tep)"
  echo "[dry-run] dich=${TARGET:-R2 bucket '${R2_BUCKET:-<chua dat>}'} giu=$KEEP ban; khoa=$KEYFILE ($haskey)"
  echo "[dry-run] khong snapshot, khong ghi kho, khong ghi last_ok"
  exit 0
fi

check_key
if [ -z "$TARGET" ]; then load_r2_env "${TN_R2_ENV:-$TN_ETC/r2.env}"; fi

# Mot khoa chung ngan luot dem va luot gio chay chong nhau. Khong cho doi khoa:
# timer sau bo qua thanh cong de tranh hang doi sao luu dai.
mkdir -p "$(dirname "$DB")/backups"
LOCKFILE="$(dirname "$DB")/backups/backup_r2.lock"
exec 9>"$LOCKFILE"
if ! flock -n 9; then
  log INFO "bo qua: dang co luot khac"
  exit 0
fi

WORK="$(mktemp -d "$(dirname "$DB")/backups/.r2tmp.XXXXXX" 2>/dev/null || mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
STAMP="$(TZ=Asia/Ho_Chi_Minh date +%Y%m%d-%H%M%S)"
TODAY="$(TZ=Asia/Ho_Chi_Minh date +%Y-%m-%d)"
log INFO "backup_r2 bat dau env=$ENVN stamp=$STAMP dich=${TARGET:-R2}"

mkdir "$WORK/snap"
tool snapshot --db "$DB" --out "$WORK/snap" --env "$ENVN" --stamp "$STAMP" $OWN >"$WORK/snap.json" || fail "snapshot/verify"
log INFO "snapshot: $(cat "$WORK/snap.json")"
tar -C "$WORK/snap" -cf - . | zstd -q -T1 -9 -o "$WORK/db.tar.zst" || fail "nen"
enc "$WORK/db.tar.zst" "$WORK/db.enc" || fail "ma hoa"
if [ "$HOURLY" = 1 ]; then DB_KIND="db-hourly"; else DB_KIND="db"; fi
KEY_DB="$ENVN/$DB_KIND/truenest-$ENVN-$STAMP.tar.zst.enc"
tool put --key "$KEY_DB" --file "$WORK/db.enc" >/dev/null || fail "tai len $KEY_DB"
log INFO "da tai len $KEY_DB ($(stat -c %s "$WORK/db.enc") byte ma hoa)"

# Anh: chi gui tep moi (ten bam, khong doi) gop thanh mot goi; khong bao gio xoa anh cu tren kho.
if [ "$HOURLY" != 1 ]; then
  NEW="$(tool photos-new --dir "$PHOTOS" --state "$STATE" --list-out "$WORK/photos.list")" || fail "quet anh"
  if [ "$NEW" -gt 0 ]; then
    tar -C "$PHOTOS" -T "$WORK/photos.list" -cf - | zstd -q -T1 -3 -o "$WORK/ph.tar.zst" || fail "nen anh"
    enc "$WORK/ph.tar.zst" "$WORK/ph.enc" || fail "ma hoa anh"
    KEY_PH="$ENVN/photos/photos-$ENVN-$STAMP.tar.zst.enc"
    tool put --key "$KEY_PH" --file "$WORK/ph.enc" >/dev/null || fail "tai anh len"
    tool photos-commit --dir "$PHOTOS" --state "$STATE" --list-in "$WORK/photos.list"
    log INFO "anh: $NEW tep moi -> $KEY_PH"
  else
    log INFO "anh: khong co tep moi"
  fi

  # Chi dua tep thuong vao goi bi mat. Loai *.bak*, moi lien ket, va moi tep
  # co cung noi dung voi backup.key (ke ca hardlink hay ban sao doi ten).
  : >"$WORK/secrets.list"
  while IFS= read -r -d '' secret_file; do
    rel="${secret_file#"$TN_ETC"/}"
    case "$rel" in *'.bak'*) continue ;; esac
    if cmp -s "$secret_file" "$KEYFILE"; then continue; fi
    printf '%s\0' "$rel" >>"$WORK/secrets.list"
  done < <(find "$TN_ETC" -xdev -type f -print0 | sort -z)
  SECRET_COUNT="$(tr -cd '\0' <"$WORK/secrets.list" | wc -c)"
  tar -C "$TN_ETC" --null --files-from="$WORK/secrets.list" --sort=name --mtime='UTC 1970-01-01' \
    --owner=0 --group=0 --numeric-owner -cf "$WORK/secrets.tar" || fail "dong goi bi mat"
  SECRET_SHA="$(sha256sum "$WORK/secrets.tar" | cut -d' ' -f1)"
  OLD_SECRET_SHA=""; [ ! -f "$SECRET_STATE" ] || read -r OLD_SECRET_SHA <"$SECRET_STATE"
  if [ "$SECRET_SHA" = "$OLD_SECRET_SHA" ]; then
    log INFO "bi mat khong doi"
  else
    zstd -q -T1 -9 "$WORK/secrets.tar" -o "$WORK/secrets.tar.zst" || fail "nen bi mat"
    enc "$WORK/secrets.tar.zst" "$WORK/secrets.enc" || fail "ma hoa bi mat"
    KEY_SECRET="host/etc-truenest-$STAMP.tar.zst.enc"
    tool put --key "$KEY_SECRET" --file "$WORK/secrets.enc" >/dev/null || fail "tai bi mat len"
    umask 077
    printf '%s\n' "$SECRET_SHA" >"$SECRET_STATE.tmp" && mv -f "$SECRET_STATE.tmp" "$SECRET_STATE"
    log INFO "bi mat: $SECRET_COUNT tep, $(stat -c %s "$WORK/secrets.enc") byte ma hoa"
  fi
  tool prune --env host --kind host --keep 30 | while read -r l; do log INFO "prune host: $l"; done
fi

tool prune --env "$ENVN" --kind "$DB_KIND" --keep "$KEEP" | while read -r l; do log INFO "prune: $l"; done

umask 077
if [ "$HOURLY" = 1 ]; then LAST_OK="$LOGDIR/backup_r2_hourly.last_ok"; else LAST_OK="$LOGDIR/backup_r2.last_ok"; fi
printf '%s\n%s\n' "$TODAY" "$KEY_DB" >"$LAST_OK.tmp" \
  && mv -f "$LAST_OK.tmp" "$LAST_OK" || log WARN "khong ghi duoc last_ok"
log INFO "backup_r2 THANH CONG env=$ENVN $KEY_DB"
