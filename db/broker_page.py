"""BROKER-KHO (03/12/2026): the broker's own stock page /m/<name>. Spec: docs/spec/broker-kho-page-2026-12-03.md.

Pure domain module (R24): no telegram, no HTTP, no DOM. Schema, name rules (/m/<name> = Telegram username or id, Khanh 04/12), the trust line, hidden listings,
listing groups and phone verification. Rendering and routes live in webapp/broker_page.py.

Tier: one feature code, s_stock = premium (db/gate.py FEATURE_TIER). A page is OPEN when the row exists, the broker may use
s_stock and the broker is not banned; anything else is the same shared 404 (spec 6).
"""
from __future__ import annotations

import json
import re
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone

from .core import connect

DAY = 86400.0
ALIAS_TTL = 90 * DAY           # old name redirects for 90 days
GROUP_TITLE_MAX = 40
OPEN_STATUSES = ("submitted", "negotiating")
PALETTES = ("cl", "clm", "clo", "clb")
LIST_STYLES = ("chat", "dense", "luoi", "anh")
OG_DESCRIPTION_MAX = 200
BIO_MAX = 300
FEATURE = "s_stock"
VN_TZ = timezone(timedelta(hours=7))

RESERVED_SLUGS = frozenset({
    "admin", "api", "kho", "s", "m", "v2", "v3", "help", "truenest", "staging", "static", "media", "pay",
    "www", "bot", "ops", "login", "settings", "support", "gioi-thieu", "tro-giup",
})
# BROKERKHO-SETTINGS (Khanh 04/12): the page name is the broker's Telegram username, lower case, '_' kept (like t.me);
# no username, or a username that is a system path -> the Telegram id. Nobody types a name, so nobody sees a "taken" check.
_TG_USERNAME_RE = re.compile(r"^[a-z][a-z0-9_]{3,31}$")
MIGRATION_KEY = "page_name_username_0412"


# ---------------------------------------------------------------- schema
def migrate(conn):
    """The BROKER-KHO tables (+ broker_page_views, broker_page_share, broker_page_handoff 04/12). Idempotent; never touches clients or brokers (spec 2)."""
    conn.executescript("""
CREATE TABLE IF NOT EXISTS broker_pages (
    broker_id           INTEGER PRIMARY KEY REFERENCES brokers(user_id),
    slug                TEXT NOT NULL UNIQUE COLLATE NOCASE,
    slug_changed_at     REAL,
    avatar_url          TEXT NOT NULL DEFAULT '',
    cover_url           TEXT NOT NULL DEFAULT '',
    palette             TEXT NOT NULL DEFAULT 'cl'   CHECK (palette IN ('cl','clm','clo','clb')),
    list_style          TEXT NOT NULL DEFAULT 'chat' CHECK (list_style IN (%s)),
    seo_index           INTEGER NOT NULL DEFAULT 1,
    og_image_listing_id TEXT NOT NULL DEFAULT '',
    og_description      TEXT NOT NULL DEFAULT '',
    created_at          REAL NOT NULL,
    updated_at          REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS broker_page_aliases (
    slug        TEXT PRIMARY KEY COLLATE NOCASE,
    broker_id   INTEGER NOT NULL,
    created_at  REAL NOT NULL,
    expires_at  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS broker_page_hidden (
    broker_id  INTEGER NOT NULL,
    listing_id TEXT NOT NULL,
    hidden_at  REAL NOT NULL,
    PRIMARY KEY (broker_id, listing_id)
);
CREATE TABLE IF NOT EXISTS broker_page_groups (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    broker_id  INTEGER NOT NULL,
    title      TEXT NOT NULL,
    position   INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bpg_broker ON broker_page_groups(broker_id, position);
CREATE TABLE IF NOT EXISTS broker_page_group_items (
    group_id   INTEGER NOT NULL,
    listing_id TEXT NOT NULL,
    position   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (group_id, listing_id)
);
CREATE TABLE IF NOT EXISTS broker_phone_verifications (
    broker_id   INTEGER PRIMARY KEY,
    phone       TEXT NOT NULL,
    verified_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS broker_page_views (
    day        TEXT NOT NULL,
    broker_id  INTEGER NOT NULL,
    listing_id TEXT NOT NULL,
    views      INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, broker_id, listing_id)
);
CREATE TABLE IF NOT EXISTS broker_page_share (
    broker_id  INTEGER NOT NULL,
    listing_id TEXT NOT NULL,
    token      TEXT NOT NULL,
    PRIMARY KEY (broker_id, listing_id)
);
CREATE TABLE IF NOT EXISTS broker_page_handoff (
    code        TEXT PRIMARY KEY,
    broker_id   INTEGER NOT NULL,
    listing_ids TEXT NOT NULL,
    created_at  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS broker_page_ask (
    token      TEXT PRIMARY KEY,
    broker_id  INTEGER NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS broker_page_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
""" % ",".join("'%s'" % x for x in LIST_STYLES))
    _migrate_names(conn)


def _migrate_names(conn):
    """Once (Khanh 04/12): pages made before the username rule move to the username in brokers.username, or to the
    Telegram id; the old name redirects for 90 days. Later changes follow the username when the broker opens the screen."""
    if conn.execute("SELECT 1 FROM broker_page_meta WHERE key = ?", (MIGRATION_KEY,)).fetchone():
        return
    now = time.time()
    rows = conn.execute("SELECT p.broker_id, b.username FROM broker_pages p LEFT JOIN brokers b ON b.user_id = p.broker_id"
                        " ORDER BY p.broker_id").fetchall()
    for row in rows:
        _sync(conn, row[0], row[1], now)
    # fixed value: init_db seed rows must not depend on the run (tests/test_testfast.py); the 90 days live on each alias row
    conn.execute("INSERT OR REPLACE INTO broker_page_meta(key, value) VALUES (?, ?)", (MIGRATION_KEY, "1"))


# ---------------------------------------------------------------- name rules (Khanh 04/12)
def page_name_for(broker_id, username):
    """Pure: the page name for this broker. Username lower-cased when it has Telegram's form and is not a system path,
    else the Telegram id (never taken by anyone else: ids are unique and a username never is all digits)."""
    name = str(username or "").strip().lstrip("@").lower()
    if _TG_USERNAME_RE.match(name) and name not in RESERVED_SLUGS:
        return name
    return str(int(broker_id))


def _sync(conn, broker_id, username, now):
    """Give the broker the name page_name_for() says, inside the caller's transaction. A username wins over another
    broker's old redirect and over another broker's not-yet-synced current name (that broker moves to its id, Khanh 04/12).
    The broker's own previous name redirects for 90 days. Creates the page row when missing."""
    target = page_name_for(broker_id, username)
    if target != str(int(broker_id)):
        other = conn.execute("SELECT broker_id FROM broker_pages WHERE slug = ? AND broker_id != ?",
                             (target, broker_id)).fetchone()
        if other:
            conn.execute("UPDATE broker_pages SET slug = ?, updated_at = ? WHERE broker_id = ?",
                         (str(int(other[0])), now, other[0]))
        conn.execute("DELETE FROM broker_page_aliases WHERE slug = ? AND broker_id != ?", (target, broker_id))
    row = conn.execute("SELECT slug FROM broker_pages WHERE broker_id = ?", (broker_id,)).fetchone()
    if row is None:
        conn.execute("INSERT INTO broker_pages(broker_id, slug, created_at, updated_at) VALUES (?,?,?,?)",
                     (broker_id, target, now, now))
        return
    old = str(row[0]).lower()
    if old == target:
        return
    conn.execute("INSERT OR REPLACE INTO broker_page_aliases(slug, broker_id, created_at, expires_at) VALUES (?,?,?,?)",
                 (old, broker_id, now, now + ALIAS_TTL))
    conn.execute("DELETE FROM broker_page_aliases WHERE slug = ? AND broker_id = ?", (target, broker_id))
    conn.execute("UPDATE broker_pages SET slug = ?, slug_changed_at = ?, updated_at = ? WHERE broker_id = ?",
                 (target, now, now, broker_id))


def slug_is_username(page, broker_id):
    return bool(page) and page["slug"] != str(int(broker_id))


# ---------------------------------------------------------------- page row
def _page(conn, broker_id):
    row = conn.execute("SELECT * FROM broker_pages WHERE broker_id = ?", (broker_id,)).fetchone()
    return dict(row) if row else None


def get_page(broker_id, path=None):
    with closing(connect(path)) as conn:
        return _page(conn, broker_id)


def sync_page_name(broker_id, username, *, now=None, path=None):
    """The broker's page row, named after `username` (None = no username). Called each time the broker opens the screen."""
    now = now or time.time()
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        _sync(conn, broker_id, username, now)
        conn.commit()
        return _page(conn, broker_id)


def get_or_create_page(broker_id, *, now=None, path=None):
    """The broker's page row; when missing, created with the name from brokers.username (or the id)."""
    with closing(connect(path)) as conn:
        page = _page(conn, broker_id)
        if page:
            return page
        row = conn.execute("SELECT username FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
    return sync_page_name(broker_id, row["username"] if row else None, now=now, path=path)


_FIELDS = ("avatar_url", "cover_url", "palette", "list_style", "seo_index", "og_image_listing_id", "og_description")


def update_page(broker_id, fields, *, now=None, path=None):
    """Write the allowed fields (already validated by the caller). Returns the page row."""
    sets = {k: v for k, v in fields.items() if k in _FIELDS}
    if "seo_index" in sets:
        sets["seo_index"] = 1 if sets["seo_index"] else 0
    with closing(connect(path)) as conn:
        if sets:
            cols = ", ".join("%s = ?" % k for k in sets)
            conn.execute("UPDATE broker_pages SET %s, updated_at = ? WHERE broker_id = ?" % cols,
                         (*sets.values(), now or time.time(), broker_id))
            conn.commit()
        return _page(conn, broker_id)


def format_vn_date(ts):
    """dd/mm/yyyy in Vietnam time (UTC+7)."""
    return datetime.fromtimestamp(ts, VN_TZ).strftime("%d/%m/%Y")


# ---------------------------------------------------------------- open or not
def page_open(broker_id, path=None):
    """Tier + spam gates (spec 6.1 points 2 and 3)."""
    from . import gate
    from .spam import get_spam_status
    return gate.feature_refusal(broker_id, FEATURE) is None and not get_spam_status(broker_id, path=path)["banned"]


def resolve_public(slug, path=None):
    """'ok' | ('redirect', slug) | 'not_found' for /m/<slug> (spec 6.1). The slug is matched case-insensitively."""
    x = str(slug or "")
    low = x.lower()
    now = time.time()
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT broker_id, slug FROM broker_pages WHERE slug = ?", (low,)).fetchone()
        if row:
            if not page_open(row["broker_id"], path):
                return "not_found"
            return "ok" if x == row["slug"] else ("redirect", row["slug"])
        row = conn.execute(
            "SELECT p.slug, p.broker_id FROM broker_page_aliases a JOIN broker_pages p ON p.broker_id = a.broker_id"
            " WHERE a.slug = ? AND a.expires_at > ?", (low, now)).fetchone()
        if row and page_open(row["broker_id"], path):
            return ("redirect", row["slug"])
    return "not_found"


def broker_id_for_slug(slug, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT broker_id FROM broker_pages WHERE slug = ?", (str(slug or "").lower(),)).fetchone()
        return row["broker_id"] if row else None


# ---------------------------------------------------------------- listings on the page
def shown_listing_ids(broker_id, path=None):
    """Open listings of the broker that are not hidden, newest first (spec 7.1)."""
    marks = ",".join("?" * len(OPEN_STATUSES))
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT id FROM tg_listings WHERE broker_id = ? AND status IN (%s) AND COALESCE(duplicate_of, '') = ''"
            " AND id NOT IN (SELECT listing_id FROM broker_page_hidden WHERE broker_id = ?)"
            " ORDER BY created_at DESC, id" % marks, (broker_id, *OPEN_STATUSES, broker_id)).fetchall()
    return [r["id"] for r in rows]


def listing_on_page(broker_id, listing_id, path=None):
    """BROKERKHO-DETAIL 04/12: the listing shows on /m/ right now (open, the broker's own, not a duplicate, not hidden)."""
    marks = ",".join("?" * len(OPEN_STATUSES))
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT 1 FROM tg_listings WHERE id = ? AND broker_id = ? AND status IN (%s) AND COALESCE(duplicate_of, '') = ''"
            " AND id NOT IN (SELECT listing_id FROM broker_page_hidden WHERE broker_id = ?)" % marks,
            (listing_id, broker_id, *OPEN_STATUSES, broker_id)).fetchone()
    return row is not None


def count_view(broker_id, listing_id, *, now=None, path=None):
    """One open of /m/<name>/<listing>: a daily counter per listing, source = the stock page. No visitor data is kept,
    and nothing goes to share_pages (a /m/ visitor is not a client the broker sent)."""
    day = datetime.fromtimestamp(now or time.time(), VN_TZ).strftime("%Y-%m-%d")
    with closing(connect(path)) as conn:
        conn.execute("INSERT INTO broker_page_views(day, broker_id, listing_id, views) VALUES (?,?,?,1)"
                     " ON CONFLICT(day, broker_id, listing_id) DO UPDATE SET views = views + 1",
                     (day, broker_id, listing_id))
        conn.commit()


STOCK_SHARE_TTL_DAYS = 365


def stock_share_token(broker_id, listing_id, *, path=None):
    """BROKERKHO-DETAIL part 1+2 (Khanh 04/12): booking / report on /m/<name>/<listing> reuse the /s/ handlers, which need a
    share page. One hidden page per (broker, listing), made 'prepared' and never confirmed, so it is left out of the sent
    links, the send counts and the stats (they all skip prepared-not-confirmed pages); bookings still reach the broker's
    booking list. The token never leaves the server. A page past its TTL or cancelled is replaced by a new one."""
    from . import share as share_db
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT token FROM broker_page_share WHERE broker_id = ? AND listing_id = ?",
                           (broker_id, listing_id)).fetchone()
    token = row[0] if row else None
    if token and share_db.get_share_page(token, bump_view=False, path=path):
        return token
    token = share_db.create_share_page(broker_id, [listing_id], prepared=True, lang="vi",
                                       ttl_days=STOCK_SHARE_TTL_DAYS, path=path, origin="m_stock")
    with closing(connect(path)) as conn:
        conn.execute("INSERT INTO broker_page_share(broker_id, listing_id, token) VALUES (?,?,?)"
                     " ON CONFLICT(broker_id, listing_id) DO UPDATE SET token = excluded.token",
                     (broker_id, listing_id, token))
        conn.commit()
    return token


def create_ask_page(broker_id, listing_ids, *, path=None):
    """MASKMANY 10/12 (Khanh): «Đặt lịch xem» in the saved-homes sheet of /m/<name>. A /s/ page of the saved homes, made exactly
    like a broker's many-homes link but 'prepared' and never confirmed, so it stays out of the sent links, the send counts and
    the stats (Khanh: the renter made it, not the broker); client_id None. Remembered in broker_page_ask so the /s/ page says
    «Homes you saved» and the broker's message names the personal page. Returns the token."""
    from . import share as share_db
    token = share_db.create_share_page(broker_id, list(listing_ids), prepared=True, lang="vi", path=path,
                                       origin="m_ask")
    with closing(connect(path)) as conn:
        conn.execute("INSERT OR REPLACE INTO broker_page_ask(token, broker_id, created_at) VALUES (?,?,?)",
                     (token, broker_id, time.time()))
        conn.commit()
    return token


def is_ask_page(token, *, path=None):
    """True when the /s/ page was made by a renter from /m/ «Đặt lịch xem» (create_ask_page)."""
    with closing(connect(path)) as conn:
        return conn.execute("SELECT 1 FROM broker_page_ask WHERE token = ?", (str(token or ""),)).fetchone() is not None


def is_m_page(token, *, path=None):
    """True for any /s/ page that /m/ made: the saved-homes page (broker_page_ask) or the hidden one-home booking page
    (broker_page_share). The broker's booking message then says «Trang cá nhân» (Khanh 10/12)."""
    with closing(connect(path)) as conn:
        t = str(token or "")
        return (conn.execute("SELECT 1 FROM broker_page_ask WHERE token = ?", (t,)).fetchone() is not None
                or conn.execute("SELECT 1 FROM broker_page_share WHERE token = ?", (t,)).fetchone() is not None)


HANDOFF_TTL = 7 * DAY
HANDOFF_MAX = 10
_HANDOFF_RE = re.compile(r"^[0-9a-f]{12}$")


def create_handoff(broker_id, listing_ids, *, now=None, path=None):
    """BROKERKHO-SHORTLIST (04/12): homes a visitor saved on /m/<name>, carried to the renter bot as /start m_<code>.
    The caller keeps only listings on the page. A code lives 7 days; it holds listing ids only, no visitor data."""
    import secrets
    stamp = float(now if now is not None else time.time())
    with closing(connect(path)) as conn:
        conn.execute("DELETE FROM broker_page_handoff WHERE created_at < ?", (stamp - HANDOFF_TTL,))
        while True:
            code = secrets.token_hex(6)
            if not conn.execute("SELECT 1 FROM broker_page_handoff WHERE code = ?", (code,)).fetchone():
                break
        conn.execute("INSERT INTO broker_page_handoff(code, broker_id, listing_ids, created_at) VALUES (?,?,?,?)",
                     (code, broker_id, json.dumps(list(listing_ids)), stamp))
        conn.commit()
    return code


def read_handoff(code, *, now=None, path=None):
    """{"broker_id", "listing_ids"} for a live code: not older than 7 days, the page still open, only the listings still
    on it. Anything else (bad, unknown, expired, nothing left) -> None."""
    if not _HANDOFF_RE.match(str(code or "")):
        return None
    stamp = float(now if now is not None else time.time())
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT broker_id, listing_ids, created_at FROM broker_page_handoff WHERE code = ?",
                           (code,)).fetchone()
    if not row or stamp - row["created_at"] > HANDOFF_TTL or not page_open(row["broker_id"], path):
        return None
    try:
        ids = [str(x) for x in json.loads(row["listing_ids"] or "[]")]
    except ValueError:
        return None
    keep = [lid for lid in ids if listing_on_page(row["broker_id"], lid, path)]
    return {"broker_id": row["broker_id"], "listing_ids": keep} if keep else None


def hidden_listing_ids(broker_id, path=None):
    """Hidden marks that still point at an open listing of the broker (the ones the count C3 shows)."""
    marks = ",".join("?" * len(OPEN_STATUSES))
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT h.listing_id FROM broker_page_hidden h JOIN tg_listings l ON l.id = h.listing_id"
            " WHERE h.broker_id = ? AND l.broker_id = ? AND l.status IN (%s) AND COALESCE(l.duplicate_of, '') = ''"
            " ORDER BY h.hidden_at" % marks, (broker_id, broker_id, *OPEN_STATUSES)).fetchall()
    return [r["listing_id"] for r in rows]


def counts(broker_id, path=None):
    return {"shown": len(shown_listing_ids(broker_id, path)), "hidden": len(hidden_listing_ids(broker_id, path))}


def set_hidden(broker_id, listing_id, hidden, *, now=None, path=None):
    """Hide / show one listing on the page (any tier, Khanh 03/12)."""
    with closing(connect(path)) as conn:
        if hidden:
            conn.execute("INSERT OR IGNORE INTO broker_page_hidden(broker_id, listing_id, hidden_at) VALUES (?,?,?)",
                         (broker_id, listing_id, now or time.time()))
        else:
            conn.execute("DELETE FROM broker_page_hidden WHERE broker_id = ? AND listing_id = ?", (broker_id, listing_id))
        conn.commit()
    return counts(broker_id, path)


# ---------------------------------------------------------------- groups
def _group(conn, row):
    items = conn.execute("SELECT listing_id FROM broker_page_group_items WHERE group_id = ? ORDER BY position, listing_id",
                         (row["id"],)).fetchall()
    return {"id": row["id"], "title": row["title"], "position": row["position"],
            "listing_ids": [i["listing_id"] for i in items]}


def list_groups(broker_id, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT * FROM broker_page_groups WHERE broker_id = ? ORDER BY position, id",
                            (broker_id,)).fetchall()
        return [_group(conn, r) for r in rows]


def valid_group_title(title):
    title = re.sub(r"\s+", " ", str(title or "")).strip()
    return title if 1 <= len(title) <= GROUP_TITLE_MAX else None


def create_group(broker_id, title, *, now=None, path=None):
    title = valid_group_title(title)
    if title is None:
        raise ValueError("bad_title")
    with closing(connect(path)) as conn:
        pos = conn.execute("SELECT COALESCE(MAX(position) + 1, 0) FROM broker_page_groups WHERE broker_id = ?",
                           (broker_id,)).fetchone()[0]
        cur = conn.execute("INSERT INTO broker_page_groups(broker_id, title, position, created_at) VALUES (?,?,?,?)",
                           (broker_id, title, pos, now or time.time()))
        conn.commit()
        return _group(conn, conn.execute("SELECT * FROM broker_page_groups WHERE id = ?", (cur.lastrowid,)).fetchone())


def update_group(broker_id, group_id, *, title=None, listing_ids=None, position=None, path=None):
    """The group after the change, or None when it is not this broker's. `listing_ids` replaces the whole list, order kept."""
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM broker_page_groups WHERE id = ? AND broker_id = ?", (group_id, broker_id)).fetchone()
        if not row:
            return None
        if title is not None:
            clean = valid_group_title(title)
            if clean is None:
                raise ValueError("bad_title")
            conn.execute("UPDATE broker_page_groups SET title = ? WHERE id = ?", (clean, group_id))
        if position is not None:
            conn.execute("UPDATE broker_page_groups SET position = ? WHERE id = ?", (int(position), group_id))
        if listing_ids is not None:
            conn.execute("DELETE FROM broker_page_group_items WHERE group_id = ?", (group_id,))
            seen = set()
            for pos, lid in enumerate(i for i in listing_ids if not (i in seen or seen.add(i))):
                conn.execute("INSERT INTO broker_page_group_items(group_id, listing_id, position) VALUES (?,?,?)",
                             (group_id, lid, pos))
        conn.commit()
        return _group(conn, conn.execute("SELECT * FROM broker_page_groups WHERE id = ?", (group_id,)).fetchone())


def delete_group(broker_id, group_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT id FROM broker_page_groups WHERE id = ? AND broker_id = ?", (group_id, broker_id)).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM broker_page_group_items WHERE group_id = ?", (group_id,))
        conn.execute("DELETE FROM broker_page_groups WHERE id = ?", (group_id,))
        conn.commit()
        return True


# ---------------------------------------------------------------- trust line + phone verification
def canonical_phone(value):
    """Digits only, '84...' written as '0...' (spec 5.5)."""
    digits = re.sub(r"\D", "", str(value or ""))
    if digits.startswith("84") and len(digits) > 9:
        digits = "0" + digits[2:]
    return digits


def trust(broker_id, path=None):
    """{'verified': bool, 'rented_n': int}. Only deals with source 'truenest' count (spec 5.5)."""
    with closing(connect(path)) as conn:
        broker = conn.execute("SELECT phone FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
        ver = conn.execute("SELECT phone FROM broker_phone_verifications WHERE broker_id = ?", (broker_id,)).fetchone()
        n = conn.execute("SELECT COUNT(*) FROM deals WHERE broker_id = ? AND source = 'truenest'", (broker_id,)).fetchone()[0]
    profile = canonical_phone(broker["phone"]) if broker else ""
    return {"verified": bool(ver and profile and ver["phone"] == profile), "rented_n": int(n)}


def verify_phone(broker_id, contact_user_id, contact_phone, *, now=None, path=None):
    """'ok' | 'not_own' | 'mismatch' (spec 5.5). The contact must be the sender's own and match the profile number."""
    if contact_user_id != broker_id:
        return "not_own"
    with closing(connect(path)) as conn:
        broker = conn.execute("SELECT phone FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
        profile = canonical_phone(broker["phone"]) if broker else ""
        sent = canonical_phone(contact_phone)
        if not sent or sent != profile:
            return "mismatch"
        conn.execute("INSERT INTO broker_phone_verifications(broker_id, phone, verified_at) VALUES (?,?,?)"
                     " ON CONFLICT(broker_id) DO UPDATE SET phone = excluded.phone, verified_at = excluded.verified_at",
                     (broker_id, sent, now or time.time()))
        conn.commit()
    return "ok"


def phone_mismatch_text(lang="vi"):
    """C36 (COPY.md)."""
    from webapp import broker_page_copy as copy  # noqa: PLC0415
    return copy.text("C36", lang)


# ---------------------------------------------------------------- LISTINGREPORT L2 (11/12/2026): what visitors do on /m/
# Spec docs/spec/listingreport-2026-12-11.md 3.3-3.8. Counts only: no IP, no User-Agent, no name, no phone. Tables are made
# by db.funnel.migrate (so its 400-day clean-up covers them). Every writer returns True when it counted, False when it did
# not (same visitor inside 30 minutes, a bad input) and never raises: a counter never breaks the page.
import hashlib as _hashlib
import logging as _logging
import secrets as _secrets

_log = _logging.getLogger(__name__)
MPAGE_EVENT_KINDS = ("map", "filter", "compare", "save", "share")
SEEN_MAX = 50                       # cards one «seen» beacon may carry
_VID_RE = re.compile(r"^[A-Za-z0-9]{16,40}$")      # the random visitor code kept 30 days on the visitor's own device (Q1)


def _fnl():
    from . import funnel
    return funnel


def record_page_open(broker_id, slug, src="unknown", visitor_key=None, now=None, path=None):
    """One open of the list page /m/<name> (3.3). Same visitor inside 30 minutes = one open."""
    fnl = _fnl()
    try:
        now = fnl._now(now)
        with closing(connect(path)) as conn:
            fnl.migrate(conn)
            if visitor_key and fnl._same_visitor_recently(conn, "m/%s" % str(slug)[:60], visitor_key, now):
                conn.commit()
                return False
            day = fnl.vn_day(now)
            src = src if src in fnl._SRC_SET else "unknown"
            conn.execute("INSERT INTO mpage_opens(day, broker_id, src, opens, last_at) VALUES (?,?,?,1,?)"
                         " ON CONFLICT(day, broker_id, src) DO UPDATE SET opens = opens + 1,"
                         " last_at = MAX(last_at, excluded.last_at)", (day, int(broker_id), src, now))
            fnl._write_src(conn, day, "m/%s" % str(slug)[:60], "", src)
            conn.commit()
        return True
    except Exception:
        _log.exception("broker_page.record_page_open failed")
        return False


def record_page_event(broker_id, kind, visitor_key=None, now=None, path=None):
    """One behaviour event (3.6). Same visitor + same kind on the same page inside 30 minutes = one."""
    if kind not in MPAGE_EVENT_KINDS:
        return False
    fnl = _fnl()
    try:
        now = fnl._now(now)
        with closing(connect(path)) as conn:
            fnl.migrate(conn)
            if visitor_key and fnl._same_visitor_recently(conn, "mev#%d#%s" % (int(broker_id), kind), visitor_key, now):
                conn.commit()
                return False
            conn.execute("INSERT INTO mpage_events(day, broker_id, kind, n) VALUES (?,?,?,1)"
                         " ON CONFLICT(day, broker_id, kind) DO UPDATE SET n = n + 1", (fnl.vn_day(now), int(broker_id), kind))
            conn.commit()
        return True
    except Exception:
        _log.exception("broker_page.record_page_event failed")
        return False


def record_impressions(broker_id, listing_ids, visitor_key=None, now=None, path=None):
    """Cards that stayed on screen >= 1 second (3.8): one batch, +1 per card. The batch is deduped as a whole per
    (page, visitor) for 30 minutes. `listing_ids` must already be checked against the page by the caller."""
    ids = []
    for lid in listing_ids or []:
        lid = str(lid or "")
        if lid and lid not in ids:
            ids.append(lid)
    ids = ids[:SEEN_MAX]
    if not ids:
        return False
    fnl = _fnl()
    try:
        now = fnl._now(now)
        with closing(connect(path)) as conn:
            fnl.migrate(conn)
            if visitor_key and fnl._same_visitor_recently(conn, "mimp#%d" % int(broker_id), visitor_key, now):
                conn.commit()
                return False
            day = fnl.vn_day(now)
            for lid in ids:
                conn.execute("INSERT INTO mpage_impressions(day, broker_id, listing_id, n) VALUES (?,?,?,1)"
                             " ON CONFLICT(day, broker_id, listing_id) DO UPDATE SET n = n + 1", (day, int(broker_id), lid))
            conn.commit()
        return True
    except Exception:
        _log.exception("broker_page.record_impressions failed")
        return False


def valid_visitor_code(vid):
    return isinstance(vid, str) and bool(_VID_RE.match(vid))


def record_visitor(broker_id, vid, now=None, path=None):
    """Q1(a) (Khanh 11/12): the random code the visitor's own browser keeps 30 days -> one row per (day, page, hash). The hash is
    sha256(this broker's fixed salt | code)[:16], so a code means nothing on another page and cannot be read back."""
    if not valid_visitor_code(vid):
        return False
    fnl = _fnl()
    try:
        now = fnl._now(now)
        with closing(connect(path)) as conn:
            fnl.migrate(conn)
            row = conn.execute("SELECT salt FROM mpage_vsalt WHERE broker_id=?", (int(broker_id),)).fetchone()
            if row:
                salt = row[0]
            else:
                conn.execute("INSERT OR IGNORE INTO mpage_vsalt(broker_id, salt) VALUES (?,?)", (int(broker_id), _secrets.token_hex(16)))
                salt = conn.execute("SELECT salt FROM mpage_vsalt WHERE broker_id=?", (int(broker_id),)).fetchone()[0]
            vkey = _hashlib.sha256(("%s|%s" % (salt, vid)).encode("utf-8")).hexdigest()[:16]
            cur = conn.execute("INSERT OR IGNORE INTO mpage_visitors(day, broker_id, vkey) VALUES (?,?,?)",
                               (fnl.vn_day(now), int(broker_id), vkey))
            conn.commit()
            return cur.rowcount > 0
    except Exception:
        _log.exception("broker_page.record_visitor failed")
        return False
