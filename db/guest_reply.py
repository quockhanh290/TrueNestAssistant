"""GUESTMODE 29/11: reading a client's request and picking the broker's OWN listings (no Telegram here).

The broker mentions the bot in a chat where the bot is not a member; this module turns the text into
at most 3 of that broker's sendable listings and the reply text. Rules are the existing ones: the request
reader (broker_clients.client_request), the hard matching rules (db.matching) and the send gate.
"""
import re
import time

import db
from db import matching, send_rules, share as share_db
from db.listing_rules import listing_display_name
from db.post_lang import detect_language

MAX_LISTINGS = 3
MIN_GAP = 3.0            # seconds between two answered guest queries of one broker
_clock = time.monotonic
_last = {}               # broker id -> clock of the last answered query

_VI_HINT = re.compile(r"\b(pn|tr|can|thue|nha|gia|trieu|phong|ngu|tim|muon|cho)\b", re.I)

TEXTS = {
    "vi": {
        "intro": "Em gợi ý {n} căn hợp với anh/chị ạ:",
        "none": "Em chưa có căn hợp, em tìm thêm rồi báo anh/chị nhé.",
        "unreg": "Em là trợ lý TrueNest của môi giới. Môi giới đăng ký và dùng em tại {bot} nhé.",
        "empty": "Anh/chị nhắn rõ khu vực, số phòng ngủ và giá giúp em nhé.",
    },
    "en": {
        "intro": "Here are {n} matching places:",
        "none": "I have nothing matching yet; I will look further and get back to you.",
        "unreg": "I am the TrueNest assistant for brokers. Brokers can sign up and use me at {bot}.",
        "empty": "Please tell me the area, number of bedrooms and budget.",
    },
}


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
    rows = db.list_broker_listings(broker_id, limit=1_000_000)
    own = [r for r in rows
           if r.get("broker_id") == broker_id and matching.is_sendable(r)
           and matching._passes_hard(r, client)]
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


def _line(row, token, base_url):
    from core.utils import fmt_price
    parsed = row.get("parsed") or {}
    url = send_rules.share_links(base_url, token, 1)["url"]
    bits = [listing_display_name(parsed), fmt_price(parsed.get("price_vnd")), _brief(parsed)]
    return " · ".join(b for b in bits if b) + "\n" + url, url


def compose(caller_id, query_text, reply_text, bot_username=""):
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
    lines, first = [], None
    for row in hits if base_url else []:
        # prepared=True, lang="": the /s/ page follows the visitor's own language (as inline mode does)
        token = share_db.create_share_page(caller_id, [row["id"]], title=listing_display_name(row.get("parsed")),
                                           prepared=True, lang="")
        line, url = _line(row, token, base_url)
        lines.append(line)
        first = first or url
    if not lines:
        return {"state": "none", "lang": lang, "need": need, "text": tx["none"], "preview": None}
    return {"state": "ok", "lang": lang, "need": need, "preview": first,
            "text": tx["intro"].format(n=len(lines)) + "\n\n" + "\n\n".join(lines)}


