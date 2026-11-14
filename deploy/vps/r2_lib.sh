# r2_lib.sh — ham dung chung cho backup_r2.sh / restore_r2.sh (duoc `source`, khong chay rieng).
# KHONG bat `set -x` o day: bien R2_* co the nam trong moi truong.

TN_ETC="${TN_ETC:-/etc/truenest}"
TN_VAR="${TN_VAR:-/var/lib/truenest}"
TN_ROOT="${TN_ROOT:-/opt/truenest}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
R2_TOOL="${R2_TOOL:-$HERE/r2_tool.py}"
PY="${TN_PYTHON:-$TN_ROOT/venv/bin/python}"
[ -x "$PY" ] || PY="$(command -v python3)"
KEYFILE="${TN_BACKUP_KEY:-$TN_ETC/backup.key}"

LOGFILE=""
log() {  # log LEVEL msg...  -> stderr + tep nhat ky (neu ghi duoc)
  local lvl="$1"; shift
  local line; line="$(TZ=Asia/Ho_Chi_Minh date '+%Y-%m-%d %H:%M:%S %z') $lvl $*"
  echo "$line" >&2
  if [ -n "$LOGFILE" ]; then echo "$line" >>"$LOGFILE" 2>/dev/null || true; fi
}
die() { log ERROR "$*"; exit 1; }

valid_env() { [[ "$1" =~ ^[a-z0-9-]+$ ]] || { echo "ten moi truong chi gom [a-z0-9-]" >&2; exit 2; }; }

# Doc KEY=value an toan (khong `source`, khong thuc thi). Chi nhan bien R2_*.
load_r2_env() {
  local f="$1" k v
  [ -r "$f" ] || die "khong doc duoc $f"
  # prod.env (EnvironmentFile) co the mang R2_BUCKET cua kho ANH: bo het, chi tin r2.env.
  unset R2_ACCOUNT_ID R2_BUCKET R2_ACCESS_KEY_ID R2_SECRET_ACCESS_KEY R2_ENDPOINT
  while IFS='=' read -r k v || [ -n "$k" ]; do
    case "$k" in
      R2_ACCOUNT_ID|R2_BUCKET|R2_ACCESS_KEY_ID|R2_SECRET_ACCESS_KEY|R2_ENDPOINT)
        v="${v%$'\r'}"; v="${v%\"}"; v="${v#\"}"; export "$k=$v" ;;
    esac
  done <"$f"
}

check_key() {
  [ -f "$KEYFILE" ] || die "thieu khoa ma hoa $KEYFILE"
  local m; m="$(stat -c %a "$KEYFILE")"
  case "$m" in ?00) ;; *) die "$KEYFILE quyen $m — phai 600 hoac 400" ;; esac
  [ -s "$KEYFILE" ] || die "$KEYFILE rong"
}

# Ma hoa AES-256-CBC + PBKDF2 (openssl co san tren VPS; age khong co, gpg co nhung can homedir/agent).
# CBC khong tu xac thuc, nhung giai nen zstd + so hang manifest se bat tep hong/sai khoa.
enc() { openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass "file:$KEYFILE" -in "$1" -out "$2"; }
dec() { openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass "file:$KEYFILE" -in "$1" -out "$2"; }
