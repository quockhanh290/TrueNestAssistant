"""S12 shared rules: the list of liked homes a renter may keep after her request ends (owner decisions 04/11, 05/11).

The list is computed when read, never copied: every home the renter ticked for this request (renter_shortlist), minus
the homes she marked "not liked" after a viewing (S9). Homes no longer for rent are kept and marked gone. The bot
buttons, the /my block and the mini app page all call the functions below.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import json
from contextlib import closing

from db.core import connect, _now
from db import renter
import listing_photos
import photos
import renter_offers
import renter_rules
import renter_text

ENDED = ("closed", "expired")
CHOICES = ("keep", "drop")
FOR_RENT = ("submitted", "uncertain", "active")
MY_DAYS = 30                     # owner 05/11: a kept list stays in /my for 30 days after the request ended
KEEP_ASK_KIND = "notice:" + "keep_ask"


def _stamp(value):
    return value.timestamp() if hasattr(value, "timestamp") else float(value)


def _lang(request):
    return renter_rules.preferred_language(request=request, fallback="vi")


def homes(conn, request, lang=None):
    """Every home of the list, in tick order: [{title, gone, verdict}]."""
    lang = lang or _lang(request)
    out = []
    rows = conn.execute(
        "SELECT s.listing_id,l.* FROM renter_shortlist s JOIN tg_listings l ON l.id=s.listing_id"
        " WHERE s.request_id=? ORDER BY s.created_at,s.broker_id,s.listing_id", (request["id"],)).fetchall()
    for row in rows:
        verdict = conn.execute(
            "SELECT verdict FROM renter_debrief WHERE request_id=? AND listing_id=?"
            " ORDER BY updated_at DESC LIMIT 1", (request["id"], row["listing_id"])).fetchone()
        verdict = verdict[0] if verdict else None
        if verdict == "disliked":
            continue
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except (TypeError, ValueError):
            parsed = {}
        urls = [listing_photos.web_url(entry) for entry in listing_photos.list_entries(dict(row))]
        urls = [url for url in urls if url]
        price = parsed.get("price_vnd")
        out.append({"title": renter_offers.safe_title(parsed, lang), "gone": row["status"] not in FOR_RENT,
                    "verdict": verdict,
                    "thumb": (photos.thumb_url(urls[0]) or urls[0]) if urls else None,
                    "price_text": renter_text.money(price / 1_000_000 if price is not None else None,
                                                     lang, short=True),
                    "area_label": " · ".join(value for value in
                                                   (parsed.get("ward"), parsed.get("district")) if value) or "—"})
    return out


def ask_due(conn, request):
    """The keep question is due once: request ended after S12, not answered, list not empty."""
    request = dict(request)
    if request.get("status") not in ENDED or request.get("keep_choice") is not None:
        return False
    if not request.get("ended_at"):          # NULL = follow-up not run yet; 0 = ended before S12
        return False
    return bool(homes(conn, request))


def page(tg_id, request_id, now=None, path=None):
    """None when the request is not this renter's; else the kept list as every screen shows it."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                           (request_id, tg_id)).fetchone()
        if not row:
            return None
        request = dict(row)
        lang = _lang(request)
        choice = request.get("keep_choice")
        shown = request["status"] in ENDED and choice != "drop"
        until = (request.get("ended_at") or 0) + MY_DAYS * 86400 if request.get("ended_at") else None
        return {"request": request_id, "status": request["status"], "choice": choice, "lang": lang,
                "texts": renter_text.public_schedule_texts(lang), "until": until,
                "homes": homes(conn, request, lang) if shown else []}


def answer(tg_id, request_id, choice, now=None, path=None, first_only=False):
    """Save keep/drop. The mini app may change its mind; a bot button only answers once (first_only)."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT status,keep_choice FROM renter_requests WHERE id=? AND renter_telegram_id=?",
                           (request_id, tg_id)).fetchone()
        if not row:
            return {"error": "not_found"}, 404
        if row["status"] not in ENDED:
            return {"error": "request_open", "reason": "Nhu cầu còn mở"}, 409
        if choice not in CHOICES:
            return {"error": "bad_field", "reason": "Lựa chọn phải là giữ hoặc không giữ"}, 400
        if first_only and row["keep_choice"] is not None:
            return {"choice": row["keep_choice"], "changed": False}, 200
        conn.execute("UPDATE renter_requests SET keep_choice=? WHERE id=?", (choice, request_id))
        conn.commit()
    return {"choice": choice, "changed": True}, 200


def my_blocks(tg_id, now=None, path=None):
    """Ended requests whose kept list /my shows (read-only), newest first: [{request, lang, homes}]."""
    renter.migrate(path)
    now = _stamp(_now() if now is None else now)
    out = []
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM renter_requests WHERE renter_telegram_id=? AND status IN ('closed','expired')"
            " AND ended_at>0 AND ended_at>=? AND (keep_choice IS NULL OR keep_choice='keep')"
            " ORDER BY ended_at DESC, rowid DESC", (tg_id, now - MY_DAYS * 86400)).fetchall()
        for row in rows:
            request = dict(row)
            lang = _lang(request)
            found = homes(conn, request, lang)
            if found:
                out.append({"request": request, "lang": lang, "homes": found})
    return out
