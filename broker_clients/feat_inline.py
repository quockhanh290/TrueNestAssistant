"""INLINEMODE 29/11: broker types ``@bot 2pn son tra`` in any chat and picks one of THEIR OWN listings.

No new rules: the query is read by the client-request reader, listings are filtered by the
matching hard rules, the card text is the client message template, the link is a /s/ share page.
"""
import json
import logging
import re
import time
import unicodedata
from contextlib import closing

from telegram import (InlineKeyboardButton, InlineKeyboardMarkup, InlineQueryResultArticle,
                      InlineQueryResultCachedPhoto, InlineQueryResultPhoto,
                      InlineQueryResultsButton, InputTextMessageContent, Update)
from telegram.ext import ContextTypes

import db
from db import matching, share as share_db
from db import send_rules
from db.listing_rules import listing_display_name

logger = logging.getLogger(__name__)

MAX_RESULTS = 20
EMPTY_QUERY_RESULTS = 10
CACHE_TIME = 5
RESULT_PREFIX = "sh-"
REGISTER_TEXT = "Đăng ký TrueNest"
REGISTER_PARAM = "inline"
TOKEN_MIN_LIFE = 2 * 86400   # reuse a page only while it still lives > 2 days


def _fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    return re.sub(r"\s+", " ", "".join(c for c in text if unicodedata.category(c) != "Mn")).strip()


def _own_sendable(broker_id):
    """The broker's own live listings: sendable status and a price. Newest first."""
    rows = db.list_broker_listings(broker_id, limit=1_000_000)
    return [r for r in rows
            if r.get("broker_id") == broker_id
            and r.get("status") in matching.SENDABLE_STATUSES
            and (r.get("parsed") or {}).get("price_vnd")]


def _text_hits(rows, query):
    folded = _fold(query)
    if not folded:
        return []
    out = []
    for r in rows:
        p = r.get("parsed") or {}
        hay = _fold(" ".join([listing_display_name(p), str(r.get("id") or "")] + [
            str(p.get(k) or "") for k in ("building_name", "street", "district", "ward")]))
        if folded in hay:
            out.append(r)
    return out


def _criteria_client(broker_id, query):
    from broker_clients import client_request
    parsed = client_request.parse_client_request(query)
    client = {"broker_id": broker_id, "status": "new",
              **client_request.read_client_area(query)}
    if parsed.get("bedrooms") is not None:
        client["bedrooms"] = parsed["bedrooms"]
    if parsed.get("max_price"):
        client["budget_max"] = parsed["max_price"]
        client["budget_approx"] = bool(parsed.get("budget_approx"))
    if parsed.get("min_price"):
        client["budget_min"] = parsed["min_price"]
    return client if matching.client_is_matchable(client) else None


def search_own_listings(broker_id, query, limit=MAX_RESULTS):
    """Own sendable listings for ``query``; empty query -> newest EMPTY_QUERY_RESULTS."""
    rows = _own_sendable(broker_id)
    query = (query or "").strip()
    if not query:
        return rows[:EMPTY_QUERY_RESULTS]
    hits = _text_hits(rows, query)
    if not hits:
        client = _criteria_client(broker_id, query)
        if client:
            hits = [r for r in rows if matching._passes_hard(r, client)]
    return hits[:limit]


def _photo(row):
    from media.listing_photos import list_entries, web_url
    first_url = None
    for entry in list_entries(row):
        if entry.get("telegram_file_id"):
            return "file", entry["telegram_file_id"]
        url = web_url(entry)
        if url and not first_url:
            first_url = url
    if first_url:
        if first_url.startswith("/"):
            base = send_rules.public_base_url()
            first_url = base + first_url if base else ""
        if first_url.startswith("https://"):
            return "url", first_url
    return None, None


def _brief(parsed):
    from core.utils import fmt_price
    parts = []
    br = parsed.get("bedrooms")
    if br is not None:
        parts.append("Studio" if br == 0 else f"{int(br)}PN")
    if parsed.get("area_m2"):
        parts.append(f"{parsed['area_m2']:g}m²")
    parts.append(parsed.get("district") or parsed.get("ward") or "")
    return " · ".join(p for p in parts if p), fmt_price(parsed.get("price_vnd"))


def build_result(broker_id, row, base_url, pronoun):
    from db import copylink
    parsed = row.get("parsed") or {}
    # The same card (template + /s/ link on its own line) the web "copy link" gives for Zalo/WA clients.
    card = copylink.listing_card(broker_id, row["id"], prepared=True, allow_no_photo=True)
    if not card.get("ok"):
        raise ValueError(card["refusal"]["kind"])
    token, text, url = card["token"], card["text"], card["url"]
    desc, price = _brief(parsed)
    title = f"{listing_display_name(parsed)} · {price}"
    rid = RESULT_PREFIX + token
    markup = (InlineKeyboardMarkup([[InlineKeyboardButton("Xem căn", url=url)]]) if url else None)
    kind, photo = _photo(row)
    if kind == "file":
        return InlineQueryResultCachedPhoto(id=rid, photo_file_id=photo, title=title, description=desc,
                                            caption=text[:1024], reply_markup=markup)
    if kind == "url":
        return InlineQueryResultPhoto(id=rid, photo_url=photo, thumbnail_url=photo, title=title,
                                      description=desc, caption=text[:1024], reply_markup=markup)
    return InlineQueryResultArticle(id=rid, title=title, description=desc,
                                    input_message_content=InputTextMessageContent(text),
                                    reply_markup=markup)


async def inline_query_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    iq = update.inline_query
    if not iq:
        return
    uid = iq.from_user.id
    register = InlineQueryResultsButton(text=REGISTER_TEXT, start_parameter=REGISTER_PARAM)
    broker = db.get_broker(uid)
    if not broker or send_rules.gate.feature_refusal(uid, "send2client"):
        await iq.answer([], cache_time=CACHE_TIME, is_personal=True, button=register)
        return
    from core.utils import get_pronoun
    base_url = send_rules.public_base_url()
    pronoun = get_pronoun(uid)
    results = []
    for row in search_own_listings(uid, iq.query):
        try:
            results.append(build_result(uid, row, base_url, pronoun))
        except Exception:
            logger.exception("inline result failed for %s", row.get("id"))
    await iq.answer(results, cache_time=CACHE_TIME, is_personal=True)


async def chosen_inline_result_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Needs /setinlinefeedback in BotFather; counts the chosen page as sent (idempotent)."""
    chosen = update.chosen_inline_result
    if not chosen or not str(chosen.result_id).startswith(RESULT_PREFIX):
        return
    from db import prepared_share
    prepared_share.confirm_send(chosen.from_user.id, chosen.result_id[len(RESULT_PREFIX):])
