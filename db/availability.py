"""AVAIL L1 (Khanh 10/12/2026): «căn còn trống». Spec docs/design/availability-spec-2026-12-10.md (sections 1-3, 5, 8, 11).

Two layers, kept apart:
- a broker's own listing (tg_listings.status, confirmed_at) is changed ONLY by that broker, never from here;
- the TrueNest catalogue card (kho: /kho, renter bot, renter_stock) reads kho_age.excluded_ids, which reads the
  "group freshness" this module writes (table kho_group_fresh).

When listing L is confirmed (new post E1, repost E2, "Còn trống" E3), every listing that passes the gate of spec 1.2
with L (two different brokers, rule F sure, >= AVAIL_MIN_SHARED_PHOTOS shared photos, price gap <= AVAIL_MAX_PRICE_GAP_PCT,
no admin "different" label; direct edges only, never transitive) gets kho_group_fresh = max(old, fresh_ts(L)).

Invariant (spec 3, test 1): this module never writes tg_listings, listing_refresh_log or any log of another broker.
Domain layer: no Telegram, no webapp import. Every hook is wrapped by the caller; a failure here never blocks the
broker's own action.
"""
import json
import logging
import re
import sqlite3
import time
from contextlib import closing

from db.core import connect

log = logging.getLogger(__name__)

DAY = 86400.0
_EPS = 1.0
NEW_POST_KINDS = ("new_post", "repost")       # spec 2.1 applies to these (E1, E2)
KINDS = NEW_POST_KINDS + ("confirm",)         # E3 (and later E7/E8 of L3) = "confirm"
COPY_JACCARD = 0.9                            # spec 2.1: a verbatim copy of a peer's post does not refresh that peer
LIVE = "submitted"


# ---- settings -----------------------------------------------------------------------------------------------------

def _get(key, path=None):
    from . import settings
    return settings.get(key, path)


def enabled(path=None):
    """AVAIL_ENABLED. Spec 8: on on staging, off on prod until the gate. An explicit value (Quản trị or env) wins;
    left at its default it follows TRUENEST_ENV (staging = on). Unreadable -> off (nothing changes)."""
    import os
    try:
        from . import settings
        if settings.source_of("AVAIL_ENABLED", path) == "code":
            return os.environ.get("TRUENEST_ENV", "").strip().lower() == "staging"
        return bool(settings.get("AVAIL_ENABLED", path))
    except Exception:
        return False


def _int(key, path=None):
    return int(_get(key, path))


# ---- schema -------------------------------------------------------------------------------------------------------

def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_group_fresh (
        listing_id TEXT PRIMARY KEY, fresh_at REAL NOT NULL, source_listing_id TEXT, kind TEXT, at REAL NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS availability_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id TEXT NOT NULL, source_listing_id TEXT,
        source_broker_id INTEGER, kind TEXT NOT NULL, impact TEXT NOT NULL, old_value REAL, new_value REAL,
        at REAL NOT NULL)""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_availability_events_at ON availability_events(at)")


# ---- the gate of spec 1.2 -----------------------------------------------------------------------------------------

def _price(item_parsed):
    try:
        value = float((item_parsed or {}).get("price_vnd") or 0)
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def price_gap_pct(a, b):
    """Gap in % of the lower price; None when one side has no price (spec 1.2.4: a missing price passes)."""
    if a is None or b is None:
        return None
    return abs(a - b) * 100.0 / min(a, b)


def _words(text):
    return set(re.findall(r"\w+", str(text or "").lower()))


def jaccard(a, b):
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / len(wa | wb)


def _parsed(row):
    try:
        out = json.loads(row["parsed"] or "{}")
    except (TypeError, ValueError):
        return {}
    return out if isinstance(out, dict) else {}


def peers(conn, listing_id, path=None, snap=None):
    """[(peer_id, shared_photos, price_gap_pct_or_None)]: the live listings of OTHER brokers that pass the gate of
    spec 1.2 with ``listing_id``. Direct edges only (spec 1.3). Banned brokers neither send nor receive (spec 7)."""
    from . import kho_review, same_home, same_unit, unit_pick
    labeled = _labeled_same_peers(conn, listing_id, path)
    snap = snap or same_unit.Snapshot(conn)
    me = snap.listing(conn, listing_id)
    if me is None or not me.hashes:
        return sorted(labeled)
    min_photos = _int("AVAIL_MIN_SHARED_PHOTOS", path)
    max_gap = float(_get("AVAIL_MAX_PRICE_GAP_PCT", path))
    brokers = set()
    for value in me.hashes:
        brokers.update(tag for _, tag in snap.index.near(value))
    brokers.discard(me.broker)
    if not brokers:
        return sorted(labeled)
    banned = unit_pick.banned_brokers(list(brokers | {me.broker}), path)
    if me.broker in banned:
        return []
    cands = [item for item in snap.listings.values()
             if item.broker in brokers and item.broker not in banned and item.id != me.id]
    if not cands:
        return sorted(labeled)
    ids = [me.id] + [item.id for item in cands]
    marks = ",".join("?" * len(ids))
    rows = {r["id"]: r for r in conn.execute(
        "SELECT id, status, parsed FROM tg_listings WHERE id IN (%s)" % marks, ids).fetchall()}
    my_price = _price(_parsed(rows[me.id])) if me.id in rows else None
    different = {frozenset((a, b)) for a, b, label in kho_review.current_label_rows(ids, conn) if label == "different"}
    out = []
    blocked = []
    for item in cands:
        if item.id in labeled:
            continue
        row = rows.get(item.id)
        if row is None or row["status"] != LIVE:
            continue
        if same_unit.same_broker(me, item):
            continue
        if frozenset((me.id, item.id)) in different:
            continue
        verdict = same_home.judge_same_home(me, item, ctx=snap)
        if verdict.label != same_home.SURE or not verdict.reasons:
            continue
        if not str(verdict.reasons[0]).startswith(("photo:", "photo-set:")) or verdict.score < min_photos:
            continue
        gap = price_gap_pct(my_price, _price(_parsed(row)))
        if gap is not None and gap > max_gap + 1e-9:
            blocked.append((me.id, item.id, int(verdict.score), ["gap:%d" % int(round(gap))]))
            continue
        out.append((item.id, int(verdict.score), gap))
    if blocked and enabled(path):
        try:
            kho_review.offer_pairs(blocked, source="avail", path=path)
        except Exception:
            log.exception("availability: queueing price-blocked pairs failed for %s", listing_id)
    out.extend(p for p in labeled.values() if p[0] not in {o[0] for o in out})
    return sorted(out)


def _labeled_same_peers(conn, listing_id, path=None):
    """{peer_id: (peer_id, shared, gap)}: live listings of other, unbanned brokers that Khanh labelled «same» directly
    with ``listing_id`` (Khanh 10/12): no price or photo gate, no bridging."""
    from . import kho_review, unit_pick
    try:
        mine = conn.execute("SELECT broker_id FROM tg_listings WHERE id=?", (str(listing_id),)).fetchone()
        others = [b if a == listing_id else a for a, b, label in kho_review.current_label_rows(None, conn)
                  if label == "same" and listing_id in (a, b)]
        if mine is None or not others:
            return {}
        marks = ",".join("?" * len(others))
        rows = conn.execute("SELECT id, broker_id, status FROM tg_listings WHERE id IN (%s)" % marks, others).fetchall()
        rows = [r for r in rows if r["status"] == LIVE and r["broker_id"] != mine["broker_id"]]
        banned = unit_pick.banned_brokers([mine["broker_id"]] + [r["broker_id"] for r in rows], path)
        if mine["broker_id"] in banned:
            return {}
        return {r["id"]: (r["id"], 0, None) for r in rows if r["broker_id"] not in banned}
    except Exception:
        log.exception("availability: labelled-same lookup failed for %s", listing_id)
        return {}


# ---- write side ---------------------------------------------------------------------------------------------------

def on_confirmed(listing_id, kind="confirm", at=None, origin_ts=None, path=None):
    """E1 (new_post), E2 (repost), E3 (confirm): refresh the catalogue card of every peer (spec 2, 3).
    Writes only kho_group_fresh + availability_events. Returns the number of peers refreshed (0 when off)."""
    if kind not in KINDS or not enabled(path):
        return 0
    at = time.time() if at is None else float(at)
    if kind in NEW_POST_KINDS:
        origin = at if origin_ts is None else float(origin_ts)
        if at - origin > _int("AVAIL_NEW_POST_DAYS", path) * DAY + _EPS:      # spec 2.1: an old post refreshes nobody
            return 0
    from . import listings
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM tg_listings WHERE id=?", (str(listing_id),)).fetchone()
        if row is None or row["status"] != LIVE:
            return 0
        me = listings._listing_dict(row)
        fresh = listings.fresh_ts(dict(me, confirmed_at=me.get("confirmed_at") or me.get("created_at")), path=path)
        found = peers(conn, me["id"], path=path)
        if kind in NEW_POST_KINDS and found:
            texts = {r["id"]: r["raw_text"] for r in conn.execute(
                "SELECT id, raw_text FROM tg_listings WHERE id IN (%s)" % ",".join("?" * len(found)),
                [p for p, _, _ in found]).fetchall()}
            found = [p for p in found if jaccard(me.get("raw_text"), texts.get(p[0])) < COPY_JACCARD]
        if not found:
            return 0
        migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        done = 0
        for peer_id, _, _ in found:
            old = conn.execute("SELECT fresh_at FROM kho_group_fresh WHERE listing_id=?", (peer_id,)).fetchone()
            old_value = old["fresh_at"] if old else None
            if old_value is not None and old_value >= fresh:
                continue
            conn.execute("INSERT INTO kho_group_fresh(listing_id, fresh_at, source_listing_id, kind, at)"
                         " VALUES (?,?,?,?,?) ON CONFLICT(listing_id) DO UPDATE SET fresh_at=excluded.fresh_at,"
                         " source_listing_id=excluded.source_listing_id, kind=excluded.kind, at=excluded.at",
                         (peer_id, fresh, me["id"], kind, at))
            conn.execute("INSERT INTO availability_events(listing_id, source_listing_id, source_broker_id, kind, impact,"
                         " old_value, new_value, at) VALUES (?,?,?,?,?,?,?,?)",
                         (peer_id, me["id"], me.get("broker_id"), kind, "kho_fresh", old_value, fresh, at))
            done += 1
        conn.commit()
    return done


def hook_confirmed(listing_id, kind, at=None, origin_ts=None, path=None):
    """The call sites' wrapper: a failure is logged and never reaches the broker's flow (spec 2)."""
    try:
        return on_confirmed(listing_id, kind, at=at, origin_ts=origin_ts, path=path)
    except Exception:
        log.exception("availability hook failed for %s (%s)", listing_id, kind)
        return 0


# ---- read side ----------------------------------------------------------------------------------------------------

def group_fresh_map(conn, ids=None):
    """{listing_id: fresh_at} from kho_group_fresh. A missing table (old database) gives {} (R14)."""
    try:
        if ids is None:
            rows = conn.execute("SELECT listing_id, fresh_at FROM kho_group_fresh").fetchall()
        else:
            ids = [str(i) for i in ids]
            if not ids:
                return {}
            rows = []
            for start in range(0, len(ids), 500):
                part = ids[start:start + 500]
                rows += conn.execute("SELECT listing_id, fresh_at FROM kho_group_fresh WHERE listing_id IN (%s)"
                                     % ",".join("?" * len(part)), part).fetchall()
    except sqlite3.OperationalError:
        return {}
    return {r[0]: r[1] for r in rows}


def kho_fresh_ts(conn, listing, own=None, group=None, path=None):
    """Catalogue freshness of one copy: max(own freshness, group freshness) (spec 1.4.3). Off -> own freshness."""
    from . import kho_age
    own = kho_age._freshness(listing) if own is None else own
    if not enabled(path):
        return own
    if group is None:
        group = group_fresh_map(conn, [listing["id"]]).get(listing["id"])
    return max(own, group or 0)


def _own_age_days(row, now):
    from . import listings
    base = listings.confirmed_ts(row) or row.get("created_at") or now
    return (now - listings.fresh_ts(dict(row, confirmed_at=base))) / DAY


def own_state(row, now=None, path=None):
    """'ok' | 'uncertain' | 'hidden' for /s/ by the listing's OWN age (spec 5). Off, or not a live status -> 'ok'."""
    if not row or row.get("status") not in (LIVE, "uncertain") or not enabled(path):
        return "ok"
    now = time.time() if now is None else now
    days = _own_age_days(row, now)
    if days > _int("AVAIL_HIDE_DAYS", path):
        return "hidden"
    if days > _int("AVAIL_UNCERTAIN_DAYS", path):
        return "uncertain"
    return "ok"


def own_hidden_ids(conn, ids, now=None, path=None):
    """Ids whose own age is past AVAIL_HIDE_DAYS (spec 3). For /s/, never for the kho."""
    from . import listings
    ids = [str(i) for i in ids or ()]
    if not ids or not enabled(path):
        return set()
    out = set()
    for start in range(0, len(ids), 500):
        part = ids[start:start + 500]
        for row in conn.execute("SELECT * FROM tg_listings WHERE id IN (%s)" % ",".join("?" * len(part)), part):
            if own_state(listings._listing_dict(row), now, path) == "hidden":
                out.add(row["id"])
    return out


def admin_check(key, value, path=None):
    """Quản trị refuses AVAIL_HIDE_DAYS <= AVAIL_UNCERTAIN_DAYS (spec 8). Returns True when the pair is valid."""
    if key not in ("AVAIL_HIDE_DAYS", "AVAIL_UNCERTAIN_DAYS"):
        return True
    hide = value if key == "AVAIL_HIDE_DAYS" else _int("AVAIL_HIDE_DAYS", path)
    unsure = value if key == "AVAIL_UNCERTAIN_DAYS" else _int("AVAIL_UNCERTAIN_DAYS", path)
    return int(hide) > int(unsure)


__all__ = ["enabled", "migrate", "peers", "on_confirmed", "hook_confirmed", "group_fresh_map", "kho_fresh_ts",
           "own_state", "own_hidden_ids", "admin_check", "price_gap_pct", "jaccard"]
