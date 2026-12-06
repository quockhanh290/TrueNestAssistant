#!/usr/bin/env bash
# pilot_reset_staging.sh [--yes | --dry-run]  — lam moi DB staging truoc dot thu moi gioi that (27/11/2026; sua 06/12 PILOTRESET).
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s' < deploy/vps/pilot_reset_staging.sh            # chi in ke hoach + so dem (= --dry-run)
#   ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --yes' < deploy/vps/pilot_reset_staging.sh   # lam that
#
# Chuyen nguyen DB + anh sang thu muc sao luu (khong xoa gi), roi db.migrate tao DB moi rong.
# 06/12 (Khanh chot): TU GIU cai dat Quan tri + che do thu. Tu ban snapshot da kiem toan ven, chep lai 4 bang vao DB moi:
#   settings, settings_audit        (cai dat Quan tri: GROUPGATE_CHAT_ID, GROUPGATE_INVITE_LINK, cac cong tac...; cong nhom mac dinh BAT
#                                    nen thieu ma nhom la chan moi moi gioi)
#   pilot_mode, pilot_mode_audit    (che do thu /pilotmode: enabled + round_no + lich su bat/tat)
# KHONG giu: pilot_round_usage / pilot_fee_waivers / pilot_off_confirmations (khoa theo broker_id / deal_id cua du lieu thu cu),
#   ai_budget_overrides (han trong ngay), ops_admin_audit / ops_alerts / ops_action_log / ops_counters (nhat ky van hanh, so dem ngay),
#   moi bang nghiep vu (can, khach, deal, moi gioi, zalo_links, bridge_*...).
# Giu nguyen ngoai DB: market_cells.db, thu muc bridge/ (phien dang nhap Zalo/WA), env, log.
# Mat (phai lam lai): lien ket Zalo/WA cua Kevin (/linkzalo, /linkwhatsapp; nam trong DB nghiep vu: zalo_links, bridge_*), cai dat ca nhan cua tai khoan thu.
# Khoi phuc xong thi SO SANH tung dong truoc/sau; khac thi thoat 1, dich vu giu nguyen trang thai dung, in lenh lui.
#
# Bien moi truong ghi de (dung cho test; tren VPS de mac dinh): VAR, ENV_FILE, APP, PY, OPS, RUN_AS, OWNER, SLEEP_S.
set -euo pipefail
YES=0; [ "${1:-}" = "--yes" ] && YES=1
ENVN=staging
VAR=${VAR:-/var/lib/truenest/$ENVN}
ENV_FILE=${ENV_FILE:-/etc/truenest/$ENVN.env}
DB=$(grep -E '^BOT_DB_PATH=' "$ENV_FILE" | cut -d= -f2- | tr -d '"\r' || true)
DB=${DB:-$VAR/broker_bot.db}
PHOTOS="$(dirname "$DB")/photos"
APP=${APP:-/opt/truenest/app/current/$ENVN}
PY=${PY:-/opt/truenest/venv/bin/python}
OPS=${OPS:-/opt/truenest/bin/opsctl}
RUN_AS=${RUN_AS-sudo -u truenest}      # rong = chay thang (test)
OWNER=${OWNER-truenest:truenest}       # rong = bo chown (test)
SLEEP_S=${SLEEP_S:-15}
TS=${TS:-$(TZ=Asia/Ho_Chi_Minh date +%Y%m%d-%H%M%S)}
DEST="$(dirname "$DB")/backups/pre-pilot-$TS"
SNAP="$DEST/broker_bot.snapshot.db"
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

# keep_tables <mode> <old.db> [new.db]   mode: plan (so dong bang giu trong DB cu) | restore | verify
keep_tables() {
  "$PY" -I - "$@" <<'EOF'
import sqlite3, sys
KEEP = ("settings", "settings_audit", "pilot_mode", "pilot_mode_audit")
mode, old_path = sys.argv[1], sys.argv[2]
new_path = sys.argv[3] if len(sys.argv) > 3 else None

def has(c, schema, t):
    return c.execute(f"select 1 from {schema}.sqlite_master where type='table' and name=?", (t,)).fetchone() is not None
def cols(c, schema, t):
    return [r[1] for r in c.execute(f'pragma {schema}.table_info("{t}")')]

if mode == "plan":
    c = sqlite3.connect(f"file:{old_path}?mode=ro", uri=True)
    for t in KEEP:
        n = c.execute(f'select count(*) from "{t}"').fetchone()[0] if has(c, "main", t) else "(khong co bang)"
        print(f"  giu {t}: {n}")
    sys.exit(0)

c = sqlite3.connect(new_path)
c.execute("attach database ? as old", (old_path,))
if mode == "restore":
    for t in KEEP:
        if not has(c, "old", t):
            print(f"  {t}: khong co trong ban cu, bo qua"); continue
        if not has(c, "main", t):   # schema lay tu chinh ban cu, khong viet CREATE TABLE lap lai
            c.execute(c.execute("select sql from old.sqlite_master where type='table' and name=?", (t,)).fetchone()[0])
        common = [x for x in cols(c, "old", t) if x in cols(c, "main", t)]
        cl = ", ".join(f'"{x}"' for x in common)
        c.execute(f'delete from main."{t}"')   # migrate co the da gieo dong mac dinh (vd pilot_mode id=1)
        c.execute(f'insert into main."{t}" ({cl}) select {cl} from old."{t}"')
    c.commit()
    print("  da chep lai", ", ".join(KEEP))
    sys.exit(0)

bad = 0
for t in KEEP:
    had = has(c, "old", t)
    if not had:
        n_new = c.execute(f'select count(*) from main."{t}"').fetchone()[0] if has(c, "main", t) else 0
        print(f"  {t}: truoc (khong co) -> sau {n_new}")
        continue
    if not has(c, "main", t):
        print(f"  {t}: THIEU trong DB moi"); bad += 1; continue
    common = [x for x in cols(c, "old", t) if x in cols(c, "main", t)]
    cl = ", ".join(f'"{x}"' for x in common)
    a = sorted(map(repr, c.execute(f'select {cl} from old."{t}"').fetchall()))
    b = sorted(map(repr, c.execute(f'select {cl} from main."{t}"').fetchall()))
    flag = "" if a == b else "  <-- KHAC"
    if a != b: bad += 1
    print(f"  {t}: truoc {len(a)} -> sau {len(b)}{flag}")
for label, db in (("truoc", "old"), ("sau", "main")):
    g = c.execute(f"select value from {db}.settings where key='GROUPGATE_CHAT_ID'").fetchone() if has(c, db, "settings") else None
    p = c.execute(f"select enabled, round_no from {db}.pilot_mode where id=1").fetchone() if has(c, db, "pilot_mode") else None
    print(f"  [{label}] GROUPGATE_CHAT_ID={g[0] if g else '(khong dat)'}  pilot_mode.enabled={p[0] if p else '(khong co)'} round_no={p[1] if p else '-'}")
sys.exit(1 if bad else 0)
EOF
}

echo "DB: $DB"; echo "Anh: $PHOTOS ($(ls "$PHOTOS" 2>/dev/null | wc -l) tep)"
echo "So dem hien tai:"; count "$DB"
echo "Bang cai dat se GIU lai (chep tu snapshot vao DB moi):"; keep_tables plan "$DB"
echo "Se chuyen DB (+wal/shm) va thu muc anh vao: $DEST"
if [ "$YES" != 1 ]; then echo "Chua lam gi (them --yes de lam that)."; exit 0; fi

mkdir -p "$DEST"; [ -n "$OWNER" ] && chown "$OWNER" "$DEST"; chmod 750 "$DEST"
# 1. Sao luu nhat quan khi dich vu con chay (API backup cua SQLite) + kiem toan ven
"$PY" -I - "$DB" "$SNAP" <<'EOF'
import sqlite3, sys
src = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True); dst = sqlite3.connect(sys.argv[2])
src.backup(dst); ok = dst.execute("pragma integrity_check").fetchone()[0]
print("  snapshot integrity:", ok); sys.exit(0 if ok == "ok" else 1)
EOF
# 2. Dung dich vu staging (bot tat em qua opsctl)
for s in "${STOP_ORDER[@]}"; do $RUN_AS "$OPS" stop "$s" || true; done
# 3. Chuyen (khong xoa) DB + anh
for f in "$DB" "$DB-wal" "$DB-shm"; do [ -e "$f" ] && mv "$f" "$DEST/"; done
[ -d "$PHOTOS" ] && mv "$PHOTOS" "$DEST/photos"
if [ -n "$OWNER" ]; then install -d -o "${OWNER%%:*}" -g "${OWNER##*:}" -m 750 "$PHOTOS"; else mkdir -p "$PHOTOS"; fi
LUI="LUI LAI: dich vu dang DUNG; rm -f $DB $DB-wal $DB-shm; mv $DEST/broker_bot.db* $(dirname "$DB")/ (tru broker_bot.snapshot.db); rm -rf $PHOTOS && mv $DEST/photos $PHOTOS; roi start lai: ${START_ORDER[*]} qua opsctl."
# 4. DB moi rong bang migrate cua ban dang chay (giong deploy.sh), roi chep lai cai dat Quan tri + che do thu (dich vu van dung)
( cd "$APP" && $RUN_AS env BOT_DB_PATH="$DB" "$PY" -m db.migrate ) || { echo "LOI: migrate that bai. $LUI"; exit 1; }
echo "Khoi phuc cai dat Quan tri + che do thu tu snapshot:"
if ! keep_tables restore "$SNAP" "$DB"; then echo "LOI: khoi phuc that bai. $LUI"; exit 1; fi
echo "Kiem sau khoi phuc (truoc/sau):"
if ! keep_tables verify "$SNAP" "$DB"; then echo "LOI: bang giu lai KHAC truoc/sau, KHONG bat dich vu. $LUI"; exit 1; fi
[ -n "$OWNER" ] && chown "$OWNER" "$DB" "$DB-wal" "$DB-shm" 2>/dev/null || true
# 5. Bat lai + kiem
for s in "${START_ORDER[@]}"; do $RUN_AS "$OPS" start "$s" || echo "CANH BAO: khong start duoc $s"; done
sleep "$SLEEP_S"
PORT=$(grep -E '^WEBAPP_PORT=' "$ENV_FILE" | cut -d= -f2 | tr -d '"\r' || true); PORT=${PORT:-18081}
echo "health: $(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/api/health" || true)"
for s in "${START_ORDER[@]}"; do $RUN_AS "$OPS" status "$s" 2>/dev/null | head -1 || true; done
echo "So dem sau khi lam moi:"; count "$DB"
echo "Ban cu nam o $DEST"
echo "NHO: cai dat Quan tri + che do thu (/pilotmode) da duoc giu nguyen, khong can bat lai. Kevin noi lai /linkzalo, /linkwhatsapp (lien ket cau nam trong DB nghiep vu nen da mat)."
echo "LUI LAI (neu can): dung 6 dich vu nhu buoc 2; mv $DEST/broker_bot.db* $(dirname "$DB")/; rm -rf $PHOTOS && mv $DEST/photos $PHOTOS; start lai nhu buoc 5."
