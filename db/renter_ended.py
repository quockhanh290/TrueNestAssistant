"""S5 + S12 shared rules (owner decisions 04/11 and 05/11/2026), used by the bot jobs and the mini app alike.

S5: a broker keeps a released number unless the renter cancels a future confirmed viewing. Then that broker's card loses
the number (``revoke_contact``)
unless another confirmed viewing of an open request still points at the same card. Closing/expiry no longer revokes all.

S12: when a request ends, each broker who still held the number (a visit that took place) is told once, without a
reason (send_queue kind ``renter_request_ended``). A broker whose visit was still ahead gets only the existing
cancellation message. ``settle`` runs this once per request; it is a single SELECT when nothing has ended.
"""
from contextlib import closing

from .core import connect, _now
from . import pair_events

OPEN_STATUSES = ("open", "proposed", "chosen")
ENDED_KIND = "renter_request_ended"
INVITE_ENDED_KIND = "renter_invite_ended"      # FLOWFIX-A: a viewing invitation that stopped being answerable


def short_name(name):
    """First word of the renter name, the only part a broker may see (same rule as the S9 summary)."""
    return (str(name or "").split() or ["—"])[0]


def _ask_was_sent(conn, request_id, broker_id):
    """The broker really got the invitation message (an unsent one is dropped at send time, nothing to withdraw)."""
    return conn.execute(
        "SELECT 1 FROM send_queue WHERE request_id=? AND broker_id=? AND status='sent'"
        " AND kind IN ('renter_viewing_ask','renter_viewing_nudge') LIMIT 1", (request_id, broker_id)).fetchone() is not None


def queue_invite_ended(conn, request_id, broker_id, why, name, now):
    """FLOWFIX-A F1/F2/F3: tell one broker his pending viewing invitation is over (no commit; caller owns the transaction).

    ``why``: closed | expired_request | withdrawn | timeout. Only when the invitation message was delivered."""
    if not isinstance(broker_id, int) or broker_id <= 0 or not _ask_was_sent(conn, request_id, broker_id):
        return False
    import json
    if why == "closed" and _merge_into_proposal_closed(conn, request_id, broker_id):
        return True
    conn.execute(
        "INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
        " VALUES (?,?,?,?,'queued',0,?)"
        " ON CONFLICT(request_id,broker_id,kind) DO UPDATE SET payload=excluded.payload,"
        " status='queued',attempts=0,next_try_at=excluded.next_try_at,sent_at=NULL,attempted_at=NULL",
        (INVITE_ENDED_KIND, request_id, broker_id,
         json.dumps({"request_id": request_id, "why": why, "name": short_name(name)}, ensure_ascii=False), now))
    return True


def _merge_into_proposal_closed(conn, request_id, broker_id):
    """FINAL345 (Khanh 30/11): a renter close gives a broker ONE message. When his "closed, N homes proposed" message
    (SMALLFIX 2) is still queued, the pending invitation rides on it (payload invite=1) instead of a second message."""
    cur = conn.execute(
        "UPDATE send_queue SET payload=json_set(COALESCE(NULLIF(payload,''),'{}'),'$.invite',1)"
        " WHERE request_id=? AND broker_id=? AND kind=? AND status='queued'",
        (request_id, broker_id, PROPOSED_CLOSED_KIND))
    return cur.rowcount > 0


def end_pending_invites(conn, request_id, name, status, now):
    """FLOWFIX-A F1: the request ended (renter closed it / it expired) while brokers still had a pending invitation:
    the invitation ends too (it leaves the broker's Pending tab) and the broker is told once."""
    why = "expired_request" if status == "expired" else "closed"
    brokers = [row[0] for row in conn.execute(
        "SELECT broker_id FROM renter_contact_intents WHERE request_id=? AND status='pending'", (request_id,))]
    for broker_id in brokers:
        queue_invite_ended(conn, request_id, broker_id, why, name, now)
        pair_events.record(conn, request_id=request_id, broker_id=broker_id, kind="invite_closed", actor="system", detail={"reason": "request_ended"}, now=now)
    if brokers:
        conn.execute("UPDATE renter_contact_intents SET status='closed',updated_at=?"
                     " WHERE request_id=? AND status='pending'", (now, request_id))
    return len(brokers)


def _card_still_backed(conn, broker_id, client_id):
    return conn.execute(
        "SELECT 1 FROM renter_contact_intents i JOIN renter_requests r ON r.id=i.request_id"
        " WHERE i.broker_id=? AND i.client_id=? AND i.status='booked'"
        f" AND r.status IN ({','.join('?' for _ in OPEN_STATUSES)}) LIMIT 1",
        (broker_id, client_id, *OPEN_STATUSES)).fetchone() is not None


def _strip_card(conn, broker_id, client_id, now):
    """Take every trace of the renter's contact off one broker card; True when something changed."""
    if not client_id or _card_still_backed(conn, broker_id, client_id):
        return False
    card = conn.execute("SELECT phone,notes FROM clients WHERE id=? AND broker_id=?",
                        (client_id, broker_id)).fetchone()
    contacts = {str(row[0]).strip() for row in conn.execute(
        "SELECT confirmed_contact FROM renter_contact_intents WHERE broker_id=? AND client_id=?"
        " AND confirmed_contact IS NOT NULL", (broker_id, client_id)) if str(row[0] or "").strip()}
    if card is None:
        return False
    if not contacts:
        return False
    squeezed = {value.replace(" ", "") for value in contacts}
    card_phone = str(card["phone"] or "").strip()
    clear_phone = bool(card_phone) and (
        card_phone in contacts or card_phone.replace(" ", "") in squeezed)
    lines = str(card["notes"] or "").splitlines()
    kept = [line for line in lines
            if not any(value in line or value in line.replace(" ", "") for value in contacts | squeezed)]
    changed = clear_phone or kept != lines
    if changed:
        conn.execute("UPDATE clients SET phone=?,notes=?,updated_at=? WHERE id=? AND broker_id=?",
                     ("" if clear_phone else card["phone"], "\n".join(kept), now, client_id, broker_id))
    # The next confirm after a reopen compares request.phone with confirmed_contact: clear it so the number is
    # written back on the card then.
    if not card_phone or clear_phone:
        conn.execute("UPDATE renter_contact_intents SET confirmed_contact=NULL WHERE broker_id=? AND client_id=?"
                     " AND confirmed_contact IS NOT NULL", (broker_id, client_id))
    return changed


def revoke_contact(conn, request_id, broker_id, now=None):
    """S5: the broker of this request loses the renter's number (no commit; caller owns the transaction)."""
    row = conn.execute("SELECT client_id FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                       (request_id, broker_id)).fetchone()
    if not row or not row[0]:
        return False
    return _strip_card(conn, broker_id, row[0], _now() if now is None else now)


def card_holds_contact(conn, broker_id, client_id, contact):
    """Whether the broker card still contains the released contact (used by the renter truth screen)."""
    if not client_id or not str(contact or "").strip():
        return False
    row = conn.execute("SELECT phone,notes FROM clients WHERE id=? AND broker_id=?",
                       (client_id, broker_id)).fetchone()
    if not row:
        return False
    needle = str(contact).strip()
    packed = needle.replace(" ", "")
    return needle in str(row["phone"] or "") or packed in str(row["phone"] or "").replace(" ", "") \
        or needle in str(row["notes"] or "") or packed in str(row["notes"] or "").replace(" ", "")


def revoke_all(conn, request_id, now=None):
    """S5: every broker of an ended request loses the number; safe to run again (no commit)."""
    now = _now() if now is None else now
    changed = 0
    for row in conn.execute("SELECT broker_id FROM renter_contact_intents WHERE request_id=?"
                            " AND client_id IS NOT NULL", (request_id,)).fetchall():
        changed += revoke_contact(conn, request_id, row[0], now)
    return changed


def _cancel_future_visits(request_id, now, path):
    """Decision 05/11 (7): a request that ends with a visit still ahead cancels it like close_request_for."""
    with closing(connect(path)) as conn:
        visits = conn.execute(
            "SELECT broker_id,viewing_id,slot_at FROM renter_contact_intents WHERE request_id=?"
            " AND status='booked' AND viewing_id IS NOT NULL AND slot_at>?", (request_id, now)).fetchall()
    if not visits:
        return
    from listings import write_core
    from . import send_queue
    with closing(connect(path)) as conn:
        request = conn.execute("SELECT name,status FROM renter_requests WHERE id=?", (request_id,)).fetchone()
    origin = "renter" if request and request["status"] == "closed" else "system"
    revoked = {}
    for visit in visits:
        changed = write_core.close_viewing(visit["broker_id"], visit["viewing_id"], "cancelled", origin=origin,
                                           reopen=False)
        revoked[visit["broker_id"]] = bool(changed.get("revoked"))
    if request and request["status"] == "closed":
        return tell_closed_visits(request_id, request["name"], visits, now, path=path)
    for visit in visits:
        send_queue.enqueue("renter_viewing_cancelled", request_id, visit["broker_id"],
                           {"request_id": request_id, "slot_at": visit["slot_at"],
                            "revoked": revoked.get(visit["broker_id"], False)}, now=now, path=path)


def tell_closed_visits(request_id, name, visits, now, path=None):
    """PRODFIX 19/11 viec 8 (K7): the renter closed the request (or deleted the profile) and future visits were
    cancelled: one broker-bot message per broker, "the renter closed the request", with every cancelled time."""
    from . import send_queue
    by_broker = {}
    for visit in visits:
        by_broker.setdefault(visit["broker_id"], []).append(float(visit["slot_at"]))
    for broker_id, slots in by_broker.items():
        slots.sort()
        send_queue.enqueue("renter_viewing_cancelled", request_id, broker_id,
                           {"request_id": request_id, "slot_at": slots[0], "slots": slots, "closed": True,
                            "name": short_name(name)}, now=now, path=path)


PROPOSED_CLOSED_KIND = "renter_proposal_closed"


def tell_closed_proposals(request_id, name, now, path=None):
    """SMALLFIX 2 (RENTERCLOSE): a broker who only sent proposals (no visit booked) is told once, merged over all
    his homes, that the renter closed the request. Brokers with a booked visit already get their own message. No
    contact, only the first name (same rule as tell_closed_visits). Returns the broker ids told."""
    import json
    from . import match, send_queue
    with closing(connect(path)) as conn:
        request = conn.execute("SELECT match_request_ids FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        booked = {row[0] for row in conn.execute(
            "SELECT broker_id FROM renter_contact_intents WHERE request_id=? AND status IN ('booked','cancelled')", (request_id,))}
    try:
        ids = json.loads(request["match_request_ids"] or "[]") if request else []
    except (TypeError, ValueError):
        ids = []
    homes = {}
    for proposal in match.offers_for_requests(ids, path=path):
        broker_id = proposal.get("responder_broker_id")
        try:
            listed = json.loads(proposal.get("listing_ids") or "[]")
            struck = set(json.loads(proposal.get("struck_listing_ids") or "[]"))
        except (TypeError, ValueError):
            continue
        homes.setdefault(broker_id, set()).update(x for x in listed if x not in struck)
    told = []
    for broker_id, listed in sorted(homes.items(), key=lambda kv: str(kv[0])):
        if broker_id in booked or not listed:
            continue
        if send_queue.enqueue(PROPOSED_CLOSED_KIND, request_id, broker_id,
                              {"request_id": request_id, "name": short_name(name), "n": len(listed)},
                              now=now, path=path):
            told.append(broker_id)
    if told:   # FINAL345: an invitation-ended "closed" message queued first is folded into the one message
        with closing(connect(path)) as conn:
            for broker_id in told:
                gone = conn.execute(
                    "DELETE FROM send_queue WHERE request_id=? AND broker_id=? AND kind=? AND status='queued'"
                    " AND json_extract(payload,'$.why')='closed'", (request_id, broker_id, INVITE_ENDED_KIND)).rowcount
                if gone:
                    _merge_into_proposal_closed(conn, request_id, broker_id)
            conn.commit()
    return told


def settle(now=None, path=None):
    """Run the S5/S12 follow-up once for every request that has ended and was not settled yet."""
    now = _now() if now is None else float(now)
    with closing(connect(path)) as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(renter_requests)")}
        if "ended_at" not in cols:
            return 0
        pending = [row[0] for row in conn.execute(
            "SELECT id FROM renter_requests WHERE status IN ('closed','expired') AND ended_at IS NULL")]
    done = 0
    for request_id in pending:
        _cancel_future_visits(request_id, now, path)
        with closing(connect(path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            request = conn.execute("SELECT id,name,status FROM renter_requests WHERE id=? AND ended_at IS NULL"
                                   " AND status IN ('closed','expired')", (request_id,)).fetchone()
            if not request:
                conn.rollback()
                continue
            # Holding the number at the end = a confirmed viewing still stands (it took place, or it is the
            # last one of a shared card). Brokers told by a cancellation are already 'cancelled' here.
            told = [row[0] for row in conn.execute(
                "SELECT DISTINCT broker_id FROM renter_contact_intents WHERE request_id=? AND status='booked'"
                " AND viewing_id IS NOT NULL", (request_id,))]
            conn.execute("UPDATE renter_requests SET ended_at=? WHERE id=?", (now, request_id))
            end_pending_invites(conn, request_id, request["name"], request["status"], now)
            import json
            payload = json.dumps({"status": request["status"], "name": short_name(request["name"])},
                                 ensure_ascii=False)
            for broker_id in told:
                conn.execute("INSERT OR IGNORE INTO send_queue(kind,request_id,broker_id,payload,status,attempts,"
                             "next_try_at) VALUES (?,?,?,?,'queued',0,?)",
                             (ENDED_KIND, request_id, broker_id, payload, now))
            conn.commit()
            done += 1
    with closing(connect(path)) as conn:      # requests settled before FLOWFIX-A: close their invitations quietly
        if conn.execute("SELECT 1 FROM renter_contact_intents i JOIN renter_requests r ON r.id=i.request_id"
                        " WHERE i.status='pending' AND r.status IN ('closed','expired') LIMIT 1").fetchone():
            conn.execute("UPDATE renter_contact_intents SET status='closed',updated_at=? WHERE status='pending'"
                         " AND request_id IN (SELECT id FROM renter_requests WHERE status IN ('closed','expired'))",
                         (now,))
            conn.commit()
    return done
