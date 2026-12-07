#!/bin/bash
# Chong rac TrueNest phinh tren VPS (Khanh yeu cau 15/11/2026).
#   disk_guard.sh clean   : don rac tu sinh (chay moi dem bang truenest-disk-guard.timer, root)
#   disk_guard.sh report  : in dung luong tung vung + CANH BAO neu vuot nguong (deploy-staging.ps1 goi sau moi deploy)
# Phan cua bot da tu gioi han trong code: sao luu truoc migrate 10 ban (db/migrate.py KEEP_BACKUPS),
# sao luu hang ngay 14 ban (scripts/backup_db.py), sao luu 6 gio 14 ban gzip (backup_local.py, backups/periodic), log 5 MB x 6 tep (db/logsetup.py), release 5 ban (deploy.sh).
# Cai KHONG tu gioi han = rac cua cac luot chay test + cache uv -> don o day.
# Chi dong vao duong dan TrueNest va tep cua user truenest trong /tmp. KHONG dong radar-*, /root, /etc.
set -u
SCRATCH_DAYS=3      # thu muc trong scratch cu hon so ngay nay thi xoa (README.txt giu)
TMP_HOURS=24        # tep/thu muc cua user truenest trong /tmp cu hon so gio nay thi xoa
WARN_SCRATCH_MB=2048
WARN_TRUENEST_MB=6144
WARN_FREE_GB=15
# Thu muc chi root ghi duoc (M10 review bao mat 15/11): khong ghi vao thu muc truenest so huu,
# vi truenest co the dat symlink san de root ghi de tep he thong.
REPORT=/var/log/truenest-disk-report.txt
# Release chay tgkit.admin_notify + env-file: theo OPS_HOST_ENV trong /etc/truenest/ops.env (PRODPREP 05/12:
# cutover-prod.sh dat OPS_HOST_ENV=prod -> tu doi sang current/prod + prod.env, khong sua tep nay). Thieu dong = staging.
HOSTENV=$(sed -n -E 's/^OPS_HOST_ENV=//p' /etc/truenest/ops.env 2>/dev/null | tail -n 1 | tr -d '"[:space:]')
case "$HOSTENV" in prod|staging) ;; *) HOSTENV=staging ;; esac
RELEASE=/opt/truenest/app/current/$HOSTENV

# Gui tin bot ops: notify incident|resolve disk <text>. Root KHONG chay code release (leo quyen): ha xuong user truenest.
notify() {
  local kind=$1 topic=$2 text=$3
  (
    cd "$RELEASE" || exit 97
    if [ "$(id -u)" -eq 0 ]; then
      runuser -u truenest -- env PYTHONDONTWRITEBYTECODE=1 /opt/truenest/venv/bin/python -m tgkit.admin_notify         --env-file /etc/truenest/ops.env --env-file "/etc/truenest/$HOSTENV.env" "$kind" "$topic" --text "$text"
    else
      env PYTHONDONTWRITEBYTECODE=1 /opt/truenest/venv/bin/python -m tgkit.admin_notify         --env-file /etc/truenest/ops.env --env-file "/etc/truenest/$HOSTENV.env" "$kind" "$topic" --text "$text"
    fi
  ) || echo "disk_guard: khong gui duoc canh bao ($kind $topic)" >&2
}

mb() { du -sm "$@" 2>/dev/null | awk '{s+=$1} END{print s+0}'; }

clean() {
  local n=0
  for d in /opt/truenest/scratch /var/lib/truenest/scratch; do
    [ -d "$d" ] || continue
    while IFS= read -r -d '' p; do rm -rf -- "$p"; n=$((n+1)); done \
      < <(find "$d" -mindepth 1 -maxdepth 1 ! -name README.txt -mtime +"$SCRATCH_DAYS" -print0)
  done
  while IFS= read -r -d '' p; do rm -rf -- "$p"; n=$((n+1)); done \
    < <(find /tmp -mindepth 1 -maxdepth 1 -user truenest -mmin +"$((TMP_HOURS*60))" -print0)
  # cache uv: bo goi khong con ban venv nao dung (an toan, uv tu tai lai khi can)
  sudo -u truenest HOME=/opt/truenest /opt/truenest/bin/toolvenv/bin/uv cache prune -q 2>/dev/null || true
  echo "disk_guard clean: xoa $n muc"
}

report() {
  local scratch tmpt total free warn=""
  scratch=$(mb /opt/truenest/scratch /var/lib/truenest/scratch)
  tmpt=$(find /tmp -mindepth 1 -maxdepth 1 -user truenest -print0 2>/dev/null | du -smc --files0-from=- 2>/dev/null | tail -1 | cut -f1)
  tmpt=${tmpt:-0}
  total=$(mb /opt/truenest /var/lib/truenest)
  free=$(df -BG --output=avail / | tail -1 | tr -dc 0-9)
  [ "$scratch" -gt "$WARN_SCRATCH_MB" ] && warn="$warn scratch>${WARN_SCRATCH_MB}MB"
  [ "$((total + tmpt))" -gt "$WARN_TRUENEST_MB" ] && warn="$warn truenest>${WARN_TRUENEST_MB}MB"
  [ "$free" -lt "$WARN_FREE_GB" ] && warn="$warn dia_trong<${WARN_FREE_GB}GB"
  {
    echo "$(date '+%F %T') dung luong TrueNest (MB):"
    printf '    %-34s %s\n' "releases (giu 5)" "$(mb /opt/truenest/releases)" \
      "venv + cache" "$(mb /opt/truenest/venv /opt/truenest/.cache)" \
      "du lieu staging (DB, anh, log, sao luu)" "$(mb /var/lib/truenest/staging)" \
      "du lieu prod" "$(mb /var/lib/truenest/prod)" \
      "rac test: scratch" "$scratch" \
      "rac test: /tmp cua truenest" "$tmpt" \
      "TONG TrueNest" "$((total + tmpt))" \
      "o dia con trong (GB)" "$free"
    if [ -n "$warn" ]; then echo "    CANH BAO:$warn -> chay: sudo /usr/local/sbin/truenest-disk-guard clean"; else echo "    trong nguong"; fi
  } | if [ -w "$(dirname "$REPORT")" ]; then tee "$REPORT"; else cat; fi
  if [ -n "$warn" ]; then
    notify incident disk "⚠️ Ổ đĩa VPS vượt ngưỡng:$warn. Dọn: sudo /usr/local/sbin/truenest-disk-guard clean"
  else
    notify resolve disk "✅ Ổ đĩa VPS đã về trong ngưỡng."
  fi
  [ -z "$warn" ]
}

case "${1:-}" in
  clean) clean; report >/dev/null ;;
  report) report ;;
  *) echo "dung: disk_guard.sh clean|report"; exit 2 ;;
esac
