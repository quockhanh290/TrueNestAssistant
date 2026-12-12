#!/usr/bin/env bash
set -euo pipefail

TN_VAR="${TN_VAR:-/var/lib/truenest}"
TN_SYSTEMCTL="${TN_SYSTEMCTL:-systemctl}"
TN_PY="${TN_PY:-python3}"
TN_APP="${TN_APP:-/opt/truenest/app/current/prod}"

src=""
dst=""
into=""
mode="dry-run"
overwrite=0
hide_broker_args=()

usage() {
  echo "Cách dùng: $0 --src staging --dst prod [--into DIR] [--dry-run] [--apply] [--overwrite] [--hide-broker ID]"
}

while (($#)); do
  case "$1" in
    --src) src="${2:-}"; shift 2 ;;
    --dst) dst="${2:-}"; shift 2 ;;
    --into) into="${2:-}"; mode="into"; shift 2 ;;
    --dry-run) mode="dry-run"; shift ;;
    --apply) mode="apply"; shift ;;
    --overwrite) overwrite=1; shift ;;
    --hide-broker)
      if [[ -z "${2:-}" ]]; then echo "Thiếu ID sau --hide-broker." >&2; usage >&2; exit 2; fi
      hide_broker_args+=(--hide-broker "$2")
      shift 2
      ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Tham số không hợp lệ: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "$src" || -z "$dst" ]]; then
  usage >&2
  exit 2
fi
if [[ "$mode" == "apply" && -n "$into" ]]; then
  echo "Không dùng đồng thời --apply và --into." >&2
  exit 2
fi

src_dir="$TN_VAR/$src"
dst_dir="$TN_VAR/$dst"
src_db="$src_dir/broker_bot.db"
if [[ ! -s "$src_db" ]]; then
  echo "Không tìm thấy DB nguồn: $src_db" >&2
  exit 1
fi

# Refuse before creating the private snapshot in this script's temporary workspace.
if [[ "$mode" == "apply" ]]; then
  services=("truenest-bot@$dst" "truenest-web@$dst" "truenest-renter@$dst"
            "truenest-bot@$src" "truenest-renter@$src")
  for unit in "${services[@]}"; do
    if "$TN_SYSTEMCTL" is-active --quiet "$unit"; then
      echo "Từ chối --apply: dịch vụ còn chạy: $unit" >&2
      exit 1
    fi
  done
  if [[ -s "$dst_dir/broker_bot.db" && "$overwrite" -ne 1 ]]; then
    echo "Từ chối --apply: DB đích đã có dữ liệu; cần --overwrite." >&2
    exit 1
  fi
fi

tmp_root="$(mktemp -d "${TMPDIR:-/tmp}/truenest-promote.XXXXXX")"
trap 'rm -rf -- "$tmp_root"' EXIT
work_dir="$tmp_root/result"
mkdir -p "$work_dir/photos"
work_db="$work_dir/broker_bot.db"

"$TN_PY" - "$src_db" "$work_db" <<'PY'
import sqlite3
import sys
from pathlib import Path


def table_row_counts(conn):
    names = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    return {
        name: conn.execute(
            'SELECT COUNT(*) FROM "' + name.replace('"', '""') + '"'
        ).fetchone()[0]
        for (name,) in names
    }


source_path, snapshot_path = sys.argv[1:]
source_uri = Path(source_path).resolve().as_uri() + "?mode=ro"
source = sqlite3.connect(source_uri, uri=True)
try:
    # Keep the expected counts and SQLite backup on one committed snapshot.
    source.execute("BEGIN")
    expected_counts = table_row_counts(source)
    snapshot = sqlite3.connect(snapshot_path)
    try:
        source.backup(snapshot)
    finally:
        snapshot.close()
finally:
    source.close()

with sqlite3.connect(snapshot_path) as snapshot:
    integrity = snapshot.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        raise SystemExit("source snapshot integrity_check failed: " + str(integrity))
    actual_counts = table_row_counts(snapshot)
if actual_counts != expected_counts:
    raise SystemExit(
        "source snapshot table row counts differ: expected %r, got %r"
        % (expected_counts, actual_counts)
    )
PY
if [[ -d "$src_dir/photos" ]]; then
  rsync -a "$src_dir/photos/" "$work_dir/photos/"
fi

"$TN_PY" "$TN_APP/deploy/vps/promote_fixup.py" --db "$work_db" "${hide_broker_args[@]}"
(
  cd "$TN_APP"
  BOT_DB_PATH="$work_db" "$TN_PY" -m db.migrate "$work_db"
)
# migrate can enqueue consent notices; block all queues once more.
"$TN_PY" "$TN_APP/deploy/vps/promote_fixup.py" --db "$work_db" "${hide_broker_args[@]}"

"$TN_PY" - "$src_db" "$work_db" <<'PY'
import sqlite3, sys
src, dst = sys.argv[1:]
with sqlite3.connect(dst) as conn:
    result = conn.execute("PRAGMA integrity_check").fetchone()[0]
    if result != "ok":
        raise SystemExit("integrity_check thất bại")
    pending_outbox = conn.execute(
        "SELECT COUNT(*) FROM outbox_notifications WHERE sent_at IS NULL").fetchone()[0]
    pending_send = conn.execute(
        "SELECT COUNT(*) FROM send_queue WHERE status='queued'").fetchone()[0]
    has_renter_queue = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='renter_message_queue'").fetchone()
    pending_renter = (conn.execute(
        "SELECT COUNT(*) FROM renter_message_queue WHERE sent_at IS NULL").fetchone()[0]
        if has_renter_queue else 0)
    if pending_outbox or pending_send or pending_renter:
        raise SystemExit("Vẫn còn hàng chờ chưa vô hiệu hoá")
    keys = [row[0] for row in conn.execute("SELECT key FROM settings ORDER BY key")]
with sqlite3.connect(src) as a, sqlite3.connect(dst) as b:
    def counts(c):
        names = [r[0] for r in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        return {name: c.execute('SELECT COUNT(*) FROM "' + name.replace('"', '""') + '"').fetchone()[0]
                for name in names}
    ca, cb = counts(a), counts(b)
    missing = sorted(set(ca) - set(cb))
    if missing:
        raise SystemExit("Thiếu bảng ở đích: " + ", ".join(missing))
    allowed = {"bot_user_state", "rate_hits", "broker_bot_blocked", "photo_upload_retries"}
    bad = {name: (ca[name], cb[name]) for name in ca if ca[name] != cb[name] and name not in allowed}
    if bad:
        raise SystemExit("Chênh số dòng ngoài danh sách cho phép: " + ", ".join(sorted(bad)))
print("integrity_check: ok")
print("Khoá settings có mặt: " + ", ".join(keys))
PY

if [[ "$mode" == "dry-run" ]]; then
  echo "Dry-run hoàn tất; không ghi vào đích."
  exit 0
fi

target="$into"
if [[ "$mode" == "apply" ]]; then
  target="$dst_dir"
fi
target_fs="$target"
if command -v cygpath >/dev/null 2>&1; then
  target_fs="$(cygpath -u "$target")"
fi
mkdir -p "$target_fs/photos"
if [[ "$mode" == "apply" && -s "$target_fs/broker_bot.db" ]]; then
  stamp="$(date +%Y%m%d-%H%M%S)"
  mv "$target_fs/broker_bot.db" "$target_fs/broker_bot.db.before-promote-$stamp"
fi
cp -p "$work_db" "$target_fs/broker_bot.db"
rsync -a "$work_dir/photos/" "$target_fs/photos/"

if [[ "$mode" == "apply" ]]; then
  chown --reference="$src_db" "$target_fs/broker_bot.db"
  chmod --reference="$src_db" "$target_fs/broker_bot.db"
  chown -R --reference="$src_dir/photos" "$target_fs/photos" 2>/dev/null || true
  echo "Đã đặt DB prod. Bước tiếp theo: kiểm tra rồi khởi động dịch vụ theo trình tự cắt."
else
  echo "Đã tạo bản diễn tập: $target/broker_bot.db và $target/photos/"
fi
