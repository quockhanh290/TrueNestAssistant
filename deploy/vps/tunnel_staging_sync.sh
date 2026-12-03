#!/usr/bin/env bash
# tunnel_staging_sync.sh - vong lap (systemd: truenest-tunnel-staging-sync.service, root).
# Moi 10 giay doc URL duong ham tu cloudflared (/quicktunnel), neu khac WEBAPP_URL trong staging.env
# (hoac lan truoc lam do dang) thi: sao luu env, ghi URL moi, restart web + bot + bot khach (bot tu dat nut Menu
# luc khoi dong), cho /api/health 200 qua URL moi, kiem getChatMenuButton 2 bot, bao admin qua bot ops
# (tgkit.admin_notify send; that bai thi chi ghi log). Khong in token/env.
set -uo pipefail
ENVF=${TN_ENVF:-/etc/truenest/staging.env}
OPSENV=${TN_OPSENV:-/etc/truenest/ops.env}
METRICS=${TN_METRICS:-http://127.0.0.1:20250/quicktunnel}
PENDING=${TN_PENDING:-/run/truenest-tunnel-staging.pending}
DEPLOY_LOCK=${TN_DEPLOY_LOCK:-/opt/truenest/releases/.deploy.lock}   # cung tep khoa flock voi deploy.sh
APP=/opt/truenest/app/current/staging
PY=/opt/truenest/venv/bin/python
log() { echo "tunnel-sync: $*"; }

notify() {  # $1 = noi dung; that bai chi ghi log
  runuser -u truenest -- env -C "$APP" OPS_ALERT_DIR=/var/lib/truenest/ops/alerts PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH="$APP" "$PY" -m tgkit.admin_notify --env-file "$OPSENV" --env-file "$ENVF" send --text "$1" >/dev/null 2>&1 \
    && log "da bao admin" || log "CANH BAO: khong bao duoc admin qua bot ops"
}

current_url() { curl -s -m 5 "$METRICS" 2>/dev/null | grep -oE '[a-z0-9-]+\.trycloudflare\.com' | head -1; }
env_url() { grep -E '^WEBAPP_URL=' "$ENVF" | cut -d= -f2- | tr -d '"\r'; }

menu_ok() {  # $1 = URL moi; 0 neu ca 2 bot co nut Menu tro URL moi
  "$PY" - "$ENVF" "$1" <<'PYEOF'
import json, sys, urllib.request
envf, new = sys.argv[1], sys.argv[2]
env = {}
for line in open(envf, encoding="utf-8"):
    if "=" in line and not line.lstrip().startswith("#"):
        k, v = line.rstrip("\r\n").split("=", 1); env[k.strip()] = v.strip().strip('"')
bad = 0
for key in ("TELEGRAM_BOT_TOKEN", "RENTER_BOT_TOKEN"):
    tok = env.get(key, "")
    try:
        data = json.load(urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/getChatMenuButton", timeout=10))
        url = (data.get("result") or {}).get("web_app", {}).get("url", "")
    except Exception as exc:
        url = ""; print(f"{key}: loi {type(exc).__name__}")
    ok = url.startswith(new)
    print(f"{key}: menu {'dung' if ok else 'SAI'}")
    bad += 0 if ok else 1
sys.exit(1 if bad else 0)
PYEOF
}

apply() {  # $1 = URL moi (https://...)
  local new=$1 t0 code=000 i s menu=0 dt
  t0=$(date +%s)
  touch "$PENDING"
  log "URL moi: $new (cu: $(env_url))"
  cp -p "$ENVF" "$ENVF.bak-tunnel-$(date +%Y%m%d-%H%M%S)"
  ls -1t "$ENVF".bak-tunnel-* 2>/dev/null | tail -n +6 | xargs -r rm -f
  sed -i -E "s#^WEBAPP_URL=.*#WEBAPP_URL=$new#" "$ENVF"
  for s in web-staging broker-staging renter-staging; do
    runuser -u truenest -- /opt/truenest/bin/opsctl restart "$s" >/dev/null 2>&1 || log "LOI restart $s"
  done
  for i in $(seq 1 25); do
    code=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$new/api/health" || true)
    [ "$code" = 200 ] && break; sleep 3
  done
  log "/api/health qua URL moi: $code"
  for i in $(seq 1 10); do menu_ok "$new" && { menu=1; break; }; sleep 4; done
  dt=$(( $(date +%s) - t0 ))
  if [ "$code" = 200 ] && [ "$menu" = 1 ]; then
    rm -f "$PENDING"
    log "xong sau ${dt}s"
    notify "Duong ham staging doi URL, da tu cap nhat WEBAPP_URL + nut Menu 2 bot (${dt}s). URL moi: $new. Link /s/ gui khach truoc do can gui lai."
  else
    rm -f "$PENDING"   # khong lap vo han; lan URL doi sau se thu lai
    log "LOI: health=$code menu_ok=$menu sau ${dt}s - can chay staging_tunnel_fix.sh --force"
    notify "CANH BAO: duong ham staging doi URL ($new) nhung chua cap nhat xong (health $code, menu $([ "$menu" = 1 ] && echo dung || echo sai)). Chay staging_tunnel_fix.sh --force."
    sleep 120
  fi
}

log "bat dau; theo doi $METRICS"
while true; do
  host=$(current_url)
  # STAGING-DOMAIN 03/12: WEBAPP_URL da la ten mien co dinh -> khong bao gio ghi de bang URL quick tunnel
  # (phong khi ai bat lai unit nay). Lui ve quick tunnel: staging_domain_cutover.sh --rollback ghi lai URL trycloudflare truoc.
  cur=$(env_url)
  if [ -n "$cur" ] && ! [[ "$cur" =~ \.trycloudflare\.com/?$ ]]; then
    [ -z "${SKIP_LOGGED:-}" ] && { log "WEBAPP_URL la ten mien co dinh ($cur), bo qua quick tunnel"; SKIP_LOGGED=1; }
    sleep 60; continue
  fi
  SKIP_LOGGED=
  if [ -n "$host" ]; then
    new="https://$host"
    if [ "$new" != "$(env_url)" ] || [ -e "$PENDING" ]; then
      # deploy.sh giu flock tren cung tep tu luc bat dau toi khi xong (gom dung -> migrate -> doi symlink -> start).
      # Dang deploy thi de vong sau (28/11: restart chen giua deploy lam bot chay tiep release cu).
      # Giu khoa trong luc apply de deploy khong chen nguoc lai.
      if exec 8>>"$DEPLOY_LOCK" && flock -n 8; then
        apply "$new"
        flock -u 8; exec 8>&-
      else
        exec 8>&- 2>/dev/null; log "deploy dang giu khoa, thu lai vong sau"
      fi
    fi
  fi
  sleep 10
done
