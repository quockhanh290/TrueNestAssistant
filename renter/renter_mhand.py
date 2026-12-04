"""BROKERKHO-SHORTLIST (04/12/2026): homes a visitor saved on a broker's page /m/<name>, carried to the renter bot as
/start m_<code> (db.broker_page.create_handoff). No telegram, no HTTP here: feat_renter draws the messages.

- attach(): the saved homes go into the shortlist of one request, broker = the page owner, pair event via "broker_page".
  Like a normal shortlist tick, nothing is sent to the broker.
- home_entry(): the listing as the small dict the kho start uses (_home_line, rules.draft_fields_from_home).
"""
import re
from contextlib import closing

from db import broker_page as bp, get_broker, get_listing, pair_events
from db.core import connect

START_RE = re.compile(r"^m_([0-9a-f]{12})$")
DRAFT_KEY = "kho_mhand"       # draft-only: submit_draft drops every kho_* key before the request is written


def read(code, now=None):
    return bp.read_handoff(code, now=now)


def broker_name(broker_id):
    broker = get_broker(broker_id) or {}
    return broker.get("display_name") or broker.get("name") or ""


def home_entry(listing_id):
    row = get_listing(listing_id) or {}
    parsed = row.get("parsed") or {}
    return {"id": listing_id, "price_vnd": parsed.get("price_vnd"), "bedrooms": parsed.get("bedrooms"),
            "property_type": parsed.get("property_type"), "district": parsed.get("district")}


def attach(request_id, handoff, now):
    """INSERT OR IGNORE the handoff's homes into the request's shortlist; returns how many are new."""
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    with closing(connect()) as conn:
        before = pair_events.shortlist_snapshot(conn, request_id)
        count = conn.execute("SELECT COUNT(*) FROM renter_shortlist WHERE request_id=?", (request_id,)).fetchone()[0]
        conn.executemany(
            "INSERT OR IGNORE INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
            [(request_id, handoff["broker_id"], lid, stamp) for lid in handoff["listing_ids"]])
        pair_events.on_shortlist_changed(conn, request_id, before, stamp, "broker_page")
        added = conn.execute("SELECT COUNT(*) FROM renter_shortlist WHERE request_id=?", (request_id,)).fetchone()[0] - count
        conn.commit()
    return added
