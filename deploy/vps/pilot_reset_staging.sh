#!/usr/bin/env bash
# pilot_reset_staging.sh [--yes]  — lam moi DB staging truoc dot thu moi gioi that (27/11/2026).
# CHUA CHAY. Dieu phoi hoi Khanh truoc. Chay bang root tren VPS:
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s' < deploy/vps/pilot_reset_staging.sh            # chi in ke hoach + so dem
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --yes' < deploy/vps/pilot_reset_staging.sh   # lam that
#
# Do 27/11 17:30 gio VN: moi dong trong DB staging thuoc 3 tai khoan thu (8214732977 ADMIN, 9119079238 Kevin,
# 8848727396 "Test Abc") + chu ao -900000001; 0 moi gioi that, 0 deal. Nen KHONG xoa tung dong: chuyen nguyen
# DB + anh sang thu muc sao luu (khong xoa gi), roi db.migrate tao DB moi rong. Lui lai = chuyen nguoc (cuoi tep).
# Giu nguyen: market_cells.db (so thi truong; do 27/11: CHUA CO tep nay tren staging), thu muc bridge/ (phien dang nhap Zalo/WA), env, log.
# Mat (phai lam lai): lien ket Zalo/WA cua Kevin (/linkzalo, /linkwhatsapp), cai dat ca nhan cua 3 tai khoan thu.
set -euo pipefail
YES=0; [ "${1:-}" = "--yes" ] && YES=1
ENVN=staging
VAR=/var/lib/truenest/$ENVN
DB=$(grep -E '^BOT_DB_PATH=' /etc/truenest/$ENVN.env | cut -d= -f2- | tr -d '"\r')
DB=${DB:-$VAR/broker_bot.db}
PHOTOS="$(dirname "$DB")/photos"
APP=/opt/truenest/app/current/$ENVN
PY=/opt/truenest/venv/bin/python
OPS=/opt/truenest/bin/opsctl
TS=$(TZ=Asia/Ho_Chi_Minh date +%Y%m%d-%H%M%S)
DEST="$(dirname "$DB")/backups/pre-pilot-$TS"
# thu tu dung: ket noi + bot truoc, web sau (deploy.sh start web truoc, dung nguoc lai)
STOP_ORDER=(embed-staging zalo-staging wa-staging renter-staging broker-staging web-staging)
START_ORDER=(web-staging broker-staging renter-staging wa-staging zalo-staging embed-staging)

count() {  # in so dong cac bang chinh, chi doc
  "$PY" -I - "$1" <<'EOF'
import sqlite3, sys
c = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
for t in ("brokers", "tg_listings", "clients", "deals", "viewings", "paste_drafts", "group_memberships", "group_post_seen", "group_listing_origin", "group_advice_sent", "renter_requests", "share_pages", "match_requests"):
    try: print(f"  {t}: {c.execute(f'select count(*) from {t}').fetchone()[0]}")
    except Exception as e: print(f"  {t}: (khong co bang)")
EOF
}

echo "DB: $DB"; echo "Anh: $PHOTOS ($(ls "$PHOTOS" 2>/dev/null | wc -l) tep)"
echo "So dem hien tai:"; count "$DB"
echo "Se chuyen DB (+wal/shm) va thu muc anh vao: $DEST"
if [ "$YES" != 1 ]; then echo "Chua lam gi (them --yes de lam that)."; exit 0; fi

mkdir -p "$DEST"; chown truenest:truenest "$DEST"; chmod 750 "$DEST"
# 1. Sao luu nhat quan khi dich vu con chay (API backup cua SQLite) + kiem toan ven
"$PY" -I - "$DB" "$DEST/broker_bot.snapshot.db" <<'EOF'
import sqlite3, sys
src = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True); dst = sqlite3.connect(sys.argv[2])
src.backup(dst); ok = dst.execute("pragma integrity_check").fetchone()[0]
print("  snapshot integrity:", ok); sys.exit(0 if ok == "ok" else 1)
EOF
# 2. Dung dich vu staging (bot tat em qua opsctl)
for s in "${STOP_ORDER[@]}"; do sudo -u truenest "$OPS" stop "$s" || true; done
# 3. Chuyen (khong xoa) DB + anh
for f in "$DB" "$DB-wal" "$DB-shm"; do [ -e "$f" ] && mv "$f" "$DEST/"; done
[ -d "$PHOTOS" ] && mv "$PHOTOS" "$DEST/photos"
install -d -o truenest -g truenest -m 750 "$PHOTOS"
# 4. DB moi rong bang migrate cua ban dang chay (giong deploy.sh)
( cd "$APP" && sudo -u truenest env BOT_DB_PATH="$DB" "$PY" -m db.migrate )
# 5. Bat lai + kiem
for s in "${START_ORDER[@]}"; do sudo -u truenest "$OPS" start "$s" || echo "CANH BAO: khong start duoc $s"; done
sleep 15
PORT=$(grep -E '^WEBAPP_PORT=' /etc/truenest/$ENVN.env | cut -d= -f2 | tr -d '"\r'); PORT=${PORT:-18081}
echo "health: $(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/api/health")"
for s in "${START_ORDER[@]}"; do sudo -u truenest "$OPS" status "$s" 2>/dev/null | head -1 || true; done
echo "So dem sau khi lam moi:"; count "$DB"
echo "Ban cu nam o $DEST"
echo "NHO: co /pilotmode nam trong DB (bang pilot_mode) nen da mat -> admin go /pilotmode on tren bot staging. Kevin noi lai /linkzalo, /linkwhatsapp."
echo "LUI LAI (neu can): dung 6 dich vu nhu buoc 2; mv $DEST/broker_bot.db* $(dirname "$DB")/; rm -rf $PHOTOS && mv $DEST/photos $PHOTOS; start lai nhu buoc 5."
