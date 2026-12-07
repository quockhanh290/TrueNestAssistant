"""P2 (chep DB staging -> prod): dung DB gia tu SCHEMA THAT va du lieu mau cho test chap nhan.

Schema: goi dung cac ham tao bang cua code san pham (`db.renter.migrate`, `db.core.init_db`, roi cac ham tao bang
"luoi" cua tung module: `core.state_persistence._migrate`, `db.outbox_block._ensure`, `db.photo_retry._migrate`,
`db.pending_asks.migrate`; `ops_counters` dung dung cau CREATE cua `db/consent.py`). Moi duong dan DB duoc truyen
tuong minh (khong dung config.DB_PATH), nen khong bao gio cham broker_bot.db that.
"""
import hashlib
import json
import os
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parents[3]
T0 = 1_790_000_000.0          # moc thoi gian du lieu mau
NOW = 1_800_000_000.0         # "luc chep" truyen vao fixup(now=...)

B1, B2 = 7001, 7002

# Bang ma buoc 3 cua dac ta duoc phep sua/xoa. Moi bang khac phai giu nguyen tung dong.
TOUCHED = {
    "tg_listings", "outbox_notifications", "send_queue", "pending_asks", "bot_user_state", "rate_hits",
    "broker_bot_blocked", "photo_upload_retries", "bridge_relay_out",
}
# Bang buoc 3 xoa dong (so dong dich duoc phep nho hon nguon).
CLEARED = {"bot_user_state", "rate_hits", "broker_bot_blocked", "photo_upload_retries"}

GROUPGATE_LINK = "https://t.me/+p2SecretInviteXYZ"

# Anh: L1 hai muc deu co web_url; L2 mot muc chi co file_id (C) + mot muc co web_url; L3 chi co cot cu.
LISTING_PHOTOS = {
    "L1": ([{"id": "p_a", "telegram_file_id": "FID_A", "web_url": "/media/a.jpg"},
            {"id": "p_b", "telegram_file_id": "FID_B", "web_url": "https://pub-x.r2.dev/broker/b.jpg"}],
           ["FID_A", "FID_B"], ["/media/a.jpg", "https://pub-x.r2.dev/broker/b.jpg"]),
    "L2": ([{"id": "p_c", "telegram_file_id": "FID_C", "web_url": None},
            {"id": "p_d", "telegram_file_id": "FID_D", "web_url": "/media/d.jpg"}],
           ["FID_C", "FID_D"], ["/media/d.jpg"]),
    "L3": ([], ["FID_E", "FID_F"], ["/media/e.jpg", "/media/f.jpg"]),
}
FILE_IDS_WITH_URL = {"FID_A", "FID_B", "FID_D", "FID_E", "FID_F"}
ONLY_FILE_ID_LISTING = "L2"


def build_schema(path):
    path = os.fspath(path)
    from db import core, renter, pending_asks, outbox_block, photo_retry
    from core import state_persistence
    renter.migrate(path)
    core.init_db(path)
    conn = sqlite3.connect(path)
    try:
        state_persistence._migrate(conn)
        outbox_block._ensure(conn)
        photo_retry._migrate(conn)
        pending_asks.migrate(conn)
        conn.execute("CREATE TABLE IF NOT EXISTS ops_counters (name TEXT NOT NULL, day TEXT NOT NULL, "
                     "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(name,day))")
        conn.commit()
    finally:
        conn.close()


def seed(path):
    from db import consent
    conn = sqlite3.connect(os.fspath(path))
    try:
        for uid in (B1, B2):
            conn.execute("INSERT INTO brokers (user_id, name, status, created_at, updated_at) VALUES (?,?,?,?,?)",
                         (uid, f"MG {uid}", "approved", T0, T0))
        for lid, (entries, fids, urls) in LISTING_PHOTOS.items():
            conn.execute("INSERT INTO tg_listings (id, broker_id, raw_text, photos, photo_file_ids, photo_urls, status,"
                         " created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                         (lid, B1, f"can {lid}", json.dumps(entries), json.dumps(fids), json.dumps(urls),
                          "active", T0, T0))
        # outbox: o1, o2 chua gui (o2 dang giu gio yen lang), o3 da gui
        conn.executemany(
            "INSERT INTO outbox_notifications (id, ntype, request_id, payload, created_at, sent_at, not_before)"
            " VALUES (?,?,?,?,?,?,?)",
            [("consent-fee:3:7001", "consent_fee", None, json.dumps({"broker_id": B1}), T0, None, None),
             ("o2", "match_notify", "r1", json.dumps({"broker_id": B2}), T0, None, NOW + 3600),
             ("o3", "match_notify", "r1", json.dumps({"broker_id": B1}), T0, T0 + 5, None)])
        conn.executemany(
            "INSERT INTO send_queue (id, kind, request_id, broker_id, payload, status, attempts, next_try_at, sent_at)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            [(1, "renter_lead", "rq1", B1, "{}", "queued", 0, T0, None),
             (2, "renter_lead", "rq2", B1, "{}", "sent", 1, T0, T0 + 1),
             (3, "renter_lead", "rq3", B2, "{}", "failed", 5, T0, None)])
        conn.executemany(
            "INSERT INTO pending_asks (id, broker_id, kind, ref_id, question_text, asked_at, reasked_at, closed_at,"
            " skip_how) VALUES (?,?,?,?,?,?,?,?,?)",
            [(1, B1, "field", "L1", "Gia bao nhieu?", T0, None, None, None),
             (2, B2, "contact", "", "So dien thoai?", T0, T0 + 1800, None, None),
             (3, B1, "dup", "L2", "Trung can?", T0, None, T0 + 100, "button")])
        conn.executemany("INSERT INTO bot_user_state (user_id, data, updated_at) VALUES (?,?,?)",
                         [(B1, '{"awaiting":"price"}', T0), (B2, "{}", T0)])
        conn.executemany("INSERT INTO rate_hits (bucket, key, ts) VALUES (?,?,?)",
                         [("msg", str(B1), T0), ("msg", str(B1), T0 + 1), ("ai", str(B2), T0)])
        conn.execute("INSERT INTO broker_bot_blocked (broker_id, blocked_at, reason) VALUES (?,?,?)",
                     (B2, T0, "Forbidden"))
        conn.executemany(
            "INSERT INTO photo_upload_retries (listing_id, entry_id, reason, attempts, next_at, status, created_at,"
            " updated_at) VALUES (?,?,?,?,?,?,?,?)",
            [("L2", "p_c", "fetch", 1, T0, "pending", T0, T0),
             ("L1", "p_a", "r2", 0, T0, "pending", T0, T0)])
        conn.executemany(
            "INSERT INTO bridge_relay_out (id, broker_id, channel, text, options_json, created_at, sent_at,"
            " answered_at) VALUES (?,?,?,?,?,?,?,?)",
            [(1, B1, "zalo", "cho gui", "[]", T0, None, None),
             (2, B1, "zalo", "cau hoi mo", '["Co","Khong"]', T0, T0 + 1, None),
             (3, B2, "whatsapp", "da tra loi", '["Co","Khong"]', T0, T0 + 1, T0 + 2)])
        conn.executemany(
            "INSERT INTO reminder_log (kind, ref_id, window_key, broker_id, status, created_at, sent_at)"
            " VALUES (?,?,?,?,?,?,?)",
            [("viewing", "v1", "d-1", B1, "sent", T0, T0 + 1),
             ("draft", "L2", "w1", B2, "skipped_blocked", T0, None)])
        conn.executemany("INSERT INTO ops_counters (name, day, n) VALUES (?,?,?)",
                         [(consent.VERSION_MARK, consent._version_pair(), int(T0)),
                          ("ai_alert", "2026-12-06", 3)])
        conn.executemany("INSERT OR REPLACE INTO settings (key, value, updated_at, updated_by) VALUES (?,?,?,?)",
                         [("GROUPGATE_CHAT_ID", "-1001234567890", T0, 1),
                          ("GROUPGATE_INVITE_LINK", GROUPGATE_LINK, T0, 1),
                          ("AI_DAILY_BUDGET_USD", "5", T0, 1),
                          ("CONSENT_GATE_ENABLED", "false", T0, 1)])
        conn.execute("INSERT OR REPLACE INTO pilot_mode (id, enabled, changed_by, changed_at, round_no)"
                     " VALUES (1, 1, 1, ?, 2)", (T0,))
        conn.executemany(
            "INSERT INTO renter_requests (id, renter_telegram_id, name, status, created_at, expires_at)"
            " VALUES (?,?,?,?,?,?)",
            [("rq_open", 9001, "Khach mo", "open", T0, NOW + 86400 * 7),
             ("rq_chosen", 9002, "Khach chon", "chosen", T0, NOW + 86400 * 7),
             ("rq_closed", 9003, "Khach dong", "closed", T0, T0 + 10)])
        conn.commit()
    finally:
        conn.close()


def build_seeded_db(path):
    build_schema(path)
    seed(path)
    return path


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def tables(conn):
    return sorted(r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))


def dump(conn, table):
    cols = [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]
    rows = conn.execute(f'SELECT * FROM "{table}"').fetchall()
    return cols, sorted((tuple(r) for r in rows), key=repr)


def counts(conn):
    return {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables(conn)}


def listing_entries(conn, lid):
    from media import listing_photos
    row = conn.execute("SELECT photos, photo_file_ids, photo_urls FROM tg_listings WHERE id=?", (lid,)).fetchone()
    return listing_photos.list_entries({"photos": row[0], "photo_file_ids": row[1], "photo_urls": row[2]}), row
