"""RENTNOTIFY: tell a renter at once when a home he is looking at changes price, bedrooms or gets rented.

The broker's save path only calls snapshot() before and changed() after (db/listings.py); changed() compares the
values, finds the open requests that hold the home (renter_shortlist, or a proposal of their match request), and
queues ONE notice per request and change into renter_message_queue. Sending, quiet hours and the closed-request
check are the existing outbox (renter_notify.outbox_batch). Nothing here sends; nothing here names a broker."""
import json
import logging
from contextlib import closing

from db import pair_events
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
        now = _now()
        with closing(connect(path)) as conn:
            holders = _requests_holding(conn, listing_id)
        cancelled = {}
        if any(event[0] == "rented" for event in events):          # RENTNOTIFY4 3: a rented home ends its viewings
            for request in holders:
                visit = cancel_rented_visit(request, listing_id, now, path)
                if visit:
                    cancelled[request["id"]] = visit
        with closing(connect(path)) as conn:
            for request in holders:
                for what, old, new in events:
                    payload = {"change": what, "listing_id": listing_id, "old": old, "new": new}
                    if what == "rented" and request["id"] in cancelled:
                        payload["viewing_cancelled"] = cancelled[request["id"]]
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
                if payload.get("viewing_cancelled"):        # RENTNOTIFY4: the viewing is gone for good, say so
                    payload["reopened"] = True
                    row["payload"] = json.dumps(payload)
                else:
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


# ---- RENTNOTIFY4 (owner 29/11) --------------------------------------------------------------------------------
REPLY_KIND = "notice:listing_reply"
CHOICES = {"k": "keep", "s": "skip"}


def _visit_homes(conn, request_id, visit):
    try:
        ids = json.loads(visit["listing_ids"] or "[]")
    except (TypeError, ValueError):
        ids = []
    if not ids:
        ids = [r[0] for r in conn.execute("SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?",
                                          (request_id, visit["broker_id"]))]
    return {str(i) for i in ids}


def cancel_rented_visit(request, listing_id, now, path=None):
    """The renter holds a booked viewing (not yet held) whose ONLY home is the one just rented: cancel it quietly (the
    renter hears it inside the rented notice) and tell the broker. Returns {"slot_at", "viewing_id"} or None. A viewing
    that also covers other homes stays: only that one home is gone."""
    try:
        with closing(connect(path)) as conn:
            visits = conn.execute(
                "SELECT i.viewing_id,i.broker_id,i.slot_at,v.listing_ids FROM renter_contact_intents i"
                " LEFT JOIN viewings v ON v.id=i.viewing_id WHERE i.request_id=? AND i.status='booked'"
                " AND i.viewing_id IS NOT NULL AND i.slot_at>?", (request["id"], now)).fetchall()
            visit = next((v for v in visits if _visit_homes(conn, request["id"], v) == {str(listing_id)}), None)
        if not visit:
            return None
        from listings import write_core
        result = write_core.close_viewing(visit["broker_id"], visit["viewing_id"], "cancelled", origin="system")
        if not result.get("ok"):
            return None
        with closing(connect(path)) as conn:     # the renter's own "viewing cancelled" notice would be a second message
            conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE request_id=? AND kind='notice:viewing_changed'"
                         " AND sent_at IS NULL AND payload LIKE ?",
                         (now, request["id"], '%"viewing_id": "' + visit["viewing_id"] + '"%'))
            conn.commit()
        from db import renter_ended, send_queue
        send_queue.enqueue("renter_viewing_cancelled", request["id"], visit["broker_id"],
                           {"request_id": request["id"], "slot_at": visit["slot_at"], "home_rented": True,
                            "home": _title(listing_id, "vi"), "name": renter_ended.short_name(request["name"])},
                           now=now, path=path)
        return {"viewing_id": visit["viewing_id"], "slot_at": float(visit["slot_at"])}
    except Exception:
        log.exception("cancel rented visit failed for %s", listing_id)
        return None


def _title(listing_id, lang):
    from db.listings import get_listing
    from core import schema
    from renter import renter_offers
    listing = get_listing(listing_id) or {}
    return renter_offers.safe_title(schema.normalize_parsed(listing.get("parsed") or {}), lang)


def similar_homes(request_id, listing_id, now, limit=3):
    """Up to `limit` (title, price text) of homes still free from the renter's own proposals (the offers page rule:
    live, not skipped; not over budget, bedrooms right). No broker name, no phone."""
    from db import renter
    from renter import renter_offers
    request = renter.get_request(request_id)
    if not request:
        return []
    try:
        _stats, homes = renter_offers.hub_offers(request, now)
    except Exception:
        log.exception("similar homes failed for %s", request_id)
        return []
    mine = renter_offers._opaque_code(request_id, "home", listing_id)
    return [(home["title"], home["price_text"]) for home in homes
            if home["key"] != mine and not home.get("over_budget") and not home.get("bedrooms_miss")][:limit]


def answer(queue_id, uid, choice, now):
    """The renter pressed 'still want to view' (k) or 'skip' (s) under a price / bedrooms notice.
    Returns (state, what): state is ok | closed | stale. Once per notice, only the request's own renter."""
    what = CHOICES.get(choice)
    if not what:
        return "stale", None
    with closing(connect()) as conn:
        row = conn.execute("SELECT * FROM renter_message_queue WHERE id=? AND kind=?", (queue_id, KIND)).fetchone()
        if not row or row["renter_telegram_id"] != uid or row["sent_at"] is None or not row["request_id"]:
            return "stale", None
        request = conn.execute("SELECT * FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                               (row["request_id"], uid)).fetchone()
        payload = json.loads(row["payload"] or "{}")
        listing = conn.execute("SELECT broker_id,status FROM tg_listings WHERE id=?",
                               (payload.get("listing_id"),)).fetchone()
        if not request or payload.get("change") not in ("price", "bedrooms") or not listing:
            return "stale", None
        if request["status"] not in OPEN:
            return "closed", None
        if listing["status"] == "rented" or conn.execute(
                "SELECT 1 FROM renter_offer_skips WHERE request_id=? AND listing_id=?",
                (request["id"], payload["listing_id"])).fetchone():
            return "stale", None
        stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
        first = conn.execute("INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
                             (request["id"], REPLY_KIND, str(queue_id), stamp)).rowcount
        conn.commit()
    if not first:
        return "stale", None                                         # second tap on the same notice
    if what == "skip" and not _skip(request["id"], payload["listing_id"], listing["broker_id"], now):
        with closing(connect()) as conn:
            conn.execute("DELETE FROM renter_notice_log WHERE request_id=? AND kind=? AND ref=?",
                         (request["id"], REPLY_KIND, str(queue_id)))
            conn.commit()
        return "stale", None
    _tell_broker(request, payload, what, listing["broker_id"], stamp)
    return "ok", what


def _skip(request_id, listing_id, broker_id, now):
    """Skip = the offers page's own Skip (renter_offers.skip_home); a home only on the shortlist is skipped directly."""
    from db import renter
    from renter import renter_offers
    row = renter.get_request(request_id)
    body, status = renter_offers.skip_home(row, renter_offers._opaque_code(request_id, "home", listing_id), now)
    if status == 200:
        return True
    if status != 404:
        return False
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    with closing(connect()) as conn:
        conn.execute("INSERT OR IGNORE INTO renter_offer_skips(request_id,listing_id,broker_id,created_at) VALUES (?,?,?,?)",
                     (request_id, listing_id, broker_id, stamp))
        before = pair_events.shortlist_snapshot(conn, request_id)
        conn.execute("DELETE FROM renter_shortlist WHERE request_id=? AND listing_id=? AND broker_id=?",
                     (request_id, listing_id, broker_id))
        pair_events.on_shortlist_changed(conn, request_id, before, stamp)
        conn.commit()
    return True


def _tell_broker(request, payload, what, broker_id, stamp):
    """One short line to the broker who owns the home, through the paced broker queue (his quiet hours apply there);
    not queued when he switched the match notices off."""
    try:
        import db
        from db import renter_ended, send_queue
        if not db.get_notify_prefs(broker_id).get("notify_match", True):
            return
        send_queue.enqueue("renter_home_reply", request["id"], broker_id,
                           {"request_id": request["id"], "listing_id": payload["listing_id"], "choice": what,
                            "change": payload["change"], "home": _title(payload["listing_id"], "vi"),
                            "name": renter_ended.short_name(request["name"])}, now=stamp)
    except Exception:
        log.exception("telling the broker failed")
