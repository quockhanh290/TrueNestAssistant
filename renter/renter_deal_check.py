"""DEAL30 D8: the renter's answer to the neutral "how is it going with {home}?" question.

Domain layer (no telegram): content and storage. The answer only goes to the renter's own record; the deal and its
fee never change from it (owner 07/11 point 8)."""
from contextlib import closing
import sqlite3

from db import pair_events, renter
from db.core import connect, _now

ANSWERS = ("deposited", "negotiating", "not_renting")
CODES = {"d": "deposited", "n": "negotiating", "x": "not_renting"}


def record_answer(renter_tg, request_id, listing_id, answer, path=None):
    """Store one answer; a renter who does not own the request is refused (PermissionError)."""
    if answer not in ANSWERS:
        raise ValueError("bad_answer")
    renter.migrate(path)
    answered_at = _now()
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT renter_telegram_id FROM renter_requests WHERE id = ?", (request_id,)).fetchone()
        if not row:
            raise LookupError("request_not_found")
        if row["renter_telegram_id"] != renter_tg:
            raise PermissionError("not_your_request")
        cur = conn.execute(
            "INSERT INTO renter_deal_checks (request_id, listing_id, answer, answered_at) VALUES (?,?,?,?)"
            " ON CONFLICT(request_id, listing_id) DO UPDATE SET answer=excluded.answer,"
            " answered_at=excluded.answered_at"
            " WHERE renter_deal_checks.answer <> excluded.answer",
            (request_id, listing_id, answer, answered_at))
        if cur.rowcount:
            pair_events.on_home_answer(conn, request_id, listing_id, None, "deal_check_answered", {"answer": answer}, answered_at)
        conn.commit()
    if cur.rowcount == 0:
        return {"request_id": request_id, "listing_id": listing_id,
                "answer": answer, "changed": False}
    from renter import renter_followup
    renter_followup.append_deal_check(
        request_id, listing_id, answer, answered_at=answered_at, path=path)
    try:
        from db import availability
        availability.hook_bad_news(listing_id, "deposit_said" if answer == "deposited" else answer,
                                   path=path, at=answered_at)
    except Exception:
        # The answer is durable already; catalogue propagation must never block renter work.
        pass
    return {"request_id": request_id, "listing_id": listing_id,
            "answer": answer, "changed": True}


def answers(request_id, path=None):
    """{listing_id: answer} for one request."""
    try:
        with closing(connect(path)) as conn:
            return {r["listing_id"]: r["answer"] for r in conn.execute(
                "SELECT listing_id, answer FROM renter_deal_checks WHERE request_id = ?", (request_id,))}
    except sqlite3.OperationalError:
        return {}


def home_label(listing_id, path=None):
    """The home's name for the question; the renter sees a building name, never broker details."""
    import db
    from db import listing_rules
    listing = db.get_listing(listing_id)
    return listing_rules.listing_display_name((listing or {}).get("parsed") or {}) if listing else ""
