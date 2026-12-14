#!/usr/bin/env bash
# deploy.sh <hash|main> <env>
# Chay bang user truenest (sudoers cho phep start/stop dung cac unit truenest-* cua registry).
#   1. doi chieu ma nguon -> /opt/truenest/releases/<12 ky tu hash> (git archive tu /opt/truenest/app)
#   2. cai requirements vao venv NEU requirements.txt doi
#   3. kiem khoi (compileall + import cac module chinh) TRUOC khi doi symlink
#   4. dung dich vu cua env (bot tat em) -> db.migrate (tu sao luu) -> doi symlink nguyen tu -> start
#   5. cho health toi da 60 s; hong thi quay symlink ve ban truoc, start lai, exit 1
#   6. giu 5 release gan nhat (khong xoa ban dang duoc env nao tro toi, hay dang co tien trinh chay trong do)
# BRIDGEKEEP 06/12: cau Zalo/WhatsApp (truenest-zalo@/truenest-wa@) KHONG dung/start neu cac tep cau nap
#   (deploy/vps/bridge_deps.py) giong het giua release cau dang chay va release moi: cau chay tiep release cu.
#   Ep khoi dong lai: tham so thu 3 --restart-bridges hoac TN_BRIDGE_RESTART=1.
# Con tro moi truong: /opt/truenest/app/current/<env> -> ../../releases/<hash>
# Bien dung cho kiem thu: TN_ROOT TN_ETC TN_VAR TN_SKIP_FETCH=1 TN_SKIP_DEPS=1 TN_HEALTH_WAIT TN_KEEP
# KHONG BAO GIO in noi dung tep env (chi doc ra BOT_DB_PATH).
set -euo pipefail

REF="${1:-}"; ENVN="${2:-}"
# BRIDGEKEEP 06/12: tham so thu 3 --restart-bridges (hoac TN_BRIDGE_RESTART=1) = ep khoi dong lai cau Zalo/WA
case "${3:-}" in
  "") ;;
  --restart-bridges) TN_BRIDGE_RESTART=1 ;;
  *) echo "dung: deploy.sh <hash|main> <env> [--restart-bridges]" >&2; exit 2 ;;
esac
[ -n "$REF" ] && [ -n "$ENVN" ] || { echo "dung: deploy.sh <hash|main> <env> [--restart-bridges]" >&2; exit 2; }
[[ "$ENVN" =~ ^[a-z][a-z0-9]{0,20}$ ]] || { echo "ten env khong hop le: $ENVN" >&2; exit 2; }
[[ "$REF" =~ ^[A-Za-z0-9._/-]{1,100}$ ]] || { echo "ref khong hop le" >&2; exit 2; }

TN_ROOT="${TN_ROOT:-/opt/truenest}"
TN_ETC="${TN_ETC:-/etc/truenest}"
TN_VAR="${TN_VAR:-/var/lib/truenest}"
APP="$TN_ROOT/app"
REL="$TN_ROOT/releases"
CUR="$APP/current"
VENV="${TN_VENV:-$TN_ROOT/venv}"
PY="$VENV/bin/python"
UV="${TN_UV:-$TN_ROOT/bin/toolvenv/bin/uv}"
OPSCTL="${TN_OPSCTL:-$TN_ROOT/bin/opsctl}"
KEEP="${TN_KEEP:-5}"
HEALTH_WAIT="${TN_HEALTH_WAIT:-60}"
ENVFILE="$TN_ETC/$ENVN.env"

step() { printf '\n==> [%s] %s\n' "$(date +%H:%M:%S)" "$*"; }
fail() { echo "LOI: $*" >&2; exit 1; }

[ -f "$ENVFILE" ] || fail "thieu $ENVFILE"
# Soat bao mat 15/11 M8: WEBAPP_DEV khac 0 cho ?demo=1 bo qua dang nhap -> khong bao gio deploy.
# Chi doc gia tri dong WEBAPP_DEV cuoi cung, khong in ra.
DEVV="$(grep -E '^[[:space:]]*(export[[:space:]]+)?WEBAPP_DEV[[:space:]]*=' "$ENVFILE" | tail -n 1 | cut -d= -f2- | tr -d " \"'\r\t" || true)"
case "$DEVV" in
  ""|0) ;;
  *) fail "$ENVFILE bat WEBAPP_DEV (phai la 0 hoac bo trong): tu choi deploy" ;;
esac
unset DEVV
[ -d "$APP/.git" ] || fail "$APP khong phai git checkout"
mkdir -p "$REL" "$CUR"

exec 9>"$REL/.deploy.lock"
flock -n 9 || fail "dang co mot lan deploy khac chay"

# OPSACT S19: ghi hash, gio, ket qua vao thu muc canh bao de bot ops doc (ghi loi thi bo qua, khong lam hong deploy).
RESULT=fail
record_deploy() {
  local dir="${OPS_ALERT_DIR:-$TN_VAR/ops/alerts}" tmp
  mkdir -p "$dir" 2>/dev/null || return 0
  tmp="$dir/.deploy-$ENVN.json.$$"
  printf '{"hash":"%s","env":"%s","at":%s,"result":"%s"}
' "${SHORT:-$REF}" "$ENVN" "$(date +%s)" "$RESULT" >"$tmp" 2>/dev/null     && mv -f "$tmp" "$dir/deploy-$ENVN.json" 2>/dev/null || rm -f "$tmp" 2>/dev/null || true
  return 0
}
trap record_deploy EXIT

# ---- 1. ma nguon ----
step "Doi chieu '$REF'"
if [ "${TN_SKIP_FETCH:-0}" != 1 ]; then git -C "$APP" fetch --quiet origin || echo "canh bao: fetch loi, dung ban dia phuong"; fi
if [ "$REF" = main ] && git -C "$APP" rev-parse --verify -q origin/main >/dev/null; then REF=origin/main; fi
FULL="$(git -C "$APP" rev-parse --verify -q "$REF^{commit}")" || fail "khong tim thay commit '$REF'"
SHORT="${FULL:0:12}"
echo "commit $FULL"
DEST="$REL/$SHORT"
if [ -f "$DEST/.release-ok" ]; then
  echo "release $SHORT da co, dung lai"
else
  rm -rf "${DEST:?}.partial"
  mkdir -p "$DEST.partial"
  git -C "$APP" archive "$FULL" | tar -x -C "$DEST.partial"
  echo "$FULL" >"$DEST.partial/.release-commit"
  rm -rf "$DEST"
  mv -T "$DEST.partial" "$DEST"
  echo "da giai nen vao $DEST"
fi

# ---- 2. requirements ----
step "Requirements"
REQ="$DEST/requirements.txt"
[ -f "$REQ" ] || fail "release thieu requirements.txt"
WANT="$(sha256sum "$REQ" | cut -d' ' -f1)"
HAVE="$(cat "$TN_ROOT/.requirements.sha256" 2>/dev/null || true)"
if [ "${TN_SKIP_DEPS:-0}" = 1 ]; then
  echo "bo qua (TN_SKIP_DEPS=1)"
elif [ "$WANT" = "$HAVE" ]; then
  echo "requirements khong doi"
else
  [ -x "$UV" ] || fail "khong co uv o $UV"
  "$UV" pip install --quiet --python "$PY" -r "$REQ"
  echo "$WANT" >"$TN_ROOT/.requirements.sha256"
  echo "da cai requirements"
fi

EMBED_REQ="$DEST/requirements-embed.txt"
if [ -f "$EMBED_REQ" ]; then
  EMBED_WANT="$(sha256sum "$EMBED_REQ" | cut -d' ' -f1)"
  EMBED_HAVE="$(cat "$TN_ROOT/.requirements-embed.sha256" 2>/dev/null || true)"
  if [ ! -x /opt/truenest/embed-venv/bin/python ]; then
    echo "bo qua embed-venv (chua co)"
  elif [ "${TN_SKIP_DEPS:-0}" = 1 ]; then
    echo "bo qua embed requirements (TN_SKIP_DEPS=1)"
  elif [ "$EMBED_WANT" = "$EMBED_HAVE" ]; then
    echo "embed requirements khong doi"
  else
    [ -x "$UV" ] || fail "khong co uv o $UV"
    "$UV" pip install --quiet --python /opt/truenest/embed-venv/bin/python -r "$EMBED_REQ"
    echo "$EMBED_WANT" >"$TN_ROOT/.requirements-embed.sha256"
    echo "da cai embed requirements"
  fi
fi

# ---- 2b. goi Node cua cau Zalo ----
step "Zalo bridge dependencies"
ZALO_LOCK="$DEST/zalo_bridge/package-lock.json"
RUNNING_ZALO="$CUR/$ENVN/zalo_bridge"
if ! command -v npm >/dev/null 2>&1; then
  echo "bo qua cau Zalo (chua cai node)"
elif [ ! -f "$ZALO_LOCK" ]; then
  fail "release thieu zalo_bridge/package-lock.json"
elif [ -f "$RUNNING_ZALO/package-lock.json" ] \
    && cmp -s "$ZALO_LOCK" "$RUNNING_ZALO/package-lock.json" \
    && [ -d "$DEST/zalo_bridge/node_modules" ]; then
  echo "package-lock Zalo khong doi; node_modules da co"
elif [ -f "$RUNNING_ZALO/package-lock.json" ] \
    && cmp -s "$ZALO_LOCK" "$RUNNING_ZALO/package-lock.json" \
    && [ -d "$RUNNING_ZALO/node_modules" ]; then
  cp -a "$RUNNING_ZALO/node_modules" "$DEST/zalo_bridge/node_modules"
  echo "package-lock Zalo khong doi; da sao chep node_modules"
else
  (cd "$DEST/zalo_bridge" && npm ci --omit=dev --ignore-scripts) \
    || fail "npm ci cho cau Zalo loi"
  echo "da cai goi Node cho cau Zalo"
fi

# ---- 3. kiem khoi TRUOC khi doi symlink ----
step "Kiem khoi"
SMOKE_TMP="$(mktemp -d)"
trap 'rm -rf "$SMOKE_TMP"' EXIT
"$PY" -m compileall -q -j 0 -x '(/|^)(tests|\.coord|ui|stitch_ui|scripts|docs|deploy)(/|$)' "$DEST" \
  || fail "compileall loi, KHONG doi symlink"
(
  cd "$DEST"
  # DB va nhat ky tam: kiem khoi khong duoc cham du lieu that
  env -i PATH="$PATH" PYTHONPATH="$DEST" PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 \
      BOT_DB_PATH="$SMOKE_TMP/smoke.db" TRUENEST_LOG_DIR="$SMOKE_TMP/logs" \
      TELEGRAM_BOT_TOKEN="0:smoke" WEBAPP_DEV=0 \
      "$PY" -c "
import importlib
for m in ('core.config','core.schema','db.core','db.migrate','media.photos','media.embed_service','ai.ai_budget','renter.feat_renter','renter_bot','bot','webapp.api','webapp.server'):
    importlib.import_module(m)
print('import ok')
"
) || fail "import loi, KHONG doi symlink"
touch "$DEST/.release-ok"

# ---- 4. danh sach don vi cua env ----
declare -a NAMES=() UNITS=() KINDS=()
while IFS=$'\t' read -r n k u e _h _l; do
  # bot ops (env "ops") chay tu current/<env> -> deploy dung env do phai khoi dong lai no (su co 01/12: chay code cu 7 ngay).
  # PRODPREP 05/12: env lay tu WorkingDirectory cua unit (cutover-prod.sh doi sang current/prod bang drop-in);
  # khong doc duoc thi coi la staging nhu truoc.
  if [ "$k" = ops ] && [ "$e" = ops ]; then
    OPS_WD="$(systemctl show -p WorkingDirectory --value "$u" 2>/dev/null || true)"
    [ "$(basename "${OPS_WD:-/staging}")" = "$ENVN" ] || continue
  else [ "$e" = "$ENVN" ] || continue; fi
  case "$k" in web|broker|renter|worker|connector|ops) ;; *) continue;; esac
  # chi dong den don vi dang chay hoac da enable (staging/renter co the tat chu y)
  if systemctl is-active --quiet "$u" 2>/dev/null || systemctl is-enabled --quiet "$u" 2>/dev/null; then
    NAMES+=("$n"); UNITS+=("$u"); KINDS+=("$k")
  else
    echo "bo qua $n ($u dang tat va khong enable)"
  fi
done < <("$OPSCTL" _registry)
[ "${#NAMES[@]}" -gt 0 ] || echo "canh bao: env $ENVN khong co don vi nao dang bat; chi doi symlink, khong start gi"

WEB_HEALTH=""
while IFS=$'\t' read -r n k _u e h _l; do
  if [ "$e" = "$ENVN" ] && [ "$k" = web ] && [ "$h" != "-" ]; then WEB_HEALTH="$h"; fi
done < <("$OPSCTL" _registry)

PREV=""
if [ -L "$CUR/$ENVN" ]; then PREV="$(readlink "$CUR/$ENVN")"; fi
echo "ban truoc: ${PREV:-(chua co)}"

# ---- 4b. BRIDGEKEEP: cau Zalo/WA chi khoi dong lai khi ma cau doi ----
REL_REAL="$(readlink -f "$REL")"
declare -A KEEPU=()      # unit cau duoc giu -> thu muc release no dang chay
BRIDGE_SUMMARY=""
bridge_of() { case "$1" in truenest-zalo@*) echo zalo ;; truenest-wa@*) echo wa ;; *) echo "" ;; esac; }
unit_release() { # in <REL that>/<hash> ma MainPID cua unit dang chay (theo cwd); rong neu khong xac dinh
  local pid cwd r
  pid="$(systemctl show -p MainPID --value "$1" 2>/dev/null || echo 0)"
  [ -n "$pid" ] && [ "$pid" != 0 ] || return 0
  cwd="$(readlink "/proc/$pid/cwd" 2>/dev/null || true)"
  case "$cwd" in "$REL_REAL"/*) ;; *) return 0 ;; esac
  case "$cwd" in *" (deleted)") return 0 ;; esac
  r="${cwd#"$REL_REAL"/}"; r="${r%%/*}"
  echo "$REL_REAL/$r"
}
bridge_note() { echo "$1"; BRIDGE_SUMMARY="$BRIDGE_SUMMARY$1"$'\n'; }
kept() { [ -n "${KEEPU[$1]:-}" ]; }
step "Cau Zalo/WhatsApp: giu hay khoi dong lai"
for i in "${!UNITS[@]}"; do
  b="$(bridge_of "${UNITS[$i]}")"; [ -n "$b" ] || continue
  if [ "${TN_BRIDGE_RESTART:-0}" = 1 ]; then bridge_note "cau $b: khoi dong lai (ep --restart-bridges)"; continue; fi
  if ! systemctl is-active --quiet "${UNITS[$i]}" 2>/dev/null; then bridge_note "cau $b: khoi dong lai (dang khong chay)"; continue; fi
  rr="$(unit_release "${UNITS[$i]}")"
  if [ -z "$rr" ] || [ ! -d "$rr" ]; then bridge_note "cau $b: khoi dong lai (khong xac dinh duoc release dang chay)"; continue; fi
  if ! ch="$("$PY" "$DEST/deploy/vps/bridge_deps.py" changed "$rr" "$DEST" "$b")"; then
    bridge_note "cau $b: khoi dong lai (loi khi so sanh tep)"; continue
  fi
  if [ -z "$ch" ]; then
    KEEPU["${UNITS[$i]}"]="$rr"
    bridge_note "cau $b: giu (khong doi), chay tiep release $(basename "$rr")"
  else
    n="$(printf '%s\n' "$ch" | wc -l | tr -d ' ')"
    first="$(printf '%s\n' "$ch" | head -n 5 | tr '\n' ' ' || true)"
    bridge_note "cau $b: khoi dong lai (doi: ${first% }$([ "$n" -gt 5 ] && echo " ... tong $n tep" || true))"
  fi
done

flip() { # flip <muc tieu tuong doi> : doi symlink nguyen tu
  ln -sfn "$1" "$CUR/.$ENVN.new"
  mv -T "$CUR/.$ENVN.new" "$CUR/$ENVN"
}
stop_all() {
  local i
  for ((i = ${#NAMES[@]} - 1; i >= 0; i--)); do
    kept "${UNITS[$i]}" && continue   # cau giu nguyen: khong dung
    "$OPSCTL" stop "${NAMES[$i]}" || true
  done
}
start_all() {
  local i rc=0
  # web truoc, roi bot, worker sau cung; cau duoc giu thi khong dung toi
  for i in "${!NAMES[@]}"; do [ "${KINDS[$i]}" = web ] && { "$OPSCTL" start "${NAMES[$i]}" || rc=1; }; done
  for i in "${!NAMES[@]}"; do
    kept "${UNITS[$i]}" && continue
    [ "${KINDS[$i]}" != web ] && [ "${KINDS[$i]}" != worker ] && { "$OPSCTL" start "${NAMES[$i]}" || rc=1; }
  done
  for i in "${!NAMES[@]}"; do
    [ "${KINDS[$i]}" = worker ] && { "$OPSCTL" start "${NAMES[$i]}" || rc=1; }
  done
  return "$rc"
}
# OPSRETRY 14/12: mot dich vu chet 1 lan luc khoi dong (vd Telegram ConnectError thoang qua) roi systemd tu bat lai sau
# RestartSec=10 la binh thuong. Truoc day chi kiem is-active sau TN_SETTLE (5 s): luc do unit dang "activating (auto-restart)"
# nen deploy lui ban. Gio: dang cho systemd thi cho toi TN_REVIVE_WAIT (35 s); active sau khi da tu bat lai thi kiem them
# mot chu ky; chet lien tuc (NRestarts > TN_MAX_RESTARTS=1), "failed"/"inactive" (het StartLimit, import loi) thi hong ngay.
unit_settled() {
  local u="$1" deadline=$((SECONDS + ${TN_REVIVE_WAIT:-35})) st nr confirm=0
  while :; do
    st="$(systemctl is-active "$u" 2>/dev/null || true)"
    nr="$(systemctl show -p NRestarts --value "$u" 2>/dev/null || true)"; nr="${nr:-0}"
    case "$nr" in *[!0-9]*) nr=0 ;; esac
    if [ "$nr" -gt "${TN_MAX_RESTARTS:-1}" ]; then echo "$u tu khoi dong lai $nr lan: chet lien tuc"; return 1; fi
    case "$st" in
      active)
        if [ "$nr" -eq 0 ] || [ "$confirm" = 1 ]; then return 0; fi
        echo "$u da tu bat lai $nr lan, kiem them mot chu ky"; confirm=1; sleep "${TN_SETTLE:-5}"; continue ;;
      activating|reloading|deactivating) confirm=0 ;;
      *) echo "$u: $st"; return 1 ;;
    esac
    [ "$SECONDS" -lt "$deadline" ] || { echo "$u van $st sau ${TN_REVIVE_WAIT:-35}s"; return 1; }
    sleep "${TN_REVIVE_POLL:-2}"
  done
}
wait_healthy() {
  local deadline=$((SECONDS + HEALTH_WAIT)) i
  if [ -n "$WEB_HEALTH" ]; then
    until curl -fsS -o /dev/null -m 3 "$WEB_HEALTH" 2>/dev/null; do
      [ "$SECONDS" -lt "$deadline" ] || { echo "health khong len trong ${HEALTH_WAIT}s ($WEB_HEALTH)"; return 1; }
      sleep 2
    done
    echo "health OK"
  fi
  sleep "${TN_SETTLE:-5}"
  for i in "${!UNITS[@]}"; do
    if [ "${KINDS[$i]}" = worker ]; then
      echo "worker ${UNITS[$i]}: $(systemctl is-active "${UNITS[$i]}" 2>/dev/null || true)"
      continue
    fi
    unit_settled "${UNITS[$i]}" || { echo "${UNITS[$i]} khong con active sau khi start"; return 1; }
  done
  return 0
}

# Sau start: moi don vi phai chay dung release moi (cwd cua MainPID nam trong release dang tro toi).
# Loi 28/11: mot lenh restart ben ngoai chen giua stop va doi symlink -> bot chay tiep ban cu, start khong lam gi.
unit_in_release() { # unit_in_release <unit> -> 0 dung/khong kiem duoc, 1 lech
  local pid cwd want
  pid="$(systemctl show -p MainPID --value "$1" 2>/dev/null || echo 0)"
  [ -n "$pid" ] && [ "$pid" != 0 ] || return 0
  cwd="$(readlink "/proc/$pid/cwd" 2>/dev/null || true)"
  [ -n "$cwd" ] || return 0
  want="$(readlink -f "$CUR/$ENVN")"
  case "$cwd/" in "$want"/*) return 0 ;; esac
  echo "$1: pid $pid chay o $cwd, khong nam trong $want" >&2
  return 1
}
verify_release() {
  local i bad=0
  for i in "${!UNITS[@]}"; do
    # BRIDGEKEEP: cau duoc giu co y chay release cu (tep cau giong het) -> khong restart
    if kept "${UNITS[$i]}"; then echo "${NAMES[$i]}: giu o release $(basename "${KEEPU[${UNITS[$i]}]}") (co y)"; continue; fi
    unit_in_release "${UNITS[$i]}" && continue
    echo "restart ${NAMES[$i]} vi dang chay release cu" >&2
    "$OPSCTL" restart "${NAMES[$i]}" || true
    sleep 5
    unit_in_release "${UNITS[$i]}" || bad=1
  done
  [ "$bad" = 0 ] && echo "moi don vi chay release moi"
  return "$bad"
}

# ---- 5. dung, migrate, doi, start ----
step "Dung dich vu cua $ENVN"
# OPSNOISE 12/12: moc gio truoc khi dung; bo kiem cau (account/ops_signals_bridge.py) khong bao «cau da dung» trong 5 phut sau moc nay
{ mkdir -p "${OPS_ALERT_DIR:-$TN_VAR/ops/alerts}" && date +%s >"${OPS_ALERT_DIR:-$TN_VAR/ops/alerts}/deploy-start-$ENVN"; } 2>/dev/null || true
stop_all

step "Migrate DB (tu sao luu vao <thu muc DB>/backups)"
DBPATH="$(grep -E '^BOT_DB_PATH=' "$ENVFILE" | tail -n1 | cut -d= -f2- || true)"
[ -n "$DBPATH" ] || fail "BOT_DB_PATH khong co trong $ENVFILE (da dung dich vu; start lai bang: opsctl start <ten>)"
if ! (cd "$DEST" && env -i PATH="$PATH" PYTHONPATH="$DEST" PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 \
        BOT_DB_PATH="$DBPATH" "$PY" -m db.migrate); then
  echo "Migrate loi: khong doi symlink, start lai ban cu" >&2
  start_all || true
  exit 1
fi

step "Doi symlink current/$ENVN -> $SHORT"
flip "../../releases/$SHORT"

step "Start"
if start_all && wait_healthy && verify_release; then
  echo "Deploy $SHORT -> $ENVN: OK"
else
  echo "HONG: quay lai" >&2
  stop_all
  if [ -n "$PREV" ]; then
    flip "$PREV"
    echo "da quay symlink ve $PREV (luu y: schema DB da migrate toi; ban sao luu truoc migrate nam trong backups/)" >&2
    start_all || true
  else
    echo "khong co ban truoc de quay lai; dich vu dang dung" >&2
  fi
  exit 1
fi

# ---- 6. don dep ----
step "Giu $KEEP release gan nhat"
IN_USE="$(for l in "$CUR"/*; do [ -L "$l" ] && basename "$(readlink -f "$l")"; done || true)"
# BRIDGEKEEP: release ma tien trinh nao do con chay trong (cwd), vd cau Zalo/WA duoc giu, cung khong xoa
RUNNING_REL="$(for p in /proc/[0-9]*; do
  c="$(readlink "$p/cwd" 2>/dev/null || true)"
  case "$c" in "$REL_REAL"/*) r="${c#"$REL_REAL"/}"; r="${r%%/*}"
    case "$r" in *" (deleted)") ;; *) echo "$r" ;; esac ;; esac
done | sort -u || true)"
KEPT_REL="$(for u in "${!KEEPU[@]}"; do basename "${KEEPU[$u]}"; done || true)"
IN_USE="$(printf '%s\n%s\n%s\n' "$IN_USE" "$RUNNING_REL" "$KEPT_REL" | grep -v '^$' | sort -u || true)"
mapfile -t OLD < <(cd "$REL" && ls -1dt -- */ 2>/dev/null | sed 's#/$##' | grep -E '^[0-9a-f]{12}$' | tail -n +"$((KEEP + 1))" || true)
for d in "${OLD[@]}"; do
  if grep -qx -- "$d" <<<"$IN_USE"; then echo "giu $d (dang duoc tro toi)"; continue; fi
  # Don dep chi la viec phu: deploy da OK + health OK o tren. Loi xoa (vd tep thuoc root do ai do chay python bang root
  # trong releases/) CHI CANH BAO, khong lam deploy that bai, de van in bang dich vu/loi/dung luong o buoc sau.
  if rm -rf -- "${REL:?}/$d"; then echo "xoa release cu $d"
  else echo "CANH BAO: khong xoa duoc release cu $d (xem: find $REL/$d ! -user truenest); deploy van OK" >&2; fi
done
# Tien trinh truenest con chay tu thu muc release da xoa (cwd "(deleted)"): chi bao, khong tu restart
# (vd truenest-tunnel-wa@: restart doi URL quick tunnel, webhook WhatsApp khong tu cap nhat -> phai restart tay + dan URL moi).
STALE="$(for p in /proc/[0-9]*; do
  c="$(readlink "$p/cwd" 2>/dev/null || true)"
  case "$c" in "$REL"/*"(deleted)") echo "pid ${p#/proc/} $(ps -o user=,comm= -p "${p#/proc/}" 2>/dev/null | tr -s " ") cwd=$c";; esac
done || true)"
if [ -n "$STALE" ]; then echo "CANH BAO: tien trinh chay tu release da xoa:" >&2; echo "$STALE" >&2
else echo "tien trinh chay tu release da xoa: khong co"; fi
# in lai quyet dinh cau o cuoi: deploy-staging.ps1/deploy-prod.ps1 chi hien vai dong cuoi
[ -z "$BRIDGE_SUMMARY" ] || printf '%s' "$BRIDGE_SUMMARY"
RESULT=ok
echo "Xong."
