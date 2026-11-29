"""RENTNOTIFY: tell a renter at once when a home he is looking at changes price, bedrooms or gets rented.

The broker's save path only calls snapshot() before and changed() after (db/listings.py); changed() compares the
values, finds the open requests that hold the home (renter_shortlist, or a proposal of their match request), and
queues ONE notice per request and change into renter_message_queue. Sending, quiet hours and the closed-request
check are the existing outbox (renter_notify.outbox_batch). Nothing here sends; nothing here names a broker."""
import json
import logging
from contextlib import closing

from db.core import connect, _now

log = logging.getLogger(__name__)
KIND = "notice:listing_changed"
OPEN = ("open", "proposed", "chosen")


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def snapshot(listing_id, path=None):
    """The three watched values of a listing, or None (unknown listing / any failure: never blocks a save)."""
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT parsed, status FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
        if not row:
            return None
        parsed = json.loads(row["parsed"] or "{}")
        return {"price": _int(parsed.get("price_vnd")), "bedrooms": _int(parsed.get("bedrooms")),
                "status": row["status"]}
    except Exception:
        log.exception("listing watch snapshot failed")
        return None


def _requests_holding(conn, listing_id):
    """Open requests holding the home, minus those whose renter pressed Skip on it (renter_offer_skips)."""
    marks = ",".join("?" for _ in OPEN)
    return [dict(r) for r in conn.execute(
        "SELECT r.* FROM renter_requests r WHERE r.status IN (" + marks + ") AND ("
        " EXISTS (SELECT 1 FROM renter_shortlist s WHERE s.request_id=r.id AND s.listing_id=?)"
        " OR EXISTS (SELECT 1 FROM json_each(r.match_request_ids) j JOIN match_responses m ON m.request_id=j.value"
        "            JOIN json_each(m.listing_ids) k ON 1=1 WHERE CAST(k.value AS TEXT)=?))"
        " AND NOT EXISTS (SELECT 1 FROM renter_offer_skips o WHERE o.request_id=r.id AND o.listing_id=?)",
        (*OPEN, listing_id, listing_id, listing_id)).fetchall()]


def _event_ref(conn, request_id, what, listing_id, old, new):
    """The log ref of this change, or None when it is the very event logged last.

    A change is the same event only while it is the latest one logged for (request, kind of change, home): two hooks
    firing for one save give one notice, but 12 -> 15 -> 12 -> 15 is three events and rented -> reopened -> rented is
    two. changed() logs the reopen as a marker (never queued). The count suffix keeps every event's ref unique."""
    base = "%s:%s:%s>%s" % (what, listing_id, old, new)
    if what in ("rented", "reopened"):
        like = ("rented:%s:" % listing_id, "reopened:%s:" % listing_id)
    else:
        like = ("%s:%s:" % (what, listing_id),)
    rows = conn.execute("SELECT ref FROM renter_notice_log WHERE request_id=? AND kind=? ORDER BY rowid DESC",
                        (request_id, KIND)).fetchall()
    mine = [r[0] for r in rows if r[0].startswith(like)]
    if mine and mine[0].split("#")[0] == base:
        return None
    return "%s#%d" % (base, len(mine) + 1)


def changed(listing_id, before, path=None):
    """Queue the notices for what differs between `before` (snapshot) and now. Returns how many were queued."""
    if not before:
        return 0
    try:
        after = snapshot(listing_id, path)
        if not after:
            return 0
        events = []
        if before["price"] is not None and after["price"] is not None and before["price"] != after["price"]:
            events.append(("price", before["price"], after["price"]))
        if (before["bedrooms"] is not None and after["bedrooms"] is not None
                and before["bedrooms"] != after["bedrooms"]):
            events.append(("bedrooms", before["bedrooms"], after["bedrooms"]))
        if after["status"] == "rented" and before["status"] != "rented":
            events.append(("rented", None, None))
        if before["status"] == "rented" and after["status"] != "rented":
            events.append(("reopened", None, None))
        if not events:
            return 0
        from db import renter
        from renter import renter_notify
        renter.migrate(path)
        made = 0
        with closing(connect(path)) as conn:
            now = _now()
            for request in _requests_holding(conn, listing_id):
                for what, old, new in events:
                    payload = {"change": what, "listing_id": listing_id, "old": old, "new": new}
                    ref = _event_ref(conn, request["id"], what, listing_id, old, new)
                    if ref is None:                                        # this very event is already logged
                        continue
                    if what == "reopened":                                 # marker only: a later rent notifies again
                        conn.execute("INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at)"
                                     " VALUES (?,?,?,?)", (request["id"], KIND, ref, now))
                        continue
                    if renter_notify._add(conn, request, KIND, ref, payload, now,
                                          next_try_at=renter_notify.quiet_until(now, path)):
                        made += 1
            conn.commit()
        return made
    except Exception:
        log.exception("listing watch failed for %s", listing_id)
        return 0
