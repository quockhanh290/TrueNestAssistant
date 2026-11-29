"""INLINEMODE 29/11: broker types ``@bot 2pn son tra`` in any chat and picks one of THEIR OWN listings.

No new rules: the query is read by the client-request reader, listings are filtered by the
matching hard rules, the card text is the client message template, the link is a /s/ share page.
DB reads and card building run in a worker thread (never on the event loop); at most one query
per person per half second, a burst is answered once, for its newest query.
"""
import asyncio
import json
import logging
import re
import time
import unicodedata

from telegram import (InlineKeyboardButton, InlineKeyboardMarkup, InlineQueryResultArticle,
                      InlineQueryResultCachedPhoto, InlineQueryResultPhoto,
                      InlineQueryResultsButton, InputTextMessageContent, Update)
from telegram.error import BadRequest
from telegram.ext import ContextTypes

import db
from db import matching, share as share_db
from db import send_rules
from db.listing_rules import listing_display_name

logger = logging.getLogger(__name__)

MAX_RESULTS = 20
PAGE_SIZE = 10
EMPTY_QUERY_RESULTS = 10
CACHE_TIME = 5
RESULT_PREFIX = "sh-"
REGISTER_TEXT = "Đăng ký TrueNest"
REGISTER_PARAM = "inline"
MIN_GAP = 0.5            # seconds between two answered queries of one person
PAGE_REUSE_DAYS = 7      # same reuse horizon as the app's "copy link"

_latest = {}             # uid -> sequence number of the newest query seen
_last_run = {}           # uid -> monotonic time the last query started
_seq = 0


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


def _reusable_tokens(broker_id):
    """listing id -> token of the newest live single-listing, no-client page. ONE read per query."""
    horizon = time.time() + PAGE_REUSE_DAYS * 86400
    out = {}
    conn = share_db.connect()
    try:
        rows = conn.execute(
            "SELECT token, listing_ids FROM share_pages WHERE broker_id = ? AND client_id IS NULL"
            " AND cancelled_at IS NULL AND expires_at >= ? ORDER BY created_at DESC",
            (broker_id, horizon)).fetchall()
    finally:
        conn.close()
    for row in rows:
        try:
            ids = json.loads(row["listing_ids"] or "[]")
        except ValueError:
            continue
        if len(ids) == 1:
            out.setdefault(ids[0], row["token"])
    return out


def _photo(row):
    """('file', telegram_file_id) | ('url', (photo_url, thumb_url)) | (None, None)."""
    from media import photos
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
            return "url", (first_url, photos.thumb_url(first_url) or first_url)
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


def build_cards(broker_id, rows):
    """Plain-data cards for ``rows`` (the broker's own, already filtered). Runs in a thread."""
    from core import utils
    from db.send_message import build_client_message
    base_url = send_rules.public_base_url()
    if not base_url:
        return []                       # no public address -> no /s/ link to hand out
    tokens = _reusable_tokens(broker_id)
    pronoun = utils.get_pronoun(broker_id)
    lang = send_rules.default_send_language(None)
    cards = []
    for row in rows:
        try:
            parsed = row.get("parsed") or {}
            token = tokens.get(row["id"]) or share_db.create_share_page(
                broker_id, [row["id"]], title=listing_display_name(parsed), prepared=True)
            text = build_client_message(None, [row], pronoun, lang, base_url=base_url,
                                        token=token, template="short")
            desc, price = _brief(parsed)
            kind, photo = _photo(row)
            cards.append({"id": RESULT_PREFIX + token, "title": f"{listing_display_name(parsed)} · {price}",
                          "desc": desc, "text": text,
                          "url": send_rules.share_links(base_url, token, 1)["url"],
                          "kind": kind, "photo": photo})
        except Exception:
            logger.exception("inline card failed for %s", row.get("id"))
    return cards


def to_result(card, article=False):
    markup = InlineKeyboardMarkup([[InlineKeyboardButton("Xem căn", url=card["url"])]])
    caption = card["text"][:1024]
    if not article and card["kind"] == "file":
        return InlineQueryResultCachedPhoto(id=card["id"], photo_file_id=card["photo"], title=card["title"],
                                            description=card["desc"], caption=caption, reply_markup=markup)
    if not article and card["kind"] == "url":
        photo_url, thumb = card["photo"]
        return InlineQueryResultPhoto(id=card["id"], photo_url=photo_url, thumbnail_url=thumb,
                                      title=card["title"], description=card["desc"], caption=caption,
                                      reply_markup=markup)
    return InlineQueryResultArticle(id=card["id"], title=card["title"], description=card["desc"],
                                    input_message_content=InputTextMessageContent(card["text"]),
                                    reply_markup=markup)


def _answer_data(uid, query, offset):
    """Everything the handler needs, computed off the event loop.
    Returns (state, cards, next_offset); state is 'ok' or 'unregistered'."""
    if not db.get_broker(uid) or send_rules.gate.feature_refusal(uid, "send2client"):
        return "unregistered", [], ""
    hits = search_own_listings(uid, query)
    page = hits[offset:offset + PAGE_SIZE]
    nxt = offset + PAGE_SIZE
    next_offset = str(nxt) if (query or "").strip() and nxt < len(hits) else ""
    return "ok", build_cards(uid, page), next_offset


async def _debounce(uid):
    """True when this query should be answered; False when a newer one of the same person superseded it."""
    global _seq
    _seq += 1
    mine = _seq
    _latest[uid] = mine
    wait = _last_run.get(uid, 0) + MIN_GAP - time.monotonic()
    if wait > 0:
        await asyncio.sleep(wait)
    if _latest.get(uid) != mine:
        return False
    now = time.monotonic()
    _last_run[uid] = now
    if len(_last_run) > 2000:           # forget people idle for a minute
        for key in [k for k, v in _last_run.items() if now - v > 60 and _latest.get(k) is not None]:
            _last_run.pop(key, None)
            _latest.pop(key, None)
    return True


async def inline_query_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    iq = update.inline_query
    if not iq:
        return
    uid = iq.from_user.id
    if not await _debounce(uid):
        return
    try:
        offset = max(0, int(iq.offset or 0))
    except ValueError:
        offset = 0
    state, cards, next_offset = await asyncio.to_thread(_answer_data, uid, iq.query, offset)
    if state == "unregistered":
        register = InlineQueryResultsButton(text=REGISTER_TEXT, start_parameter=REGISTER_PARAM)
        await iq.answer([], cache_time=CACHE_TIME, is_personal=True, button=register)
        return
    kwargs = dict(cache_time=CACHE_TIME, is_personal=True, next_offset=next_offset)
    try:
        await iq.answer([to_result(c) for c in cards], **kwargs)
    except BadRequest:
        # One bad photo makes Telegram refuse the whole answer: send the same list as text cards.
        logger.exception("inline answer refused; retrying without photos")
        await iq.answer([to_result(c, article=True) for c in cards], **kwargs)


async def chosen_inline_result_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Needs /setinlinefeedback in BotFather. Only sets sent_confirmed_at of the broker's OWN prepared
    page (idempotent); it records no client and no send history."""
    chosen = update.chosen_inline_result
    if not chosen or not str(chosen.result_id).startswith(RESULT_PREFIX):
        return
    from db import prepared_share
    await asyncio.to_thread(prepared_share.confirm_send, chosen.from_user.id,
                            chosen.result_id[len(RESULT_PREFIX):])
