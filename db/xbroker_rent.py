"""XRENTCONFIRM (Khanh 29/11): broker A reports "rented" on a listing that belongs to broker B.

A's report never changes B's listing. It queues ONE private question to B ("MG A báo căn X đã cho
thuê - đúng không?", buttons "Đúng, đã thuê" / "Chưa thuê"). Only B's yes moves the listing to rented,
through listing_rules.change_listing_status (-> db.set_listing_status, the one writer, so RENTNOTIFY
and the XBROKER2 "Đã thuê" label fire as for any rented path). B's no keeps the listing and tells A in
one short line. A's own listings are untouched by this module (the caller keeps the old behaviour).

Ownership is checked here on the server: ``answer`` only acts for the listing's owner.
Hooked from db.deals.create_deal and db.deal_outcome.record_listing_outcome ("closed"); A's deal and
commission are written first and are never blocked by this step.
"""
import logging
import sqlite3
import uuid
from contextlib import closing

from .core import connect, _now

log = logging.getLogger(__name__)

NTYPE = "xrent_confirm"

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS xrent_confirm ("
    " id TEXT PRIMARY KEY, listing_id TEXT NOT NULL, owner_id INTEGER NOT NULL,"
    " reporter_id INTEGER NOT NULL, source TEXT, status TEXT NOT NULL DEFAULT 'pending',"
    " created_at REAL NOT NULL, answered_at REAL)",
    "CREATE INDEX IF NOT EXISTS idx_xrent_confirm_listing ON xrent_confirm(listing_id, reporter_id, status)",
)


def _ensure(conn):
    for ddl in _SCHEMA:
        conn.execute(ddl)


def get(confirm_id, path=None):
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT * FROM xrent_confirm WHERE id = ?", (confirm_id,)).fetchone()
        except sqlite3.OperationalError:
            return None
        return dict(row) if row else None


def _broker_name(broker_id, path=None):
    from .brokers import get_broker
    b = get_broker(broker_id, path=path) or {}
    return (b.get("display_name") or b.get("name") or (("@" + b["username"]) if b.get("username") else "")
            or "một môi giới")


def _listing_name(listing_id, path=None):
    from . import listing_rules
    from .listings import get_listing
    try:
        return listing_rules.listing_display_name((get_listing(listing_id, path=path) or {}).get("parsed") or {}) or "căn"
    except Exception:
        return "căn"


def report_rented(reporter_id, listing_id, source="deal", path=None):
    """A says listing_id is rented. Returns {"kind": ...}:
    "own" (A owns it: the caller keeps its old path), "not_found", "already" (listing already rented),
    "asked" (question queued to the owner, ``confirm_id``), "pending" (the same question is still open).
    Never raises and never changes the listing."""
    try:
        from .ownership import owner_of
        owner = owner_of("listing", listing_id, path=path)
        if owner is None:
            return {"kind": "not_found"}
        if owner == reporter_id:
            return {"kind": "own"}
        from .listings import get_listing
        if (get_listing(listing_id, path=path) or {}).get("status") == "rented":
            return {"kind": "already"}
        now = _now()
        with closing(connect(path)) as conn:
            _ensure(conn)
            conn.execute("BEGIN IMMEDIATE")
            open_row = conn.execute(
                "SELECT id FROM xrent_confirm WHERE listing_id = ? AND reporter_id = ? AND status = 'pending'",
                (listing_id, reporter_id)).fetchone()
            if open_row:
                conn.rollback()
                return {"kind": "pending", "confirm_id": open_row["id"]}
            cid = "xrc:" + uuid.uuid4().hex[:12]
            conn.execute(
                "INSERT INTO xrent_confirm (id, listing_id, owner_id, reporter_id, source, status, created_at)"
                " VALUES (?,?,?,?,?, 'pending', ?)", (cid, listing_id, owner, reporter_id, source, now))
            conn.commit()
        from .notify import queue_notification
        queue_notification(NTYPE, path=path, payload={
            "broker_id": owner, "confirm_id": cid, "listing_id": listing_id,
            "reporter_name": _broker_name(reporter_id, path), "listing_name": _listing_name(listing_id, path)})
        return {"kind": "asked", "confirm_id": cid}
    except Exception:
        log.exception("xrent report failed for %s", listing_id)
        return {"kind": "error"}


def confirm_text(payload, pronoun):
    """The question the owner reads (built at send time so the address form is the owner's current one)."""
    return (f"MG {payload.get('reporter_name') or 'một môi giới'} báo căn {payload.get('listing_name') or 'này'}"
            f" đã cho thuê — đúng không {pronoun} ạ?")


def answer(confirm_id, owner_id, yes, path=None):
    """The owner's tap. Returns {"ok", "kind"}: "rented" (listing moved), "kept" (stays open),
    "not_owner" (nothing written), "already" (answered before), "not_found", "write_failed"."""
    row = get(confirm_id, path=path)
    if not row:
        return {"ok": False, "kind": "not_found"}
    if row["owner_id"] != owner_id:
        return {"ok": False, "kind": "not_owner"}
    with closing(connect(path)) as conn:      # one conditional write: only the first tap wins
        cur = conn.execute("UPDATE xrent_confirm SET status = ?, answered_at = ? WHERE id = ? AND status = 'pending'",
                           ("yes" if yes else "no", _now(), confirm_id))
        conn.commit()
        if cur.rowcount != 1:
            return {"ok": False, "kind": "already"}
    from .notify import queue_notification
    name = _listing_name(row["listing_id"], path)
    if not yes:
        queue_notification("broker_text", path=path, payload={
            "broker_id": row["reporter_id"],
            "text": f"MG {_broker_name(owner_id, path)} cho biết căn {name} chưa cho thuê, căn vẫn mở ạ."})
        return {"ok": True, "kind": "kept"}
    from . import listing_rules
    result = listing_rules.change_listing_status(owner_id, row["listing_id"], "rented", source="bot", path=path)
    if not result.get("ok"):
        return {"ok": False, "kind": "write_failed", "result": result.get("kind")}
    queue_notification("broker_text", path=path, payload={
        "broker_id": row["reporter_id"],
        "text": f"MG {_broker_name(owner_id, path)} đã xác nhận căn {name} cho thuê rồi ạ."})
    return {"ok": True, "kind": "rented", "changed": result.get("kind") == "changed"}
