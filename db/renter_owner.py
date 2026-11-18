"""Virtual renter-owner routing and two-way close synchronisation."""
from contextlib import closing

from .core import connect, _now
from . import renter

UNLIMITED_RESPONDER_CAP = 2 ** 63 - 1


def is_virtual_owner(broker_id):
    return renter.is_virtual_owner(broker_id)


def _renter_id(request_row):
    client_id = (request_row or {}).get("client_id") or ""
    if client_id.startswith(renter.VIRTUAL_CLIENT_PREFIX):
        return client_id[len(renter.VIRTUAL_CLIENT_PREFIX):]
    return None


def owner_delivery(request_row, path=None):
    """Return an owner route without making a virtual owner addressable."""
    owner = (request_row or {}).get("broker_id")
    if isinstance(owner, int) and owner > 0:
        return {"route": "broker", "chat_id": owner}
    if not is_virtual_owner(owner):
        return {"route": "skip"}
    request_id = _renter_id(request_row)
    row = renter.get_request(request_id, path=path) if request_id else None
    if not row:
        return {"route": "skip"}
    return {"route": "renter_queue", "renter_telegram_id": row["renter_telegram_id"]}


def unlimited_renter_owner(request_row, path=None):
    """Whether a virtual match request belongs to a configured unlimited renter."""
    if not is_virtual_owner((request_row or {}).get("broker_id")):
        return False
    request_id = _renter_id(request_row)
    if not request_id:
        return False
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT renter_telegram_id FROM renter_requests WHERE id=?",
                               (request_id,)).fetchone()
    except Exception as exc:
        if "no such table" in str(exc).lower():
            return False
        raise
    from .gate import is_unlimited
    return bool(row and is_unlimited(row["renter_telegram_id"]))


def request_cap(request_row, path=None, x2=None):
    """Responder cap: five per renter round, legacy three otherwise."""
    if not is_virtual_owner((request_row or {}).get("broker_id")):
        from . import xbroker
        if x2 is None:     # pass x2 when a write transaction is open (no second connection)
            x2 = xbroker.is_xbroker_request((request_row or {}).get("id"), path=path)
        if x2:
            return UNLIMITED_RESPONDER_CAP    # XBROKER2: caps are on listings, not brokers
        from .match import MAX_RESPONDERS
        return MAX_RESPONDERS
    if unlimited_renter_owner(request_row, path=path):
        return UNLIMITED_RESPONDER_CAP
    from . import lead_priority
    request_id = (request_row or {}).get("id")
    if not request_id:
        return lead_priority.brokers_per_round(path)
    return lead_priority.brokers_per_round(path) * lead_priority.round_number(
        request_id, path=path)


def sync_closed(now=None, path=None):
    """Synchronise renter and linked match closure in both directions."""
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='renter_requests'"
        ).fetchone()
    if not exists:
        return {"expired": 0, "match_closed": 0, "renter_closed": 0}
    expired = renter.expire_requests(now=now, path=path)
    match_closed = 0
    renter_closed = 0
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT id, status, match_request_ids FROM renter_requests"
            " WHERE status IN ('closed','expired')").fetchall()
        for row in rows:
            import json
            try:
                ids = json.loads(row["match_request_ids"] or "[]")
            except (TypeError, ValueError):
                ids = []
            reason = "expired" if row["status"] == "expired" else "closed_by_customer"
            for match_id in ids:
                cur = conn.execute(
                    "UPDATE match_requests SET status='closed', closed_reason=?,"
                    " closed_at=COALESCE(closed_at, ?), updated_at=?"
                    " WHERE id=? AND status!='closed'",
                    (reason, now, now, match_id))
                match_closed += cur.rowcount

        rows = conn.execute(
            "SELECT mr.id, mr.client_id, mr.closed_reason"
            " FROM match_requests mr WHERE mr.broker_id=? AND mr.status='closed'",
            (renter.PLATFORM_BROKER_ID,)).fetchall()
        for row in rows:
            request_id = (row["client_id"][len(renter.VIRTUAL_CLIENT_PREFIX):]
                          if (row["client_id"] or "").startswith(renter.VIRTUAL_CLIENT_PREFIX) else None)
            if not request_id:
                continue
            status = "expired" if row["closed_reason"] == "expired" else "closed"
            cur = conn.execute(
                "UPDATE renter_requests SET status=?,phone=NULL,contact_channel=NULL"
                " WHERE id=? AND status IN ('open','proposed','chosen')"
                " AND NOT EXISTS (SELECT 1 FROM renter_contact_intents i WHERE i.request_id=renter_requests.id"
                " AND i.status='booked' AND i.slot_at+86400>?)",
                (status, request_id, now))
            if cur.rowcount:
                renter_closed += cur.rowcount
                conn.execute(
                    "UPDATE clients SET status='cancelled', updated_at=? WHERE id=?",
                    (now, renter.VIRTUAL_CLIENT_PREFIX + request_id))
        conn.commit()
    if renter_closed:
        from . import renter_ended
        renter_ended.settle(now, path=path)
    return {"expired": expired, "match_closed": match_closed,
            "renter_closed": renter_closed}
