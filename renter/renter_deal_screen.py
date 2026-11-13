"""RENTERUI6: the mini app screen for the DEAL30 deal_check question (domain layer, no telegram).

One tap, one answer. The answer goes through ``renter_deal_check.record_answer`` - the same function the bot button
calls - so bot and web share one rule: it only reaches the renter's own record, never a deal or a fee."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
from contextlib import closing

import renter_deal_check
import renter_debrief
import renter_rules
import renter_text
from db import renter
from db.core import connect, _now


def _lang(request):
    language = request.get("language")
    return language if language in renter_rules.LANGS else "vi"


def _find(conn, request_id, home_key, now):
    """(listing_id, home card) of a home the renter saw in this request, or None."""
    code = conn.execute("SELECT target FROM renter_offer_codes WHERE request_id=? AND kind='home' AND code=?",
                        (request_id, str(home_key))).fetchone()
    if not code:
        return None
    # RUIFIX8 1: every home on the renter's shortlist whose broker has had the contact released can be asked about
    # (a broker may mark it rented before any viewing); viewing state and slot time do not matter.
    row = conn.execute(
        "SELECT s.listing_id, l.* FROM renter_shortlist s JOIN tg_listings l ON l.id=s.listing_id"
        " WHERE s.request_id=? AND s.listing_id=? AND EXISTS (SELECT 1 FROM renter_contact_intents i"
        " WHERE i.request_id=s.request_id AND i.broker_id=s.broker_id AND i.contact_released_at IS NOT NULL"
        " AND i.contact_released_at != 0) LIMIT 1", (request_id, str(code["target"]))).fetchone()
    if row:
        return str(row["listing_id"]), {"key": home_key, **renter_debrief._listing(row, _lang_of(conn, request_id))}
    return None


def _lang_of(conn, request_id):
    row = conn.execute("SELECT language FROM renter_requests WHERE id=?", (request_id,)).fetchone()
    return _lang(dict(row) if row else {})


def page(tg_id, request_id, home_key, now=None, path=None):
    renter.migrate(path)
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        request = renter_debrief._owned(conn, tg_id, request_id)
        found = _find(conn, request_id, home_key, now) if request else None
        if not found:
            return {"error": "not_found"}, 404
        lang = _lang(request)
        listing_id, home = found
    texts = {kind: renter_text._TEXT[lang][kind] for kind in renter_text.DEAL_CHECK_KINDS}
    texts.update({kind: renter_text._TEXT[lang][kind] for kind in ("debrief_load_error_title", "debrief_load_error_body",
                                                                   "debrief_reply", "debrief_session_expired_title",
                                                                   "debrief_session_expired_body", "debrief_empty",
                                                                   "debrief_empty_body", "debrief_save_error_title",
                                                                   "debrief_save_error_body", "deal_check_empty_title",
                                                                   "deal_check_empty_body", "answer_deposited_signed")})
    return {"lang": lang, "home": home, "texts": texts,
            "answer": renter_deal_check.answers(request_id, path).get(listing_id)}, 200


def answer(tg_id, request_id, home_key, body, now=None, path=None):
    value = body.get("answer") if isinstance(body, dict) else None
    if value not in renter_deal_check.ANSWERS:
        return {"error": "bad_field", "reason": "answer"}, 400
    renter.migrate(path)
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        request = renter_debrief._owned(conn, tg_id, request_id)
        found = _find(conn, request_id, home_key, now) if request else None
    if not found:
        return {"error": "not_found"}, 404
    try:
        renter_deal_check.record_answer(tg_id, request_id, found[0], value, path)
    except PermissionError:
        return {"error": "not_found"}, 404
    return {"ok": True, "answer": value}, 200
