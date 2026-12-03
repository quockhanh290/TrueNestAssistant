#!/usr/bin/env bash
# staging_domain_cutover.sh [--check | --apply | --rollback] [--domain staging.truenest.vn]
# STAGING-DOMAIN 03/12/2026: chuyen mini app + webhook WhatsApp staging tu quick tunnel (*.trycloudflare.com, doi URL
# moi lan chay lai) sang duong ham co ten truenest-tunnel-named-staging (ten mien co dinh). Chay bang root tren VPS:
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --check'    < deploy/vps/staging_domain_cutover.sh
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --apply'    < deploy/vps/staging_domain_cutover.sh
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --rollback' < deploy/vps/staging_domain_cutover.sh
# --check  (mac dinh) chi doc: ham co ten song?, /api/health + /wa-webhook qua ten mien, WEBAPP_URL hien tai,
#          2 bot co "Main Mini App" dat trong BotFather khong (getMe.has_main_web_app). Khong doi gi.
# --apply  check phai qua -> giu khoa deploy -> TAT watcher quick tunnel truoc (neu khong no ghi lai URL cu) -> sao luu
#          env -> ghi WEBAPP_URL=https://<ten mien> -> restart web + 2 bot (bot tu dat lai nut Menu) -> health + Menu
#          2 bot tro ten mien -> tat quick tunnel mini app + WhatsApp. Buoc nao hong thi tu lui.
# --rollback ghi lai WEBAPP_URL cu (tu ban sao luu), bat lai 3 unit quick tunnel; watcher tu cap nhat URL moi + Menu.
#          Webhook Meta phai doi tay lai sang URL quick tunnel WhatsApp (cat /var/lib/truenest/staging/bridge/wa/tunnel_url).
# Khong in token/bi mat: chi in ten bien, ma HTTP, URL cong khai.
set -uo pipefail
MODE=check; DOMAIN=staging.truenest.vn
while [ $# -gt 0 ]; do
  case "$1" in
    --check) MODE=check ;; --apply) MODE=apply ;; --rollback) MODE=rollback ;;
    --domain) DOMAIN=${2:-}; shift ;;
    *) echo "dung: staging_domain_cutover.sh [--check|--apply|--rollback] [--domain ten.mien]" >&2; exit 2 ;;
  esac
  shift
done
[[ "$DOMAIN" =~ ^[a-z0-9.-]+$ ]] || { echo "ten mien sai: $DOMAIN" >&2; exit 2; }
[ "$(id -u)" -eq 0 ] || { echo "can quyen root" >&2; exit 1; }

ENVF=${TN_ENVF:-/etc/truenest/staging.env}
DEPLOY_LOCK=${TN_DEPLOY_LOCK:-/opt/truenest/releases/.deploy.lock}
APP=/opt/truenest/app/current/staging
PY=/opt/truenest/venv/bin/python
NAMED=truenest-tunnel-named-staging
SYNC=truenest-tunnel-staging-sync
QUICK=truenest-tunnel-staging
WAQ=truenest-tunnel-wa@staging
NEW="https://$DOMAIN"

env_url() { grep -E '^WEBAPP_URL=' "$ENVF" | cut -d= -f2- | tr -d '"\r'; }
code_of() { curl -s -o /dev/null -m 10 -w '%{http_code}' "$1" 2>/dev/null || echo 000; }
restart_apps() {
  local s
  for s in web-staging broker-staging renter-staging; do
    runuser -u truenest -- /opt/truenest/bin/opsctl restart "$s" >/dev/null 2>&1 || echo "LOI restart $s"
  done
}

bots() {  # $1 = menu <url> | mainapp ; doc token trong tien trinh, chi in ket qua
  "$PY" - "$ENVF" "$@" <<'PYEOF'
import json, sys, urllib.request
envf, what = sys.argv[1], sys.argv[2]
want = sys.argv[3] if len(sys.argv) > 3 else ""
env = {}
for line in open(envf, encoding="utf-8"):
    if "=" in line and not line.lstrip().startswith("#"):
        k, v = line.rstrip("\r\n").split("=", 1); env[k.strip()] = v.strip().strip('"')
bad = 0
for key, name in (("TELEGRAM_BOT_TOKEN", "bot moi gioi"), ("RENTER_BOT_TOKEN", "bot khach")):
    tok = env.get(key, "")
    if not tok:
        print(f"{name}: khong co token trong env"); bad += 1; continue
    method = "getChatMenuButton" if what == "menu" else "getMe"
    try:
        res = json.load(urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/{method}", timeout=10)).get("result") or {}
    except Exception as exc:
        print(f"{name}: loi {type(exc).__name__}"); bad += 1; continue
    if what == "menu":
        url = (res.get("web_app") or {}).get("url", "")
        ok = url.startswith(want)
        print(f"{name}: nut Menu {'tro ten mien moi' if ok else 'CHUA tro ten mien moi'}: {url}")
        bad += 0 if ok else 1
    else:
        has = res.get("has_main_web_app")
        txt = "khong ro (Bot API khong tra truong nay)" if has is None else ("CO - phai sua URL trong BotFather" if has else "khong co")
        print(f"{name} (@{res.get('username', '?')}): Main Mini App dat trong BotFather: {txt}")
sys.exit(1 if bad else 0)
PYEOF
}

check() {  # tra so loi chan
  local fail=0 h w wl
  echo "== kiem truoc ($DOMAIN)"
  echo "WEBAPP_URL hien tai: $(env_url)"
  echo "$NAMED: $(systemctl is-active "$NAMED" 2>/dev/null) / $(systemctl is-enabled "$NAMED" 2>/dev/null)"
  systemctl is-active --quiet "$NAMED" || { echo "  -> CHUA chay: Khanh chay set-tunnel-token.ps1 truoc"; fail=$((fail+1)); }
  h=$(code_of "$NEW/api/health"); echo "$NEW/api/health: $h (can 200)"
  [ "$h" = 200 ] || fail=$((fail+1))
  wl=$(code_of "http://127.0.0.1:18090/wa-webhook"); w=$(code_of "$NEW/wa-webhook")
  echo "$NEW/wa-webhook: $w, cau WhatsApp tai cho: $wl (can giong nhau, thuong 403)"
  { [ "$w" = "$wl" ] && [ "$w" != 000 ] && [ "$w" != 404 ]; } || { echo "  -> /wa-webhook chua toi cau: kiem Public Hostname path wa-webhook.* (dat TRUOC dong mini app)"; fail=$((fail+1)); }
  bots mainapp || true
  return $fail
}

rollback() {
  local bak old
  echo "== lui ve quick tunnel"
  bak=$(ls -1t "$ENVF".bak-domain-* 2>/dev/null | head -1 || true)
  old=""; [ -n "$bak" ] && old=$(grep -E '^WEBAPP_URL=' "$bak" | cut -d= -f2- | tr -d '"\r')
  if [[ "$old" =~ ^https://[a-z0-9-]+\.trycloudflare\.com$ ]]; then
    sed -i -E "s#^WEBAPP_URL=.*#WEBAPP_URL=$old#" "$ENVF"; echo "WEBAPP_URL: ghi lai URL cu tu $(basename "$bak")"
  else
    sed -i -E "s#^WEBAPP_URL=.*#WEBAPP_URL=https://cho-quick-tunnel.trycloudflare.com#" "$ENVF"
    echo "WEBAPP_URL: khong thay ban sao luu, ghi URL tam de watcher ghi de"
  fi
  systemctl enable --now "$QUICK" "$SYNC" "$WAQ" >/dev/null 2>&1 || echo "LOI bat lai unit quick tunnel"
  echo "da bat lai $QUICK $SYNC $WAQ; watcher tu ghi URL moi + Menu trong ~1 phut (journalctl -u $SYNC -f)"
  echo "Webhook Meta: doi tay lai sang \$(cat /var/lib/truenest/staging/bridge/wa/tunnel_url)/wa-webhook"
}

case "$MODE" in
  check)
    check; n=$?; [ "$n" = 0 ] && echo "KET QUA: san sang --apply" || echo "KET QUA: $n muc chua dat, CHUA chuyen duoc"
    exit "$n" ;;
  rollback)
    rollback; exit 0 ;;
esac

# --apply
check || { echo "KET QUA: kiem truoc chua dat, khong doi gi"; exit 1; }
exec 8>>"$DEPLOY_LOCK"
flock -w 300 8 || { echo "deploy dang giu khoa qua 5 phut, thu lai sau"; exit 1; }
echo "== chuyen"
systemctl disable --now "$SYNC" >/dev/null 2>&1; echo "$SYNC: $(systemctl is-active "$SYNC")"   # tat truoc: no ghi lai URL cu
cp -p "$ENVF" "$ENVF.bak-domain-$(date +%Y%m%d-%H%M%S)"
sed -i -E "s#^WEBAPP_URL=.*#WEBAPP_URL=$NEW#" "$ENVF"
echo "WEBAPP_URL: $(env_url) (so dong WEBAPP_URL=$(grep -c '^WEBAPP_URL=' "$ENVF"))"
restart_apps
h=000; for _ in $(seq 1 25); do h=$(code_of "$NEW/api/health"); [ "$h" = 200 ] && break; sleep 3; done
echo "$NEW/api/health sau restart: $h"
menu=1; for _ in $(seq 1 10); do bots menu "$NEW" && { menu=0; break; }; sleep 4; done
if [ "$h" != 200 ] || [ "$menu" != 0 ]; then
  echo "LOI: health=$h menu_ok=$([ "$menu" = 0 ] && echo co || echo khong) -> tu lui"
  rollback; flock -u 8; exit 1
fi
systemctl disable --now "$QUICK" "$WAQ" >/dev/null 2>&1
echo "$QUICK: $(systemctl is-active "$QUICK"), $WAQ: $(systemctl is-active "$WAQ") (can inactive)"
flock -u 8
echo "XONG: mini app staging = $NEW; quick tunnel da tat. Link /s/ gui khach truoc luc nay (ten trycloudflare) khong mo duoc nua."
