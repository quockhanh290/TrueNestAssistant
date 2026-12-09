"""SASKQ (08/12/2026): public HTTP side of «Hoi them ve can» on /s/<token>.

    POST /s/<token>/ask        {listing_id, preset?("Q1".."Q6"), text?, lang?}  -> {ok, item, text} | {error, text?}
    POST /s/<token>/questions  {listing_id?, ids?[], lang?}                     -> {items:[...], pending, pending_max}

Thin adapter: the rules live in db/share_questions.py. Spam guard like /book (webapp/share.py): per link AND per IP,
persisted in db.rate_limit, plus a wider guard for rejected input. This module does not touch webapp/share.py.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))

import logging
import threading
import time
from collections import defaultdict, deque

import db
from db import rate_limit, share as share_db, share_questions

log = logging.getLogger(__name__)

RATE_WINDOW = 10 * 60
RATE_MAX = 5                 # valid questions per link and per IP in 10 minutes (the 3-waiting cap bites first in practice)
INVALID_RATE_MAX = 20        # rejected submissions
READ_RATE_MAX = 120          # page polls of the answers
_ram = defaultdict(deque)
_ram_lock = threading.Lock()


def clear_rate():
    _ram.clear()
    rate_limit.clear_bucket("shareask")


def _limited(bucket, token, client_ip, limit, record=True):
    keys = ("link:" + str(token), "ip:" + str(client_ip or "unknown"))
    if record:
        try:
            return not rate_limit.hit(bucket, keys, limit, RATE_WINDOW)
        except rate_limit.RateStoreError:
            log.warning("rate store unavailable; using in-memory limit", exc_info=True)
    now = time.monotonic()
    with _ram_lock:
        queues = [_ram[(bucket, k)] for k in keys]
        for q in queues:
            while q and q[0] <= now - RATE_WINDOW:
                q.popleft()
        if any(len(q) >= limit for q in queues):
            return True
        if record:
            for q in queues:
                q.append(now)
    return False


def _page(token):
    page = db.get_share_page(token, bump_view=False)
    if not page or share_db.page_closed_by_group_gate(page):
        return None
    return page


def _lang(page, data):
    return share_db.page_language(page, (data or {}).get("lang"))


def _words_lang(lang):
    return lang if lang in share_questions.TEXT else "en"


def handle_ask(token, data, client_ip=None):
    page = _page(token)
    if not page:
        return {"error": "invalid_token"}, 404
    if not isinstance(data, dict):
        data = {}
    lang = _lang(page, data)
    wl = _words_lang(lang)

    def invalid(payload, status=400):
        if _limited("shareaskinv", token, client_ip, INVALID_RATE_MAX):
            return {"error": "rate_limited", "text": share_questions.words(wl, "rate")}, 429
        return payload, status

    preset = data.get("preset")
    preset = preset if preset in (None, "") or isinstance(preset, str) else "?"
    bad, _text = share_questions.validate(page, data.get("listing_id"), preset or None, data.get("text"), wl)
    if bad:
        return invalid(*bad)
    if _limited("shareask", token, client_ip, RATE_MAX):
        return {"error": "rate_limited", "text": share_questions.words(wl, "rate")}, 429
    try:
        payload, status = share_questions.create(
            page, data.get("listing_id"), preset or None, data.get("text"), lang)
    except Exception:                                                   # noqa: BLE001 - the page shows a plain line
        log.exception("share question could not be saved")
        return {"error": "failed", "text": share_questions.words(wl, "failed")}, 500
    if status >= 400 and payload.get("error") in ("bad_field", "invalid_listing", "contact_blocked"):
        return invalid(payload, status)
    return payload, status


def handle_questions(token, data, client_ip=None):
    page = _page(token)
    if not page:
        return {"error": "invalid_token"}, 404
    if not isinstance(data, dict):
        data = {}
    lang = _lang(page, data)
    if _limited("shareaskread", token, client_ip, READ_RATE_MAX):
        return {"error": "rate_limited", "text": share_questions.words(_words_lang(lang), "rate")}, 429
    ids = data.get("ids")
    ids = ids if isinstance(ids, list) else None
    listing_id = data.get("listing_id")
    listing_id = listing_id if isinstance(listing_id, str) and listing_id else None
    items = share_questions.list_items(token, lang, listing_id=listing_id, ids=ids)
    pending = sum(1 for it in share_questions.list_items(token, lang) if it["status"] == "waiting")
    return {"items": items, "pending": pending, "pending_max": share_questions.MAX_PENDING}, 200
