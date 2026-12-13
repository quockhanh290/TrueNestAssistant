#!/bin/bash
# cutover-prod.sh [--dry-run | --apply | --rollback] [--with-khoreview]
# PRODPREP 05/12/2026: chuyen phan "may chung" cua VPS (bot ops, canh bao, sao luu, don rac) tu ban thu sang ban that
# trong MOT lenh. Chay bang root tren VPS, doc tu stdin (khong cai len VPS):
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --dry-run' < deploy/vps/cutover-prod.sh
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --apply'   < deploy/vps/cutover-prod.sh
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --rollback' < deploy/vps/cutover-prod.sh
#
# 5 cho dang tro current/staging -> current/prod (khong sua tep unit trong repo: dung drop-in
# /etc/systemd/system/<unit>.d/50-prodprep.conf, install.sh/deploy-*.ps1 khong dong toi drop-in):
#   1. truenest-ops.service            ConditionPathExists + WorkingDirectory + ExecStart
#   2. truenest-alert@.service         WorkingDirectory + EnvironmentFile staging.env -> prod.env
#   3. truenest-backup.service         ExecStartPost PYTHONPATH
#   4. truenest-restore-test.service   ExecStartPost PYTHONPATH
#   5. disk_guard.sh                   RELEASE + env-file: tu theo OPS_HOST_ENV (buoc 6), khong sua tep
#   6. /etc/truenest/ops.env           OPS_HOST_ENV=staging -> prod (sao luu ops.env.bak-cutover-*)
#   7. bat timer prod: truenest-ops-act@prod, truenest-ops-report@prod, truenest-alert-check@prod
#      (+ truenest-khoreview@prod chi khi --with-khoreview, Khanh duyet)
# KHONG bat/tat bot prod, web prod, cau Zalo/WA, timer sao luu; KHONG doc/in gia tri bi mat (chi kiem dong co/khong).
# --rollback: xoa 4 drop-in, OPS_HOST_ENV ve staging, tat 3-4 timer prod, restart bot ops. Khong dong toi bot prod.
set -u
MODE=dry; KHO=0
for a in "$@"; do
  case "$a" in
    --dry-run|--check) MODE=dry ;;
    --apply) MODE=apply ;;
    --rollback) MODE=rollback ;;
    --with-khoreview) KHO=1 ;;
    *) echo "dung: cutover-prod.sh [--dry-run|--apply|--rollback] [--with-khoreview]" >&2; exit 2 ;;
  esac
done
[ "$(id -u)" -eq 0 ] || { echo "can chay bang root" >&2; exit 2; }

ETC=${TN_ETC:-/etc/truenest}
UD=${TN_UNIT_DIR:-/etc/systemd/system}
CUR=${TN_CUR:-/opt/truenest/app/current}
SYSTEMCTL=${TN_SYSTEMCTL:-systemctl}
VPS_SRC=${TN_DEPLOY_VPS:-$CUR/prod/deploy/vps}
DISK_GUARD=${TN_DISK_GUARD:-/usr/local/sbin/truenest-disk-guard}
OPSENV=$ETC/ops.env
PRODENV=$ETC/prod.env
DROP=50-prodprep.conf
TIMERS="truenest-ops-act@prod.timer truenest-ops-report@prod.timer truenest-alert-check@prod.timer"
[ "$KHO" = 1 ] && TIMERS="$TIMERS truenest-khoreview@prod.timer"
PY=/opt/truenest/venv/bin/python

# Drop-in tam ma repo cai cho staging. Chi quan ly dung tep staging.conf;
# drop-in khac trong cung thu muc la cua operator va phai duoc giu nguyen.
STAGING_DROPINS="truenest-backup.service:r2-staging-backup.conf truenest-backup-hourly.service:r2-staging-backup-hourly.conf truenest-restore-test.service:r2-staging-restore-test.conf"

show_staging_dropin_plan() {
  local pair unit source target
  echo "-- drop-in backup/restore tam cua staging"
  for pair in $STAGING_DROPINS; do
    unit=${pair%%:*}; source=${pair#*:}; target=$UD/$unit.d/staging.conf
    if [ -f "$target" ]; then
      echo "     --apply se xoa $target (nguon $source); --rollback se phuc hoi"
    else
      echo "     $target: khong co; --apply khong lam gi, --rollback se phuc hoi tu $source"
    fi
  done
  echo "     sau thay doi: $SYSTEMCTL daemon-reload"
}

remove_staging_dropins() {
  local pair unit target
  for pair in $STAGING_DROPINS; do
    unit=${pair%%:*}; target=$UD/$unit.d/staging.conf
    if [ -f "$target" ]; then
      rm -f "$target"
      rmdir "$UD/$unit.d" 2>/dev/null || true
      echo "  xoa drop-in staging $target"
    else
      echo "  drop-in staging khong co (giu nguyen) $target"
    fi
  done
}

restore_staging_dropins() {
  local pair unit source target
  for pair in $STAGING_DROPINS; do
    unit=${pair%%:*}; source=${pair#*:}; target=$UD/$unit.d/staging.conf
    if [ ! -f "$VPS_SRC/$source" ]; then
      echo "  LOI: khong co nguon rollback $VPS_SRC/$source" >&2
      return 1
    fi
    install -d -m 0755 "$UD/$unit.d"
    install -m 0644 "$VPS_SRC/$source" "$target"
    echo "  phuc hoi drop-in staging $target tu $source"
  done
}

dropin_ops() { cat <<EOF
# cutover-prod.sh (PRODPREP 05/12): bot ops chay tu ban that. Xoa tep nay + daemon-reload = ve staging.
[Unit]
ConditionPathExists=
ConditionPathExists=$OPSENV
ConditionPathExists=$CUR/prod/deploy/vps/ops_bot/ops_bot.py

[Service]
WorkingDirectory=$CUR/prod
ExecStart=
ExecStart=$PY $CUR/prod/deploy/vps/ops_bot/ops_bot.py
EOF
}
dropin_alert() { cat <<EOF
# cutover-prod.sh (PRODPREP 05/12): canh bao don vi hong chay tu ban that + env prod.
[Service]
WorkingDirectory=$CUR/prod
EnvironmentFile=
EnvironmentFile=-$OPSENV
EnvironmentFile=-$PRODENV
EOF
}
dropin_post() { cat <<EOF
# cutover-prod.sh (PRODPREP 05/12): bao "xong" qua bot ops bang code ban that.
[Service]
ExecStartPost=
ExecStartPost=-/usr/bin/env PYTHONPATH=$CUR/prod PYTHONDONTWRITEBYTECODE=1 $PY -m tgkit.admin_notify unit-ok %n
EOF
}
UNITS="truenest-ops.service truenest-alert@.service truenest-backup.service truenest-restore-test.service"
body() { case "$1" in
  truenest-ops.service) dropin_ops ;;
  truenest-alert@.service) dropin_alert ;;
  *) dropin_post ;;
esac; }

hostenv() { sed -n -E 's/^OPS_HOST_ENV=//p' "$OPSENV" 2>/dev/null | tail -n 1 | tr -d '"[:space:]'; }
has_val() { grep -qE "^$1=[^[:space:]]+" "$PRODENV" 2>/dev/null; }   # chi kiem co gia tri, khong in

# ---- dieu kien (in o moi che do; --apply tu choi neu thieu) ----
fail=0
need() { if eval "$2"; then echo "  [ok]   $1"; else echo "  [THIEU] $1"; fail=$((fail+1)); fi; }
conditions() {
  echo "== Dieu kien truoc --apply"
  need "current/prod ton tai (da chay deploy-prod.ps1)" "[ -e $CUR/prod/deploy/vps/ops_bot/ops_bot.py ]"
  need "current/prod co tgkit/admin_notify.py" "[ -f $CUR/prod/tgkit/admin_notify.py ]"
  need "$PRODENV ton tai, 640 root:truenest" "[ \"\$(stat -c '%a %U:%G' $PRODENV 2>/dev/null)\" = '640 root:truenest' ]"
  need "prod.env: TELEGRAM_BOT_TOKEN co gia tri" "has_val TELEGRAM_BOT_TOKEN"
  need "prod.env: WEBAPP_URL co gia tri" "has_val WEBAPP_URL"
  need "prod.env: WEBAPP_DEV=0" "grep -qE '^WEBAPP_DEV=0[[:space:]]*\$' $PRODENV"
  need "$OPSENV ton tai" "[ -f $OPSENV ]"
  need "truenest-web@prod dang chay (cat chuyen bot truoc, roi moi chuyen ops)" "\"$SYSTEMCTL\" is-active --quiet truenest-web@prod"
}

show_plan() {
  local u
  for u in $UNITS; do
    echo "-- $UD/$u.d/$DROP  (hien: $([ -f "$UD/$u.d/$DROP" ] && echo 'DA CO' || echo 'chua co'))"
    body "$u" | sed 's/^/     /'
  done
  echo "-- disk_guard.sh: RELEASE=$CUR/<OPS_HOST_ENV>, env-file /etc/truenest/<OPS_HOST_ENV>.env (tu doi theo buoc OPS_HOST_ENV)"
  echo "     cai tren VPS: $(grep -q 'OPS_HOST_ENV' "$DISK_GUARD" 2>/dev/null && echo 'ban moi (doc OPS_HOST_ENV)' || echo 'BAN CU (cung staging): chay deploy-staging.ps1 voi commit PRODPREP truoc')"
  echo "-- $OPSENV: OPS_HOST_ENV hien='$(hostenv)' -> 'prod'"
  echo "-- bat timer: $TIMERS"
  for u in $TIMERS; do echo "     $u: $("$SYSTEMCTL" is-enabled "$u" 2>/dev/null || true)"; done
  show_staging_dropin_plan
  echo "-- daemon-reload + restart truenest-ops (bot ops chay code current/prod)"
}

do_rollback() {
  local u ts restore_bad=0
  echo "== Lui ve staging"
  for u in $UNITS; do
    if [ -f "$UD/$u.d/$DROP" ]; then rm -f "$UD/$u.d/$DROP"; rmdir "$UD/$u.d" 2>/dev/null; echo "  xoa drop-in $u"; fi
  done
  restore_staging_dropins || { echo "  LOI phuc hoi drop-in staging"; restore_bad=1; }
  if [ -f "$OPSENV" ]; then
    ts=$(date +%Y%m%d-%H%M%S); cp -p "$OPSENV" "$OPSENV.bak-rollback-$ts"
    sed -i -E '/^OPS_HOST_ENV=/d' "$OPSENV"; printf 'OPS_HOST_ENV=staging\n' >> "$OPSENV"
    chown root:truenest "$OPSENV"; chmod 640 "$OPSENV"; echo "  OPS_HOST_ENV=staging"
  fi
  for u in $TIMERS truenest-khoreview@prod.timer; do "$SYSTEMCTL" disable --now "$u" >/dev/null 2>&1 && echo "  tat $u"; done
  "$SYSTEMCTL" daemon-reload
  "$SYSTEMCTL" restart truenest-ops.service || echo "  LOI restart truenest-ops"
  sleep 3
  echo "  truenest-ops: $("$SYSTEMCTL" is-active truenest-ops.service) WorkingDirectory=$("$SYSTEMCTL" show -p WorkingDirectory --value truenest-ops.service)"
  echo "Bot prod KHONG bi dong toi. Lui han ve Windows: systemctl disable --now truenest-bot@prod truenest-renter@prod (VPS)"
  echo "  roi tren Windows: .\\start-all.ps1"
  return "$restore_bad"
}

case "$MODE" in
  dry)
    echo "=== cutover-prod.sh --dry-run: KHONG ghi gi ==="
    show_plan; conditions
    echo "=== ket qua: $([ "$fail" = 0 ] && echo 'du dieu kien --apply' || echo "thieu $fail dieu kien, --apply se tu choi")"
    exit 0 ;;
  rollback)
    do_rollback; exit $? ;;
  apply)
    conditions
    [ "$fail" = 0 ] || { echo "TU CHOI: thieu $fail dieu kien (xem tren). Khong ghi gi." >&2; exit 1; }
    grep -q 'OPS_HOST_ENV' "$DISK_GUARD" 2>/dev/null || { echo "TU CHOI: disk_guard tren VPS la ban cu" >&2; exit 1; }
    show_plan
    echo "== Ghi"
    ts=$(date +%Y%m%d-%H%M%S)
    cp -p "$OPSENV" "$OPSENV.bak-cutover-$ts"
    for u in $UNITS; do
      install -d -o root -g root -m 0755 "$UD/$u.d"
      body "$u" > "$UD/$u.d/$DROP.new" && chmod 0644 "$UD/$u.d/$DROP.new" && mv -f "$UD/$u.d/$DROP.new" "$UD/$u.d/$DROP"
      echo "  drop-in $u"
    done
    sed -i -E '/^OPS_HOST_ENV=/d' "$OPSENV"; printf 'OPS_HOST_ENV=prod\n' >> "$OPSENV"
    chown root:truenest "$OPSENV"; chmod 640 "$OPSENV"; echo "  OPS_HOST_ENV=prod (sao luu $OPSENV.bak-cutover-$ts)"
    remove_staging_dropins
    "$SYSTEMCTL" daemon-reload
    bad=0
    for u in truenest-ops.service truenest-alert@x.service; do
      wd=$("$SYSTEMCTL" show -p WorkingDirectory --value "$u")
      [ "$wd" = "$CUR/prod" ] || { echo "  LOI: $u WorkingDirectory=$wd"; bad=1; }
    done
    for u in truenest-backup.service truenest-restore-test.service; do
      "$SYSTEMCTL" show -p ExecStartPost --value "$u" | grep -q "PYTHONPATH=$CUR/prod" || { echo "  LOI: $u ExecStartPost chua doi"; bad=1; }
    done
    "$SYSTEMCTL" show -p EnvironmentFiles --value truenest-alert@x.service | grep -q "$PRODENV" || { echo "  LOI: alert@ chua doc prod.env"; bad=1; }
    if [ "$bad" = 0 ]; then
      "$SYSTEMCTL" restart truenest-ops.service; sleep 5
      "$SYSTEMCTL" is-active --quiet truenest-ops.service || { echo "  LOI: truenest-ops khong chay sau restart"; bad=1; }
    fi
    if [ "$bad" = 0 ]; then
      for u in $TIMERS; do "$SYSTEMCTL" enable --now "$u" >/dev/null 2>&1 && echo "  bat $u" || { echo "  LOI bat $u"; bad=1; }; done
    fi
    if [ "$bad" != 0 ]; then echo "HONG: tu lui" >&2; do_rollback; exit 1; fi
    echo "XONG: bot ops/canh bao/sao luu/don rac tro current/prod; OPS_HOST_ENV=prod; timer prod da bat."
    echo "  truenest-ops: $("$SYSTEMCTL" is-active truenest-ops.service)"
    exit 0 ;;
esac
