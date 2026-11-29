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


def notice_still_due(conn, row, request):
    """At send time: does the home still look the way this notice says? (called from renter_notify._still_due)

    Dropped (and logged) when the request is closed, the renter has pressed Skip on the home since, the home is gone,
    a 'rented' notice meets a home that is open again, or a price / bedrooms notice meets a home whose current value
    is back to the one the renter already saw."""
    payload = json.loads(row["payload"] or "{}")
    listing_id, change = payload.get("listing_id"), payload.get("change")
    reason = None
    if request["status"] not in OPEN:
        reason = "request %s" % request["status"]
    elif conn.execute("SELECT 1 FROM renter_offer_skips WHERE request_id=? AND listing_id=?",
                      (row["request_id"], listing_id)).fetchone():
        reason = "renter skipped the home"
    else:
        current = conn.execute("SELECT parsed, status FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
        if not current:
            reason = "home gone"
        elif change == "rented":
            if current["status"] != "rented":
                reason = "home is open again"
        elif change in ("price", "bedrooms"):
            parsed = json.loads(current["parsed"] or "{}")
            now_value = _int(parsed.get("price_vnd" if change == "price" else "bedrooms"))
            if now_value is not None and now_value == _int(payload.get("old")):
                reason = "%s is back to %s" % (change, payload.get("old"))
            elif _cancels_unsent(conn, row, payload):
                reason = "%s went %s>%s and back before any was sent" % (change, payload.get("new"), payload.get("old"))
    if reason:
        log.info("listing notice %s dropped at send time: %s", row["id"], reason)
    return reason is None


def _cancels_unsent(conn, row, payload):
    """True when an earlier notice of the same request, home and change that never left (sent_at empty) went the
    opposite way: a -> b then b -> a. The renter never saw b, so 'was b' would mean nothing to him."""
    for other in conn.execute(
            "SELECT payload FROM renter_message_queue WHERE request_id=? AND kind=? AND sent_at IS NULL"
            " AND id<>? AND (created_at<? OR (created_at=? AND id<?))",
            (row["request_id"], KIND, row["id"], row["created_at"], row["created_at"], row["id"])).fetchall():
        before = json.loads(other["payload"] or "{}")
        if (before.get("listing_id") == payload.get("listing_id") and before.get("change") == payload.get("change")
                and before.get("old") == payload.get("new") and before.get("new") == payload.get("old")):
            return True
    return False
