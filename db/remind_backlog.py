"""Clock-injected candidate queries for backlog reminder R6."""
from contextlib import closing
import json

from .core import connect


def _client_rows(conn, sql, values):
    rows = []
    for row in conn.execute(sql, values).fetchall():
        item = dict(row)
        for field in ("viewed_listings", "sent_listings"):
            try:
                item[field] = json.loads(item.get(field) or "[]")
            except (TypeError, ValueError):
                item[field] = []
        rows.append(item)
    return rows


def idle_new_clients(broker_id, before_ts, limit=20, path=None):
    with closing(connect(path)) as conn:
        return _client_rows(
            conn,
            "SELECT * FROM clients WHERE broker_id = ? "
            "AND status NOT IN ('rented', 'cancelled') "
            "AND created_at < ? "
            "AND (viewed_listings IS NULL OR viewed_listings = '[]') "
            "ORDER BY created_at ASC LIMIT ?",
            (broker_id, before_ts, limit),
        )


def _latest_booking_by_client(conn, broker_id):
    """{client_id: created_at of the newest non-cancelled viewing}.  A client who booked a viewing (e.g. herself via the
    /s/ link) wrote to the broker, so that booking counts as contact (SENTCONFIRM 02/12, BOOKCONTACT 02/12)."""
    return {v["client_id"]: v["at"] or 0 for v in conn.execute(
        "SELECT client_id, MAX(created_at) AS at FROM viewings WHERE broker_id = ? AND client_id IS NOT NULL "
        "AND status != 'cancelled' GROUP BY client_id", (broker_id,)).fetchall()}


def drop_clients_booked_since_contact(broker_id, clients, path=None):
    """Keep only clients with no non-cancelled viewing created at/after their last contact (last_contact_at, else
    created_at).  Used by the 'chưa được liên lạc' line."""
    with closing(connect(path)) as conn:
        booked = _latest_booking_by_client(conn, broker_id)
    return [c for c in clients
            if booked.get(c["id"], -1) < (c.get("last_contact_at") or c.get("created_at") or 0)]


def clients_awaiting_choice(broker_id, before_ts, limit=20, path=None):
    with closing(connect(path)) as conn:
        rows = _client_rows(
            conn,
            "SELECT * FROM clients WHERE broker_id = ? "
            "AND sent_listings != '[]' "
            "AND (client_choice IS NULL OR client_choice = '')",
            (broker_id,),
        )
        booked = _latest_booking_by_client(conn, broker_id)
    out = []
    for item in rows:
        sent_at = max((entry.get("sent_at") or 0
                       for entry in item["sent_listings"]), default=0)
        if booked.get(item["id"], -1) >= sent_at:
            continue
        if sent_at <= before_ts:
            out.append(item)
        if len(out) >= limit:
            break
    return out


def rented_clients_without_deal(broker_id, before_ts, limit=20, path=None):
    """FLOWFIX-D F22: clients the broker moved to "rented" (changed before `before_ts`) that still have no deal
    row - the commission is not recorded.  Renter virtual cards (renter-client:...) are not the broker's own."""
    with closing(connect(path)) as conn:
        return _client_rows(
            conn,
            "SELECT * FROM clients WHERE broker_id = ? AND status = 'rented' AND updated_at < ? "
            "AND id NOT LIKE 'renter-client:%' "
            "AND NOT EXISTS (SELECT 1 FROM deals d WHERE d.client_id = clients.id) "
            "ORDER BY updated_at ASC LIMIT ?",
            (broker_id, before_ts, limit),
        )


def unseen_match_responses(broker_id, before_ts, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT mr.*, COUNT(msp.id) AS n_resp, "
            "MAX(msp.created_at) AS latest_at "
            "FROM match_requests mr JOIN match_responses msp "
            "ON msp.request_id = mr.id "
            "WHERE mr.broker_id = ? AND mr.status IN ('open', 'matched') "
            "GROUP BY mr.id HAVING n_resp > 0 AND MAX(msp.created_at) < ? "
            "AND (mr.responses_seen_at IS NULL "
            "OR mr.responses_seen_at < MAX(msp.created_at))",
            (broker_id, before_ts),
        ).fetchall()
        return [dict(row) for row in rows]
