#!/usr/bin/env bash
# staging_tunnel_fix.sh [--force] — dung lai duong ham nhanh cua mini app staging khi no chet (tam, toi khi co ten mien).
# Chay bang root tren VPS, tu Windows:
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s' < deploy/vps/staging_tunnel_fix.sh             # chi lam khi URL hien tai hong
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --force' < deploy/vps/staging_tunnel_fix.sh  # ep lam lai
# Vi sao can: truenest-tunnel-staging la unit tam (systemd-run, Restart=no) tao tay 14/11; khoi dong lai VPS hoac
# cloudflared chet la mat, URL *.trycloudflare.com moi la ngau nhien, con WEBAPP_URL trong staging.env thi KHONG tu doi
# -> nut Menu, nut mo mini app, link /s/ moi deu tro vao URL chet. Script: tao lai duong ham, ghi URL moi vao
# WEBAPP_URL (sao luu env truoc), restart web + bot + bot khach (bot tu dat lai nut Menu luc khoi dong).
# KHONG cuu duoc link /s/ da gui khach truoc do (chua host cu): phai gui lai.
# Tu 03/12 (STAGING-DOMAIN): neu WEBAPP_URL da la ten mien co dinh (staging.truenest.vn) thi chi restart duong ham
# co ten + web, khong doi WEBAPP_URL, link /s/ cu van song.
set -euo pipefail
FORCE=0; [ "${1:-}" = "--force" ] && FORCE=1
ENVF=/etc/truenest/staging.env
UNIT=truenest-tunnel-staging
OLD=$(grep -E '^WEBAPP_URL=' "$ENVF" | cut -d= -f2- | tr -d '"\r')
code=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$OLD/api/health" || true)
echo "URL hien tai: $OLD -> /api/health $code"
if [ "$code" = 200 ] && [ "$FORCE" != 1 ]; then echo "Duong ham dang song, khong lam gi."; exit 0; fi

if ! [[ "$OLD" =~ \.trycloudflare\.com/?$ ]] && [ -f /etc/systemd/system/truenest-tunnel-named-staging.service ]; then
  # STAGING-DOMAIN 03/12: ten mien co dinh qua duong ham co ten -> chi restart ham, WEBAPP_URL + link /s/ giu nguyen.
  systemctl restart truenest-tunnel-named-staging
  sudo -u truenest /opt/truenest/bin/opsctl restart web-staging || true
  for _ in $(seq 1 20); do
    code=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$OLD/api/health" || true); [ "$code" = 200 ] && break; sleep 3
  done
  echo "Da restart truenest-tunnel-named-staging; $OLD/api/health: $code"
  [ "$code" = 200 ] && exit 0
  echo "Van hong: xem journalctl -u truenest-tunnel-named-staging -n 50 va trang Zero Trust > Tunnels (ham co Healthy khong)."
  exit 1
fi

if [ -f "/etc/systemd/system/$UNIT.service" ]; then
  # Da co unit co dinh (28/11): chi restart; truenest-tunnel-staging-sync tu cap nhat WEBAPP_URL + Menu.
  systemctl restart "$UNIT"; echo "Da restart unit co dinh; xem: journalctl -u truenest-tunnel-staging-sync -f"; exit 0
fi
systemctl stop "$UNIT" 2>/dev/null || true
systemctl reset-failed "$UNIT" 2>/dev/null || true
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemd-run --unit "$UNIT" --uid truenest --gid truenest -p Restart=no -p Slice=truenest-staging.slice \
  /opt/truenest/bin/cloudflared tunnel --url http://127.0.0.1:18081 --no-autoupdate >/dev/null
NEW=""
for _ in $(seq 1 30); do
  NEW=$(journalctl -u "$UNIT" --since "$SINCE" --no-pager 2>/dev/null | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' | tail -1 || true)
  [ -n "$NEW" ] && break; sleep 2
done
[ -n "$NEW" ] || { echo "LOI: 60 giay chua thay URL moi; xem journalctl -u $UNIT"; exit 1; }
echo "URL moi: $NEW"
cp -p "$ENVF" "$ENVF.bak-tunnel-$(date +%Y%m%d-%H%M%S)"
sed -i -E "s#^WEBAPP_URL=.*#WEBAPP_URL=$NEW#" "$ENVF"
for s in web-staging broker-staging renter-staging; do sudo -u truenest /opt/truenest/bin/opsctl restart "$s"; done
ok=000
for _ in $(seq 1 20); do
  ok=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$NEW/api/health" || true); [ "$ok" = 200 ] && break; sleep 3
done
echo "/api/health qua URL moi: $ok"
[ "$ok" = 200 ] || exit 1
echo "Xong. Bao cac moi gioi thu: dong bot roi mo lai, bam Menu. Link gui khach truoc luc nay can gui lai."
