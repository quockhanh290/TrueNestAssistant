"""XRENTCONFIRM (Khanh 29/11): broker A reports "rented" on a listing that belongs to broker B.

A's report never changes B's listing. It queues ONE private question to B ("MG A báo căn X đã cho
thuê - đúng không?", buttons "Đúng, đã thuê" / "Chưa thuê"). Only B's yes moves the listing to rented,
through listing_rules.change_listing_status (-> db.set_listing_status, the one writer, so RENTNOTIFY
and the XBROKER2 "Đã thuê" label fire as for any rented path). B's no keeps the listing and tells A in
one short line. A's own listings are untouched by this module (the caller keeps the old behaviour).

Row status: pending -> yes | no (B answered) | closed (nothing left to ask: listing gone / already rented,
send failed, A withdrew the report, or the question went stale after PENDING_TTL_S).
Ownership is checked here on the server: ``answer`` only acts for the listing's owner. A's lines never carry
B's house number or contact (public_title, as xbroker_confirm._notify_confirmed).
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
PENDING_TTL_S = 7 * 86400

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


def _listing_name(listing_id, path=None):
    """The owner's own full name of the home (only ever shown to the owner)."""
    from . import listing_rules
    from .listings import get_listing
    try:
        return listing_rules.listing_display_name((get_listing(listing_id, path=path) or {}).get("parsed") or {}) or "căn"
    except Exception:
        return "căn"


def _public_name(listing_id, path=None):
    """What the reporter may read: street + area, no house number / unit."""
    from .listings import get_listing
    from .xbroker_confirm import public_title
    try:
        return public_title(get_listing(listing_id, path=path))
    except Exception:
        return "căn"


def _broker_name(broker_id, path=None):
    from .brokers import get_broker
    b = get_broker(broker_id, path=path) or {}
    return (b.get("display_name") or b.get("name") or (("@" + b["username"]) if b.get("username") else "")
            or "một môi giới")


def _tell(broker_id, text, path=None):
    from .notify import queue_notification
    queue_notification("broker_text", path=path, payload={"broker_id": broker_id, "text": text})


def _close(confirm_id, status="closed", path=None):
    """pending -> status in one conditional write; True when this call closed it."""
    with closing(connect(path)) as conn:
        cur = conn.execute("UPDATE xrent_confirm SET status = ?, answered_at = ? WHERE id = ? AND status = 'pending'",
                           (status, _now(), confirm_id))
        conn.commit()
        return cur.rowcount == 1


def _listing_state(listing_id, path=None):
    """"open" | "rented" | "gone" (deleted / missing)."""
    from .listings import get_listing
    row = get_listing(listing_id, path=path)
    if not row or row.get("status") == "deleted":
        return "gone"
    return "rented" if row.get("status") == "rented" else "open"


def report_rented(reporter_id, listing_id, source="deal", path=None):
    """A says listing_id is rented. Returns {"kind": ..., "text_vi"}:
    "own" (A owns it: the caller keeps its old path), "not_found", "already" (listing already rented),
    "asked" / "pending" (question queued / still open: A is told the owner was asked, ``text_vi``).
    A pending question older than PENDING_TTL_S is closed and asked again. Never raises, never changes the listing."""
    try:
        from .ownership import owner_of
        owner = owner_of("listing", listing_id, path=path)
        if owner is None:
            return {"kind": "not_found"}
        if owner == reporter_id:
            return {"kind": "own"}
        if _listing_state(listing_id, path) == "rented":
            return {"kind": "already"}
        now = _now()
        asked = "Em đã hỏi MG chủ căn xác nhận ạ, căn chỉ đổi sang đã thuê khi họ đồng ý."
        with closing(connect(path)) as conn:
            _ensure(conn)
            conn.execute("BEGIN IMMEDIATE")
            open_row = conn.execute(
                "SELECT id, created_at FROM xrent_confirm WHERE listing_id = ? AND reporter_id = ?"
                " AND status = 'pending'", (listing_id, reporter_id)).fetchone()
            if open_row and now - open_row["created_at"] <= PENDING_TTL_S:
                conn.rollback()
                return {"kind": "pending", "confirm_id": open_row["id"], "text_vi": asked}
            if open_row:       # stale: close it, ask again
                conn.execute("UPDATE xrent_confirm SET status = 'closed', answered_at = ? WHERE id = ?",
                             (now, open_row["id"]))
            cid = "xrc:" + uuid.uuid4().hex[:12]
            conn.execute(
                "INSERT INTO xrent_confirm (id, listing_id, owner_id, reporter_id, source, status, created_at)"
                " VALUES (?,?,?,?,?, 'pending', ?)", (cid, listing_id, owner, reporter_id, source, now))
            conn.commit()
        from .notify import queue_notification
        queue_notification(NTYPE, path=path, payload={
            "broker_id": owner, "confirm_id": cid, "listing_id": listing_id,
            "reporter_name": _broker_name(reporter_id, path), "listing_name": _listing_name(listing_id, path)})
        return {"kind": "asked", "confirm_id": cid, "text_vi": asked}
    except Exception:
        log.exception("xrent report failed for %s", listing_id)
        return {"kind": "error"}


def withdraw(reporter_id, listing_id, source="outcome", path=None):
    """A took the report back (the viewing outcome is no longer "closed"): close the question still open."""
    try:
        with closing(connect(path)) as conn:
            cur = conn.execute("UPDATE xrent_confirm SET status = 'closed', answered_at = ? WHERE listing_id = ?"
                               " AND reporter_id = ? AND source = ? AND status = 'pending'",
                               (_now(), listing_id, reporter_id, source))
            conn.commit()
            return cur.rowcount
    except sqlite3.OperationalError:
        return 0


def question_due(confirm_id, path=None):
    """Called when the outbox row is about to be sent (maybe hours later, quiet hours): look at the listing again.
    Returns True when the owner should still be asked; otherwise the row is closed and nothing is sent."""
    row = get(confirm_id, path=path)
    if not row or row["status"] != "pending":
        return False
    if _now() - row["created_at"] > PENDING_TTL_S or _listing_state(row["listing_id"], path) != "open":
        _close(confirm_id, path=path)
        return False
    return True


def send_failed(confirm_id, path=None):
    """The owner could not be reached (blocked the bot): nothing to answer any more."""
    _close(confirm_id, path=path)


def confirm_text(payload, pronoun):
    """The question the owner reads (built at send time so the address form is the owner's current one)."""
    return (f"MG {payload.get('reporter_name') or 'một môi giới'} báo căn {payload.get('listing_name') or 'này'}"
            f" đã cho thuê — đúng không {pronoun} ạ?")


def answer(confirm_id, owner_id, yes, path=None):
    """The owner's tap. Returns {"ok", "kind"}: "rented" (listing moved), "kept" (stays open), "gone" (listing
    removed: row closed), "not_owner" (nothing written), "already" (answered before), "closed" (no longer asked),
    "not_found", "write_failed" (row stays pending so he can tap again)."""
    row = get(confirm_id, path=path)
    if not row:
        return {"ok": False, "kind": "not_found"}
    if row["owner_id"] != owner_id:
        return {"ok": False, "kind": "not_owner"}
    if row["status"] in ("yes", "no"):
        return {"ok": False, "kind": "already"}
    if row["status"] != "pending":
        return {"ok": False, "kind": "closed"}
    if _now() - row["created_at"] > PENDING_TTL_S:
        _close(confirm_id, path=path)
        return {"ok": False, "kind": "closed"}
    state = _listing_state(row["listing_id"], path)
    if state == "gone":
        if _close(confirm_id, path=path):
            _tell(row["reporter_id"], "Căn mà MG chủ căn được hỏi đã được gỡ khỏi danh mục ạ.", path)
        return {"ok": False, "kind": "gone"}
    name = _public_name(row["listing_id"], path)
    if not yes:
        if not _close(confirm_id, "no", path=path):
            return {"ok": False, "kind": "already"}
        from . import listings as _listings      # AVAIL L4: 'not rented' from the owner = strong, his own listing only
        _listings.mark_strong_signal(row["listing_id"], owner_id, "xrent_kept", path=path)
        _tell(row["reporter_id"], f"MG chủ căn cho biết căn {name} chưa cho thuê, căn vẫn mở ạ.", path)
        return {"ok": True, "kind": "kept"}
    if state != "rented":
        from . import listing_rules
        try:
            result = listing_rules.change_listing_status(owner_id, row["listing_id"], "rented", source="bot", path=path)
        except Exception:
            log.exception("xrent status change failed for %s", row["listing_id"])
            return {"ok": False, "kind": "write_failed"}
        if not result.get("ok"):
            if result.get("kind") == "not_found":     # deleted between the check and the write
                if _close(confirm_id, path=path):
                    _tell(row["reporter_id"], "Căn mà MG chủ căn được hỏi đã được gỡ khỏi danh mục ạ.", path)
                return {"ok": False, "kind": "gone"}
            return {"ok": False, "kind": "write_failed", "result": result.get("kind")}
    if not _close(confirm_id, "yes", path=path):      # the row is marked yes only after the listing really moved
        return {"ok": False, "kind": "already"}
    _tell(row["reporter_id"], f"MG chủ căn đã xác nhận căn {name} cho thuê rồi ạ.", path)
    return {"ok": True, "kind": "rented"}
