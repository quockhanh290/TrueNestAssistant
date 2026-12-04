"""BROKER-KHO (03/12/2026): the broker's own stock page /m/<name>. Spec: docs/spec/broker-kho-page-2026-12-03.md.

Pure domain module (R24): no telegram, no HTTP, no DOM. Schema, name rules (/m/<name>), the trust line, hidden listings,
listing groups and phone verification. Rendering and routes live in webapp/broker_page.py.

Tier: one feature code, s_stock = premium (db/gate.py FEATURE_TIER). A page is OPEN when the row exists, the broker may use
s_stock and the broker is not banned; anything else is the same shared 404 (spec 6).
"""
from __future__ import annotations

import re
import time
import unicodedata
from contextlib import closing
from datetime import datetime, timedelta, timezone

from .core import connect

DAY = 86400.0
RENAME_GAP = 30 * DAY          # one rename per 30 days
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
_SLUG_RE = re.compile(r"^[a-z](?:[a-z0-9]|-(?=[a-z0-9])){2,29}$")
_FALLBACK_NAME = "moi-gioi"


class SlugError(Exception):
    """Base of the rename refusals; .code is the API error code."""
    code = "bad_slug"


class BadSlug(SlugError):
    code = "bad_slug"


class SlugTaken(SlugError):
    code = "slug_taken"

    def __init__(self, suggest):
        super().__init__(suggest)
        self.suggest = suggest


class RenameTooSoon(SlugError):
    code = "rename_too_soon"

    def __init__(self, until):
        super().__init__(until)
        self.until = until


# ---------------------------------------------------------------- schema
def migrate(conn):
    """The six BROKER-KHO tables. Idempotent; never touches clients or brokers (spec 2)."""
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
""" % ",".join("'%s'" % x for x in LIST_STYLES))


# ---------------------------------------------------------------- name rules
def validate_slug(text):
    """Pure: the lower-cased name, or ValueError (spec 5.1). No accents, no '_', 3-30 chars, starts with a letter."""
    value = str(text or "").strip().lower()
    if not _SLUG_RE.match(value):
        raise ValueError("bad_slug")
    return value


def _fold(text):
    text = unicodedata.normalize("NFD", str(text or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def _taken(conn, slug, broker_id, now):
    """True when `slug` is a reserved name, another broker's name or another broker's unexpired old name (spec 5.3)."""
    if slug in RESERVED_SLUGS:
        return True
    row = conn.execute("SELECT broker_id FROM broker_pages WHERE slug = ?", (slug,)).fetchone()
    if row and row["broker_id"] != broker_id:
        return True
    row = conn.execute("SELECT broker_id FROM broker_page_aliases WHERE slug = ? AND expires_at > ?",
                       (slug, now)).fetchone()
    return bool(row and row["broker_id"] != broker_id)


def _suggest(conn, base, broker_id, now):
    slug = re.sub(r"[^a-z0-9]+", "-", _fold(base)).strip("-")[:30].strip("-")
    if not _SLUG_RE.match(slug):
        slug = _FALLBACK_NAME
    if not _taken(conn, slug, broker_id, now):
        return slug
    n = 2
    while True:
        tail = "-%d" % n
        cand = slug[:30 - len(tail)].rstrip("-") + tail
        if _SLUG_RE.match(cand) and not _taken(conn, cand, broker_id, now):
            return cand
        n += 1


def suggest_slug(base, broker_id=None, *, now=None, path=None):
    """Free name from a broker's name: accents dropped, hyphens, then -2, -3... (spec 5.3)."""
    with closing(connect(path)) as conn:
        return _suggest(conn, base, broker_id, now or time.time())


# ---------------------------------------------------------------- page row
def _page(conn, broker_id):
    row = conn.execute("SELECT * FROM broker_pages WHERE broker_id = ?", (broker_id,)).fetchone()
    return dict(row) if row else None


def get_page(broker_id, path=None):
    with closing(connect(path)) as conn:
        return _page(conn, broker_id)


def get_or_create_page(broker_id, name="", *, now=None, path=None):
    """The broker's page row; the first call creates it with a suggested name (not a rename, spec 5.3)."""
    now = now or time.time()
    with closing(connect(path)) as conn:
        page = _page(conn, broker_id)
        if page:
            return page
        if not name:
            row = conn.execute("SELECT display_name, name FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
            name = (row["display_name"] or row["name"]) if row else ""
        conn.execute("BEGIN IMMEDIATE")
        page = _page(conn, broker_id)
        if not page:
            conn.execute("INSERT INTO broker_pages(broker_id, slug, created_at, updated_at) VALUES (?,?,?,?)",
                         (broker_id, _suggest(conn, name, broker_id, now), now, now))
            page = _page(conn, broker_id)
        conn.commit()
        return page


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


def rename(broker_id, new_slug, *, now=None, path=None):
    """Change the name (spec 5.4). Returns the page row. Raises BadSlug, SlugTaken(suggest), RenameTooSoon(until)."""
    now = now or time.time()
    low = str(new_slug or "").strip().lower()
    with closing(connect(path)) as conn:
        if low in RESERVED_SLUGS:                       # a reserved word reads as taken even when it is too short ('v3')
            raise SlugTaken(_suggest(conn, low, broker_id, now))
    try:
        slug = validate_slug(new_slug)
    except ValueError:
        raise BadSlug() from None
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        page = _page(conn, broker_id)
        if not page:
            conn.rollback()
            raise BadSlug()
        if slug == page["slug"].lower():
            conn.rollback()
            return page                                   # the same name again: free, not a rename
        if _taken(conn, slug, broker_id, now):
            conn.rollback()
            raise SlugTaken(_suggest(conn, slug, broker_id, now))
        changed = page["slug_changed_at"]
        if changed is not None and now < changed + RENAME_GAP:
            conn.rollback()
            raise RenameTooSoon(changed + RENAME_GAP)
        conn.execute("INSERT OR REPLACE INTO broker_page_aliases(slug, broker_id, created_at, expires_at)"
                     " VALUES (?,?,?,?)", (page["slug"].lower(), broker_id, now, now + ALIAS_TTL))
        conn.execute("DELETE FROM broker_page_aliases WHERE slug = ? AND broker_id = ?", (slug, broker_id))
        conn.execute("UPDATE broker_pages SET slug = ?, slug_changed_at = ?, updated_at = ? WHERE broker_id = ?",
                     (slug, now, now, broker_id))
        conn.commit()
        return _page(conn, broker_id)


def can_rename_after(page):
    changed = (page or {}).get("slug_changed_at")
    return None if changed is None else changed + RENAME_GAP


def revoke_slug(broker_id, actor_id, *, now=None, path=None):
    """Admin only (spec 5.6): a fresh name from 'moi-gioi', no redirect from the old one, rename counter reset."""
    now = now or time.time()
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not _page(conn, broker_id):
            conn.rollback()
            return None
        conn.execute("DELETE FROM broker_page_aliases WHERE broker_id = ?", (broker_id,))
        conn.execute("UPDATE broker_pages SET slug = ?, slug_changed_at = NULL, updated_at = ? WHERE broker_id = ?",
                     ("tmp-revoke-%d" % broker_id, now, broker_id))
        new = _suggest(conn, _FALLBACK_NAME, broker_id, now)
        conn.execute("UPDATE broker_pages SET slug = ? WHERE broker_id = ?", (new, broker_id))
        conn.commit()
        return new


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
