"""FEERENT 3 (Khanh 11/12): the fee uses the listed price AT DEAL TIME, but a price cut made after the TrueNest renter
opened the home is flagged for the admin page and the ops bot, with both prices. Every cut, no threshold yet.
Spec: docs/design/feerent-spec-2026-12-11.md section 8. The table is created lazily here (db/core.py is not touched)."""
import sqlite3
import time
from contextlib import closing

from .core import connect

_SCHEMA = """
CREATE TABLE IF NOT EXISTS deal_price_flags (
    deal_id TEXT PRIMARY KEY, broker_id INTEGER, listing_id TEXT, request_id TEXT, opened_at REAL,
    price_open_vnd INTEGER, price_deal_vnd INTEGER, at REAL
)"""
_COLS = ("deal_id", "broker_id", "listing_id", "request_id", "opened_at", "price_open_vnd", "price_deal_vnd", "at")


def opened_at(request_id, listing_id, path=None):
    """When the renter first opened the home: the earliest shortlist row or page click/photo open; None if never."""
    stamps = []
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT MIN(created_at) FROM renter_shortlist WHERE request_id=? AND listing_id=?",
                               (request_id, str(listing_id))).fetchone()
            if row and row[0] is not None:
                stamps.append(float(row[0]))
            row = conn.execute(
                "SELECT MIN(e.created_at) FROM renter_page_events e JOIN renter_suggestion_pages p ON p.token=e.page_token "
                "WHERE p.request_id=? AND e.listing_id=? AND e.kind IN ('click_listing','open_photo')",
                (request_id, str(listing_id))).fetchone()
            if row and row[0] is not None:
                stamps.append(float(row[0]))
        except sqlite3.OperationalError:
            pass
    return min(stamps) if stamps else None


def price_at(listing_id, ts, path=None):
    """The listed price at moment ts from listing_history.price_history; the first price when ts is before every
    point; None when the home has no price point."""
    from .listing_history import price_history
    points = price_history(str(listing_id), path=path)
    if not points:
        return None
    price = points[0]["price_vnd"]
    for p in points:
        if p["at"] is None or p["at"] <= ts:
            price = p["price_vnd"]
    return price


def may_have_cut(conn, listing_id):
    """Cheap pre-check on the caller's open connection (no new connection): has this home's price ever been changed?
    A home whose price never changed cannot have been cut, so create_deal skips check_deal (Khanh 11/12: «không làm
    chậm app»; check_deal opens several connections, ~27 ms)."""
    if not listing_id:
        return False
    try:
        return conn.execute("SELECT 1 FROM listing_changes WHERE listing_id=? AND field='parsed.price_vnd' LIMIT 1",
                            (str(listing_id),)).fetchone() is not None
    except sqlite3.OperationalError:          # a database from before LISTINGHIST: let check_deal decide
        return True


def _ensure(conn):
    conn.execute(_SCHEMA)


def check_deal(deal_id, path=None):
    """Write (once) and return the flag row when the home's price fell between the renter opening it and the deal."""
    with closing(connect(path)) as conn:
        deal = conn.execute("SELECT id, broker_id, listing_id, renter_request_id, source, created_at FROM deals "
                            "WHERE id=?", (deal_id,)).fetchone()
    if not deal or deal["source"] != "truenest" or not deal["listing_id"] or not deal["renter_request_id"]:
        return None
    opened = opened_at(deal["renter_request_id"], deal["listing_id"], path)
    if opened is None:
        return None
    p_open = price_at(deal["listing_id"], opened, path)
    p_deal = price_at(deal["listing_id"], deal["created_at"], path)
    if not p_open or not p_deal or not p_deal < p_open:
        return None
    row = {"deal_id": deal["id"], "broker_id": deal["broker_id"], "listing_id": deal["listing_id"],
           "request_id": deal["renter_request_id"], "opened_at": opened, "price_open_vnd": int(p_open),
           "price_deal_vnd": int(p_deal), "at": float(time.time())}
    with closing(connect(path)) as conn:
        _ensure(conn)
        conn.execute("INSERT OR IGNORE INTO deal_price_flags (%s) VALUES (%s)" % (", ".join(_COLS), ", ".join("?" * len(_COLS))),
                     tuple(row[c] for c in _COLS))
        conn.commit()
    return row


def flags(since_ts=0, path=None):
    """Flag rows (dicts) with at >= since_ts, oldest first."""
    with closing(connect(path)) as conn:
        try:
            rows = conn.execute("SELECT * FROM deal_price_flags WHERE at >= ? ORDER BY at, deal_id",
                                (float(since_ts or 0),)).fetchall()
        except sqlite3.OperationalError:
            return []
    return [dict(r) for r in rows]
