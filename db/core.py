"""DB core: connection, schema, migrations, metrics."""
import contextlib
from contextlib import closing
import json
import logging
import sqlite3
import threading
import time

from core import config

log = logging.getLogger(__name__)


CITY_COLUMNS = (
    ("tg_listings", "city", "TEXT NOT NULL DEFAULT 'danang'"),
    ("tg_listings", "city_source", "TEXT NOT NULL DEFAULT 'migrated'"),
    # BRIDGEFIX3 (Khanh 27/11 "chi ghep cung kenh"): zalo / whatsapp / telegram; NULL = old listing, channel unknown.
    ("tg_listings", "source_channel", "TEXT"),
    ("clients", "city", "TEXT NOT NULL DEFAULT 'danang'"),
    ("brokers", "default_city", "TEXT NOT NULL DEFAULT 'danang'"),
    ("renter_requests", "city", "TEXT NOT NULL DEFAULT 'danang'"),
)



SCHEMA = """
CREATE TABLE IF NOT EXISTS brokers (
    user_id        INTEGER PRIMARY KEY,
    username       TEXT,
    display_name   TEXT,
    name           TEXT,
    pronoun        TEXT,
    phone          TEXT,
    zalo           TEXT,
    facebook       TEXT,
    status         TEXT NOT NULL DEFAULT 'new',
    listings_count INTEGER NOT NULL DEFAULT 0,
    approved_count INTEGER NOT NULL DEFAULT 0,
    match_requests_sent     INTEGER NOT NULL DEFAULT 0,
    match_responses_received INTEGER NOT NULL DEFAULT 0,
    match_contacts_unlocked INTEGER NOT NULL DEFAULT 0,
    last_match_at  REAL,
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS tg_listings (
    id             TEXT PRIMARY KEY,
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    raw_text       TEXT NOT NULL DEFAULT '',
    photos         TEXT NOT NULL DEFAULT '[]',
    photo_file_ids TEXT NOT NULL DEFAULT '[]',
    parsed         TEXT NOT NULL DEFAULT '{}',
    missing_fields TEXT NOT NULL DEFAULT '[]',
    status         TEXT NOT NULL DEFAULT 'draft',
    view_count     INTEGER NOT NULL DEFAULT 0,
    inquiry_count  INTEGER NOT NULL DEFAULT 0,
    duplicate_of   TEXT,
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL,
    public_updated_at REAL
);
CREATE INDEX IF NOT EXISTS idx_listings_broker ON tg_listings(broker_id);
CREATE INDEX IF NOT EXISTS idx_listings_status ON tg_listings(status);
-- composite: covers list_broker_listings / count_broker_listings /
-- count_recent_listings (broker_id prefix) + status-filtered ORDER BY created_at
CREATE INDEX IF NOT EXISTS idx_listings_broker_status_created
    ON tg_listings(broker_id, status, created_at);

-- NOTE: tg_events intentionally has NO updated_at. It is an append-only
-- audit log: rows are never modified after insert (old_status/new_status/
-- field edits are immutable history). created_at is the single timestamp.
CREATE TABLE IF NOT EXISTS tg_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id  TEXT NOT NULL REFERENCES tg_listings(id),
    old_status  TEXT,
    new_status  TEXT,
    changed_by  TEXT NOT NULL DEFAULT 'broker',
    created_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_listing ON tg_events(listing_id);

CREATE TABLE IF NOT EXISTS intake_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    broker_id INTEGER NOT NULL,
    chat_id INTEGER,
    update_id INTEGER,
    message_id INTEGER,
    kind TEXT NOT NULL,
    received_at REAL NOT NULL,
    tg_date REAL,
    media_group_id TEXT,
    file_id TEXT,
    file_unique_id TEXT,
    caption TEXT,
    text TEXT,
    callback_data TEXT,
    forward_source TEXT,
    forward_origin_ts REAL,
    forward_origin_key TEXT,
    reply_to_message_id INTEGER,
    reply_to_is_bot INTEGER,
    door TEXT,
    batch_id TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    meta TEXT NOT NULL DEFAULT '{}',
    purge_after REAL NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_intake_events_update
    ON intake_events(update_id) WHERE update_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_intake_events_message
    ON intake_events(chat_id, message_id, kind)
    WHERE update_id IS NULL AND kind IN ('text', 'photo');
CREATE INDEX IF NOT EXISTS idx_intake_events_broker_status_received
    ON intake_events(broker_id, status, received_at);
CREATE INDEX IF NOT EXISTS idx_intake_events_batch ON intake_events(batch_id);
CREATE INDEX IF NOT EXISTS idx_intake_events_purge ON intake_events(purge_after);

CREATE TABLE IF NOT EXISTS intake_batches (
    id TEXT PRIMARY KEY,
    broker_id INTEGER NOT NULL,
    opened_at REAL NOT NULL,
    closed_at REAL,
    snapshot TEXT,
    legacy_effects TEXT,
    shadow_decision TEXT,
    verdict TEXT,
    diff_class TEXT,
    purge_after REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_intake_batches_broker_closed
    ON intake_batches(broker_id, closed_at);
CREATE INDEX IF NOT EXISTS idx_intake_batches_verdict ON intake_batches(verdict);
CREATE INDEX IF NOT EXISTS idx_intake_batches_purge ON intake_batches(purge_after);

CREATE TABLE IF NOT EXISTS paste_drafts (
    id                    TEXT PRIMARY KEY,
    broker_id             INTEGER NOT NULL REFERENCES brokers(user_id),
    chat_id               INTEGER NOT NULL,
    raw_text              TEXT NOT NULL DEFAULT '',
    photo_file_ids        TEXT NOT NULL DEFAULT '[]',
    source                TEXT NOT NULL DEFAULT 'text',
    forward_source        TEXT,
    reply_to_message_id   INTEGER,
    duplicate_of          TEXT,
    created_at            REAL NOT NULL,
    expires_at            REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_paste_drafts_broker_expiry
    ON paste_drafts(broker_id, expires_at, created_at);

-- GROUPPACK (29/11): groups the bot was added to by a registered broker, and the one-time "one group is enough" advice
CREATE TABLE IF NOT EXISTS group_memberships (
    chat_id    INTEGER PRIMARY KEY,
    broker_id  INTEGER NOT NULL,
    title      TEXT,
    added_at   REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_group_memberships_broker ON group_memberships(broker_id);
CREATE TABLE IF NOT EXISTS group_post_seen (
    broker_id  INTEGER NOT NULL,
    hash       TEXT NOT NULL,
    group_id   INTEGER NOT NULL,
    seen_at    REAL NOT NULL,
    title      TEXT,
    confirmed  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (broker_id, hash, group_id)
);
CREATE TABLE IF NOT EXISTS group_listing_origin (
    listing_id TEXT PRIMARY KEY,
    title      TEXT,
    group_id   INTEGER,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS group_advice_sent (
    broker_id  INTEGER PRIMARY KEY,
    sent_at    REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS listing_duplicate_holds (
    token        TEXT PRIMARY KEY,
    broker_id    INTEGER NOT NULL REFERENCES brokers(user_id),
    draft_id     TEXT NOT NULL,
    held_kind    TEXT NOT NULL,
    old_ids      TEXT NOT NULL DEFAULT '[]',
    status       TEXT NOT NULL DEFAULT 'open',
    reminded     INTEGER NOT NULL DEFAULT 0,
    chat_id      INTEGER,
    created_at   REAL NOT NULL,
    updated_at   REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_duplicate_holds_broker_status
    ON listing_duplicate_holds(broker_id, status, created_at);

CREATE TABLE IF NOT EXISTS paste_photo_holds (
    id             TEXT PRIMARY KEY,
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    photo_file_ids TEXT NOT NULL DEFAULT '[]',
    created_at     REAL NOT NULL,
    expires_at     REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_paste_photo_holds_broker_expiry
    ON paste_photo_holds(broker_id, expires_at);

CREATE TABLE IF NOT EXISTS album_listing_links (
    broker_id       INTEGER NOT NULL,
    media_group_id  TEXT NOT NULL,
    listing_id      TEXT NOT NULL,
    materialized_at REAL NOT NULL,
    PRIMARY KEY (broker_id, media_group_id)
);

CREATE TABLE IF NOT EXISTS summary_card_listing_links (
    broker_id  INTEGER NOT NULL,
    chat_id    INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    listing_id TEXT NOT NULL,
    linked_at  REAL NOT NULL,
    PRIMARY KEY (broker_id, chat_id, message_id)
);

CREATE TABLE IF NOT EXISTS clients (
    id              TEXT PRIMARY KEY,
    broker_id       INTEGER NOT NULL REFERENCES brokers(user_id),
    name            TEXT,
    phone           TEXT,
    budget_min      REAL,
    budget_max      REAL,
    bedrooms        REAL,
    district        TEXT,
    ward            TEXT,
    property_type   TEXT,
    accepted_bedrooms TEXT NOT NULL DEFAULT '[]',
    accepted_areas TEXT NOT NULL DEFAULT '[]',
    excluded_areas TEXT NOT NULL DEFAULT '[]',
    requirements_raw TEXT NOT NULL DEFAULT '',
    status          TEXT NOT NULL DEFAULT 'new',
    urgency         TEXT NOT NULL DEFAULT 'normal',
    notes           TEXT NOT NULL DEFAULT '',
    viewed_listings TEXT NOT NULL DEFAULT '[]',
    sent_listings   TEXT NOT NULL DEFAULT '[]',
    client_choice   TEXT NOT NULL DEFAULT '',
    move_in_date    TEXT,
    pets            TEXT,
    lease_months    INTEGER,
    budget_approx   INTEGER NOT NULL DEFAULT 0,
    gender          TEXT,
    language        TEXT,
    want_amenities  TEXT NOT NULL DEFAULT '[]',
    want_views      TEXT NOT NULL DEFAULT '[]',
    want_lease_type TEXT,
    needs_foreigner_ok INTEGER NOT NULL DEFAULT 0,
    needs_ev        INTEGER NOT NULL DEFAULT 0,
    contacts        TEXT NOT NULL DEFAULT '[]',
    preferred_buildings TEXT NOT NULL DEFAULT '[]',
    created_at      REAL NOT NULL,
    updated_at      REAL NOT NULL,
    last_contact_at REAL
);
CREATE INDEX IF NOT EXISTS idx_clients_broker ON clients(broker_id);
CREATE INDEX IF NOT EXISTS idx_clients_status ON clients(status);

CREATE TABLE IF NOT EXISTS viewings (
    id          TEXT PRIMARY KEY,
    broker_id   INTEGER NOT NULL REFERENCES brokers(user_id),
    client_id   TEXT,
    client_name TEXT NOT NULL DEFAULT '',
    listing_id  TEXT,
    listing_ids TEXT NOT NULL DEFAULT '[]',
    scheduled_at REAL NOT NULL,
    status      TEXT NOT NULL DEFAULT 'scheduled',
    notes       TEXT NOT NULL DEFAULT '',
    feedback    TEXT NOT NULL DEFAULT '',
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_viewings_broker ON viewings(broker_id);
CREATE INDEX IF NOT EXISTS idx_viewings_sched ON viewings(scheduled_at);
-- covers list_viewings(upcoming): broker + status + scheduled_at range, ordered
CREATE INDEX IF NOT EXISTS idx_viewings_broker_status_sched
    ON viewings(broker_id, status, scheduled_at);
-- covers client_viewings(): WHERE client_id = ?
CREATE INDEX IF NOT EXISTS idx_viewings_client ON viewings(client_id);

CREATE TABLE IF NOT EXISTS deals (
    id             TEXT PRIMARY KEY,
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    client_id      TEXT,
    client_name    TEXT NOT NULL DEFAULT '',
    listing_id     TEXT,
    commission_vnd REAL,
    paid           INTEGER NOT NULL DEFAULT 0,
    bill_sent_at   REAL,
    received_at    REAL,
    closed_at      REAL NOT NULL,
    notes          TEXT NOT NULL DEFAULT '',
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_deals_broker ON deals(broker_id);
CREATE INDEX IF NOT EXISTS idx_deals_closed ON deals(closed_at);
-- covers list_deals(): broker + closed_at range, ORDER BY closed_at DESC
CREATE INDEX IF NOT EXISTS idx_deals_broker_closed ON deals(broker_id, closed_at);

CREATE TABLE IF NOT EXISTS write_keys (
    broker_id INTEGER NOT NULL, key TEXT NOT NULL, route TEXT NOT NULL,
    body_hash TEXT NOT NULL, status_code INTEGER, response TEXT,
    created_at REAL NOT NULL, PRIMARY KEY (broker_id, key)
);

CREATE TABLE IF NOT EXISTS templates (
    id         TEXT PRIMARY KEY,
    broker_id  INTEGER NOT NULL REFERENCES brokers(user_id),
    name       TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_templates_broker ON templates(broker_id);

CREATE TABLE IF NOT EXISTS match_requests (
    id                  TEXT PRIMARY KEY,
    broker_id           INTEGER NOT NULL REFERENCES brokers(user_id),
    client_id           TEXT NOT NULL REFERENCES clients(id),
    requirements_summary TEXT NOT NULL DEFAULT '',
    urgency             TEXT NOT NULL DEFAULT 'normal',
    status              TEXT NOT NULL DEFAULT 'open',
    closed_reason       TEXT,
    group_message_id    INTEGER,
    responses_seen_at   REAL,
    created_at          REAL NOT NULL,
    updated_at          REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mreq_broker ON match_requests(broker_id);
CREATE INDEX IF NOT EXISTS idx_mreq_status ON match_requests(status);
CREATE INDEX IF NOT EXISTS idx_mreq_groupmsg ON match_requests(group_message_id);
-- covers open_request_for_client(): broker + client + status
CREATE INDEX IF NOT EXISTS idx_mreq_broker_client_status
    ON match_requests(broker_id, client_id, status);

CREATE TABLE IF NOT EXISTS match_responses (
    id                  TEXT PRIMARY KEY,
    request_id          TEXT NOT NULL REFERENCES match_requests(id),
    responder_broker_id INTEGER NOT NULL,
    responder_username  TEXT,
    listing_id          TEXT,
    listing_ids         TEXT NOT NULL DEFAULT '[]',
    match_scores        TEXT NOT NULL DEFAULT '{}',
    messages            TEXT NOT NULL DEFAULT '[]',
    requester_consent   INTEGER NOT NULL DEFAULT 0,
    responder_consent   INTEGER NOT NULL DEFAULT 0,
    created_at          REAL NOT NULL,
    updated_at          REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mresp_request ON match_responses(request_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_mresp_unique
    ON match_responses(request_id, responder_broker_id);

CREATE TABLE IF NOT EXISTS pending_checklist (
    id        TEXT PRIMARY KEY,
    broker_id INTEGER NOT NULL REFERENCES brokers(user_id),
    kind      TEXT NOT NULL,
    ref_id    TEXT NOT NULL,
    label     TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pcl_broker ON pending_checklist(broker_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_pcl_unique
    ON pending_checklist(broker_id, kind, ref_id);

CREATE TABLE IF NOT EXISTS premium_requests (
    id             TEXT PRIMARY KEY,
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    tier_requested TEXT NOT NULL DEFAULT 'pro',
    status         TEXT NOT NULL DEFAULT 'pending',
    created_at     REAL NOT NULL,
    updated_at     REAL NOT NULL,
    decided_at     REAL
);
CREATE INDEX IF NOT EXISTS idx_premreq_broker ON premium_requests(broker_id);
CREATE INDEX IF NOT EXISTS idx_premreq_status ON premium_requests(status);
-- covers get_pending_premium_request(): broker + pending status
CREATE INDEX IF NOT EXISTS idx_premreq_broker_status
    ON premium_requests(broker_id, status);

-- anti-spam: escalating strike system (fully automatic, no admin involvement)
CREATE TABLE IF NOT EXISTS spam_strikes (
    broker_id    INTEGER PRIMARY KEY,
    strikes      INTEGER NOT NULL DEFAULT 0,
    last_strike_at REAL,
    muted_until  REAL NOT NULL DEFAULT 0,
    banned       INTEGER NOT NULL DEFAULT 0,
    created_at   REAL NOT NULL,
    updated_at   REAL NOT NULL
);

-- granular spam events for "3x in 1h" counting (spam_content, duplicate)
CREATE TABLE IF NOT EXISTS spam_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    broker_id  INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_spamev_broker_time
    ON spam_events(broker_id, created_at);
CREATE TABLE IF NOT EXISTS trial_usage (
    broker_id  INTEGER NOT NULL,
    feature    TEXT NOT NULL,
    used_count INTEGER NOT NULL DEFAULT 0,
    updated_at REAL NOT NULL,
    PRIMARY KEY (broker_id, feature)
);

-- shareable listing pages: broker creates a public link (/s/<token>) to
-- send curated listings to a client via any channel (Zalo/SMS/...).
-- 30-day expiry; view_count + share_bookings track engagement.
CREATE TABLE IF NOT EXISTS share_pages (
    token       TEXT PRIMARY KEY,
    broker_id   INTEGER NOT NULL REFERENCES brokers(user_id),
    client_id   TEXT,
    listing_ids TEXT NOT NULL DEFAULT '[]',
    title       TEXT NOT NULL DEFAULT '',
    created_at  REAL NOT NULL,
    expires_at  REAL NOT NULL,
    cancelled_at REAL,
    lang        TEXT NOT NULL DEFAULT 'vi',
    prepared_at REAL,
    sent_confirmed_at REAL,
    view_count  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_sharepages_broker ON share_pages(broker_id);

-- viewing requests submitted from a public share page (no auth).
-- Surfaced to the broker via GET /api/shares.
CREATE TABLE IF NOT EXISTS share_bookings (
    id             TEXT PRIMARY KEY,
    token          TEXT NOT NULL REFERENCES share_pages(token),
    broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
    listing_id     TEXT,
    name           TEXT NOT NULL DEFAULT '',
    phone          TEXT NOT NULL DEFAULT '',
    preferred_date TEXT NOT NULL DEFAULT '',
    note           TEXT NOT NULL DEFAULT '',
    status         TEXT NOT NULL DEFAULT 'new',
    created_at     REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sharebookings_token ON share_bookings(token);
CREATE INDEX IF NOT EXISTS idx_sharebookings_broker ON share_bookings(broker_id);

CREATE TABLE IF NOT EXISTS share_booking_locks (
    lock_key  TEXT PRIMARY KEY,
    owner     TEXT NOT NULL,
    locked_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS reminder_log (
    kind TEXT NOT NULL,
    ref_id TEXT NOT NULL,
    window_key TEXT NOT NULL,
    broker_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    transient_attempts INTEGER NOT NULL DEFAULT 0,
    next_try_at REAL NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    sent_at REAL,
    UNIQUE (kind, ref_id, window_key)
);
CREATE INDEX IF NOT EXISTS idx_reminder_log_broker_kind_sent
    ON reminder_log(broker_id, kind, sent_at);
CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at REAL NOT NULL,
    updated_by INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS settings_audit (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    key        TEXT NOT NULL,
    old_value  TEXT,
    new_value  TEXT,
    old_source TEXT NOT NULL,
    actor_id   INTEGER NOT NULL,
    source     TEXT NOT NULL,
    at         REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_settings_audit_at ON settings_audit(at);
"""


# CONCUR2 07/11: opening a connection costs ~2.9 ms here because SQLite reads
# the whole schema (264 triggers) on the first statement; a reused connection
# answers in ~0.22 ms. With 100 brokers at once the bot opened 6,589
# connections and spent ~22 s of an 80 s run inside SQLite on its one thread.
# The bot (not tests, not the web app) turns this pool on in bot.main().
_POOL = threading.local()
_POOL_ON = False
POOL_MAX_PER_THREAD = 4


_POOL_SYNC_NORMAL = False


def enable_connection_pool(on=True, wal=False):
    """Reuse connections in this process (bot only). Off drains the pool.

    CONCFIX 10/11: wal=True (bot.main only) switches config.DB_PATH to WAL once
    (the mode lives in the file) and makes every NEW pooled connection use
    synchronous=NORMAL. Measured with 100 brokers: loop stall 0.85 s -> 0,
    one commit 1.9 ms -> 0.014 ms. NORMAL in WAL can lose the last few
    transactions on power loss / OS crash (never corrupts); a bot crash loses
    nothing. Tests and the web app do not pass wal, so they stay as before.

    SQLITEBLOCK 12/11: pooled WAL connections also get wal_autocheckpoint=0 and
    journal_size_limit=64 MiB. Measured (disk under load): 15 of 16 loop stalls
    > 100 ms coincided with SQLite's automatic checkpoint inside a commit
    (p50 145 ms, max 193-682 ms). checkpoint_wal() now runs from a bot job in a
    thread (PASSIVE, TRUNCATE only above the cap)."""
    global _POOL_ON, _POOL_SYNC_NORMAL
    _POOL_ON = bool(on)
    _POOL_SYNC_NORMAL = bool(on and wal)
    if _POOL_SYNC_NORMAL:
        c = sqlite3.connect(config.DB_PATH)
        try:
            c.execute("PRAGMA journal_mode=WAL")
        finally:
            c.close()
    if not _POOL_ON:
        for conn in [c for free in getattr(_POOL, "free", {}).values() for c in free]:
            try:
                conn.close()
            except sqlite3.Error:
                pass
        _POOL.free = {}


def _pooling():
    return _POOL_ON or getattr(_POOL, "scope", 0) > 0


@contextlib.contextmanager
def reuse_connections():
    """HUBPERF 15/11: the same pool as the bot, for this thread only, while the block runs (one web request).

    Every connect() inside borrows a pooled connection (close() gives it back after a rollback of uncommitted work, as
    close did); at the end of the outermost block this thread's idle connections are closed again, unless the
    process-wide pool is on. Measured: GET /api/renter/me opened 56 connections per call."""
    _POOL.scope = getattr(_POOL, "scope", 0) + 1
    try:
        yield
    finally:
        _POOL.scope -= 1
        if not _POOL.scope and not _POOL_ON:
            for conn in [c for free in getattr(_POOL, "free", {}).values() for c in free]:
                try:
                    conn.close()
                except sqlite3.Error:
                    pass
            _POOL.free = {}


WAL_CAP_BYTES = 64 * 1024 * 1024


def checkpoint_wal(path=None, passes=5, cap_bytes=WAL_CAP_BYTES):
    """SQLITEBLOCK: checkpoint on a private connection (call from a thread).

    PASSIVE up to `passes` times (stop when everything is copied, short pause
    so a writer can restart the WAL). Only if the -wal file is still above
    cap_bytes: one TRUNCATE. Returns a dict of what happened."""
    import os
    path = path or config.DB_PATH
    t0 = time.perf_counter()
    res = {"busy": 0, "log": 0, "checkpointed": 0, "passes": 0, "ms": 0,
           "wal_bytes": 0, "truncated": False}
    conn = sqlite3.connect(path, timeout=5)
    try:
        for i in range(max(1, passes)):
            busy, lg, ck = conn.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()
            res.update(busy=busy, log=lg, checkpointed=ck, passes=i + 1)
            if lg == ck:
                break
            time.sleep(0.05)
        try:
            res["wal_bytes"] = os.path.getsize(path + "-wal")
        except OSError:
            res["wal_bytes"] = 0
        if res["wal_bytes"] > cap_bytes:
            busy, lg, ck = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            res.update(busy=busy, log=lg, checkpointed=ck, truncated=True)
            try:
                res["wal_bytes"] = os.path.getsize(path + "-wal")
            except OSError:
                res["wal_bytes"] = 0
    finally:
        conn.close()
        res["ms"] = int((time.perf_counter() - t0) * 1000)
    return res


def _free_list(path):
    free = getattr(_POOL, "free", None)
    if free is None:
        free = _POOL.free = {}
    return free.setdefault(path, [])


def _release(path, conn):
    try:
        if conn.in_transaction:
            conn.rollback()          # what close() did to uncommitted work
        conn.row_factory = sqlite3.Row
        # db/match._immediate sets isolation_level=None on the borrowed
        # connection; give the next borrower the default back.
        conn.isolation_level = ""
    except sqlite3.Error:
        conn.close()
        return
    free = _free_list(path)
    if _pooling() and len(free) < POOL_MAX_PER_THREAD:
        free.append(conn)
    else:
        conn.close()


class _Lease:
    """One borrow of a pooled connection; behaves like the connection.

    close() gives the connection back once (a second close is a no-op), and
    after close the lease refuses use like a closed connection does. A lease
    dropped without close() gives the connection back when it is collected.
    """
    __slots__ = ("_conn", "_path")

    def __init__(self, conn, path):
        object.__setattr__(self, "_conn", conn)
        object.__setattr__(self, "_path", path)

    def _live(self):
        conn = self._conn
        if conn is None:
            raise sqlite3.ProgrammingError("Cannot operate on a closed database.")
        return conn

    def __getattr__(self, name):
        return getattr(self._live(), name)

    def __setattr__(self, name, value):
        setattr(self._live(), name, value)

    def __enter__(self):
        self._live().__enter__()
        return self

    def __exit__(self, *exc):
        return self._live().__exit__(*exc)

    def close(self):
        conn = self._conn
        if conn is None:
            return
        object.__setattr__(self, "_conn", None)
        _release(self._path, conn)

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass


def connect(path=None):
    path = path or config.DB_PATH
    if _pooling():
        free = _free_list(path)
        if free:
            conn = free.pop()
        else:
            conn = sqlite3.connect(path)
            if _POOL_SYNC_NORMAL:
                conn.execute("PRAGMA synchronous=NORMAL")
                # SQLITEBLOCK: no checkpoint inside a commit on the loop thread;
                # checkpoint_wal (bot job, own thread) does it. Cap the -wal file.
                conn.execute("PRAGMA wal_autocheckpoint=0")
                conn.execute("PRAGMA journal_size_limit=%d" % WAL_CAP_BYTES)
        conn.row_factory = sqlite3.Row
        return _Lease(conn, path)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(path=None):
    with closing(connect(path)) as conn:
        conn.executescript(SCHEMA)
        _migrate_brokers(conn)
        _migrate_clients(conn)
        _migrate_deals_received_at(conn)
        _migrate_feeblock_debt_state(conn)
        _migrate_listings_private_note(conn)
        _migrate_listings_description_source(conn)
        _migrate_desc_ai_calls(conn)
        _migrate_viewings(conn)
        _migrate_match_requests(conn)
        _migrate_match_responses(conn)
        _migrate_listings_duplicate_of(conn)
        from .paste_drafts import _migrate_paste_drafts
        _migrate_paste_drafts(conn)
        from .paste_drafts import _migrate_photo_holds
        _migrate_photo_holds(conn)
        from .listing_dupupdate import _migrate_duplicate_holds
        _migrate_duplicate_holds(conn)
        from .album_links import _migrate_album_listing_links
        _migrate_album_listing_links(conn)
        from .pending_albums import _migrate_pending_album_photos
        _migrate_pending_album_photos(conn)
        from .consent import migrate as _migrate_broker_consent
        _migrate_broker_consent(conn)       # FEEVERSION 06/12: fee columns on broker_consent
        from .terms_sync import migrate as _migrate_terms_sync
        _migrate_terms_sync(conn)           # TERMSYNC 08/12: pending/effective columns on fee_terms_versions
        _migrate_updated_at(conn)
        _migrate_deals_paid(conn)
        _migrate_deal_edit(conn)
        _migrate_deal_terms(conn)
        _migrate_listings_content_hash(conn)
        _migrate_listings_saved_post(conn)
        _migrate_listings_saved_post_meta(conn)
        _migrate_listings_photos(conn)
        _migrate_listings_photo_urls(conn)
        _migrate_listings_photo_hashes(conn)
        _migrate_listings_photo_phashes(conn)
        _migrate_web_photo_hashes(conn)
        _migrate_trial_usage(conn)
        _migrate_share_pages(conn)
        from . import viewing_listings
        viewing_listings.migrate(conn)      # BOOKALL 08/12: per-home state inside a viewing + viewings.confirmed_at
        _migrate_outbox(conn)
        from . import bridge, group_notice
        bridge.migrate(conn)
        group_notice.migrate(conn)
        from core import choice_lock
        choice_lock.migrate(conn)
        from . import listing_defaults
        listing_defaults.migrate(conn)
        from .gate import _ensure_pilot_read_schema
        _ensure_pilot_read_schema(conn)
        _migrate_match_notifications(conn)
        _migrate_match_waitlist(conn)
        _migrate_match_slot_history(conn)
        _migrate_broker_notify_prefs(conn)
        _migrate_broker_post_settings(conn)
        _migrate_refresh_reputation(conn)
        _migrate_refresh_log(conn)
        _migrate_listing_reports(conn)
        _migrate_referrals(conn)
        _migrate_listings_confirmed_at(conn)
        _migrate_listings_last_shared_at(conn)
        _migrate_listings_soft_signal_at(conn)
        _migrate_listings_public_updated_at(conn)
        _migrate_broker_last_seen_at(conn)
        from . import group_status          # ADMINBROKERS round 3
        group_status.migrate(conn)
        from . import bot_lang_misses       # BOTLANG 10/12
        bot_lang_misses.migrate(conn)
        _migrate_broker_area_code(conn)
        _migrate_broker_ui_lang(conn)       # BOTLANG 09/12
        _migrate_area_levels(conn)
        _migrate_city(conn)
        _migrate_broker_notify_web(conn)
        from .stale_review import _migrate_stale_review
        _migrate_stale_review(conn)
        from .kho_review import _migrate_kho_review
        _migrate_kho_review(conn)
        from . import kho_age, kho_metrics      # KHOREVIEW2 L2 / L3 tables
        kho_age.migrate(conn)
        kho_metrics.migrate(conn)
        from . import kho_sources
        kho_sources.migrate(conn)
        from . import softreq
        softreq.migrate(conn)       # SOFTREQ: listing_softreq + clients.soft_keys
        from . import rate_limit
        rate_limit.migrate(conn)    # SIPLIMIT: rate_hits (public-page per-IP limits)
        _migrate_client_source(conn)  # VIEWINGTIME 1b: clients.source + source_listing_id
        from . import broker_page
        broker_page.migrate(conn)     # BROKER-KHO: trang /m/<tên>
        from . import read_counts
        read_counts.migrate(conn)   # READMETER 06/12: reads per account per UTC hour
        from . import namebar
        namebar.migrate(conn)       # NAMEBAR 11/12: successful named-photo downloads
        from . import pending_asks
        pending_asks.migrate(conn)  # PENDSKIP: questions waiting for the broker's answer
        from . import pilot_bugs
        pilot_bugs.migrate(conn)    # PILOTBUG: reports, feedback, group drafts
        from . import support
        support.migrate(conn)       # HOTRO 07/12: phiếu hỗ trợ (sau pilot_bugs: chép Báo lỗi sang phiếu)
        from . import sponsor_credit
        sponsor_credit.migrate(conn)
        from . import listing_history
        listing_history.migrate(conn)   # LISTINGHIST: after every tg_listings column exists
        from . import availability
        availability.migrate(conn)      # AVAIL L1-L3: catalogue freshness, marks, share mode and asks
        # last: needs every column above to exist
        _migrate_type_triggers(conn)
        conn.commit()
        conn.close()


def _migrate_updated_at(conn):
    """Add updated_at to tables that lacked it + backfill from created_at.

    Idempotent: skips columns/indexes that already exist. tg_events is
    deliberately excluded (append-only audit log — see SCHEMA note).
    Also creates the composite indexes added in the 2026-10-16 optimization
    pass for pre-existing DBs (fresh DBs get them from SCHEMA).
    """
    tables = ("brokers", "viewings", "deals", "templates",
              "match_responses", "pending_checklist", "premium_requests")
    for t in tables:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({t})")}
        if "updated_at" not in cols:
            conn.execute(
                f"ALTER TABLE {t} ADD COLUMN updated_at REAL NOT NULL DEFAULT 0"
            )
        # backfill anything still unset (0 from the default, or NULL)
        conn.execute(
            f"UPDATE {t} SET updated_at = created_at"
            " WHERE updated_at IS NULL OR updated_at = 0"
        )
    new_indexes = [
        ("idx_listings_broker_status_created",
         "CREATE INDEX IF NOT EXISTS idx_listings_broker_status_created"
         " ON tg_listings(broker_id, status, created_at)"),
        ("idx_viewings_broker_status_sched",
         "CREATE INDEX IF NOT EXISTS idx_viewings_broker_status_sched"
         " ON viewings(broker_id, status, scheduled_at)"),
        ("idx_viewings_client",
         "CREATE INDEX IF NOT EXISTS idx_viewings_client"
         " ON viewings(client_id)"),
        ("idx_deals_broker_closed",
         "CREATE INDEX IF NOT EXISTS idx_deals_broker_closed"
         " ON deals(broker_id, closed_at)"),
        ("idx_mreq_broker_client_status",
         "CREATE INDEX IF NOT EXISTS idx_mreq_broker_client_status"
         " ON match_requests(broker_id, client_id, status)"),
        ("idx_premreq_broker_status",
         "CREATE INDEX IF NOT EXISTS idx_premreq_broker_status"
         " ON premium_requests(broker_id, status)"),
    ]
    for _name, sql in new_indexes:
        conn.execute(sql)


def _migrate_client_source(conn):
    """VIEWINGTIME 1b: where a client came from. Written once at creation, never overwritten.

    Old clients (NULL): share_booking when a share_bookings row points (viewing_id -> viewings.client_id)
    at them, with the earliest booking's home as source_listing_id; otherwise 'unknown' (never guessed 'manual').
    Idempotent: only rows with source IS NULL are touched.
    """
    cols = {r[1] for r in conn.execute("PRAGMA table_info(clients)")}
    if not cols:
        return
    if "source" not in cols:
        conn.execute("ALTER TABLE clients ADD COLUMN source TEXT")
    if "source_listing_id" not in cols:
        conn.execute("ALTER TABLE clients ADD COLUMN source_listing_id TEXT")
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "share_bookings" in tables and "viewings" in tables:
        booking_cols = {r[1] for r in conn.execute("PRAGMA table_info(share_bookings)")}
        if "viewing_id" in booking_cols:
            conn.execute(
                "UPDATE clients SET source='share_booking', source_listing_id=("
                " SELECT b.listing_id FROM share_bookings b JOIN viewings v ON v.id=b.viewing_id"
                " WHERE v.client_id=clients.id ORDER BY b.created_at ASC LIMIT 1)"
                " WHERE source IS NULL AND EXISTS ("
                " SELECT 1 FROM share_bookings b JOIN viewings v ON v.id=b.viewing_id"
                " WHERE v.client_id=clients.id)")
    conn.execute("UPDATE clients SET source='unknown' WHERE source IS NULL")


def _migrate_clients(conn):
    """Add urgency + last_contact_at columns to clients (no data loss)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(clients)")}
    if "urgency" not in cols:
        conn.execute(
            "ALTER TABLE clients ADD COLUMN urgency TEXT NOT NULL DEFAULT 'normal'"
        )
    if "last_contact_at" not in cols:
        conn.execute("ALTER TABLE clients ADD COLUMN last_contact_at REAL")
    if "noshow_at" not in cols:
        conn.execute("ALTER TABLE clients ADD COLUMN noshow_at REAL")
    if "sent_listings" not in cols:
        conn.execute(
            "ALTER TABLE clients ADD COLUMN sent_listings"
            " TEXT NOT NULL DEFAULT '[]'"
        )
    if "client_choice" not in cols:
        conn.execute(
            "ALTER TABLE clients ADD COLUMN client_choice"
            " TEXT NOT NULL DEFAULT ''"
        )
    if "language" not in cols:
        conn.execute("ALTER TABLE clients ADD COLUMN language TEXT")
    if "phone_hidden" not in cols:
        # UX-FIX Q1-B: a client made from a /s/ booking hides the number until the broker confirms
        conn.execute("ALTER TABLE clients ADD COLUMN phone_hidden INTEGER NOT NULL DEFAULT 0")
    for col, ddl in (("move_in_date", "TEXT"), ("pets", "TEXT"),
                     ("lease_months", "INTEGER"),
                     ("budget_approx", "INTEGER NOT NULL DEFAULT 0"),
                     ("gender", "TEXT"),
                     ("want_amenities", "TEXT NOT NULL DEFAULT '[]'"),
                     ("want_views", "TEXT NOT NULL DEFAULT '[]'"),
                     ("want_lease_type", "TEXT"),
                     ("needs_foreigner_ok", "INTEGER NOT NULL DEFAULT 0"),
                     ("needs_ev", "INTEGER NOT NULL DEFAULT 0")):
        if col not in cols:
            conn.execute(f"ALTER TABLE clients ADD COLUMN {col} {ddl}")
    # CLIENTREAD2 (Khanh 28/11): other contacts (Telegram, Zalo...) and preferred buildings, as JSON lists
    for col in ("accepted_bedrooms", "accepted_areas", "excluded_areas", "contacts", "preferred_buildings"):
        if col not in cols:
            conn.execute(f"ALTER TABLE clients ADD COLUMN {col} TEXT NOT NULL DEFAULT '[]'")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_clients_urgency ON clients(urgency)"
    )


def _migrate_area_levels(conn):
    """Add client ward and fill only absent area levels in old rows.

    Listings keep area in their parsed JSON, clients need a real column.  The
    migration deliberately never changes an existing district or ward: a
    broker-entered value wins over inference.  Running init_db again is a
    no-op after the missing counterpart has been populated.
    """
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(clients)")}
    if "ward" not in cols:
        conn.execute("ALTER TABLE clients ADD COLUMN ward TEXT")
    from geo import locations
    client_updates = listing_updates = 0
    for row in conn.execute("SELECT id, district, ward FROM clients"):
        if row["ward"]:
            continue
        levels = locations.area_levels(row["district"])
        if levels.get("ward"):
            conn.execute("UPDATE clients SET ward = ? WHERE id = ? AND (ward IS NULL OR ward = '')",
                         (levels["ward"], row["id"]))
            client_updates += 1
    for row in conn.execute("SELECT id, parsed FROM tg_listings"):
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except (TypeError, ValueError):
            continue
        if parsed.get("ward"):
            continue
        levels = locations.area_levels(parsed.get("district"))
        if levels.get("ward"):
            parsed["ward"] = levels["ward"]
            from . import listing_history
            listing_history.stamp(conn, "system")     # LISTINGHIST: schema migration
            conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?",
                         (json.dumps(parsed, ensure_ascii=False), row["id"]))
            listing_history.clear(conn)
            listing_updates += 1
    if client_updates or listing_updates:
        log.info("area-level backfill: clients=%d listings=%d", client_updates, listing_updates)


def _migrate_city(conn):
    """Add city ownership columns without changing existing row values."""
    for table, column, ddl in CITY_COLUMNS:
        cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        if cols and column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def broker_default_city(conn, broker_id):
    """Return a broker's registered default, including for legacy callers."""
    from geo.cities import DEFAULT_CITY
    row = conn.execute("SELECT default_city FROM brokers WHERE user_id = ?",
                       (broker_id,)).fetchone()
    return (row["default_city"] if row and row["default_city"] else DEFAULT_CITY)


def _migrate_viewings(conn):
    """Add listing_ids + feedback to viewings on pre-existing DBs."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(viewings)")}
    if "listing_ids" not in cols:
        conn.execute(
            "ALTER TABLE viewings ADD COLUMN listing_ids"
            " TEXT NOT NULL DEFAULT '[]'"
        )
    if "feedback" not in cols:
        conn.execute(
            "ALTER TABLE viewings ADD COLUMN feedback TEXT NOT NULL DEFAULT ''"
        )
    if "preferred_band" not in cols:
        conn.execute("ALTER TABLE viewings ADD COLUMN preferred_band TEXT")


def _migrate_brokers(conn):
    """Add contact + tier columns to brokers on pre-existing DBs (no data loss)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(brokers)")}
    for col in ("name", "zalo", "facebook", "pronoun"):
        if col not in cols:
            conn.execute(f"ALTER TABLE brokers ADD COLUMN {col} TEXT")
    # V3-API5 (23/11/2026): work areas (JSON) and a short bio, NULL on old rows.
    for col in ("work_areas", "bio", "contact_channels"):
        if col not in cols:
            conn.execute(f"ALTER TABLE brokers ADD COLUMN {col} TEXT")
    if "tier" not in cols:
        conn.execute(
            "ALTER TABLE brokers ADD COLUMN tier TEXT NOT NULL DEFAULT 'free'"
        )
    if "tier_expires_at" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN tier_expires_at REAL")
    if "trial_ends_at" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN trial_ends_at REAL")
    if "listing_limit" not in cols:
        conn.execute(
            "ALTER TABLE brokers ADD COLUMN listing_limit INTEGER NOT NULL"
            " DEFAULT 20"
        )
    # contextual hints (2026-10-16): track which first-time feature hints
    # the broker has already seen, so we only show each once.
    if "seen_hints" not in cols:
        conn.execute(
            "ALTER TABLE brokers ADD COLUMN seen_hints TEXT NOT NULL"
            " DEFAULT '[]'"
        )
    # cross-broker match analytics (2026-10-16)
    for col, ddl in (
        ("match_requests_sent", "INTEGER NOT NULL DEFAULT 0"),
        ("match_responses_received", "INTEGER NOT NULL DEFAULT 0"),
        ("match_contacts_unlocked", "INTEGER NOT NULL DEFAULT 0"),
        ("last_match_at", "REAL"),
    ):
        if col not in cols:
            conn.execute(f"ALTER TABLE brokers ADD COLUMN {col} {ddl}")


def _migrate_match_requests(conn):
    """Add closed_reason + responses_seen_at + expires_at to match_requests (no data loss)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(match_requests)")}
    if "closed_reason" not in cols:
        conn.execute("ALTER TABLE match_requests ADD COLUMN closed_reason TEXT")
    if "responses_seen_at" not in cols:
        conn.execute("ALTER TABLE match_requests ADD COLUMN responses_seen_at REAL")
    if "expires_at" not in cols:
        conn.execute("ALTER TABLE match_requests ADD COLUMN expires_at REAL")
    for col, ddl in (
        ("requirements_snapshot", "TEXT"),
        ("change_count", "INTEGER NOT NULL DEFAULT 0"),
        ("pending_sync", "INTEGER NOT NULL DEFAULT 0"),
        ("last_change_at", "REAL"),
        ("closed_at", "REAL"),
        ("close_notified_at", "REAL"),
        ("pending_urgency", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if col not in cols:
            conn.execute(f"ALTER TABLE match_requests ADD COLUMN {col} {ddl}")


def _migrate_match_responses(conn):
    """Add listing_ids/match_scores to match_responses (no data loss)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(match_responses)")}
    if "listing_ids" not in cols:
        conn.execute(
            "ALTER TABLE match_responses"
            " ADD COLUMN listing_ids TEXT NOT NULL DEFAULT '[]'"
        )
    if "match_scores" not in cols:
        conn.execute(
            "ALTER TABLE match_responses"
            " ADD COLUMN match_scores TEXT NOT NULL DEFAULT '{}'"
        )
    # mutual-consent flags for anonymous-until-consent relay (2026-10-16)
    for col in ("requester_consent", "responder_consent"):
        if col not in cols:
            conn.execute(
                f"ALTER TABLE match_responses ADD COLUMN {col}"
                " INTEGER NOT NULL DEFAULT 0"
            )
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(match_responses)")}
    if "slot_expires_at" not in cols:
        conn.execute("ALTER TABLE match_responses ADD COLUMN slot_expires_at REAL")
    if "struck_listing_ids" not in cols:
        conn.execute("ALTER TABLE match_responses ADD COLUMN struck_listing_ids TEXT NOT NULL DEFAULT '[]'")
    if "decline_count" not in cols:
        conn.execute("ALTER TABLE match_responses ADD COLUMN decline_count INTEGER NOT NULL DEFAULT 0")
    # KHO 05/11: a proposal row created by the renter's own "Xin xem" on the stock page; it takes no lead-round
    # slot. Added only when missing, so a database that has it is never written here.
    if "renter_asked" not in cols:
        conn.execute("ALTER TABLE match_responses ADD COLUMN renter_asked INTEGER NOT NULL DEFAULT 0")
    # OFFERNEW 12/11: {listing_id: ts}, the moment each home joined this proposal row. Old rows keep '{}' and read
    # as the proposal created_at (no backfill, no data change).
    if "listing_added_at" not in cols:
        conn.execute("ALTER TABLE match_responses ADD COLUMN listing_added_at TEXT NOT NULL DEFAULT '{}'")


def _migrate_listings_duplicate_of(conn):
    """Add duplicate_of to tg_listings (nullable, no backfill needed)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "duplicate_of" not in cols:
        conn.execute(
            "ALTER TABLE tg_listings ADD COLUMN duplicate_of TEXT"
        )


def _migrate_deals_paid(conn):
    """Add paid flag to deals for công nợ tracking (2026-10-16).

    0 = chưa thanh toán (công nợ), 1 = đã thanh toán.
    """
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(deals)")}
    if "paid" not in cols:
        conn.execute(
            "ALTER TABLE deals ADD COLUMN paid INTEGER NOT NULL DEFAULT 0"
        )


def _migrate_deal_edit(conn):
    """Add the deal-edit lock and append-only audit table (2026-10-17)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(deals)")}
    if "bill_sent_at" not in cols:
        conn.execute("ALTER TABLE deals ADD COLUMN bill_sent_at REAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS deal_audit (
            id TEXT PRIMARY KEY,
            deal_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            field TEXT NOT NULL,
            old_value TEXT NOT NULL DEFAULT '',
            new_value TEXT NOT NULL DEFAULT '',
            fee_old INTEGER,
            fee_new INTEGER,
            fee_rate REAL NOT NULL,
            actor_id INTEGER NOT NULL,
            source TEXT NOT NULL,
            snapshot TEXT NOT NULL DEFAULT '{}',
            at REAL NOT NULL
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_deal_audit_at ON deal_audit(at DESC)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_deal_audit_broker_at "
        "ON deal_audit(broker_id, at DESC)"
    )


def _migrate_deal_terms(conn):
    """DEAL30 (owner 07/11): the deal's source and the fee terms frozen at creation, plus the outcome tables."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(deals)")}
    for col, ddl in (("source", "TEXT"), ("renter_request_id", "TEXT"), ("viewing_id", "TEXT"),
                     ("fee_rate", "REAL"), ("fee_vnd", "INTEGER"), ("fee_reason", "TEXT"),
                     # V3-API5: record-only fields, never read by the fee rule
                     ("rent_price_vnd", "INTEGER"), ("move_in_date", "TEXT"),
                     ("lease_months", "INTEGER"),
                     # COMMREC 29/11 (Khanh): fee a trial-mode TrueNest deal would have owed; admin stats only
                     ("fee_shadow_vnd", "INTEGER"),
                     # FEERENT 11/12: fee on one month of rent; the basis and the numbers frozen on the deal
                     ("fee_basis", "TEXT"), ("fee_base_vnd", "INTEGER"), ("fee_base_source", "TEXT"),
                     ("fee_floor_vnd", "INTEGER"), ("fee_cap_vnd", "INTEGER"),
                     # FEERENT 4: the three admin levels frozen on a "rent" deal
                     ("fee_short_months", "INTEGER"), ("fee_round_vnd", "INTEGER"), ("fee_max_share", "REAL"),
                     # FEEMONTH 13/12: fee by lease months (12 = one month of rent); NULL = the old half-fee rule
                     ("fee_full_months", "INTEGER"),
                     # FEERENEW 13/12: a renewal deal points at the deal it renews (db.deal_renewal)
                     ("renewal_of", "TEXT")):
        if col not in cols:
            conn.execute(f"ALTER TABLE deals ADD COLUMN {col} {ddl}")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS deal_viewing_state (
            viewing_id TEXT PRIMARY KEY, broker_id INTEGER NOT NULL, happened INTEGER,
            happened_at REAL, first_ask_at REAL, nudges INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS deal_outcomes (
            viewing_id TEXT NOT NULL, listing_id TEXT NOT NULL, broker_id INTEGER NOT NULL,
            outcome TEXT NOT NULL, source TEXT NOT NULL DEFAULT '', at REAL NOT NULL,
            PRIMARY KEY (viewing_id, listing_id));
        CREATE TABLE IF NOT EXISTS deal_silence (
            viewing_id TEXT PRIMARY KEY, broker_id INTEGER NOT NULL, at REAL NOT NULL,
            answered_late INTEGER NOT NULL DEFAULT 0);
        CREATE INDEX IF NOT EXISTS idx_deal_silence_broker ON deal_silence(broker_id, at);
        CREATE TABLE IF NOT EXISTS deal_review_flags (
            request_id TEXT NOT NULL, listing_id TEXT NOT NULL, reason TEXT NOT NULL,
            broker_id INTEGER NOT NULL, at REAL NOT NULL,
            PRIMARY KEY (request_id, listing_id, reason));
    """)


def _migrate_deals_received_at(conn):
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(deals)")}
    if "received_at" not in cols:
        conn.execute("ALTER TABLE deals ADD COLUMN received_at REAL")


def _migrate_feeblock_debt_state(conn):
    """FEEBLOCK sentence-2 state (db/broker_terms.py creates it lazily too; both are IF NOT EXISTS)."""
    conn.execute("CREATE TABLE IF NOT EXISTS feeblock_debt_state (broker_id INTEGER PRIMARY KEY, "
                 "active INTEGER NOT NULL, notified_at REAL, attempt_at REAL)")
    if "attempt_at" not in {r["name"] for r in conn.execute("PRAGMA table_info(feeblock_debt_state)")}:
        conn.execute("ALTER TABLE feeblock_debt_state ADD COLUMN attempt_at REAL")


def _migrate_listings_private_note(conn):
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "private_note" not in cols:
        conn.execute("ALTER TABLE tg_listings ADD COLUMN private_note TEXT NOT NULL DEFAULT ''")


def _migrate_listings_description_source(conn):
    """RAWDESC: who wrote parsed.description. NULL = old listing, 'ai' or 'broker'."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "description_source" not in cols:
        conn.execute("ALTER TABLE tg_listings ADD COLUMN description_source TEXT")


def _migrate_desc_ai_calls(conn):
    """RAWDESC: one row per AI call that writes a description (no listing text is stored)."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS desc_ai_calls ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id TEXT, called_at REAL, "
        "ok INTEGER, cost_usd REAL, source_hash TEXT, door TEXT)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_desc_ai_calls_listing ON desc_ai_calls(listing_id, source_hash)")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(desc_ai_calls)")}
    for name, kind in (("n_features", "INTEGER"), ("n_kept", "INTEGER"), ("drop_reasons", "TEXT")):
        if name not in cols:
            conn.execute(f"ALTER TABLE desc_ai_calls ADD COLUMN {name} {kind}")


def _migrate_listings_content_hash(conn):
    """Add content_hash to tg_listings for exact-duplicate detection.

    sha256(normalized_text + sorted photo file_ids). Used to suggest
    (never auto-merge) when a broker forwards the same listing twice.
    """
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "content_hash" not in cols:
        conn.execute(
            "ALTER TABLE tg_listings ADD COLUMN content_hash TEXT"
        )


def _migrate_listings_saved_post(conn):
    """Add saved_post to tg_listings.

    JSON object mapping language code -> generated FB post text,
    e.g. {"vi": "...", "en": "..."}. Vietnamese is auto-generated at
    submit time; other languages are added on demand from the write menu.
    The write-post menu only shows listings that have a saved post.
    """
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "saved_post" not in cols:
        conn.execute(
            "ALTER TABLE tg_listings ADD COLUMN saved_post"
            " TEXT NOT NULL DEFAULT ''"
        )


def _migrate_listings_saved_post_meta(conn):
    """Add per-language REGEN inputs and template-text fingerprints."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "saved_post_meta" not in cols:
        conn.execute(
            "ALTER TABLE tg_listings ADD COLUMN saved_post_meta"
            " TEXT NOT NULL DEFAULT '{}'"
        )


def _migrate_listings_photo_urls(conn):
    """Add photo_urls to tg_listings.

    JSON array of public R2 URLs for the listing's photos, uploaded in
    the background after submit. The web app renders these directly;
    the bot keeps using photo_file_ids (Telegram file_id) for sending.
    """
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "photo_urls" not in cols:
        conn.execute(
            "ALTER TABLE tg_listings ADD COLUMN photo_urls"
            " TEXT NOT NULL DEFAULT '[]'"
        )


def _migrate_listings_photos(conn):
    """Add the canonical photos column without rewriting historic rows."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "photos" not in cols:
        conn.execute("ALTER TABLE tg_listings ADD COLUMN photos TEXT NOT NULL DEFAULT '[]'")


def _migrate_listings_photo_hashes(conn):
    """Add photo_hashes to tg_listings.

    JSON object mapping R2 URL -> 16-char hex dhash, used for image
    duplicate detection. NULL hashes (PIL missing at upload time) are
    simply not stored; the mapping may be an empty object.
    """
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "photo_hashes" not in cols:
        conn.execute(
            "ALTER TABLE tg_listings ADD COLUMN photo_hashes"
            " TEXT NOT NULL DEFAULT '{}'"
        )


def _migrate_listings_photo_phashes(conn):
    """Add photo_phashes to tg_listings.

    JSON object mapping R2 URL -> 16-char hex pHash (DCT-based), used
    alongside photo_hashes (dHash) for image duplicate detection. NULL
    hashes (PIL missing at upload time) are simply not stored.
    """
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "photo_phashes" not in cols:
        conn.execute(
            "ALTER TABLE tg_listings ADD COLUMN photo_phashes"
            " TEXT NOT NULL DEFAULT '{}'"
        )


def _migrate_web_photo_hashes(conn):
    """DUPUPDATE2-L2: dHash/pHash of every photo the web server received (POST /api/photos).

    Written only by the server from the uploaded bytes; a hash sent by the browser is never stored.
    Looked up by (url, broker_id). Idempotent: CREATE TABLE IF NOT EXISTS, old DBs just gain an empty table.
    """
    conn.execute(
        """CREATE TABLE IF NOT EXISTS web_photo_hashes (
            url        TEXT PRIMARY KEY,
            broker_id  INTEGER NOT NULL,
            dhash      TEXT,
            phash      TEXT,
            created_at REAL
        )"""
    )


def _migrate_trial_usage(conn):
    """Create trial_usage table for per-feature free-trial tracking.

    Idempotent: CREATE TABLE IF NOT EXISTS.
    """
    conn.execute("""
        CREATE TABLE IF NOT EXISTS trial_usage (
            broker_id  INTEGER NOT NULL,
            feature    TEXT NOT NULL,
            used_count INTEGER NOT NULL DEFAULT 0,
            updated_at REAL NOT NULL,
            PRIMARY KEY (broker_id, feature)
        )
    """)


def _migrate_share_pages(conn):
    """Create share_pages + share_bookings for public listing share links.

    Idempotent: CREATE TABLE IF NOT EXISTS.
    """
    conn.execute("""
        CREATE TABLE IF NOT EXISTS share_pages (
            token       TEXT PRIMARY KEY,
            broker_id   INTEGER NOT NULL REFERENCES brokers(user_id),
            client_id   TEXT,
            listing_ids TEXT NOT NULL DEFAULT '[]',
            title       TEXT NOT NULL DEFAULT '',
            created_at  REAL NOT NULL,
            expires_at  REAL NOT NULL,
            cancelled_at REAL,
            lang        TEXT NOT NULL DEFAULT 'vi',
            prepared_at REAL,
            sent_confirmed_at REAL,
            view_count  INTEGER NOT NULL DEFAULT 0
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_sharepages_broker"
        " ON share_pages(broker_id)"
    )
    cols = {r[1] for r in conn.execute("PRAGMA table_info(share_pages)")}
    if "cancelled_at" not in cols:
        conn.execute("ALTER TABLE share_pages ADD COLUMN cancelled_at REAL")
    if "lang" not in cols:
        conn.execute("ALTER TABLE share_pages ADD COLUMN lang TEXT NOT NULL DEFAULT 'vi'")
    if "prepared_at" not in cols:
        conn.execute("ALTER TABLE share_pages ADD COLUMN prepared_at REAL")
    if "sent_confirmed_at" not in cols:
        conn.execute("ALTER TABLE share_pages ADD COLUMN sent_confirmed_at REAL")
        conn.execute("UPDATE share_pages SET sent_confirmed_at = created_at")
    if "origin" not in cols:       # LISTINGREPORT L1 11/12: which road made the link (NULL = old / unknown)
        try:
            conn.execute("ALTER TABLE share_pages ADD COLUMN origin TEXT")
        except sqlite3.OperationalError as exc:
            if "duplicate column" not in str(exc).lower():
                raise
    conn.execute("""
        CREATE TABLE IF NOT EXISTS share_bookings (
            id             TEXT PRIMARY KEY,
            token          TEXT NOT NULL REFERENCES share_pages(token),
            broker_id      INTEGER NOT NULL REFERENCES brokers(user_id),
            listing_id     TEXT,
            name           TEXT NOT NULL DEFAULT '',
            phone          TEXT NOT NULL DEFAULT '',
            preferred_date TEXT NOT NULL DEFAULT '',
            note           TEXT NOT NULL DEFAULT '',
            status         TEXT NOT NULL DEFAULT 'new',
            created_at     REAL NOT NULL
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_sharebookings_token"
        " ON share_bookings(token)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_sharebookings_broker"
        " ON share_bookings(broker_id)"
    )
    conn.execute("""
        CREATE TABLE IF NOT EXISTS share_booking_locks (
            lock_key  TEXT PRIMARY KEY,
            owner     TEXT NOT NULL,
            locked_at REAL NOT NULL
        )
    """)
    # RENTERUI1: day + part of day chosen on /s/ (broker still picks the exact hour)
    booking_cols = {r[1] for r in conn.execute("PRAGMA table_info(share_bookings)")}
    if "preferred_band" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN preferred_band TEXT")
    if "preferred_from" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN preferred_from TEXT")
    # UX-FIX Q1-B/Q5: contact channel, link to the pending viewing, when the number opened, when nudged
    if "contact_channel" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN contact_channel TEXT")
    if "viewing_id" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN viewing_id TEXT")
    # DOUBLE has REAL affinity but typed_columns() only covers declared REAL/INTEGER: no typechk trigger on these
    # two, so the acceptance migration test can DROP COLUMN them (SQLite refuses a drop under a trigger).
    if "nudged_at" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN nudged_at DOUBLE")
    if "contact_released_at" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN contact_released_at DOUBLE")
        # rows from before the fix: the broker already saw the number in full
        conn.execute("UPDATE share_bookings SET contact_released_at = created_at"
                     " WHERE contact_released_at IS NULL")
    if "booking_code_hash" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN booking_code_hash TEXT")
    if "expired_at" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN expired_at DOUBLE")
    if "confirmed_at" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN confirmed_at DOUBLE")
    if "renter_cancelled_at" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN renter_cancelled_at DOUBLE")
    if "renter_telegram_id" not in booking_cols:
        # FLOWFIX-C 29/11: the renter-bot user who opened /s/ inside the bot's mini app (signed initData), if any
        conn.execute("ALTER TABLE share_bookings ADD COLUMN renter_telegram_id INTEGER")
    if "consent_version" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN consent_version TEXT")
    if "consent_at" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN consent_at REAL")
    if "consent_lang" not in booking_cols:
        conn.execute("ALTER TABLE share_bookings ADD COLUMN consent_lang TEXT")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_sharebookings_code_hash"
                 " ON share_bookings(booking_code_hash) WHERE booking_code_hash IS NOT NULL")


def _now():
    return time.time()


def _migrate_outbox(conn):
    """Create outbox_notifications table (webapp writes, bot polls+sends)."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS outbox_notifications (
            id         TEXT PRIMARY KEY,
            ntype      TEXT NOT NULL,
            request_id TEXT,
            payload    TEXT NOT NULL DEFAULT '{}',
            created_at REAL NOT NULL,
            sent_at    REAL
        )"""
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_outbox_unsent"
        " ON outbox_notifications(sent_at) WHERE sent_at IS NULL"
    )
    # QUIETPRON: a row held for the broker's quiet hours stays unsent and is skipped until not_before.
    if "not_before" not in {r[1] for r in conn.execute("PRAGMA table_info(outbox_notifications)")}:
        conn.execute("ALTER TABLE outbox_notifications ADD COLUMN not_before REAL")


def _migrate_match_notifications(conn):
    """Track per-(request, broker) proactive notifications to avoid duplicates."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS match_notifications (
            request_id TEXT NOT NULL,
            broker_id  INTEGER NOT NULL,
            sent_at    REAL NOT NULL,
            PRIMARY KEY (request_id, broker_id)
        )"""
    )


def _migrate_match_waitlist(conn):
    """Brokers told "full" for a cross-broker request, in asking order (X10).

    When a held slot is released (by its holder on the web, or by the
    60-minute expiry) the first broker here not told yet gets the "slot mở
    lại" notice; notified_at makes that notice go out once.  Additive: a new
    table, no existing row changes."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS match_waitlist (
            request_id  TEXT NOT NULL,
            broker_id   INTEGER NOT NULL,
            asked_at    REAL NOT NULL,
            notified_at REAL,
            PRIMARY KEY (request_id, broker_id)
        )"""
    )


def _migrate_match_slot_history(conn):
    """Remember a broker's hold after the expiring response row is deleted."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS match_slot_history (
            request_id TEXT NOT NULL,
            broker_id INTEGER NOT NULL,
            held_at REAL NOT NULL,
            PRIMARY KEY (request_id, broker_id)
        )"""
    )


NOTIFY_PREFS =("notify_match", "notify_quality", "notify_trial", "notify_booking",
                "notify_viewing", "notify_digest", "notify_followup", "notify_pilot")

NOTIFY_PREF_LABELS = {
    "notify_match": "Khách khớp căn đang có",
    "notify_quality": "Chất lượng tin",
    "notify_trial": "Lượt thử và hạn gói",
    "notify_booking": "Nhắc khi khách đặt lịch mà chưa phản hồi",
    "notify_viewing": "Nhắc lịch xem",
    "notify_digest": "Bản tin sáng, trưa, tối",
    "notify_followup": "Nhắc việc tồn (khách, tin cũ)",
    "notify_pilot": "Nhắc việc dùng thử",
}


def _migrate_broker_notify_prefs(conn):
    """Add notification preference columns to brokers (default on)."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
    for pref in NOTIFY_PREFS:
        if pref not in cols:
            conn.execute(
                f"ALTER TABLE brokers ADD COLUMN {pref} INTEGER NOT NULL DEFAULT 1"
            )

# N1-fix: web-only flags (the bot does not read them yet). "Tin tu TrueNest"
# defaults OFF; quiet hours default "off". Separate from NOTIFY_PREFS so the
# bot's /notify menu and migration (default ON) stay unchanged.
NOTIFY_WEB_PREFS = ("notify_news",)
NOTIFY_WEB_LABELS = {"notify_news": "Tin từ TrueNest"}
QUIET_NIGHT = ("23:00", "06:00")


def _migrate_broker_notify_web(conn):
    """Add notify_news (default 0) + quiet-hours columns to brokers. Idempotent."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
    if "notify_news" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN notify_news INTEGER NOT NULL DEFAULT 0")
    if "quiet_mode" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN quiet_mode TEXT NOT NULL DEFAULT 'off'")
    if "quiet_start" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN quiet_start TEXT")
    if "quiet_end" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN quiet_end TEXT")


def _migrate_broker_post_settings(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
    if "post_settings" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN post_settings TEXT NOT NULL DEFAULT '{}'" )


def _migrate_broker_last_seen_at(conn):
    """Add the cheap message-activity timestamp for reminder audiences."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
    if "last_seen_at" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN last_seen_at REAL")


UI_LANGS = ("vi", "en")


def _migrate_broker_ui_lang(conn):
    """BOTLANG (Khanh 09/12): the mini app language the broker chose (Cài đặt › Ngôn ngữ); the broker bot speaks it.
    Default 'vi'. Never filled from Telegram's language_code. Idempotent: only adds the column."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
    if cols and "ui_lang" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN ui_lang TEXT NOT NULL DEFAULT 'vi'")


def normalize_ui_lang(value):
    """'en' stays 'en'; anything else (None, '', 'fr', 1...) is 'vi'."""
    return "en" if value == "en" else "vi"


def get_broker_ui_lang(broker_id, path=None):
    """'vi' | 'en' for one broker; 'vi' for an unknown broker or a bad id. Callers in the bot use
    core.broker_lang.broker_lang (cached) rather than this."""
    try:
        broker_id = int(broker_id)
    except (TypeError, ValueError):
        return "vi"
    with closing(connect(path)) as conn:
        _migrate_broker_ui_lang(conn)
        row = conn.execute("SELECT ui_lang FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
    return normalize_ui_lang(row[0] if row else None)


def set_broker_ui_lang(broker_id, lang, path=None):
    """Save the broker's UI language. Only 'vi' / 'en' are accepted (ValueError otherwise). Returns True when the
    stored value changed. Clears the bot-side cache (core.broker_lang) for this broker."""
    if lang not in UI_LANGS:
        raise ValueError("bad ui_lang")
    broker_id = int(broker_id)
    with closing(connect(path)) as conn:
        _migrate_broker_ui_lang(conn)
        cur = conn.execute("UPDATE brokers SET ui_lang = ? WHERE user_id = ? AND ui_lang IS NOT ?",
                           (lang, broker_id, lang))
        conn.commit()
        changed = cur.rowcount > 0
    try:
        from core import broker_lang as _bl
        _bl.forget(broker_id)
    except Exception:  # noqa: BLE001 - the cache is short-lived anyway
        log.debug("ui_lang cache clear failed", exc_info=True)
    return changed


def _migrate_broker_area_code(conn):
    """DEMANDHOOK A-1: district code from the /start link (k_<code>); only picks the greeting."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
    if "area_code" not in cols:
        conn.execute("ALTER TABLE brokers ADD COLUMN area_code TEXT")


def _migrate_refresh_reputation(conn):
    """Reputation penalty for false refresh claims (Khanh 2026-10-16).

    false_refresh_reports: count of listings claimed "available" via refresh
      but later found rented. -10 profile points each; 3 -> 7-day propose ban.
    refresh_cooldown_until: timestamp until which broker cannot propose.
    """
    cols = {r[1] for r in conn.execute("PRAGMA table_info(brokers)")}
    if "false_refresh_reports" not in cols:
        conn.execute(
            "ALTER TABLE brokers ADD COLUMN false_refresh_reports"
            " INTEGER NOT NULL DEFAULT 0"
        )
    if "refresh_cooldown_until" not in cols:
        conn.execute(
            "ALTER TABLE brokers ADD COLUMN refresh_cooldown_until REAL"
        )


def _migrate_refresh_log(conn):
    """Audit log of every refresh claim (Khanh 2026-10-16)."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS listing_refresh_log (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id     TEXT NOT NULL,
            broker_id      INTEGER NOT NULL,
            claimed_status TEXT NOT NULL,
            velocity_flag  INTEGER NOT NULL DEFAULT 0,
            created_at     REAL NOT NULL
        )"""
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_refresh_log_listing"
        " ON listing_refresh_log(listing_id)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_refresh_log_broker_time"
        " ON listing_refresh_log(broker_id, created_at)"
    )
    # Add velocity_flag to existing tables (idempotent: check the column first)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(listing_refresh_log)")}
    if "velocity_flag" not in cols:
        conn.execute(
            "ALTER TABLE listing_refresh_log"
            " ADD COLUMN velocity_flag INTEGER NOT NULL DEFAULT 0"
        )
    if "source" not in cols:      # XBROKER2 2C: 'send' = the "còn trống?" step before a proposal
        conn.execute("ALTER TABLE listing_refresh_log ADD COLUMN source TEXT")


def _migrate_listing_reports(conn):
    """Client reports of incorrect listings on share pages (Khanh 2026-10-16)."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS listing_reports (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            token      TEXT NOT NULL,
            listing_id TEXT NOT NULL,
            broker_id  INTEGER NOT NULL,
            reason     TEXT NOT NULL,
            created_at REAL NOT NULL,
            reviewed   INTEGER NOT NULL DEFAULT 0
        )"""
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_reports_broker"
        " ON listing_reports(broker_id, reviewed)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_reports_listing"
        " ON listing_reports(listing_id)"
    )
    # One row per share link that has already triggered an automatic
    # penalty: a public link can cost the broker at most one strike.
    conn.execute(
        """CREATE TABLE IF NOT EXISTS report_penalties (
            token      TEXT PRIMARY KEY,
            listing_id TEXT NOT NULL,
            report_id  INTEGER,
            reason     TEXT NOT NULL,
            created_at REAL NOT NULL
        )"""
    )
    # Penalty bookkeeping for the admin /baocao view (17/10): when the
    # reserved strike was really applied (and the lock it set, if any),
    # and when an admin took it back.
    pcols = {r[1] for r in conn.execute("PRAGMA table_info(report_penalties)")}
    for col, decl in (("broker_id", "INTEGER"), ("applied_at", "REAL"),
                      ("banned_until", "REAL"), ("revoked_at", "REAL")):
        if col not in pcols:
            conn.execute(
                f"ALTER TABLE report_penalties ADD COLUMN {col} {decl}")


def _migrate_referrals(conn):
    """Broker invite/referral system (Khanh 2026-10-16).

    3 qualified invitees = 1 month Pro free, max 3 months stacked.
    """
    conn.execute(
        """CREATE TABLE IF NOT EXISTS referrals (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            inviter_id     INTEGER NOT NULL,
            invitee_id     INTEGER NOT NULL,
            created_at     REAL NOT NULL,
            qualified_at   REAL,
            reward_claimed INTEGER NOT NULL DEFAULT 0,
            fraud_flag     INTEGER NOT NULL DEFAULT 0,
            fraud_reason   TEXT,
            UNIQUE(invitee_id)
        )"""
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_referrals_inviter"
        " ON referrals(inviter_id)"
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS referral_rewards (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            broker_id  INTEGER NOT NULL,
            months     INTEGER NOT NULL DEFAULT 1,
            granted_at REAL NOT NULL,
            expires_at REAL NOT NULL,
            reason     TEXT
        )"""
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_referral_rewards_broker"
        " ON referral_rewards(broker_id, expires_at)"
    )


def _migrate_listings_last_shared_at(conn):
    """SHAREFRESH (04/12/2026): tg_listings.last_shared_at = the last confirmed SEND of a share page that held the
    listing. A soft freshness signal read through listings.fresh_ts; confirmed_at is never changed by it."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "last_shared_at" not in cols:
        try:
            conn.execute("ALTER TABLE tg_listings ADD COLUMN last_shared_at REAL")
        except sqlite3.OperationalError as e:
            if "duplicate column" not in str(e).lower():
                raise


def _migrate_listings_soft_signal_at(conn):
    """AVAIL L4 (11/12/2026): tg_listings.soft_signal_at = a weak 'still tended' hint (price cut, moved viewing,
    liked debrief). Always created; only written while AVAIL is on. Read through listings.fresh_ts."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "soft_signal_at" not in cols:
        try:
            conn.execute("ALTER TABLE tg_listings ADD COLUMN soft_signal_at REAL")
        except sqlite3.OperationalError as e:
            if "duplicate column" not in str(e).lower():
                raise


def _migrate_listings_confirmed_at(conn):
    """tg_listings.confirmed_at: the last time the broker confirmed the
    listing is still available (create, "làm mới", stale ✅, webapp refresh).

    updated_at keeps meaning "the row changed" (price edit, photo upload,
    saved post...). Freshness, profile score, stale reminders and the stale
    count on /api/today read confirmed_at (Khanh 17/10/2026).
    Backfill = current updated_at (the meaning the code gave it until now).
    Idempotent; a second process adding the column at the same moment only
    loses the race (duplicate column), which is ignored.
    """
    cols = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "confirmed_at" not in cols:
        try:
            conn.execute("ALTER TABLE tg_listings ADD COLUMN confirmed_at REAL")
        except sqlite3.OperationalError as e:
            if "duplicate column" not in str(e).lower():
                raise
    # only copy numbers: a text updated_at stays visible to scan_types
    # instead of spreading into the new column
    conn.execute(
        "UPDATE tg_listings SET confirmed_at = updated_at"
        " WHERE confirmed_at IS NULL"
        " AND typeof(updated_at) IN ('real', 'integer')")
    conn.execute(
        "UPDATE tg_listings SET confirmed_at = created_at"
        " WHERE confirmed_at IS NULL"
        " AND typeof(created_at) IN ('real', 'integer')")


def _migrate_listings_public_updated_at(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(tg_listings)")}
    if "public_updated_at" not in cols:
        try:
            conn.execute("ALTER TABLE tg_listings ADD COLUMN public_updated_at REAL")
        except sqlite3.OperationalError as e:
            if "duplicate column" not in str(e).lower():
                raise


# Number columns (besides every *_at / *_until time column) whose type the
# triggers enforce. Kept short on purpose: these are the ones a broker types.
TYPED_NUMBER_COLUMNS = {
    "clients": ("budget_min", "budget_max", "bedrooms"),
    "deals": ("commission_vnd",),
    "trial_usage": ("used_count",),
}


def typed_columns(conn):
    """[(table, column)] the type triggers cover: every REAL/INTEGER column
    named *_at or *_until, plus TYPED_NUMBER_COLUMNS. Derived from the live
    schema, so a time column added later is covered on the next init_db."""
    out = []
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
        " AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for t in tables:
        extra = TYPED_NUMBER_COLUMNS.get(t, ())
        for r in conn.execute(f'PRAGMA table_info("{t}")'):
            name, decl, pk = r[1], (r[2] or "").upper(), r[5]
            if pk or decl not in ("REAL", "INTEGER"):
                continue
            if name.endswith("_at") or name.endswith("_until") or name in extra:
                out.append((t, name))
    return out


def _migrate_type_triggers(conn):
    """Refuse text/blob in time and number columns, for every writer —
    including scripts that open the file with sqlite3 directly (17/10:
    `updated_at = datetime('now')` stored text and crashed two screens).

    SQLite applies column affinity before the trigger sees NEW, so a numeric
    string like '1760000000' is already a number here and passes.
    The UPDATE trigger is per column (UPDATE OF col), so an old bad value in
    another column never blocks an unrelated update. Idempotent.
    """
    for t, col in typed_columns(conn):
        cond = f"typeof(NEW.\"{col}\") NOT IN ('real', 'integer', 'null')"
        msg = f"{t}.{col} must be a number (epoch seconds for times)"
        conn.execute(
            f'CREATE TRIGGER IF NOT EXISTS "typechk_{t}_{col}_ins"'
            f' BEFORE INSERT ON "{t}" WHEN {cond}'
            f" BEGIN SELECT RAISE(ABORT, '{msg}'); END")
        conn.execute(
            f'CREATE TRIGGER IF NOT EXISTS "typechk_{t}_{col}_upd"'
            f' BEFORE UPDATE OF "{col}" ON "{t}" WHEN {cond}'
            f" BEGIN SELECT RAISE(ABORT, '{msg}'); END")


def get_metrics_summary(since, path=None):
    """Aggregate MVP metrics for the admin /metrics dashboard.

    since: unix timestamp — start of the reporting window (e.g. 7 days ago).
    Debt (công nợ) is all-time unpaid, not windowed — Khanh uses it to
    cross-check when brokers upload payment bills.

    Returns dict with broker/match/revenue/warning aggregates. Each debt
    entry: {broker_id, name, deals, total, days_overdue}.
    """
    from .renter import PLATFORM_BROKER_ID, REAL_BROKER_SQL
    now = _now()
    with closing(connect(path)) as conn:

        # ---- brokers ----
        brokers_active = conn.execute(
            """SELECT COUNT(DISTINCT b.user_id) c FROM brokers b
               WHERE b.user_id > 0 AND (b.updated_at >= ?
                   OR EXISTS (SELECT 1 FROM tg_listings l
                              WHERE l.broker_id = b.user_id AND l.created_at >= ?)
                   OR EXISTS (SELECT 1 FROM clients c
                              WHERE c.broker_id = b.user_id AND c.updated_at >= ?))""",
            (since, since, since),
        ).fetchone()["c"]
        brokers_new = conn.execute(
            f"SELECT COUNT(*) c FROM brokers WHERE created_at >= ? AND {REAL_BROKER_SQL}", (since,),
        ).fetchone()["c"]
        listings_total = conn.execute(
            "SELECT COUNT(*) c FROM tg_listings WHERE status != 'deleted'",
        ).fetchone()["c"]

        # ---- match ----
        match_broadcast = conn.execute(
            "SELECT COUNT(*) c FROM match_requests WHERE created_at >= ? AND broker_id > 0",
            (since,),
        ).fetchone()["c"]
        renter_requests = conn.execute(
            "SELECT COUNT(*) c FROM match_requests WHERE created_at >= ? AND broker_id = ?",
            (since, PLATFORM_BROKER_ID),
        ).fetchone()["c"]
        match_reserve = conn.execute(
            "SELECT COUNT(*) c FROM match_responses WHERE created_at >= ?",
            (since,),
        ).fetchone()["c"]
        match_submit = conn.execute(
            """SELECT COUNT(*) c FROM match_responses
               WHERE created_at >= ?
                 AND ((listing_id IS NOT NULL AND listing_id != '')
                      OR (listing_ids NOT IN ('[]', '')))""",
            (since,),
        ).fetchone()["c"]
        match_chosen = conn.execute(
            """SELECT COUNT(*) c FROM match_responses
               WHERE created_at >= ?
                 AND requester_consent = 1 AND responder_consent = 1""",
            (since,),
        ).fetchone()["c"]

        # ---- revenue (windowed) ----
        rev = conn.execute(
            """SELECT COUNT(*) n, COALESCE(SUM(commission_vnd), 0) total
               FROM deals WHERE closed_at >= ? AND commission_vnd > 0""",
            (since,),
        ).fetchone()

        # ---- debt (công nợ): all-time unpaid deals, per broker ----
        has_waivers = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'pilot_fee_waivers'"
        ).fetchone()
        waiver_clause = ("AND NOT EXISTS (SELECT 1 FROM pilot_fee_waivers w "
                         "WHERE w.deal_id = d.id)" if has_waivers else "")
        debt_rows = conn.execute(
            """SELECT d.broker_id,
                      COALESCE(NULLIF(b.display_name, ''), b.username, '') AS name,
                      COUNT(*) AS n_deals,
                      COALESCE(SUM(d.commission_vnd), 0) AS total,
                      MIN(d.closed_at) AS oldest_closed
               FROM deals d
               LEFT JOIN brokers b ON b.user_id = d.broker_id
               WHERE d.paid = 0 AND d.commission_vnd > 0 """ + waiver_clause + """
               GROUP BY d.broker_id
               ORDER BY total DESC""",
        ).fetchall()
        debts = []
        for r in debt_rows:
            days_overdue = int((now - (r["oldest_closed"] or now)) // 86400)
            debts.append({
                "broker_id": r["broker_id"],
                "name": r["name"] or f"ID {r['broker_id']}",
                "deals": r["n_deals"],
                "total": r["total"],
                "days_overdue": max(days_overdue, 0),
            })

        # ---- warnings: deals closed in last 30d needing confirmation ----
        pending = conn.execute(
            """SELECT d.broker_id,
                      COALESCE(NULLIF(b.display_name, ''), b.username, '') AS name,
                      d.client_name, d.closed_at
               FROM deals d
               LEFT JOIN brokers b ON b.user_id = d.broker_id
               WHERE d.closed_at >= ?
               ORDER BY d.closed_at DESC LIMIT 10""",
            (now - 30 * 86400,),
        ).fetchall()
        pending_confirm = [
            {"broker_id": r["broker_id"],
             "broker_name": r["name"] or f"ID {r['broker_id']}",
             "client_name": r["client_name"] or "—",
             "days_ago": int((now - r["closed_at"]) // 86400)}
            for r in pending
        ]
        # brokers with spam strikes / muted / banned
        flagged = conn.execute(
            """SELECT s.broker_id,
                      COALESCE(NULLIF(b.display_name, ''), b.username, '') AS name,
                      s.strikes, s.banned, s.muted_until
               FROM spam_strikes s
               LEFT JOIN brokers b ON b.user_id = s.broker_id
               WHERE s.strikes > 0 OR s.banned = 1
               ORDER BY s.banned DESC, s.strikes DESC LIMIT 10""",
        ).fetchall()
        flagged_brokers = [
            {"broker_id": r["broker_id"],
             "name": r["name"] or f"ID {r['broker_id']}",
             "strikes": r["strikes"],
             "banned": bool(r["banned"]),
             "muted": r["muted_until"] > now}
            for r in flagged
        ]
        conn.close()

        return {
            "brokers_active": brokers_active,
            "brokers_new": brokers_new,
            "listings_total": listings_total,
            "match_broadcast": match_broadcast,
            "renter_requests": renter_requests,
            "match_reserve": match_reserve,
            "match_submit": match_submit,
            "match_chosen": match_chosen,
            "deals_count": rev["n"],
            "commission_total": rev["total"],
            "debts": debts,
            "pending_confirm": pending_confirm,
            "flagged_brokers": flagged_brokers,
        }
