"""Read-only queries used by the authenticated web application."""
from contextlib import closing
import json

from .core import connect, _now


def listing_status_counts(broker_id, path=None, *, listing_ids=None):
    ids = None if listing_ids is None else list(dict.fromkeys(listing_ids))
    if ids == []:
        return {}
    where = "broker_id=? AND status != 'deleted'"
    values = [broker_id]
    if ids is not None:
        where += " AND id IN (" + ",".join("?" for _ in ids) + ")"
        values.extend(ids)
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT status, COUNT(*) AS n FROM tg_listings WHERE "
                            + where + " GROUP BY status", values).fetchall()
        return {r["status"]: r["n"] for r in rows}


def client_status_counts(broker_id, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT status, COUNT(*) AS n FROM clients "
                            "WHERE broker_id=? GROUP BY status", (broker_id,)).fetchall()
        return {r["status"]: r["n"] for r in rows}


def following_client_count(broker_id, path=None):
    """Clients still being followed: every status except the closed ones (rented, cancelled, closed).

    One count for the hub row, the Khách tile and the list split, so they cannot disagree."""
    from .clients import CLOSED_CLIENT_STATUSES
    return sum(n for status, n in client_status_counts(broker_id, path=path).items()
               if status not in CLOSED_CLIENT_STATUSES)


def client_next_viewings(broker_id, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT client_id, MIN(scheduled_at) AS scheduled_at FROM viewings "
            "WHERE broker_id=? AND client_id IS NOT NULL AND status IN ('scheduled','pending') "
            "AND scheduled_at >= ? "        # BWFIX2: a past open viewing must not hide the next one
            "GROUP BY client_id", (broker_id, _now())).fetchall()
        return {r["client_id"]: r["scheduled_at"] for r in rows}


def listing_titles(broker_id, listing_ids, path=None):
    ids = list(dict.fromkeys(
        x.get("id") if isinstance(x, dict) else x
        for x in listing_ids
        if (x.get("id") if isinstance(x, dict) else x)
    ))
    if not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT id, parsed, status FROM tg_listings WHERE broker_id=? "
                            f"AND id IN ({marks})", [broker_id, *ids]).fetchall()
        result = {}
        for r in rows:
            try:
                result[r["id"]] = {"parsed": json.loads(r["parsed"] or "{}"),
                                   "status": r["status"]}
            except (TypeError, ValueError):
                result[r["id"]] = {"parsed": {}, "status": r["status"]}
        return result


def share_pages_for_client(broker_id, client_id=None, path=None):
    sql = ("SELECT s.*, c.name AS client_name FROM share_pages s "
           "LEFT JOIN clients c ON c.id=s.client_id AND c.broker_id=s.broker_id "
           "WHERE s.broker_id=? AND (s.prepared_at IS NULL"
           " OR s.sent_confirmed_at IS NOT NULL)")
    vals = [broker_id]
    if client_id:
        sql += " AND s.client_id=?"
        vals.append(client_id)
    sql += " ORDER BY s.created_at DESC"
    with closing(connect(path)) as conn:
        rows = conn.execute(sql, vals).fetchall()
        return [{**dict(r), "listing_ids": json.loads(r["listing_ids"] or "[]")}
                for r in rows]


def share_detail(broker_id, token, path=None):
    with closing(connect(path)) as conn:
        page = conn.execute(
            "SELECT s.*, c.name AS client_name FROM share_pages s "
            "LEFT JOIN clients c ON c.id=s.client_id AND c.broker_id=s.broker_id "
            "WHERE s.token=? AND s.broker_id=?", (token, broker_id)).fetchone()
        if not page:
            return None
        bookings = conn.execute(
            "SELECT id,name,phone,listing_id,preferred_date,note,created_at,"
            "contact_channel,contact_released_at "
            "FROM share_bookings WHERE token=? AND broker_id=? ORDER BY created_at DESC",
            (token, broker_id)).fetchall()
        from .share import contact_view     # UX-FIX Q1-B: number hidden until the broker confirms
        shown = []
        for r in bookings:
            row = dict(r)
            row.update(contact_view(row))
            row.pop("contact_released_at", None)
            shown.append(row)
        return {**dict(page), "listing_ids": json.loads(page["listing_ids"] or "[]"),
                "bookings": shown}


def broker_share_bookings(broker_id, path=None):
    """Bookings only for share pages owned by this broker, newest first."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT b.id,b.token,b.name,b.phone,b.listing_id,b.preferred_date,b.note,"
            "b.created_at,b.contact_channel,b.contact_released_at,"
            "s.title,s.view_count,l.parsed AS listing_parsed "
            "FROM share_bookings b JOIN share_pages s ON s.token=b.token "
            "LEFT JOIN tg_listings l ON l.id=b.listing_id AND l.broker_id=s.broker_id "
            "WHERE s.broker_id=? AND b.broker_id=s.broker_id "
            "ORDER BY b.created_at DESC", (broker_id,)).fetchall()
        out = []
        from .share import contact_view     # UX-FIX Q1-B
        for r in rows:
            d = dict(r)
            d.update(contact_view(d))
            try:
                d["listing_parsed"] = json.loads(d.pop("listing_parsed") or "{}")
            except (TypeError, ValueError):
                d["listing_parsed"] = {}
            out.append(d)
        return out
