"""SPONSOR2 (07/12/2026): sponsored homes, round 2. One decision module for the bot, the mini app and the job.

Rules live here (R24); the bot, the HTTP routes and renter_tick only call these functions.
- the renter's tick box is an append-only ``renter_consent`` row (doc 'sponsored'); no row = off
- a broker sends one home per request (``sponsor_holds`` UNIQUE) only when the natural round is already full (H9)
- sending HOLDS one credit; the first time the owner opens the home it is spent; otherwise it is released
"""
from __future__ import annotations

import datetime
import json
import sqlite3
from contextlib import closing

from . import core, gate, lead_priority, match, renter, renter_consent, sponsor_credit, sponsor_rules
from .core import connect
from .listing_rules import AVAILABLE_LISTING_STATUSES

SPONSORED_DOC = "sponsored"
TEXT_VERSION = "SR2@v1"
MAX_PER_REQUEST = 3
HOLD_SECONDS = 7 * 86400
MIN_FIT = 60
CHANNELS = ("renter_bot", "renter_app")
RELEASE_REASONS = ("expired", "closed", "renter_off", "removed", "off")


def _stamp(now):
    return float(core._now() if now is None else now)


def enabled(path=None):
    return gate.sponsor_enabled(path)


# ---- the renter's choice -----------------------------------------------------------------------------------------

def opted_in(tg_id, path=None):
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT value FROM renter_consent WHERE renter_telegram_id=? AND doc=? ORDER BY rowid DESC LIMIT 1",
                (int(tg_id), SPONSORED_DOC)).fetchone()
    except sqlite3.OperationalError:
        return False
    return bool(row and row["value"])


def has_chosen(tg_id, path=None):
    """True once the renter has ever answered the sponsored question (any renter_consent row of doc sponsored)."""
    try:
        with closing(connect(path)) as conn:
            return conn.execute("SELECT 1 FROM renter_consent WHERE renter_telegram_id=? AND doc=? LIMIT 1",
                                (int(tg_id), SPONSORED_DOC)).fetchone() is not None
    except sqlite3.OperationalError:
        return False


def set_opt_in(tg_id, on, channel, lang, now=None, path=None, record=False):
    """Append one row, only when the value changes (``record=True``: also when it does not, so an answered "no" is
    remembered: EMBERSTEPS 15/12). Returns True when a row was written."""
    on = bool(on)
    if channel not in CHANNELS:
        raise ValueError("bad_channel")
    if opted_in(tg_id, path) == on and not (record and not has_chosen(tg_id, path)):
        return False
    stamp = _stamp(now)
    with closing(connect(path)) as conn:
        renter_consent.migrate(conn=conn)
        conn.execute(
            "INSERT INTO renter_consent (renter_telegram_id,doc,version,value,accepted_at,channel,lang,text_ref) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (int(tg_id), SPONSORED_DOC, TEXT_VERSION, 1 if on else 0, stamp, channel, lang or "vi",
             "%s:%d" % (TEXT_VERSION, int(stamp * 1000))))
        conn.commit()
    return True


# ---- request lookups ---------------------------------------------------------------------------------------------

def renter_request_of(mr_id, path=None):
    """The renter_requests row behind a match request (client id renter-client:<id>), or None."""
    request = match.get_match_request(mr_id, path=path)
    if not request:
        return None, None
    client_id = request.get("client_id") or ""
    if not client_id.startswith(renter.VIRTUAL_CLIENT_PREFIX):
        return request, None
    return request, renter.get_request(client_id[len(renter.VIRTUAL_CLIENT_PREFIX):], path=path)


def round_is_full(mr_id, now=None, path=None):
    state = lead_priority.round_state(mr_id, now, path=path)
    return lead_priority.held_count(mr_id, path=path, include_renter_asked=False) >= state["cap"]


def _natural_listing_ids(rr):
    out = set()
    for proposal in match.offers_for_requests(rr.get("match_request_ids") or []):
        try:
            out.update(json.loads(proposal.get("listing_ids") or "[]"))
        except (TypeError, ValueError):
            continue
    return out


def _holds_of(mr_id, statuses, path=None):
    marks = ",".join("?" for _ in statuses)
    try:
        with closing(connect(path)) as conn:
            return [dict(r) for r in conn.execute(
                "SELECT * FROM sponsor_holds WHERE request_id=? AND status IN (%s) ORDER BY id" % marks,
                (mr_id, *statuses)).fetchall()]
    except sqlite3.OperationalError:
        return []


def _fits(request, broker_id, listing_id):
    try:
        items = match.request_matching_listings(request, responder_broker_id=broker_id, limit=None).get("items") or []
    except (ValueError, TypeError):
        return False
    return any(item["listing"]["id"] == listing_id and float(item.get("score", 0)) >= MIN_FIT for item in items)


def listing_state(mr_id, broker_id, listing, now=None, path=None):
    """'ok' or 'not_eligible' / 'duplicate'; the missing fields of an ineligible home come from sponsor_rules."""
    request, rr = renter_request_of(mr_id, path)
    if rr is None:
        return {"state": "not_found", "missing": []}
    if listing["id"] in _natural_listing_ids(rr):
        return {"state": "duplicate", "missing": []}
    gaps = sponsor_rules.listing_gaps(listing, now=_stamp(now))
    if not gaps["ok"] or not _fits(request, broker_id, listing["id"]):
        return {"state": "not_eligible", "missing": gaps["missing"]}
    return {"state": "ok", "missing": []}


def broker_listings(broker_id, path=None):
    from . import listings
    rows = listings.list_broker_listings(broker_id, limit=200, statuses=list(AVAILABLE_LISTING_STATUSES), path=path)
    return [row for row in rows if row.get("status") in AVAILABLE_LISTING_STATUSES]


# ---- pick screen / bot button ------------------------------------------------------------------------------------

def request_state(mr_id, broker_id, now=None, path=None):
    """The gate before any listing is looked at: 'ok' or one reason. Same order as send()."""
    if not enabled(path):
        return "off"
    request, rr = renter_request_of(mr_id, path)
    if rr is None or rr.get("status") not in ("open", "proposed"):
        return "not_found"
    if not opted_in(rr["renter_telegram_id"], path):
        return "renter_off"
    if not round_is_full(mr_id, now, path):
        return "natural_open"
    held = _holds_of(mr_id, ("held", "spent"), path)
    if _any_hold(mr_id, broker_id, path):
        return "already_sent"
    if len(held) >= MAX_PER_REQUEST:
        return "cap_full"
    return "ok"


def _any_hold(mr_id, broker_id, path=None):
    try:
        with closing(connect(path)) as conn:
            return conn.execute("SELECT 1 FROM sponsor_holds WHERE request_id=? AND broker_id=?",
                                (mr_id, broker_id)).fetchone() is not None
    except sqlite3.OperationalError:
        return False


def pick_state(mr_id, broker_id, now=None, path=None):
    """Everything the pick screen needs: state, balance, one row per listing of the broker."""
    state = request_state(mr_id, broker_id, now, path)
    available = sponsor_credit.available(broker_id, path)
    rows = []
    if state in ("ok",):
        for listing in broker_listings(broker_id, path):
            listing = core_get_listing(listing["id"], path) or listing       # the same full row send() judges
            info = listing_state(mr_id, broker_id, listing, now, path)
            if info["state"] == "duplicate":
                continue
            parsed = listing.get("parsed") or {}
            rows.append({"id": listing["id"], "ok": info["state"] == "ok",
                         "missing_text": sponsor_rules.missing_text_vi(info["missing"][:1]) if info["state"] != "ok" else "",
                         "title": _title(parsed), "price_vnd": parsed.get("price_vnd"),
                         "place_text": ", ".join(str(v) for v in (parsed.get("ward"), parsed.get("district")) if v),
                         "meta_text": _meta(parsed)})
    if state == "ok" and available < 1:
        state = "no_credit"
    rows.sort(key=lambda row: not row["ok"])           # sendable homes first, the greyed ones (with their gap) below
    request, _rr = renter_request_of(mr_id, path)
    return {"state": state, "available": available, "listings": rows,
            "summary": (request or {}).get("requirements_summary") or "", "since_text": _since_text(_rr)}


def _since_text(rr):
    """'Vào ở từ 01/01 · thuê 12 tháng' from the renter's own request; only the parts the request has."""
    from account import sponsor_text
    fields = (rr or {}).get("parsed_fields") or {}
    parts = []
    move_in = fields.get("move_in") or fields.get("move_in_date")
    try:
        day = datetime.date.fromisoformat(str(move_in)[:10])
        parts.append(sponsor_text.PICK_MOVE_IN.format(ngay=day.strftime("%d/%m")))
    except (TypeError, ValueError):
        pass
    months = fields.get("lease_months")
    if isinstance(months, int) and not isinstance(months, bool) and months > 0:
        parts.append(sponsor_text.PICK_LEASE.format(n=months))
    return " · ".join(parts)


def _title(parsed):
    from renter import renter_offers
    return renter_offers.safe_title(parsed, "vi")


def _meta(parsed):
    from renter import renter_offers
    area = parsed.get("area_m2")
    beds = parsed.get("bedrooms")
    parts = ["%sPN" % int(beds) if isinstance(beds, (int, float)) and not isinstance(beds, bool) and beds else None,
             "%s m²" % renter_offers._number(area) if area else None,
             renter_offers._known_label("furnishing", parsed.get("furnishing"), "vi")]
    return " · ".join(part for part in parts if part)


def full_notice_button(mr_id, broker_id, now=None, path=None):
    state = request_state(mr_id, broker_id, now, path)
    if state != "ok":
        return None
    for listing in broker_listings(broker_id, path):
        listing = core_get_listing(listing["id"], path) or listing
        if listing_state(mr_id, broker_id, listing, now, path)["state"] == "ok":
            from account import sponsor_text
            from . import gate as _gate
            price = "{:,}".format(_gate.sponsor_price_vnd(path)).replace(",", ".")
            return {"text": sponsor_text.SC1.format(gia=price), "path": "/sponsor/%s" % mr_id}
    return None


# ---- send ---------------------------------------------------------------------------------------------------------

def send(mr_id, broker_id, listing_id, now=None, path=None):
    state = request_state(mr_id, broker_id, now, path)
    if state != "ok":
        return {"ok": False, "reason": state}
    listing = core_get_listing(listing_id, path)
    if not listing or listing.get("broker_id") != broker_id:
        return {"ok": False, "reason": "not_found"}
    info = listing_state(mr_id, broker_id, listing, now, path)
    if info["state"] != "ok":
        return {"ok": False, "reason": info["state"]}
    _request, rr = renter_request_of(mr_id, path)
    from renter import renter_offers
    key = renter_offers._opaque_code(rr["id"], "home", listing_id)
    result = sponsor_credit.hold(mr_id, broker_id, listing_id, offer_key=key, path=path)
    if not result.get("ok"):
        return {"ok": False, "reason": "already_sent" if result.get("reason") == "already_held" else "no_credit"}
    return {"ok": True, "hold_id": result["hold_id"], "offer_key": key}


def core_get_listing(listing_id, path=None):
    from . import listings
    return listings.get_listing(listing_id, path=path)


# ---- the renter page ---------------------------------------------------------------------------------------------

def visible_holds(rr, path=None):
    """Held or spent holds of this renter request, switch and renter choice permitting. [] = nothing to show."""
    if not enabled(path) or not opted_in(rr["renter_telegram_id"], path):
        return []
    out = []
    for mr_id in rr.get("match_request_ids") or []:
        out.extend(_holds_of(mr_id, ("held", "spent"), path))
    return out[:MAX_PER_REQUEST]


def open_home(hold, path=None):
    """The owner opened the home: spend its hold once. A write failure never breaks the page (retried next open)."""
    if hold.get("status") != "held":
        return
    try:
        sponsor_credit.spend(hold["id"], path=path)
    except sqlite3.Error:
        return


# ---- release job -------------------------------------------------------------------------------------------------

def _release_reason(hold, now, switch_on, path):
    if not switch_on:
        return "off"
    if now - float(hold["held_at"]) >= HOLD_SECONDS:
        return "expired"
    _request, rr = renter_request_of(hold["request_id"], path)
    if rr is None or rr.get("status") not in ("open", "proposed") or float(rr.get("expires_at") or 0) <= now:
        return "closed"
    if not opted_in(rr["renter_telegram_id"], path):
        return "renter_off"
    listing = core_get_listing(hold["listing_id"], path)
    if not listing or listing.get("status") not in AVAILABLE_LISTING_STATUSES:
        return "removed"
    return None


def release_due(now=None, path=None):
    """Release every held slot that is due (idempotent). Returns [{hold_id, broker_id, listing_id, reason}]."""
    stamp = _stamp(now)
    switch_on = enabled(path)
    try:
        with closing(connect(path)) as conn:
            held = [dict(r) for r in conn.execute("SELECT * FROM sponsor_holds WHERE status='held'").fetchall()]
    except sqlite3.OperationalError:
        return []
    done = []
    for hold in held:
        reason = _release_reason(hold, stamp, switch_on, path)
        if reason and sponsor_credit.release(hold["id"], reason, path=path).get("ok"):
            done.append({"hold_id": hold["id"], "broker_id": hold["broker_id"],
                         "listing_id": hold["listing_id"], "reason": reason})
    return done
