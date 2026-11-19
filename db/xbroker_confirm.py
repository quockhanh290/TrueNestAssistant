"""XBROKER2 round 2C: the poster's shortlist -> compare -> confirm -> open contact.

ONE module, the only writer of ``xbroker_shortlist``, ``xbroker_skips`` and
``match_contact_events`` (bot = web: the bot DM opens /xbroker/<id>, the mini
app calls these same functions through webapp/api.py).

Rules (owner decisions 17/11, handoff xbroker2-spec.md 5, 6, 9b):
- the poster shortlists / skips proposed listings; confirming n listings opens
  the PHONE of every broker who proposed one of them (contact is per broker;
  the house number / unit of another broker's listing is NEVER shown, XB2NOADDR
  Khanh 18/11); one ``match_contact_events`` row per (request, broker), a repeat
  confirm only widens ``listing_ids_json`` (record only, no fee yet);
- the poster only ever sees street + area (confirmed or not): ``mask_street``
  strips the house number and the API builds its JSON from this module;
- a confirmed listing cannot be withdrawn (db.xbroker.proposal_refusal asks
  ``locked_ids``); an unconfirmed one can;
- a rented listing cannot be shortlisted or confirmed (reason ``listing_rented``);
  ``on_listing_rented`` is called from db.set_listing_status, the one writer of
  tg_listings.status, so the label appears whichever path marked it rented.
"""
import json
import logging
import re
import sqlite3
import time
from contextlib import closing

from .core import connect, _now

log = logging.getLogger(__name__)

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS xbroker_shortlist ("
    " request_id TEXT NOT NULL, owner_id INTEGER NOT NULL,"
    " listing_id TEXT NOT NULL, responder_id INTEGER NOT NULL,"
    " created_at REAL NOT NULL, PRIMARY KEY (request_id, listing_id))",
    "CREATE TABLE IF NOT EXISTS xbroker_skips ("
    " request_id TEXT NOT NULL, owner_id INTEGER NOT NULL,"
    " listing_id TEXT NOT NULL, responder_id INTEGER NOT NULL,"
    " created_at REAL NOT NULL, PRIMARY KEY (request_id, listing_id))",
    "CREATE TABLE IF NOT EXISTS match_contact_events ("
    " id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL,"
    " owner_id INTEGER NOT NULL, responder_id INTEGER NOT NULL,"
    " listing_ids_json TEXT NOT NULL DEFAULT '[]', opened_at REAL NOT NULL,"
    " UNIQUE (request_id, responder_id))",
)

# street = "Số 12 Võ Nguyên Giáp" -> "Võ Nguyên Giáp"; "30 Tháng 4" is a street NAME, kept.
_HOUSE = re.compile(
    r"^\s*(?:s[ốo]\s*|no\.?\s*)?(?:(?:kiệt|kiet|hẻm|hem|ngõ|ngo)\s*)?\d+[a-zA-Z]?(?:[/-]\d+[a-zA-Z]?)*(?!\s*th[áa]ng)\b[\s,.]*", re.I)


def mask_street(street):
    """The street without its house number (the public view before contact opens)."""
    text = str(street or "").strip()
    out = _HOUSE.sub("", text).strip(" ,.")
    return out or ("" if re.match(r"^\s*\d", text) else text)


def _ensure(conn):
    for ddl in _SCHEMA:
        conn.execute(ddl)


def _rows(sql, args=(), path=None):
    with closing(connect(path)) as conn:
        try:      # read path never creates a table
            return [dict(r) for r in conn.execute(sql, args).fetchall()]
        except sqlite3.OperationalError:
            return []


# ------------------------------------------------------------------ reads
def owner_request(request_id, owner_id, path=None):
    """The XBROKER2 request when ``owner_id`` posted it, else None."""
    from .match import get_match_request
    from .xbroker import is_xbroker_request
    req = get_match_request(request_id, path=path)
    if not req or req.get("broker_id") != owner_id:
        return None
    return req if is_xbroker_request(request_id, path=path) else None


def request_state(req):
    """open | closed | expired (7 days, db.xbroker.XBROKER_EXPIRE_DAYS)."""
    from .xbroker import XBROKER_EXPIRE_DAYS
    if req.get("status") not in ("open", "matched"):
        return "closed"
    if time.time() - float(req.get("created_at") or 0) > XBROKER_EXPIRE_DAYS * 86400:
        return "expired"
    return "open"


def proposed(request_id, path=None):
    """[(responder_id, listing_id, score)] of the CURRENT proposals, responders in
    the order they first proposed (A, B, C...)."""
    from .match import list_responses
    out = []
    for resp in list_responses(request_id, path=path):
        try:
            ids = json.loads(resp.get("listing_ids") or "[]")
            scores = json.loads(resp.get("match_scores") or "{}")
        except (TypeError, ValueError):
            continue
        for lid in ids:
            out.append((resp["responder_broker_id"], lid, scores.get(lid)))
    return out


def confirmed_by_responder(request_id, path=None):
    """{responder_id: [listing ids]} of the confirmed listings (the contact events)."""
    out = {}
    for row in _rows("SELECT responder_id, listing_ids_json FROM match_contact_events"
                     " WHERE request_id = ?", (request_id,), path):
        try:
            out[row["responder_id"]] = list(json.loads(row["listing_ids_json"] or "[]"))
        except (TypeError, ValueError):
            out[row["responder_id"]] = []
    return out


def confirmed_ids(request_id, path=None):
    return {lid for ids in confirmed_by_responder(request_id, path).values() for lid in ids}


def contact_open_for(request_id, path=None):
    """Responder ids whose contact is open on this request."""
    return set(confirmed_by_responder(request_id, path))


def locked_ids(request_id, broker_id, path=None):
    """Listings of ``broker_id`` the poster confirmed on this request and that are
    not rented: they cannot be withdrawn."""
    from .listings import get_listing
    out = []
    for lid in confirmed_by_responder(request_id, path).get(broker_id, []):
        row = get_listing(lid, path=path)
        if row and row.get("status") != "rented":
            out.append(lid)
    return out


def _marked(table, request_id, path=None):
    return {r["listing_id"] for r in _rows(
        f"SELECT listing_id FROM {table} WHERE request_id = ?", (request_id,), path)}


def board_rows(request_id, path=None):
    """One dict per proposed listing: responder_id, label (A, B...), listing_id,
    score, shortlisted, skipped, confirmed, rented, listing (the raw row).
    Listing facts and the privacy mask are the API's job (mask_street)."""
    from .listings import get_listing
    short, skips = _marked("xbroker_shortlist", request_id, path), _marked("xbroker_skips", request_id, path)
    conf = confirmed_ids(request_id, path)
    labels, rows = {}, []
    for rid, lid, score in proposed(request_id, path):
        labels.setdefault(rid, chr(ord("A") + len(labels) % 26))
        row = get_listing(lid, path=path) or {}
        rows.append({"responder_id": rid, "label": labels[rid], "listing_id": lid,
                     "score": score, "shortlisted": lid in short and lid not in skips,
                     "skipped": lid in skips, "confirmed": lid in conf,
                     "rented": row.get("status") == "rented", "listing": row})
    return rows


# --------------------------------------------------------------- refusals
_TEXT = {
    "not_found": "Không tìm thấy yêu cầu này ạ.",
    "closed": "Yêu cầu đã đóng nên chỉ xem được thôi ạ.",
    "expired": "Yêu cầu đã hết 7 ngày nên chỉ xem được thôi ạ.",
    "not_proposed": "Căn này không còn trong đề xuất (môi giới đã rút) ạ.",
    "listing_rented": "Căn này đã chuyển sang Đã thuê nên không chọn được ạ.",
    "already_confirmed": "Căn đã xác nhận rồi nên không bỏ qua được ạ.",
    "nothing_selected": "Chưa chọn căn nào để xác nhận ạ.",
}


def _refuse(reason, ids=None):
    return {"ok": False, "reason": reason, "text_vi": _TEXT.get(reason, ""),
            "listing_ids": list(ids or ())}


def _gate(request_id, owner_id, listing_ids, path, *, need_open_listing=True):
    """(refusal or None, request, {listing_id: responder_id})."""
    req = owner_request(request_id, owner_id, path=path)
    if not req:
        return _refuse("not_found"), None, {}
    state = request_state(req)
    if state != "open":
        return _refuse(state), req, {}
    owners = {lid: rid for rid, lid, _s in proposed(request_id, path)}
    missing = [x for x in listing_ids if x not in owners]
    if missing:
        return _refuse("not_proposed", missing), req, owners
    if need_open_listing:
        from .listings import get_listing
        rented = [x for x in listing_ids if (get_listing(x, path=path) or {}).get("status") == "rented"]
        if rented:
            return _refuse("listing_rented", rented), req, owners
    return None, req, owners


# ----------------------------------------------------------------- writes
def set_shortlist(request_id, owner_id, listing_id, on=True, path=None):
    """Shortlist (on) or un-shortlist a proposed listing. Shortlisting removes a skip."""
    refusal, _req, owners = _gate(request_id, owner_id, [listing_id], path, need_open_listing=bool(on))
    if refusal:
        return refusal
    if not on and listing_id in confirmed_ids(request_id, path):
        return _refuse("already_confirmed", [listing_id])
    with closing(connect(path)) as conn:
        _ensure(conn)
        if on:
            conn.execute("DELETE FROM xbroker_skips WHERE request_id = ? AND listing_id = ?",
                         (request_id, listing_id))
            conn.execute("INSERT OR IGNORE INTO xbroker_shortlist VALUES (?, ?, ?, ?, ?)",
                         (request_id, owner_id, listing_id, owners[listing_id], _now()))
        else:
            conn.execute("DELETE FROM xbroker_shortlist WHERE request_id = ? AND listing_id = ?",
                         (request_id, listing_id))
        conn.commit()
    return {"ok": True, "reason": None, "text_vi": "", "listing_ids": [listing_id]}


def set_skip(request_id, owner_id, listing_id, on=True, path=None):
    """Skip (on) / un-skip. Skipping removes the shortlist mark; a confirmed listing cannot be skipped."""
    refusal, _req, owners = _gate(request_id, owner_id, [listing_id], path, need_open_listing=False)
    if refusal:
        return refusal
    if on and listing_id in confirmed_ids(request_id, path):
        return _refuse("already_confirmed", [listing_id])
    with closing(connect(path)) as conn:
        _ensure(conn)
        if on:
            conn.execute("DELETE FROM xbroker_shortlist WHERE request_id = ? AND listing_id = ?",
                         (request_id, listing_id))
            conn.execute("INSERT OR IGNORE INTO xbroker_skips VALUES (?, ?, ?, ?, ?)",
                         (request_id, owner_id, listing_id, owners[listing_id], _now()))
        else:
            conn.execute("DELETE FROM xbroker_skips WHERE request_id = ? AND listing_id = ?",
                         (request_id, listing_id))
        conn.commit()
    return {"ok": True, "reason": None, "text_vi": "", "listing_ids": [listing_id]}


def confirm_listings(request_id, owner_id, listing_ids, path=None):
    """THE confirm step (bot = web). All-or-nothing: one rented / withdrawn / foreign
    listing refuses the whole call with ``listing_ids`` naming it. Opens the contact of
    every broker owning a confirmed listing; idempotent (a repeat writes nothing new)."""
    ids = list(dict.fromkeys(listing_ids or ()))
    if not ids:
        return _refuse("nothing_selected")
    refusal, req, owners = _gate(request_id, owner_id, ids, path)
    if refusal:
        return refusal
    by_resp = {}
    for lid in ids:
        by_resp.setdefault(owners[lid], []).append(lid)
    newly = {}
    now = _now()
    with closing(connect(path)) as conn:
        _ensure(conn)
        for rid, lids in by_resp.items():
            row = conn.execute("SELECT listing_ids_json FROM match_contact_events"
                               " WHERE request_id = ? AND responder_id = ?", (request_id, rid)).fetchone()
            old = json.loads(row["listing_ids_json"] or "[]") if row else []
            fresh = [x for x in lids if x not in old]
            if not row:
                conn.execute("INSERT INTO match_contact_events"
                             " (request_id, owner_id, responder_id, listing_ids_json, opened_at)"
                             " VALUES (?, ?, ?, ?, ?)", (request_id, owner_id, rid, json.dumps(lids), now))
            elif fresh:
                conn.execute("UPDATE match_contact_events SET listing_ids_json = ?"
                             " WHERE request_id = ? AND responder_id = ?",
                             (json.dumps(old + fresh), request_id, rid))
            if fresh:
                newly[rid] = fresh
            for lid in lids:
                conn.execute("DELETE FROM xbroker_skips WHERE request_id = ? AND listing_id = ?", (request_id, lid))
                conn.execute("INSERT OR IGNORE INTO xbroker_shortlist VALUES (?, ?, ?, ?, ?)",
                             (request_id, owner_id, lid, rid, now))
        conn.commit()
    _notify_confirmed(req, owner_id, newly, path)
    return {"ok": True, "reason": None, "text_vi": "", "listing_ids": ids,
            "responders": sorted(by_resp), "newly_opened": sorted(newly)}


def _title(listing):
    from . import listing_rules
    try:
        return listing_rules.listing_display_name((listing or {}).get("parsed") or {}) or "căn"
    except Exception:
        return "căn"


def public_title(listing):
    """Display name without house number / unit: all the poster ever sees of another
    broker's listing, confirmed or not (XB2NOADDR, Khanh 18/11 popup)."""
    parsed = dict((listing or {}).get("parsed") or {})
    parsed["street"] = mask_street(parsed.get("street"))
    parsed["unit_number"] = None
    parsed["house_number"] = None
    return _title({"parsed": parsed})


def _notify_confirmed(req, owner_id, newly, path):
    """One DM per broker whose listings were just confirmed (bot outbox, no spam:
    a repeat confirm of the same listings queues nothing)."""
    from .brokers import get_broker
    from .listings import get_listing
    from .notify import queue_notification
    owner = get_broker(owner_id, path=path) or {}
    contact = " · ".join(x for x in (owner.get("display_name") or owner.get("name"),
                                     ("@" + owner["username"]) if owner.get("username") else "",
                                     owner.get("phone")) if x)
    for rid, lids in newly.items():
        names = ", ".join(_title(get_listing(x, path=path)) for x in lids[:3])
        queue_notification("xbroker_notice", request_id=req["id"], path=path, payload={
            "broker_id": rid, "kind": "confirmed", "path": "/xbroker/" + req["id"],
            "text_vi": f"Căn {names} của mình đã được môi giới xác nhận cho khách."
                       f" Liên hệ: {contact}. Hoa hồng hai bên tự thoả thuận ạ."})


def close_by_owner(request_id, owner_id, path=None):
    """Owner closes the request: other brokers get one line (match_close outbox)."""
    from .match import close_request
    from .notify import queue_notification
    req = owner_request(request_id, owner_id, path=path)
    if not req:
        return _refuse("not_found")
    notices = close_request(request_id, reason="closed_by_owner", path=path)
    if notices:
        queue_notification("match_close", request_id=request_id, path=path,
                           payload={"notices": notices})
    return {"ok": True, "reason": None, "text_vi": "", "listing_ids": []}


# ------------------------------------------------------------------- 2D
def on_listing_rented(listing_id, path=None):
    """Called by db.set_listing_status when a listing becomes rented (every path).

    Open XBROKER2 proposals holding the listing show "Đã thuê" at once (the board
    derives the label from tg_listings.status, so it also disappears if the listing
    is reopened); the poster's shortlist mark is dropped and told once per request.
    A confirmed listing keeps its contact: only the label shows. Never raises."""
    try:
        from .clients import get_client
        from .listings import get_listing
        from .notify import queue_notification
        with closing(connect(path)) as conn:
            try:
                reqs = [dict(r) for r in conn.execute(
                    "SELECT DISTINCT r.id, r.broker_id, r.client_id, r.status, r.created_at"
                    " FROM match_requests r JOIN match_responses m ON m.request_id = r.id"
                    " JOIN xbroker_posts p ON p.request_id = r.id"
                    " WHERE r.status IN ('open', 'matched')"
                    " AND m.listing_ids LIKE ?", (f'%"{listing_id}"%',)).fetchall()]
            except sqlite3.OperationalError:
                return 0
        count = 0
        for req in reqs:
            if request_state(req) != "open":
                continue
            if listing_id not in {lid for _r, lid, _s in proposed(req["id"], path)}:
                continue
            if listing_id in confirmed_ids(req["id"], path):
                continue
            with closing(connect(path)) as conn:
                _ensure(conn)
                conn.execute("DELETE FROM xbroker_shortlist WHERE request_id = ? AND listing_id = ?",
                             (req["id"], listing_id))
                conn.commit()
            client = get_client(req["client_id"], path=path) or {}
            name = public_title(get_listing(listing_id, path=path))   # never the house number / unit
            who = f" cho khách {client['name']}" if client.get("name") else ""
            queue_notification("xbroker_notice", request_id=req["id"], path=path, payload={
                "broker_id": req["broker_id"], "kind": "rented",
                "path": "/xbroker/board/" + req["id"],
                "text_vi": f"Căn {name} trong đề xuất{who} vừa được đánh dấu đã thuê."})
            count += 1
        return count
    except Exception:
        log.exception("on_listing_rented failed for %s", listing_id)
        return 0
