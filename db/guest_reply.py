"""GUESTMODE 29/11: reading a client's request and picking the broker's OWN listings (no Telegram here).

The broker mentions the bot in a chat where the bot is not a member; this module turns the text into
at most 3 of that broker's sendable listings and the reply text. Rules are the existing ones: the request
reader (broker_clients.client_request), the hard matching rules (db.matching) and the send gate.
"""
import re
import time
from contextlib import closing

import db
from db import matching, send_rules, share as share_db
from db.listing_rules import listing_display_name
from db.post_lang import detect_language
from renter.renter_text import GUEST_TEXTS as TEXTS

MAX_LISTINGS = 3
MIN_GAP = 3.0            # seconds between two answered guest queries of one broker
_clock = time.monotonic
_last = {}               # broker id -> clock of the last answered query

REUSE_WINDOW_S = 24 * 3600   # FIX4-3: same broker + same chat + same listing inside this window -> the same /s/ page
_wall = time.time            # wall clock for the window (tests move it here)

_VI_HINT = re.compile(r"\b(pn|tr|can|thue|nha|gia|trieu|phong|ngu|tim|muon|cho)\b", re.I)

def allow(broker_id):
    """True and stamps the clock when this broker may run a query now (one per MIN_GAP seconds)."""
    now = _clock()
    last = _last.get(broker_id)
    if last is not None and now - last < MIN_GAP:
        return False
    _last[broker_id] = now
    if len(_last) > 2000:
        for key in [k for k, v in _last.items() if now - v > 60]:
            _last.pop(key, None)
    return True


def pick_lang(text):
    """vi unless the text is clearly English (unaccented Vietnamese like "can 2pn" stays vi)."""
    lang = detect_language(text)
    if lang == "en" and not _VI_HINT.search(text or ""):
        return "en"
    return "vi"


def need_text(query_text, reply_text, bot_username=""):
    """The request to read: the replied-to message, then what was typed after @bot."""
    typed = re.sub(r"@\w+", " ", query_text or "") if not bot_username else \
        re.sub(r"@" + re.escape(bot_username.lstrip("@")) + r"\b", " ", query_text or "", flags=re.I)
    return re.sub(r"\s+", " ", f"{reply_text or ''} {typed}").strip()


def criteria_client(broker_id, text):
    """A client-like dict for the hard rules, or None when the text names no usable criteria."""
    from broker_clients import client_request
    parsed = client_request.parse_client_request(text)
    client = {"broker_id": broker_id, "status": "new", **client_request.read_client_area(text)}
    if parsed.get("bedrooms") is not None:
        client["bedrooms"] = parsed["bedrooms"]
    if parsed.get("max_price"):
        client["budget_max"] = parsed["max_price"]
        client["budget_approx"] = bool(parsed.get("budget_approx"))
    if parsed.get("min_price"):
        client["budget_min"] = parsed["min_price"]
    return client if matching.client_is_matchable(client) else None


def own_matches(broker_id, client, limit=MAX_LISTINGS):
    """The broker's own sendable listings (status, price, a photo) that pass the hard rules, best first."""
    from . import availability
    rows = db.list_broker_listings(broker_id, limit=1_000_000)
    own = [r for r in rows
           if r.get("broker_id") == broker_id and matching.is_sendable(r)
           and matching._passes_hard(r, client)
           and availability.own_state(r) == "ok"]
    own.sort(key=lambda r: matching.score(r, client), reverse=True)
    return own[:limit]


def _brief(parsed):
    parts = []
    br = parsed.get("bedrooms")
    if br is not None:
        parts.append("Studio" if br == 0 else f"{int(br)}PN")
    if parsed.get("area_m2"):
        parts.append(f"{parsed['area_m2']:g}m²")
    place = parsed.get("district") or parsed.get("ward") or ""
    if place:
        parts.append(place)
    return "·".join(parts)


def _ensure_reuse(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS guest_share_page (broker_id INTEGER NOT NULL, chat_key TEXT NOT NULL,"
                 " token TEXT NOT NULL, started_at REAL NOT NULL, PRIMARY KEY (broker_id, chat_key))")


def share_page_for(broker_id, chat_key, rows, now=None, path=None):
    """The ONE /s/ token for this client's chat. FIX4-6 (Khanh 30/11): every listing the same broker sends to the same
    chat inside 24 hours lives on one page; a listing sent later is added to that page, so the link never changes.
    After 24 hours, or when the page was cancelled / expired, a new page is made and remembered.
    chat_key None = no reuse (a page for just these listings)."""
    now = _wall() if now is None else now
    ids = [r["id"] for r in rows]
    title = listing_display_name(rows[0].get("parsed")) if len(rows) == 1 else ""

    def make():
        # prepared=True, lang="": the /s/ page follows the visitor's own language (as inline mode does)
        return share_db.create_share_page(broker_id, ids, title=title, prepared=True, lang="", path=path, origin="guest")

    if chat_key is None:
        return make()
    key = str(chat_key)
    with closing(share_db.connect(path)) as conn:
        _ensure_reuse(conn)
        old = conn.execute("SELECT token, started_at FROM guest_share_page WHERE broker_id = ? AND chat_key = ?",
                           (broker_id, key)).fetchone()
        conn.commit()
    if old and now - old["started_at"] < REUSE_WINDOW_S:
        page = share_db.get_share_page(old["token"], path=path, bump_view=False)
        if page and page.get("broker_id") == broker_id:
            if share_db.add_listings_to_share_page(old["token"], broker_id, ids, path=path):
                return old["token"]
    token = make()
    with closing(share_db.connect(path)) as conn:
        _ensure_reuse(conn)
        conn.execute("INSERT OR REPLACE INTO guest_share_page (broker_id, chat_key, token, started_at)"
                     " VALUES (?,?,?,?)", (broker_id, key, token, now))
        conn.commit()
    return token


def _line(row):
    from core.utils import fmt_price
    parsed = row.get("parsed") or {}
    bits = [listing_display_name(parsed), fmt_price(parsed.get("price_vnd")), _brief(parsed)]
    return " · ".join(b for b in bits if b)


def compose(caller_id, query_text, reply_text, bot_username="", chat_key=None):
    """Everything the handler needs. Returns a dict:
    state: 'unregistered' | 'empty' | 'ok' | 'none'; text: the one answer; lang; need: the request read;
    can_save: whether the broker may be offered "Lưu khách này"; preview: first link or None."""
    lang_src = (reply_text or "").strip() or (query_text or "")
    lang = pick_lang(re.sub(r"@\w+", " ", lang_src))
    tx = TEXTS[lang]
    if not db.get_broker(caller_id) or send_rules.gate.feature_refusal(caller_id, "send2client"):
        return {"state": "unregistered", "lang": lang, "need": "", "preview": None,
                "text": tx["unreg"].format(bot=("@" + bot_username.lstrip("@")) if bot_username else "TrueNest")}
    need = need_text(query_text, reply_text, bot_username)
    if not need:
        return {"state": "empty", "lang": lang, "need": "", "text": tx["empty"], "preview": None}
    client = criteria_client(caller_id, need)
    hits = own_matches(caller_id, client) if client else []
    base_url = send_rules.public_base_url() if hits else ""
    shown = hits if base_url else []
    lines = [_line(row) for row in shown]
    url = None
    if shown:
        token = share_page_for(caller_id, chat_key, shown)
        url = send_rules.share_links(base_url, token, 1)["url"]
    if not lines:
        return {"state": "none", "lang": lang, "need": need, "text": tx["none"], "preview": None}
    return {"state": "ok", "lang": lang, "need": need, "preview": url,
            "text": tx["intro"].format(n=len(lines)) + "\n\n" + "\n".join(lines) + "\n\n" + url}


