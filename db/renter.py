"""Bảng dữ liệu riêng cho bot khách thuê (R3).

Các bảng ở đây dùng chung file SQLite nhưng không dùng queue của bot Daisy.
Chủ ảo là dữ liệu nội bộ: PLATFORM_BROKER_ID và client có tiền tố riêng.
Việc lọc chủ ảo khỏi các API cũ cần được thực hiện ở các module liệt kê
được ghi trong ``_r3/hide_owner.md``; lane R3 không sửa các module đó.
"""
import hashlib
import json
import logging
import pathlib
import secrets
import sqlite3
import uuid
from contextlib import closing

from .core import connect, _now
from . import vntime
from . import settings
from . import pair_events

PLATFORM_BROKER_ID = -900000001
VIRTUAL_CLIENT_PREFIX = "renter-client:"
REAL_BROKER_SQL = "user_id > 0"
REQUEST_STATUSES = ("open", "proposed", "chosen", "closed", "expired")


def is_virtual_owner(broker_id):
    return broker_id == PLATFORM_BROKER_ID


try:
    _MIGRATE_TAG = hashlib.sha1(pathlib.Path(__file__).read_bytes()).hexdigest()
except OSError:                                   # no source to hash: never trust a stored mark from another build
    _MIGRATE_TAG = uuid.uuid4().hex


def _schema_current(conn):
    """HUBPERF 15/11: the DDL below already ran on this file, by this code, and nothing changed the schema since.

    One mark row stores the code tag and SQLite's schema cookie (PRAGMA schema_version, bumped by every CREATE / ALTER /
    DROP from any module). Measured: the DDL is ~8 ms per call and the renter hub ran it 10 times per request."""
    try:
        mark = conn.execute("SELECT tag, schema_version FROM renter_migrate_mark WHERE id=1").fetchone()
    except sqlite3.OperationalError:
        return False
    return bool(mark) and mark[0] == _MIGRATE_TAG and mark[1] == conn.execute("PRAGMA schema_version").fetchone()[0]


def _mark_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS renter_migrate_mark (id INTEGER PRIMARY KEY CHECK (id = 1),"
                 " tag TEXT NOT NULL, schema_version INTEGER NOT NULL)")
    conn.execute("INSERT OR REPLACE INTO renter_migrate_mark(id, tag, schema_version) VALUES (1, ?, ?)",
                 (_MIGRATE_TAG, conn.execute("PRAGMA schema_version").fetchone()[0]))


def migrate(path=None):
    """Create only R3 objects; safe to call repeatedly. The DDL is skipped while _schema_current (the soft-wants
    backfill still runs on every call, as before)."""
    with closing(connect(path)) as conn:
        if _schema_current(conn):
            _backfill_soft_wants(conn)
            conn.commit()
            return
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS renter_requests (
            id TEXT PRIMARY KEY,
            renter_telegram_id INTEGER NOT NULL,
            name TEXT NOT NULL DEFAULT '',
            phone TEXT,
            parsed_fields TEXT NOT NULL DEFAULT '{}',
            original_text TEXT NOT NULL DEFAULT '',
            language TEXT NOT NULL DEFAULT 'vi',
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','proposed','chosen','closed','expired')),
            created_at REAL NOT NULL,
            expires_at REAL NOT NULL,
            match_request_ids TEXT NOT NULL DEFAULT '[]',
            chosen_broker_id INTEGER,
            unlimited_exempt INTEGER NOT NULL DEFAULT 0
                CHECK (unlimited_exempt IN (0,1))
        );
        CREATE INDEX IF NOT EXISTS idx_renter_req_account_status
            ON renter_requests(renter_telegram_id, status);
        CREATE INDEX IF NOT EXISTS idx_renter_req_created
            ON renter_requests(renter_telegram_id, created_at);
        CREATE TABLE IF NOT EXISTS renter_suggestion_pages (
            token TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES renter_requests(id),
            expires_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_renter_page_request ON renter_suggestion_pages(request_id);

        CREATE TABLE IF NOT EXISTS renter_shadow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL REFERENCES renter_requests(id),
            run_at REAL NOT NULL, listing_ids_scores TEXT NOT NULL DEFAULT '[]'
        );
        CREATE INDEX IF NOT EXISTS idx_renter_shadow_request ON renter_shadow_runs(request_id);

        CREATE TABLE IF NOT EXISTS renter_page_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, page_token TEXT NOT NULL REFERENCES renter_suggestion_pages(token),
            listing_id TEXT, kind TEXT NOT NULL CHECK(kind IN ('open','click_listing','open_photo','choose_broker')),
            created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_renter_events_page ON renter_page_events(page_token);
        CREATE INDEX IF NOT EXISTS idx_renter_events_listing ON renter_page_events(listing_id, created_at);

        CREATE TABLE IF NOT EXISTS renter_message_queue (
            id TEXT PRIMARY KEY, renter_telegram_id INTEGER NOT NULL, request_id TEXT,
            kind TEXT NOT NULL, payload TEXT NOT NULL DEFAULT '{}', created_at REAL NOT NULL,
            sent_at REAL
        );
        CREATE INDEX IF NOT EXISTS idx_renter_queue_unsent
            ON renter_message_queue(sent_at) WHERE sent_at IS NULL;

        CREATE TABLE IF NOT EXISTS renter_drafts (
            renter_telegram_id INTEGER PRIMARY KEY,
            token TEXT NOT NULL,
            step TEXT NOT NULL,
            parsed_fields TEXT NOT NULL DEFAULT '{}',
            original_text TEXT NOT NULL DEFAULT '',
            language TEXT NOT NULL DEFAULT 'en',
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            expires_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS renter_note_wait (
            renter_telegram_id INTEGER PRIMARY KEY,
            request_id TEXT NOT NULL,
            home_key TEXT NOT NULL,
            ask_id INTEGER,
            until REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS renter_ai_calls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            renter_telegram_id INTEGER NOT NULL,
            called_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_renter_ai_account_time
            ON renter_ai_calls(renter_telegram_id, called_at);

        CREATE TABLE IF NOT EXISTS renter_contact_intents (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            broker_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at REAL NOT NULL,
            PRIMARY KEY(request_id, broker_id)
        );

        CREATE TABLE IF NOT EXISTS renter_shortlist (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            broker_id INTEGER NOT NULL,
            listing_id TEXT NOT NULL,
            created_at REAL NOT NULL,
            PRIMARY KEY(request_id, listing_id, broker_id)
        );
        CREATE TABLE IF NOT EXISTS renter_availability (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            slot_at REAL NOT NULL,
            PRIMARY KEY(request_id, slot_at)
        );
        CREATE TABLE IF NOT EXISTS renter_contact_share (
            renter_telegram_id INTEGER PRIMARY KEY,
            phone TEXT NOT NULL,
            created_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS renter_phone_notice (
            renter_telegram_id INTEGER PRIMARY KEY,
            noticed_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS renter_notice_log (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            kind TEXT NOT NULL,
            ref TEXT NOT NULL,
            created_at REAL NOT NULL,
            PRIMARY KEY(request_id, kind, ref)
        );

        CREATE TABLE IF NOT EXISTS renter_deal_checks (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            listing_id TEXT NOT NULL,
            answer TEXT NOT NULL,
            answered_at REAL NOT NULL,
            PRIMARY KEY(request_id, listing_id)
        );

        CREATE TABLE IF NOT EXISTS renter_debrief (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            viewing_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            listing_id TEXT NOT NULL,
            verdict TEXT NOT NULL CHECK(verdict IN ('liked','disliked','may_close','not_viewed')),
            tags TEXT NOT NULL DEFAULT '[]',
            reason TEXT,
            note TEXT,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            PRIMARY KEY(viewing_id, listing_id)
        );
        CREATE INDEX IF NOT EXISTS idx_renter_debrief_request
            ON renter_debrief(request_id, broker_id);

        CREATE TABLE IF NOT EXISTS renter_debrief_closed (
            viewing_id TEXT PRIMARY KEY,
            request_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            closed_at REAL NOT NULL,
            how TEXT NOT NULL CHECK(how IN ('done','reason','auto','partial','none'))
        );

        CREATE TABLE IF NOT EXISTS renter_broker_review (
            viewing_id TEXT PRIMARY KEY,
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            broker_id INTEGER NOT NULL,
            stars INTEGER CHECK(stars IS NULL OR stars BETWEEN 1 AND 5),
            tags TEXT NOT NULL DEFAULT '[]',
            source TEXT NOT NULL CHECK(source IN ('bot','web')),
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            public_ok INTEGER NOT NULL DEFAULT 0,
            CHECK(stars IS NOT NULL OR tags = '[]')
        );
        CREATE INDEX IF NOT EXISTS idx_renter_broker_review_broker
            ON renter_broker_review(broker_id, created_at);
        CREATE TABLE IF NOT EXISTS renter_review_meta (
            key TEXT PRIMARY KEY,
            value REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS renter_home_states (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id TEXT NOT NULL,
            listing_id TEXT NOT NULL,
            viewing_id TEXT,
            kind TEXT NOT NULL CHECK(kind IN ('progress','move_in','close','moved')),
            value TEXT NOT NULL,
            move_in_date TEXT,
            source TEXT NOT NULL CHECK(source IN ('t1','t2','t3','t4','t5','deal_check')),
            created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_renter_home_states_request
            ON renter_home_states(request_id, listing_id, id);

        CREATE TABLE IF NOT EXISTS renter_offer_codes (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            kind TEXT NOT NULL CHECK(kind IN ('broker','home')),
            target TEXT NOT NULL,
            code TEXT NOT NULL UNIQUE,
            UNIQUE(request_id, kind, target)
        );
        CREATE INDEX IF NOT EXISTS idx_renter_offer_codes_request
            ON renter_offer_codes(request_id, kind);

        CREATE TABLE IF NOT EXISTS renter_offer_skips (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            listing_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            created_at REAL NOT NULL,
            PRIMARY KEY(request_id, listing_id, broker_id)
        );
        CREATE TABLE IF NOT EXISTS renter_ask_prices (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            broker_id INTEGER NOT NULL,
            listing_id TEXT NOT NULL,
            quoted_price_vnd INTEGER NOT NULL,
            own_price_vnd INTEGER,
            asked_at REAL NOT NULL,
            agreed_price_vnd INTEGER,
            agreed_at REAL,
            card TEXT,
            price_vnd INTEGER,
            closed_at REAL,
            PRIMARY KEY(request_id, broker_id, listing_id)
        );
        CREATE TABLE IF NOT EXISTS renter_page_seen (
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            page TEXT NOT NULL,
            seen_at REAL NOT NULL,
            PRIMARY KEY(request_id, page)
        );

        CREATE TABLE IF NOT EXISTS renter_questions (
            id TEXT PRIMARY KEY,
            request_id TEXT NOT NULL REFERENCES renter_requests(id),
            renter_telegram_id INTEGER NOT NULL,
            broker_id INTEGER NOT NULL,
            listing_id TEXT NOT NULL,
            home_key TEXT NOT NULL,
            lang TEXT NOT NULL,
            preset TEXT,
            question_src TEXT NOT NULL,
            question_vi TEXT,
            answer_vi TEXT,
            answer_tr TEXT,
            status TEXT NOT NULL DEFAULT 'queued'
                CHECK(status IN ('queued','sent_to_broker','answered','expired','broker_unreachable','cancelled')),
            broker_msg_id INTEGER,
            prompt_msg_id INTEGER,
            renter_delivery TEXT,
            created_at REAL NOT NULL,
            delivered_at REAL,
            answered_at REAL,
            reminded_at REAL,
            ops_at REAL
        );
        CREATE INDEX IF NOT EXISTS idx_rq_request_status ON renter_questions(request_id, status);
        CREATE INDEX IF NOT EXISTS idx_rq_home ON renter_questions(request_id, listing_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_rq_due ON renter_questions(status, delivered_at)
            WHERE status IN ('queued','sent_to_broker');
        CREATE INDEX IF NOT EXISTS idx_rq_broker_msg ON renter_questions(broker_id, broker_msg_id);
        CREATE INDEX IF NOT EXISTS idx_rq_broker_prompt ON renter_questions(broker_id, prompt_msg_id);

        CREATE TABLE IF NOT EXISTS send_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL,
            request_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            payload TEXT NOT NULL DEFAULT '{}',
            status TEXT NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued','sent','failed')),
            attempts INTEGER NOT NULL DEFAULT 0,
            next_try_at REAL NOT NULL,
            sent_at REAL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS idx_send_queue_unique
            ON send_queue(request_id, broker_id, kind);
        CREATE INDEX IF NOT EXISTS idx_send_queue_due
            ON send_queue(status, next_try_at);

        CREATE TABLE IF NOT EXISTS lead_rounds (
            match_request_id TEXT NOT NULL,
            round INTEGER NOT NULL,
            opened_at REAL NOT NULL,
            first_sent_at REAL,
            has_window INTEGER,
            window_ends_at REAL,
            full_at REAL,
            PRIMARY KEY(match_request_id, round)
        );
        CREATE TABLE IF NOT EXISTS near_invites (
            match_request_id TEXT NOT NULL,
            use_no INTEGER NOT NULL,
            invited_at REAL NOT NULL,
            broker_ids TEXT NOT NULL DEFAULT '[]',
            PRIMARY KEY(match_request_id, use_no)
        );
        """)
        request_cols = {row["name"] for row in conn.execute("PRAGMA table_info(renter_requests)")}
        if "unlimited_exempt" not in request_cols:
            conn.execute("ALTER TABLE renter_requests ADD COLUMN unlimited_exempt INTEGER NOT NULL DEFAULT 0 CHECK (unlimited_exempt IN (0,1))")
        from .gate import is_unlimited
        # Only rows not yet marked: once marked, migrate stays read-only and takes no write lock.
        pending = [row["renter_telegram_id"] for row in conn.execute(
            "SELECT DISTINCT renter_telegram_id FROM renter_requests WHERE unlimited_exempt=0")]
        for telegram_id in pending:
            if is_unlimited(telegram_id):
                conn.execute("UPDATE renter_requests SET unlimited_exempt=1 WHERE renter_telegram_id=?",
                             (telegram_id,))
        index_row = conn.execute("SELECT sql FROM sqlite_master WHERE type='index'"
                                 " AND name='idx_renter_one_open'").fetchone()
        if not index_row or "unlimited_exempt" not in (index_row["sql"] or ""):
            conn.execute("DROP INDEX IF EXISTS idx_renter_one_open")
            conn.execute("CREATE UNIQUE INDEX idx_renter_one_open ON renter_requests(renter_telegram_id)"
                         " WHERE status='open' AND unlimited_exempt=0")
        for name, definition in (
            ("contact_channel", "TEXT"),
            ("phone_verified", "INTEGER NOT NULL DEFAULT 0"),
            ("availability_sent_at", "REAL"),
            ("source_broker_id", "INTEGER"),      # SHAREENTRY 09/12: the broker whose /s/ page this renter came in from
        ):
            if name not in request_cols:
                conn.execute(f"ALTER TABLE renter_requests ADD COLUMN {name} {definition}")
        # S5/S12 (05/11): ended_at marks a closed/expired request whose follow-up ran (numbers taken back,
        # brokers told); keep_choice is the renter's keep/drop answer. Written only when the column is first
        # added: requests that ended before S12 get ended_at=0 (time unknown, no late notices).
        if "keep_choice" not in request_cols:
            conn.execute("ALTER TABLE renter_requests ADD COLUMN keep_choice TEXT"
                         " CHECK (keep_choice IS NULL OR keep_choice IN ('keep','drop'))")
        if "ended_at" not in request_cols:
            conn.execute("ALTER TABLE renter_requests ADD COLUMN ended_at REAL")
            conn.execute("UPDATE renter_requests SET ended_at=0 WHERE status IN ('closed','expired')")
        if "board_message_id" not in request_cols:
            conn.execute("ALTER TABLE renter_requests ADD COLUMN board_message_id INTEGER")
        if "board_closed_at" not in request_cols:
            conn.execute("ALTER TABLE renter_requests ADD COLUMN board_closed_at REAL")
        if "board_text_hash" not in request_cols:
            conn.execute("ALTER TABLE renter_requests ADD COLUMN board_text_hash TEXT")
        draft_cols = {row["name"] for row in conn.execute("PRAGMA table_info(renter_drafts)")}
        if "kho_entry" not in draft_cols:       # KHOREVIEW2 L3: the kho home a draft was opened from (/start k_...)
            conn.execute("ALTER TABLE renter_drafts ADD COLUMN kho_entry TEXT")
        queue_cols = {row["name"] for row in conn.execute("PRAGMA table_info(send_queue)")}
        if "attempted_at" not in queue_cols:
            conn.execute("ALTER TABLE send_queue ADD COLUMN attempted_at REAL")
        message_cols = {row["name"] for row in conn.execute("PRAGMA table_info(renter_message_queue)")}
        for name, definition in (
            ("attempts", "INTEGER NOT NULL DEFAULT 0"),
            ("transient_attempts", "INTEGER NOT NULL DEFAULT 0"),
            ("next_try_at", "REAL NOT NULL DEFAULT 0"),
            ("failed_at", "REAL"),
        ):
            if name not in message_cols:
                conn.execute(f"ALTER TABLE renter_message_queue ADD COLUMN {name} {definition}")
        intent_cols = {row["name"] for row in conn.execute("PRAGMA table_info(renter_contact_intents)")}
        for name, definition in (
            ("listing_count", "INTEGER"), ("notified_at", "REAL"),
            ("reminded_at", "REAL"), ("renter_told_at", "REAL"),
            ("slot_at", "REAL"), ("viewing_id", "TEXT"),
            ("updated_at", "REAL"), ("cancelled_by", "TEXT"),
            ("reopen_count", "INTEGER NOT NULL DEFAULT 0"), ("client_id", "TEXT"),
            ("confirmed_contact", "TEXT"),
            ("contact_released_at", "REAL"),
        ):
            if name not in intent_cols:
                conn.execute(f"ALTER TABLE renter_contact_intents ADD COLUMN {name} {definition}")
        ask_price_cols = {row["name"] for row in conn.execute("PRAGMA table_info(renter_ask_prices)")}
        if "closed_at" not in ask_price_cols:
            conn.execute("ALTER TABLE renter_ask_prices ADD COLUMN closed_at REAL")
        if "closed_by_viewing" not in ask_price_cols:
            conn.execute("ALTER TABLE renter_ask_prices ADD COLUMN closed_by_viewing TEXT")
        review_cols = {row["name"] for row in conn.execute("PRAGMA table_info(renter_broker_review)")}
        if "public_ok" not in review_cols:
            conn.execute("ALTER TABLE renter_broker_review ADD COLUMN public_ok INTEGER NOT NULL DEFAULT 0")
        conn.execute("CREATE TABLE IF NOT EXISTS renter_review_meta (key TEXT PRIMARY KEY, value REAL NOT NULL)")
        conn.execute("INSERT OR IGNORE INTO renter_review_meta(key,value) VALUES ('public_since',?)", (_now(),))
        conn.executescript(pair_events.DDL)  # PAIRLOG: append-only pair events
        _backfill_soft_wants(conn)
        _mark_schema(conn)
        conn.commit()


# RUIFIX8 5: a request made before the soft wants existed has a virtual client without them.  Fill, once and only
# the empty columns, from the request's own fields (re-reading its text when the fields never had them).
_EMPTY_WANTS = ("(want_amenities IS NULL OR want_amenities IN ('', '[]')) AND (want_views IS NULL OR want_views IN ('', '[]'))"
                " AND want_lease_type IS NULL AND COALESCE(needs_foreigner_ok, 0)=0 AND COALESCE(needs_ev, 0)=0"
                " AND lease_months IS NULL AND move_in_date IS NULL")


logger = logging.getLogger(__name__)


def _backfill_soft_wants(conn):
    """Once per request (marker table): later migrate() calls read nothing and parse nothing."""
    conn.execute("CREATE TABLE IF NOT EXISTS renter_wants_backfilled (request_id TEXT PRIMARY KEY)")
    # An old database whose clients table has not got the soft-want columns yet is migrated first; try again later.
    columns = {row[1] for row in conn.execute("PRAGMA table_info(clients)")}
    if not {"want_amenities", "want_views", "want_lease_type", "needs_foreigner_ok", "needs_ev", "lease_months",
            "move_in_date"} <= columns:
        return
    rows = conn.execute(
        "SELECT r.id, r.parsed_fields, r.original_text, CASE WHEN " + _EMPTY_WANTS + " THEN 1 ELSE 0 END"
        " FROM renter_requests r JOIN clients c ON c.id = ? || r.id"
        " WHERE r.status IN ('open','proposed','chosen')"
        " AND NOT EXISTS (SELECT 1 FROM renter_wants_backfilled m WHERE m.request_id = r.id)",
        (VIRTUAL_CLIENT_PREFIX,)).fetchall()
    for row in rows:
        conn.execute("INSERT OR IGNORE INTO renter_wants_backfilled(request_id) VALUES (?)", (row[0],))
        if not row[3]:
            continue
        try:
            _fill_soft_wants(conn, row)
        except (ValueError, TypeError):
            logger.warning("soft-wants backfill skipped for request %s", row[0], exc_info=True)



def _ensure(path):
    migrate(path)


def sync_virtual_client(conn, request_id, parsed_fields, now=None):
    """Write every matching field of the renter's hidden client row."""
    stamp = _now() if now is None else now
    conn.execute("""INSERT OR IGNORE INTO brokers
        (user_id, username, display_name, name, status, created_at, updated_at)
        VALUES (?, NULL, 'R3 virtual owner', 'R3 virtual owner', 'virtual', ?, ?)""",
        (PLATFORM_BROKER_ID, stamp, stamp))
    client_id = VIRTUAL_CLIENT_PREFIX + request_id
    fields = dict(parsed_fields or {})
    fields.pop("free_text", None)       # RFREE 09/12: the renter's own words never reach the broker side (clients.requirements_raw)
    budget_min = fields.get("budget_min", fields.get("min_price"))
    budget_max = fields.get("budget_max", fields.get("max_price"))
    bedrooms = fields.get("bedrooms")
    options = fields.get("accepted_bedrooms", fields.get("bedroom_options"))
    # Until range matching lands, use the smallest accepted count so the
    # broker-side scorer keeps bedroom filtering instead of ignoring it.
    def bedroom_number(value):
        if value == "studio":
            return 0
        if isinstance(value, str) and value.endswith("+") and value[:-1].isdigit():
            return int(value[:-1])     # BEDS4: "4+".."7+" -> lower bound
        return value
    bedroom_value = min(bedroom_number(value) for value in options) if isinstance(options, list) and options else (
        min(bedrooms) if isinstance(bedrooms, list) and bedrooms else
        bedrooms if isinstance(bedrooms, (int, float)) else None)
    areas = fields.get("areas", fields.get("district"))
    first_area = areas[0] if isinstance(areas, list) and areas else areas
    area_value = first_area.get("district") if isinstance(first_area, dict) else first_area if isinstance(first_area, str) else None
    ward_value = first_area.get("ward") if isinstance(first_area, dict) else fields.get("ward")
    accepted_bedrooms = options or ([] if bedroom_value is None else [
        "studio" if bedroom_value == 0 else bedroom_value])
    accepted_areas = []
    for area in areas if isinstance(areas, list) else ([areas] if areas else []):
        value = area.get("district") if isinstance(area, dict) else area
        if value and value not in accepted_areas:
            accepted_areas.append(value)
    excluded = fields.get("excluded_areas") or []
    pets = "allowed" if fields.get("pets") == "allowed" else None
    move_in = fields.get("move_in") or fields.get("move_in_date")
    # RUIFIX7 C1: the coded soft wants and the stay length (MATCHCODE) reach the row the shared matcher reads.
    wants = (json.dumps(list(fields.get("want_amenities") or []), ensure_ascii=False),
             json.dumps(list(fields.get("want_views") or []), ensure_ascii=False),
             fields.get("want_lease_type") or None,
             1 if fields.get("needs_foreigner_ok") else 0, 1 if fields.get("needs_ev") else 0,
             fields.get("lease_months"))
    values = (budget_min, budget_max, bedroom_value, area_value, ward_value,
              fields.get("property_type"),
              json.dumps(accepted_bedrooms, ensure_ascii=False),
              json.dumps(accepted_areas, ensure_ascii=False),
              json.dumps(excluded, ensure_ascii=False), pets, move_in,
              json.dumps(fields, ensure_ascii=False, sort_keys=True), stamp) + wants + (
              client_id,)
    updated = conn.execute("""UPDATE clients SET
        budget_min=?, budget_max=?, bedrooms=?, district=?, ward=?,
        property_type=?, accepted_bedrooms=?, accepted_areas=?, excluded_areas=?,
        pets=?, move_in_date=?, requirements_raw=?, updated_at=?,
        want_amenities=?, want_views=?, want_lease_type=?, needs_foreigner_ok=?, needs_ev=?,
        lease_months=? WHERE id=?""", values)
    if updated.rowcount:
        return client_id
    conn.execute("""INSERT OR IGNORE INTO clients
        (id, broker_id, name, budget_min, budget_max, bedrooms, district, ward,
         property_type, accepted_bedrooms, accepted_areas, excluded_areas, pets,
         move_in_date, requirements_raw,
         want_amenities, want_views, want_lease_type, needs_foreigner_ok, needs_ev, lease_months,
         status, created_at, updated_at)
        VALUES (?, ?, 'R3 virtual renter', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?,
                'new', ?, ?)""",
        (client_id, PLATFORM_BROKER_ID, budget_min, budget_max, bedroom_value,
         area_value, ward_value, fields.get("property_type"),
         json.dumps(accepted_bedrooms, ensure_ascii=False),
         json.dumps(accepted_areas, ensure_ascii=False),
         json.dumps(excluded, ensure_ascii=False), pets, move_in,
         json.dumps(fields, ensure_ascii=False, sort_keys=True)) + wants + (
         stamp, stamp))
    return client_id


def _virtual_owner(conn, request_id, parsed_fields, now=None):
    """Compatibility wrapper kept for the original create path."""
    return sync_virtual_client(conn, request_id, parsed_fields, now=now)


def create_request(renter_telegram_id, name, parsed_fields, original_text,
                   language="vi", expires_at=None, now=None, path=None):
    """Create a request. Supplied phone is intentionally not accepted here."""
    _ensure(path)
    now = _now() if now is None else now
    expires_at = expires_at if expires_at is not None else now + settings.get("RENTER_REQUEST_DAYS", path) * 86400
    rid = "rr:" + uuid.uuid4().hex[:12]
    fields = json.dumps(parsed_fields or {}, ensure_ascii=False, sort_keys=True)
    from .gate import is_unlimited
    unlimited = is_unlimited(renter_telegram_id)
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if (not unlimited and
                conn.execute("SELECT 1 FROM renter_requests WHERE renter_telegram_id=? AND status IN ('open','proposed','chosen')",
                             (renter_telegram_id,)).fetchone()):
            raise ValueError("renter_already_has_open_request")
        if (not unlimited and
                conn.execute("SELECT COUNT(*) FROM renter_requests WHERE renter_telegram_id=? AND created_at>=?",
                             (renter_telegram_id, now - 7 * 86400)).fetchone()[0] >= settings.get("RENTER_REQUESTS_PER_WEEK", path)):
            raise ValueError("renter_request_limit_7_days")
        latest = conn.execute("SELECT MAX(created_at) FROM renter_requests WHERE renter_telegram_id=?",
                              (renter_telegram_id,)).fetchone()[0]
        created_at = (max(float(now), float(latest) + 0.000001)
                      if unlimited and latest is not None else now)
        conn.execute("""INSERT INTO renter_requests
            (id,renter_telegram_id,name,parsed_fields,original_text,language,status,created_at,expires_at,unlimited_exempt)
            VALUES (?,?,?,?,? ,?,'open',?,?,?)""",
            (rid, renter_telegram_id, name or '', fields, original_text or '', language or 'vi', created_at, expires_at,
             int(unlimited)))
        from . import share_entry     # SHAREENTRY 09/12: came in through a broker's /s/ page -> that broker is the source
        source = share_entry.source_for(renter_telegram_id, now=created_at, conn=conn)
        if source:
            conn.execute("UPDATE renter_requests SET source_broker_id=? WHERE id=?", (source, rid))
        _virtual_owner(conn, rid, parsed_fields, now=created_at)
        conn.commit()
    return rid


def get_request(request_id, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        result["parsed_fields"] = json.loads(result["parsed_fields"] or "{}")
        result["match_request_ids"] = json.loads(result["match_request_ids"] or "[]")
        return result


def close_request(request_id, now=None, path=None):
    return _finish(request_id, "closed", now=now, path=path)


def expire_requests(now=None, path=None):
    _ensure(path)
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        cur = conn.execute("""UPDATE renter_requests SET status='expired', phone=NULL, contact_channel=NULL
            WHERE status IN ('open','proposed','chosen') AND
            MAX(expires_at, COALESCE((SELECT MAX(i.slot_at)+86400 FROM renter_contact_intents i
                WHERE i.request_id=renter_requests.id AND i.status='booked'), 0))<=?""", (now,))
        # Close each hidden client belonging to a request that just expired.
        for row in conn.execute("SELECT id FROM renter_requests WHERE status='expired' AND expires_at<=?", (now,)).fetchall():
            conn.execute("UPDATE clients SET status='cancelled', updated_at=? WHERE id=?", (_now(), VIRTUAL_CLIENT_PREFIX + row[0]))
        conn.commit()
        count = cur.rowcount
    _settle_ended(now, path)
    return count


def _settle_ended(now, path):
    """S5/S12 follow-up of every request that just ended (numbers taken back, brokers told)."""
    from . import renter_ended
    renter_ended.settle(now, path=path)


def expire_request(request_id, now=None, path=None):
    return _finish(request_id, "expired", now=now, path=path)


def _finish(request_id, status, now=None, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT status FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not row:
            return False
        conn.execute("UPDATE renter_requests SET status=?,phone=NULL,contact_channel=NULL WHERE id=?",
                     (status, request_id))
        conn.execute("UPDATE clients SET status='cancelled', updated_at=? WHERE id=?",
                     (_now(), VIRTUAL_CLIENT_PREFIX + request_id))
        conn.commit()
    _settle_ended(_now() if now is None else now, path)
    return True


def set_phone(request_id, phone, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT status, chosen_broker_id FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not row or row["status"] != "chosen" or row["chosen_broker_id"] is None:
            raise ValueError("phone_only_after_broker_choice")
        conn.execute("UPDATE renter_requests SET phone=? WHERE id=?", (phone, request_id))
        conn.commit()


def choose_broker(request_id, broker_id, phone=None, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT status FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not row or row["status"] not in ("open", "proposed"):
            raise ValueError("request_not_selectable")
        conn.execute("UPDATE renter_requests SET status='chosen', chosen_broker_id=?, phone=NULL WHERE id=?",
                     (broker_id, request_id))
        conn.commit()
    if phone is not None:
        set_phone(request_id, phone, path=path)


def add_match_request(request_id, match_request_id, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT match_request_ids FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not row:
            raise KeyError(request_id)
        ids = json.loads(row[0] or "[]")
        if match_request_id not in ids:
            ids.append(match_request_id)
        conn.execute("UPDATE renter_requests SET match_request_ids=?, status=CASE WHEN status='open' THEN 'proposed' ELSE status END WHERE id=?",
                     (json.dumps(ids), request_id))
        conn.commit()


def add_contact_intents(request_id, broker_ids, now, path=None):
    """Record contact wishes without changing the renter request itself."""
    _ensure(path)
    with closing(connect(path)) as conn:
        before = conn.total_changes
        conn.executemany(
            "INSERT OR IGNORE INTO renter_contact_intents"
            " (request_id, broker_id, created_at) VALUES (?, ?, ?)",
            [(request_id, broker_id, now) for broker_id in broker_ids],
        )
        added = conn.total_changes - before
        conn.commit()
        return added


def contact_intents(request_id, path=None):
    """Return the broker ids already selected for one renter request."""
    _ensure(path)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT broker_id FROM renter_contact_intents"
            " WHERE request_id=? ORDER BY broker_id", (request_id,)
        ).fetchall()
        return [row["broker_id"] for row in rows]


def offer_code(request_id, kind, target, path=None):
    """Return the stable opaque code for one target in one renter request."""
    target = str(target)
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT code FROM renter_offer_codes WHERE request_id=? AND kind=? AND target=?",
            (request_id, kind, target),
        ).fetchone()
        if row:
            return row["code"]
        while True:
            code = secrets.token_hex(6)
            conn.execute(
                "INSERT OR IGNORE INTO renter_offer_codes(request_id,kind,target,code) VALUES (?,?,?,?)",
                (request_id, kind, target, code),
            )
            row = conn.execute(
                "SELECT code FROM renter_offer_codes WHERE request_id=? AND kind=? AND target=?",
                (request_id, kind, target),
            ).fetchone()
            if row:
                conn.commit()
                return row["code"]


def offer_broker(broker_id, path=None):
    """Read the small broker allowlist used by the renter offers screen."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT b.display_name,b.name,s.banned FROM brokers b"
            " LEFT JOIN spam_strikes s ON s.broker_id=b.user_id WHERE b.user_id=?", (broker_id,)
        ).fetchone()
        return dict(row) if row else None


def create_suggestion_page(request_id, expires_at, path=None):
    _ensure(path)
    token = uuid.uuid4().hex
    with closing(connect(path)) as conn:
        conn.execute("INSERT INTO renter_suggestion_pages VALUES (?,?,?)", (token, request_id, expires_at))
        conn.commit()
    return token


def record_shadow_run(request_id, listing_ids_scores, run_at=None, path=None):
    _ensure(path)
    run_at = _now() if run_at is None else run_at
    with closing(connect(path)) as conn:
        cur = conn.execute("INSERT INTO renter_shadow_runs(request_id,run_at,listing_ids_scores) VALUES (?,?,?)",
                           (request_id, run_at, json.dumps(listing_ids_scores or [], ensure_ascii=False)))
        conn.commit()
        return cur.lastrowid


def record_page_event(page_token, kind, listing_id=None, created_at=None, path=None):
    _ensure(path)
    if kind not in ("open", "click_listing", "open_photo", "choose_broker"):
        raise ValueError("invalid_page_event_kind")
    with closing(connect(path)) as conn:
        cur = conn.execute("INSERT INTO renter_page_events(page_token,listing_id,kind,created_at) VALUES (?,?,?,?)",
                           (page_token, listing_id, kind, _now() if created_at is None else created_at))
        if kind == "choose_broker":
            pair_events.on_broker_chosen(conn, page_token, listing_id, created_at)
        conn.commit()
        return cur.lastrowid


def queue_message(renter_telegram_id, kind, payload=None, request_id=None, path=None):
    _ensure(path)
    mid = "rmq:" + uuid.uuid4().hex[:12]
    with closing(connect(path)) as conn:
        conn.execute("INSERT INTO renter_message_queue (id,renter_telegram_id,request_id,kind,payload,created_at,sent_at) VALUES (?,?,?,?,?,?,NULL)",
                     (mid, renter_telegram_id, request_id, kind, json.dumps(payload or {}, ensure_ascii=False), _now()))
        conn.commit()
    return mid


def queue_viewing_nudges(now, path=None):
    """Queue due broker nudges; all eligibility stays in the data layer."""
    _ensure(path)
    now = float(now)
    local = vntime.from_ts(now)
    if settings.is_quiet_minute(local.hour * 60 + local.minute, path):
        return 0
    made = 0
    with closing(connect(path)) as conn:
        due = conn.execute(
            "SELECT i.request_id,i.broker_id,i.listing_count FROM renter_contact_intents i"
            " JOIN renter_requests r ON r.id=i.request_id"
            " WHERE i.status='pending' AND r.status='chosen' AND i.reminded_at IS NULL AND i.notified_at<=?",
            (now - 43200,)).fetchall()
        for item in due:
            payload = {"request_id": item["request_id"],
                       "listing_count": item["listing_count"], "nudge": True}
            cur = conn.execute(
                "INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                " VALUES ('renter_viewing_nudge',?,?,?,'queued',0,?)"
                " ON CONFLICT(request_id,broker_id,kind) DO UPDATE SET payload=excluded.payload,"
                " status='queued',attempts=0,next_try_at=excluded.next_try_at,sent_at=NULL,attempted_at=NULL",
                (item["request_id"], item["broker_id"],
                 json.dumps(payload, ensure_ascii=False), now))
            if cur.rowcount:
                made += 1
            conn.execute(
                "UPDATE renter_contact_intents SET reminded_at=? WHERE request_id=? AND broker_id=?",
                (now, item["request_id"], item["broker_id"]))
            pair_events.record(conn, request_id=item["request_id"], broker_id=item["broker_id"], kind="invite_reminded", actor="system", now=now)
        conn.commit()
    return made


def save_contact_share(renter_telegram_id, phone, now=None, path=None):
    """Store the renter's own Telegram-shared phone for the one-hour handoff."""
    _ensure(path)
    stamp = _now() if now is None else now
    with closing(connect(path)) as conn:
        conn.execute(
            "INSERT INTO renter_contact_share(renter_telegram_id,phone,created_at) VALUES (?,?,?)"
            " ON CONFLICT(renter_telegram_id) DO UPDATE SET phone=excluded.phone,created_at=excluded.created_at",
            (renter_telegram_id, phone, stamp))
        conn.commit()


def fetch_unsent_messages(limit=100, path=None, *, kinds=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        sql = "SELECT * FROM renter_message_queue WHERE sent_at IS NULL"
        params = []
        if kinds is not None:
            kinds = tuple(kinds)
            if not kinds:
                return []
            sql += " AND kind IN (" + ",".join("?" for _ in kinds) + ")"
            params.extend(kinds)
        sql += " ORDER BY created_at, id LIMIT ?"
        params.append(limit)
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def pending_viewing_requests(broker_id, now=None, path=None):
    """Pending renter viewing requests owned by one broker.

    The broker app treats these as lightweight pending viewings until the
    existing ``/pick/<request_id>`` flow turns one into a real appointment.
    Only a future availability slot is useful as the provisional time.
    """
    _ensure(path)
    now_ts = _now() if now is None else now
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT i.request_id, r.name, MIN(a.slot_at) AS scheduled_at"
            " FROM renter_contact_intents i"
            " JOIN renter_requests r ON r.id = i.request_id"
            " LEFT JOIN renter_availability a ON a.request_id = i.request_id"
            " AND a.slot_at > ?"
            " WHERE i.broker_id = ? AND i.status = 'pending' AND r.status NOT IN ('closed','expired')"   # FLOWFIX-A F1
            " GROUP BY i.request_id, r.name, i.created_at"
            " ORDER BY CASE WHEN MIN(a.slot_at) IS NULL THEN 1 ELSE 0 END,"
            " MIN(a.slot_at), i.created_at",
            (now_ts, broker_id),
        ).fetchall()
    return [{
        "id": row["request_id"],
        "request_id": row["request_id"],
        "client_id": None,
        "client_name": row["name"] or "",
        "listing_ids": [],
        "scheduled_at": row["scheduled_at"],
        "status": "pending",
        "notes": "",
        "feedback": "",
        "source": "renter",
        "source_label": "Khách thuê",
        "target": "/pick/" + row["request_id"],
    } for row in rows]


def mark_message_sent(message_id, sent_at=None, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        cur = conn.execute("UPDATE renter_message_queue SET sent_at=? WHERE id=? AND sent_at IS NULL", (_now() if sent_at is None else sent_at, message_id))
        conn.commit()
        return cur.rowcount == 1


def save_draft(renter_telegram_id, token, step, parsed_fields=None,
               original_text="", language="en", now=None, path=None):
    """Persist all conversational progress; expiry slides on every save."""
    _ensure(path)
    stamp = _now() if now is None else now
    encoded = json.dumps(parsed_fields or {}, ensure_ascii=False, sort_keys=True)
    with closing(connect(path)) as conn:
        conn.execute("""INSERT INTO renter_drafts
            (renter_telegram_id,token,step,parsed_fields,original_text,language,
             created_at,updated_at,expires_at)
            VALUES (?,?,?,?,?,?,?,?,?)
            ON CONFLICT(renter_telegram_id) DO UPDATE SET
              token=excluded.token, step=excluded.step,
              parsed_fields=excluded.parsed_fields,
              original_text=excluded.original_text, language=excluded.language,
              updated_at=excluded.updated_at, expires_at=excluded.expires_at""",
            (renter_telegram_id, token, step, encoded, original_text or "",
             language or "en", stamp, stamp, stamp + 86400))
        conn.commit()


def set_draft_kho_entry(renter_telegram_id, entry_id, path=None):
    """Remember the public kho entry a draft was opened from (best effort; metrics only)."""
    try:
        with closing(connect(path)) as conn:
            conn.execute("UPDATE renter_drafts SET kho_entry=? WHERE renter_telegram_id=?",
                         (entry_id, renter_telegram_id))
            conn.commit()
    except sqlite3.OperationalError:
        pass


def get_draft(renter_telegram_id, now=None, path=None):
    """Return the account draft, deleting it when its sliding TTL elapsed."""
    stamp = _now() if now is None else now
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT * FROM renter_drafts WHERE renter_telegram_id=?",
                (renter_telegram_id,)).fetchone()
            if not row:
                return None
            if row["expires_at"] <= stamp:
                conn.execute("DELETE FROM renter_drafts WHERE renter_telegram_id=?",
                             (renter_telegram_id,))
                conn.commit()
                return None
            result = dict(row)
            result["parsed_fields"] = json.loads(result["parsed_fields"] or "{}")
            return result
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return None
        raise


def delete_draft(renter_telegram_id, path=None):
    try:
        with closing(connect(path)) as conn:
            cur = conn.execute("DELETE FROM renter_drafts WHERE renter_telegram_id=?",
                               (renter_telegram_id,))
            conn.commit()
            return cur.rowcount == 1
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            return False
        raise


def get_active_request(renter_telegram_id, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("""SELECT * FROM renter_requests
            WHERE renter_telegram_id=? AND status IN ('open','proposed','chosen')
            ORDER BY created_at DESC, rowid DESC LIMIT 1""", (renter_telegram_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        result["parsed_fields"] = json.loads(result["parsed_fields"] or "{}")
        result["match_request_ids"] = json.loads(result["match_request_ids"] or "[]")
        return result


def list_active_requests(renter_telegram_id, path=None):
    """Return every active request for one account, newest first."""
    _ensure(path)
    with closing(connect(path)) as conn:
        rows = conn.execute("""SELECT * FROM renter_requests
            WHERE renter_telegram_id=? AND status IN ('open','proposed','chosen')
            ORDER BY created_at DESC, rowid DESC""", (renter_telegram_id,)).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["parsed_fields"] = json.loads(item["parsed_fields"] or "{}")
            item["match_request_ids"] = json.loads(item["match_request_ids"] or "[]")
            result.append(item)
        return result


def set_renter_language(renter_telegram_id, language, path=None):
    """UXFIX 21/11: the language the renter picked in the mini app becomes the language of their live requests, of the
    newest request and of an open draft, so the bot (which reads the request/draft language) speaks it too."""
    _ensure(path)
    with closing(connect(path)) as conn:
        conn.execute("""UPDATE renter_requests SET language=? WHERE renter_telegram_id=? AND
            (status IN ('open','proposed','chosen') OR rowid=(SELECT rowid FROM renter_requests
             WHERE renter_telegram_id=? ORDER BY created_at DESC, rowid DESC LIMIT 1))""",
                     (language, renter_telegram_id, renter_telegram_id))
        try:
            conn.execute("UPDATE renter_drafts SET language=? WHERE renter_telegram_id=?",
                         (language, renter_telegram_id))
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc).lower():
                raise
        conn.commit()


def get_latest_request(renter_telegram_id, path=None):
    """Return the renter's newest request, including requests no longer active."""
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("""SELECT * FROM renter_requests
            WHERE renter_telegram_id=? ORDER BY created_at DESC, rowid DESC LIMIT 1""",
                           (renter_telegram_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        result["parsed_fields"] = json.loads(result["parsed_fields"] or "{}")
        result["match_request_ids"] = json.loads(result["match_request_ids"] or "[]")
        return result


def count_recent_requests(renter_telegram_id, now=None, path=None):
    _ensure(path)
    stamp = _now() if now is None else now
    with closing(connect(path)) as conn:
        return conn.execute("""SELECT COUNT(*) FROM renter_requests
            WHERE renter_telegram_id=? AND created_at>=?""",
            (renter_telegram_id, stamp - 7 * 86400)).fetchone()[0]


def record_ai_call(renter_telegram_id, now=None, path=None):
    _ensure(path)
    stamp = _now() if now is None else now
    with closing(connect(path)) as conn:
        conn.execute("INSERT INTO renter_ai_calls(renter_telegram_id,called_at) VALUES (?,?)",
                     (renter_telegram_id, stamp))
        conn.commit()


def get_phone_notice(renter_telegram_id, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT noticed_at FROM renter_phone_notice WHERE renter_telegram_id=?",
                           (renter_telegram_id,)).fetchone()
        return row[0] if row else None


def set_phone_notice(renter_telegram_id, now, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        conn.execute("INSERT OR REPLACE INTO renter_phone_notice(renter_telegram_id,noticed_at) VALUES (?,?)",
                     (renter_telegram_id, now))
        conn.commit()


def count_ai_calls(renter_telegram_id, now=None, path=None):
    _ensure(path)
    stamp = _now() if now is None else now
    with closing(connect(path)) as conn:
        saved = conn.execute("""SELECT MAX(created_at) FROM renter_requests
            WHERE renter_telegram_id=?""", (renter_telegram_id,)).fetchone()[0]
        if saved is None:
            return conn.execute("""SELECT COUNT(*) FROM renter_ai_calls
                WHERE renter_telegram_id=? AND called_at>=?""",
                (renter_telegram_id, stamp - 86400)).fetchone()[0]
        return conn.execute("""SELECT COUNT(*) FROM renter_ai_calls
            WHERE renter_telegram_id=? AND called_at>=? AND called_at>?""",
            (renter_telegram_id, stamp - 86400, saved)).fetchone()[0]


def update_request_fields(request_id, fields, path=None):
    _ensure(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT parsed_fields FROM renter_requests WHERE id=?",
                           (request_id,)).fetchone()
        if not row:
            return False
        current = json.loads(row[0] or "{}")
        current.update(fields or {})
        conn.execute("UPDATE renter_requests SET parsed_fields=? WHERE id=?",
                     (json.dumps(current, ensure_ascii=False, sort_keys=True), request_id))
        sync_virtual_client(conn, request_id, current)
        conn.commit()
        from . import softreq
        softreq.forget_renter(request_id)
        return True


def _fill_soft_wants(conn, row):
    try:
        fields = json.loads(row[1] or "{}")
    except ValueError:
        logger.warning("soft-wants backfill skipped for request %s: parsed_fields is not valid JSON", row[0])
        return
    if not isinstance(fields, dict):
        logger.warning("soft-wants backfill skipped for request %s: parsed_fields is not an object", row[0])
        return
    keys = ("want_amenities", "want_views", "want_lease_type", "needs_foreigner_ok", "needs_ev", "lease_months")
    if not any(fields.get(k) for k in keys) and not (fields.get("move_in") or fields.get("move_in_date")):
        from broker_clients import client_request
        fields = {**fields, **client_request.parse_client_request(row[2] or "")}
    move_in = fields.get("move_in") or fields.get("move_in_date")
    # RUIFIX10 1: the values written straight into the row must be storable; check them, do not catch sqlite errors.
    lease = fields.get("lease_months")
    if (lease is not None and (isinstance(lease, bool) or not isinstance(lease, (int, float, str)))) or any(
            value is not None and not isinstance(value, str)
            for value in (fields.get("want_lease_type"), fields.get("move_in"), fields.get("move_in_date"))):
        logger.warning("soft-wants backfill skipped for request %s: a field has the wrong type", row[0])
        return
    amenities = list(fields.get("want_amenities") or [])
    views = list(fields.get("want_views") or [])
    if not (amenities or views or move_in or fields.get("want_lease_type") or fields.get("needs_foreigner_ok")
            or fields.get("needs_ev") or fields.get("lease_months")):
        return
    conn.execute(
        "UPDATE clients SET want_amenities=?, want_views=?, want_lease_type=?, needs_foreigner_ok=?, needs_ev=?,"
        " lease_months=?, move_in_date=? WHERE id=?",
        (json.dumps(amenities, ensure_ascii=False), json.dumps(views, ensure_ascii=False),
         fields.get("want_lease_type") or None, 1 if fields.get("needs_foreigner_ok") else 0,
         1 if fields.get("needs_ev") else 0, fields.get("lease_months"), move_in,
         VIRTUAL_CLIENT_PREFIX + row[0]))
