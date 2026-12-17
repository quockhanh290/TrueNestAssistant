"""Send listings to client -> track choice -> schedule viewing.

Flow:
  Step 1: broker picks 1-4 listings for a client (toggle)
  Step 2: bot generates a copy-ready message; broker confirms sent
  Step 3: follow-up — which unit did the client pick?
  Step 4: broker types viewing datetime (VN natural) -> viewing created
"""
import asyncio
import contextvars
import datetime
import functools
import logging
import re
import sqlite3
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import TelegramError
from tgkit.keyboard_policy import MARKED_LABEL_MAX, cap_rows, numbered_label, with_app_hint
from telegram.ext import ContextTypes

from core import config
import db
from media import photo_rules
import db.send_rules as send_rules
import db.send_message as send_message
from account import feat_premium
from db.send_message import (
    _fmt_price_lang as _send_fmt_price_lang,
    _br_label as _send_br_label,
    _listing_brief as _send_listing_brief,
    build_client_message as _send_build_client_message,
    _ru_variant as _send_ru_variant,
    normalize_lang as _send_normalize_lang,
)
import db.matching as matching
from db import vntime

from core.utils import (
    menu_button_keyboard, CLIENT_STATUS_EMOJI, CLIENT_STATUS_LABEL,
    get_pronoun, natural_delay, fmt_price, listing_line,
)

from listings.feat_write import (
    PTYPE_VI, PTYPE_EN, PTYPE_KO, PTYPE_ZH, PTYPE_RU,
    FURN_VI, FURN_EN, FURN_KO, FURN_ZH, FURN_RU,
)
from broker_clients.feat_clients import client_html, require_owned_client
from core.utils import webapp_url

log = logging.getLogger("linh")

# Language metadata for the send-to-client picker
S2C_LANGS = [
    ("vi", "🇻🇳 Tiếng Việt"),
    ("en", "🇬🇧 English"),
    ("ko", "🇰🇷 한국어"),
    ("zh", "🇨🇳 中文"),
    ("ru", "🇷🇺 Русский"),
]

PTYPE_MAP = {"vi": PTYPE_VI, "en": PTYPE_EN, "ko": PTYPE_KO,
             "zh": PTYPE_ZH, "ru": PTYPE_RU}
FURN_MAP = {"vi": FURN_VI, "en": FURN_EN, "ko": FURN_KO,
            "zh": FURN_ZH, "ru": FURN_RU}

VN_WD_FULL = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5",
              "Thứ 6", "Thứ 7", "Chủ nhật"]


def _strip_accents(text):
    import unicodedata as _uc
    nfkd = _uc.normalize("NFD", text)
    stripped = "".join(c for c in nfkd if not _uc.combining(c))
    return stripped.replace("đ", "d").replace("Đ", "D")


# ---------------------------------------------------------------- VN datetime

def parse_vn_datetime(text, now=None):
    """Parse Vietnamese natural datetime -> unix timestamp or None.

    Understands: hôm nay/mai/mốt, thứ 2..7/chủ nhật, dd/mm,
    9h sáng, 2h chiều, 14:00, 9h30...
    """
    # The broker types a Vietnam wall clock; "today"/"mai" are Vietnam days.
    now = now or vntime.now()
    if now.tzinfo is None:
        now = now.replace(tzinfo=vntime.VN_TZ)
    t = _strip_accents(text.lower().strip())

    # ---- date part
    day = None
    # hôm nay / mai / mốt
    if re.search(r"\bhom nay\b", t):
        day = now.date()
    elif re.search(r"\bngay mai\b|\bmai\b", t):
        day = now.date() + datetime.timedelta(days=1)
    elif re.search(r"\bmot\b", t):
        day = now.date() + datetime.timedelta(days=2)
    else:
        # thứ N / chủ nhật
        m = re.search(r"thu\s*([2-7])", t)
        if m:
            want = int(m.group(1)) - 2  # Thứ 2=Mon(0) .. Thứ 7=Sat(5)
            delta = (want - now.weekday()) % 7
            if delta == 0:
                delta = 7  # "thứ 2" said on Monday = next Monday
            day = now.date() + datetime.timedelta(days=delta)
        elif re.search(r"chu\s*nhat|cn\b", t):
            delta = (6 - now.weekday()) % 7
            if delta == 0:
                delta = 7
            day = now.date() + datetime.timedelta(days=delta)
        else:
            # dd/mm[/yyyy]
            m = re.search(r"(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?", t)
            if m:
                d, mo = int(m.group(1)), int(m.group(2))
                yr = now.year
                if m.group(3):
                    yr = int(m.group(3))
                    if yr < 100:
                        yr += 2000
                try:
                    cand = datetime.date(yr, mo, d)
                except ValueError:
                    return None
                if cand < now.date():
                    # past this year -> assume next year
                    try:
                        cand = datetime.date(yr + 1, mo, d)
                    except ValueError:
                        return None
                day = cand
    if day is None:
        # default: today if only a time was given and it's still ahead,
        # else tomorrow
        day = now.date()

    # ---- time part
    hour, minute = None, 0
    m = re.search(r"(\d{1,2})[:h](\d{2})", t)  # 14:00, 9h30
    if m:
        hour, minute = int(m.group(1)), int(m.group(2))
    else:
        m = re.search(r"(\d{1,2})\s*h\b", t)  # 9h
        if m:
            hour = int(m.group(1))
    if hour is None:
        return None
    # buổi: sáng (am), chiều/tối (pm if hour < 12)
    if hour < 12 and re.search(r"\b(chieu|toi|dem)\b", t):
        hour += 12
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    dt = datetime.datetime.combine(day, datetime.time(hour, minute),
                                   tzinfo=now.tzinfo)
    if dt <= now:
        # time already passed today -> push to tomorrow (only when the
        # user didn't name an explicit date)
        if re.search(r"\bhom nay\b", t) or not re.search(
                r"(mai|mot|thu\s*[2-7]|chu\s*nhat|\d{1,2}[/-]\d{1,2})", t):
            dt += datetime.timedelta(days=1)
    return dt.timestamp()


def fmt_sched(ts):
    d = vntime.from_ts(ts)
    return (f"{VN_WD_FULL[d.weekday()]}, {d.day}/{d.month} "
            f"lúc {d.strftime('%H:%M')}")


# ---------------------------------------------------------------- callbacks

def _parse_s2c_cb(data):
    """'send2client:start:cli:xxx' -> ('start', 'cli:xxx')."""
    rest = data[len("send2client:"):]
    act, _, payload = rest.partition(":")
    return act, payload


# ---------------------------------------------------------------- answer once
# S2CFAST 11/11: every tap is answered exactly once (Telegram rejects a second
# answerCallbackQuery for the same id), the answer flies alongside the screen
# edit, and a failed answer never stops the screen. Telegram shell only, no rules.
_ACK = contextvars.ContextVar("s2c_ack", default=None)


async def _answer_once(q, text, alert):
    try:
        await q.answer(text, show_alert=True) if alert else await q.answer()
    except TelegramError as exc:
        log.info("s2c answer failed (%s): %s", getattr(q, "data", ""), exc)


def _ack(q, text=None, alert=False):
    """Start the one answer of this tap (no-op when already started)."""
    st = _ACK.get()
    if st is None or st["task"] is not None:
        return
    st["task"] = asyncio.ensure_future(_answer_once(q, text, alert))


def _acked(fn):
    """Handler wrapper: the tap is always answered once and the answer awaited."""
    @functools.wraps(fn)
    async def wrapper(update, ctx):
        st = {"task": None}
        token = _ACK.set(st)
        try:
            return await fn(update, ctx)
        finally:
            _ACK.reset(token)
            if st["task"] is None:
                st["task"] = asyncio.ensure_future(
                    _answer_once(update.callback_query, None, False))
            await st["task"]
    return wrapper


# KEEPMATCH 12/12: a tap on "Gửi cho <khách>" under a match notice must not overwrite the notice (it
# carries which client fits which home). The FIRST screen of the flow goes out as a NEW reply instead;
# its own buttons then edit that new message as before.
NOTICE_MARKER_CB = "notify:off:notify_match"


def is_match_notice(q):
    """True when the tapped message is a «báo hợp» notice (it carries the notice's own off-switch)."""
    markup = getattr(getattr(q, "message", None), "reply_markup", None)
    rows = getattr(markup, "inline_keyboard", None) or []
    return any(getattr(b, "callback_data", None) == NOTICE_MARKER_CB for row in rows for b in row)


class FreshFirst:
    """Wrap a callback query: the first edit_message_text becomes a new reply, later ones edit that reply."""

    def __init__(self, q):
        self._q = q
        self._sent = None

    def __getattr__(self, name):
        return getattr(self._q, name)

    async def edit_message_text(self, text, **kwargs):
        if self._sent is None:
            self._sent = await self._q.message.reply_text(text, **kwargs)
            return self._sent
        return await self._sent.edit_text(text, **kwargs)


def fresh_if_notice(q):
    return FreshFirst(q) if is_match_notice(q) else q


@_acked
async def s2c_unknown(update, ctx):
    """S2CFAST fix2: a send2client tap with an act nobody knows is only answered."""
    return None


def _candidates(uid, client_id, include_stale=False):
    """Use the shared complete candidate list for bot and mini app."""
    rows, auto, _stale = _options(uid, client_id, include_stale)
    return rows, auto


def _options(uid, client_id, include_stale=False):
    """(rows, auto, stale_count): same call as the mini app, old-listing switch included."""
    try:
        result = send_rules.send_listing_options(
            uid, client_id, include_stale=include_stale)
    except sqlite3.OperationalError:
        # Compatibility for legacy/test databases that predate the client
        # tables.  The established bot picker still has its own safe fallback.
        result = {"ok": False}
    if not result.get("ok"):
        # The shared policy owns the inventory order; legacy plan refusal only
        # blocks the web entry, while the established bot picker remains usable.
        c = db.get_client(client_id)
        rows = send_rules.legacy_sendable_inventory(uid)
        return rows, bool(c and db.gate.requires_tier(uid, "auto_match")), 0
    return (list(result["items"]), bool(result.get("suggested_ids")),
            int(result.get("stale_count") or 0))


def _current_candidates(uid, client_id, candidate_ids, include_stale=False):
    """Reload shared send items while preserving the picker's allowed IDs."""
    rows, auto = _candidates(uid, client_id, include_stale)
    by_id = {str(row["id"]): row for row in rows}
    return [by_id[str(lid)] for lid in candidate_ids if str(lid) in by_id], auto


@_acked
async def s2c_start(update, ctx):
    """Step 1: pick listings for the client."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    pn = get_pronoun(uid)
    act, client_id = _parse_s2c_cb(q.data)
    c = await require_owned_client(q, ctx, uid, client_id, "send2client")
    if not c:
        return
    if refusal := send_rules.send_refusal(uid, [], client_id):
        if refusal["kind"] in ("tier_required", "client_cancelled"):
            markup = (feat_premium.premium_gate_kb(client_id)
                      if refusal["kind"] == "tier_required"
                      else menu_button_keyboard())
            await q.edit_message_text(refusal["text_vi"], reply_markup=markup)
            return
    listings, auto, stale_n = _options(uid, client_id)
    if not listings and stale_n > 0:
        # OLDDEFAULT: every candidate is old - no dead end, point at the switch.
        ctx.user_data["send2client"] = {
            "client_id": client_id, "selected": [], "cands": [], "page": 0,
            "auto": auto, "template": "greet", "include_stale": False,
            "stale_count": stale_n,
        }
        await _render_picker(q, ctx, uid, c, listings, auto)
        return
    if not listings:
        rows = db.list_broker_listings(uid, limit=1_000_000)
        if any(photo_rules.photo_badge(
                row.get("status"), photo_rules.photo_count(row))
               for row in rows):
            await q.edit_message_text(photo_rules.REASON_MESSAGES["no_photo"],
                                      reply_markup=menu_button_keyboard())
            return
        await q.edit_message_text(
            f"{pn.capitalize()} chưa có tin nào đang trống để gửi.",
            reply_markup=menu_button_keyboard())
        return
    ctx.user_data["send2client"] = {
        "client_id": client_id, "selected": [],
        "cands": [l["id"] for l in listings], "page": 0, "auto": auto,
        "template": "greet", "include_stale": False, "stale_count": stale_n,
    }
    await _render_picker(q, ctx, uid, c, listings, auto)


async def _render_picker(q, ctx, uid, c, listings, auto):
    s2c = ctx.user_data.get("send2client") or {}
    sel = set(s2c.get("selected", []))
    page = max(0, int(s2c.get("page", 0)))
    # BTNFIT2: keep one slot for the "📱 Xem đầy đủ trong app" row.  Fixed
    # buttons: Done + Back; with more than two listings there is a Next/Prev
    # row (up to 2 buttons) and the stale toggle only fits next to <= 1 nav
    # button, so one item per page then.
    per_page = 2 if len(listings) <= 2 else 1
    if page * per_page >= len(listings):
        page = 0
    visible = listings[page * per_page:(page + 1) * per_page]
    cname = client_html(c.get("name") or "(chưa có tên)")
    lines = [f"Chọn tin gửi cho <b>{cname}</b> "
             f"(đã chọn {len(sel)}/{send_rules.max_listings()}):"]
    if not listings and int(s2c.get("stale_count") or 0) > 0 and not s2c.get("include_stale", False):
        lines.append(send_rules.ALL_STALE_TITLE)
    if auto:
        lines.append("<i>✨ Tự động gợi ý theo nhu cầu khách</i>")
    kb = []
    for idx, l in enumerate(visible):
        number = page * per_page + idx + 1
        mark = "✅" if l["id"] in sel else "⬜"
        brief = l.get("title") or listing_line(l).splitlines()[0]
        specs = send_rules.send_item_specs_vi(l)
        warning = l.get("warning_label") or ""
        prefix = f"{warning} " if warning else ""
        sent_at = next((item.get("sent_at") for item in (c.get("sent_listings") or [])
                        if isinstance(item, dict) and str(item.get("id")) == str(l["id"])), None)
        sent_label = send_rules.sent_label_vi(sent_at)
        if l.get("stale") and l.get("age_days") is not None:
            sent_label = f"{sent_label} " if sent_label else ""
            sent_label += f"Cũ · {l['age_days']} ngày"
        # BTNFIT: the message lists every item in full under its number; the
        # button carries only "mark + number + a short name".
        lines.append(f"{number}. {client_html(brief)}"
                     + (f" · {client_html(specs)}" if specs else "")
                     + (f" · {client_html(sent_label)}" if sent_label else ""))
        kb.append([InlineKeyboardButton(
            f"{mark} {numbered_label(number, prefix + brief, MARKED_LABEL_MAX)}",
            callback_data=f"send2client:toggle:{l['id']}")])
    stale_n = int(s2c.get("stale_count") or 0)
    show_old = s2c.get("include_stale", False)
    nav_count = int(page > 0) + int((page + 1) * per_page < len(listings))
    if stale_n > 0 and nav_count <= 1:
        kb.append([InlineKeyboardButton(
            f"Ẩn căn cũ ({stale_n})" if show_old
            else f"🕰 Hiện cả căn cũ ({stale_n})",
            callback_data=f"send2client:page:{c['id']}:{'s0' if show_old else 's1'}")])
    if listings:
        kb.append([InlineKeyboardButton("✅ Xong, tạo tin nhắn",
                                        callback_data="send2client:done")])
    kb.append([InlineKeyboardButton(
        "⬅️ Quay lại",
        callback_data=f"client:{c['id']}:0:a:a")])
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"send2client:page:{c['id']}:{page - 1}"))
    if (page + 1) * per_page < len(listings):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"send2client:page:{c['id']}:{page + 1}"))
    if nav:
        kb.insert(-2, nav)
    if listings:
        kb = with_app_hint(kb, webapp_url(f"/clients/{c['id']}/matches"),
                           keep_tail=1, force=True)
    await q.edit_message_text("\n".join(lines), parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(kb))


@_acked
async def s2c_page(update, ctx):
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    _act, payload = _parse_s2c_cb(q.data)
    client_id, page_s = payload.rsplit(":", 1)
    c = await require_owned_client(q, ctx, uid, client_id, "send2client")
    if not c:
        return
    s2c = ctx.user_data.get("send2client") or {}
    if page_s in ("s0", "s1"):
        # Old-listing switch: reload under the new setting, keep ticks that are still shown.
        show_old = page_s == "s1"
        listings, auto, stale_n = _options(uid, client_id, show_old)
        shown = [l["id"] for l in listings]
        s2c.update({"include_stale": show_old, "stale_count": stale_n,
                    "cands": shown, "page": 0,
                    "selected": [i for i in s2c.get("selected", []) if i in shown]})
        ctx.user_data["send2client"] = s2c
        await _render_picker(q, ctx, uid, c, listings, auto)
        return
    s2c["page"] = int(page_s)
    ctx.user_data["send2client"] = s2c
    listings, auto = _current_candidates(
        uid, client_id, s2c.get("cands", []), s2c.get("include_stale", False))
    await _render_picker(q, ctx, uid, c, listings, auto)


@_acked
async def s2c_toggle(update, ctx):
    q = update.callback_query
    uid = q.from_user.id
    act, listing_id = _parse_s2c_cb(q.data)
    s2c = ctx.user_data.get("send2client")
    if not s2c:
        _ack(q)
        await q.edit_message_text(f"Phiên chọn tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    c = await require_owned_client(q, ctx, uid, s2c.get("client_id"),
                                   "send2client")
    if not c:
        return
    if listing_id not in s2c.get("cands", []):
        _ack(q, "Tin này không nằm trong danh sách chọn.", alert=True)
        return
    sel = s2c.get("selected", [])
    if listing_id in sel:
        sel.remove(listing_id)
    elif len(sel) < send_rules.max_listings():
        sel.append(listing_id)
    else:
        _ack(q, f"Tối đa {send_rules.max_listings()} căn thôi ạ!", alert=True)
        return
    _ack(q)
    s2c["selected"] = sel
    ctx.user_data["send2client"] = s2c
    listings, auto = _current_candidates(
        uid, s2c.get("client_id"), s2c.get("cands", []),
        s2c.get("include_stale", False))
    await _render_picker(q, ctx, uid, c, listings, auto)


# Compatibility names are aliases to the domain composer; the domain module is
# the only implementation used by callers below.
_fmt_price_lang = _send_fmt_price_lang
_br_label = _send_br_label
_listing_brief = _send_listing_brief
_build_client_message = _send_build_client_message
_ru_variant = _send_ru_variant


@_acked
async def s2c_done(update, ctx):
    """Step 2: compose the message at once (no language screen).

    S2CFAST 11/11: language = the client's stored one, else Vietnamese, from
    the one shared function the mini app review also uses. Changing it is the
    "Đổi ngôn ngữ" button on the composed message.
    """
    q = update.callback_query
    uid = q.from_user.id
    s2c = ctx.user_data.get("send2client")
    if not s2c or not s2c.get("selected"):
        _ack(q, f"{get_pronoun(uid).capitalize()} tích ít nhất 1 căn nhé!", alert=True)
        return
    _ack(q)
    c = await require_owned_client(q, ctx, uid, s2c["client_id"],
                                   "send2client")
    if not c:
        return
    lang = send_rules.default_send_language(c)
    if not s2c.get("avl_done"):                  # AVAIL L3: one availability step before the first compose
        from db import availability
        mode = await asyncio.to_thread(lambda: availability.share_mode(uid))
        if mode == "ask" and await _avail_ask(q, ctx, uid, s2c, list(s2c["selected"])):
            return
        if mode == "auto":
            try:
                await asyncio.to_thread(availability.share_auto, uid, s2c["selected"])
            except Exception:
                log.exception("send-client availability auto-confirm failed")
        s2c["avl_done"] = True
    await _compose(q, ctx, uid, s2c, c, lang)


async def _avail_ask(q, ctx, uid, s2c, ids):
    """A7 + A9 per listing + A8 + S4. Nothing is created or changed until the broker taps one of them."""
    from db import availability
    from core.broker_lang import broker_lang
    lang = broker_lang(uid)
    question = await asyncio.to_thread(availability.share_question, uid, ids, lang)
    buttons = question["rented_buttons"]
    if not buttons:
        s2c["avl_done"] = True
        return False
    s2c["avl_ids"] = [b["listing_id"] for b in buttons]
    rows = [[InlineKeyboardButton(question["all_button"], callback_data="send2client:avok")]]
    for i, b in enumerate(buttons):
        rows.append([InlineKeyboardButton(b["text"], callback_data=f"send2client:avr:{i}")])
    rows.append([InlineKeyboardButton(question["never_button"], callback_data="send2client:avnever")])
    ctx.user_data["send2client"] = s2c
    await q.edit_message_text(question["text"], reply_markup=InlineKeyboardMarkup(rows))
    return True


def _avail_state(ctx):
    s2c = ctx.user_data.get("send2client")
    return s2c if s2c and s2c.get("avl_ids") else None


@_acked
async def s2c_avail_rented(update, ctx):
    """A9: this listing is rented (written through listing_rules); the question stays for the others."""
    from db import availability
    from core.broker_lang import broker_lang
    q = update.callback_query
    uid = q.from_user.id
    s2c = _avail_state(ctx)
    if not s2c:
        return
    try:
        idx = int(_parse_s2c_cb(q.data or "")[1])
        lid = s2c["avl_ids"][idx]
    except (ValueError, IndexError):
        return
    _ack(q)
    res = await asyncio.to_thread(availability.confirm_before_share, uid, [lid], [lid], source="bot",
                                  lang=broker_lang(uid))
    if lid not in res["rented"]:
        return
    s2c["selected"] = [x for x in s2c["selected"] if x != lid]
    s2c["cands"] = [x for x in s2c.get("cands", []) if x != lid]
    rest = [x for x in s2c["avl_ids"] if x != lid]
    if not rest:
        s2c.pop("avl_ids", None)
        await q.edit_message_text(res["text"])
        return
    await _avail_ask(q, ctx, uid, s2c, rest)


async def _avail_send(q, ctx, uid, s2c):
    c = await require_owned_client(q, ctx, uid, s2c["client_id"], "send2client")
    if not c:
        return
    from db.availability_text import text as availability_text
    from core.broker_lang import broker_lang
    await q.edit_message_text(availability_text("A12", broker_lang(uid)))
    s2c["avl_done"] = True
    s2c.pop("avl_ids", None)
    await _compose(q, ctx, uid, s2c, c, send_rules.default_send_language(c))


@_acked
async def s2c_avail_all(update, ctx):
    """A8: every listing still on the question is available -> confirm (E7) and compose."""
    from db import availability
    from core.broker_lang import broker_lang
    q = update.callback_query
    uid = q.from_user.id
    s2c = _avail_state(ctx)
    if not s2c:
        return
    _ack(q)
    ids = [x for x in s2c["avl_ids"] if x in s2c["selected"]]
    res = await asyncio.to_thread(availability.confirm_before_share, uid, ids, (), source="bot",
                                  lang=broker_lang(uid))
    s2c["selected"] = list(res["sendable"])
    if not s2c["selected"]:
        s2c.pop("avl_ids", None)
        await q.edit_message_text(res["text"] or availability_no_send_text(uid))
        return
    await _avail_send(q, ctx, uid, s2c)


def availability_no_send_text(uid):
    from db.availability_text import text as availability_text
    from core.broker_lang import broker_lang
    return availability_text("A11", broker_lang(uid)).replace("{n}", "0")


@_acked
async def s2c_avail_never(update, ctx):
    """S4: save «don't ask again» (S5), treat the rest as available (E8) and compose."""
    from db import availability
    from core.broker_lang import broker_lang
    q = update.callback_query
    uid = q.from_user.id
    s2c = _avail_state(ctx)
    if not s2c:
        return
    _ack(q)
    said = await asyncio.to_thread(availability.stop_asking, uid, broker_lang(uid))
    await ctx.bot.send_message(chat_id=uid, text=said)
    try:
        await asyncio.to_thread(availability.share_auto, uid, s2c["selected"])
    except Exception:
        log.exception("send-client availability auto-confirm failed")
    await _avail_send(q, ctx, uid, s2c)


async def _compose(q, ctx, uid, s2c, c, lang):
    """Build the copy-ready message in ``lang`` and show it (no answering here)."""
    from db.core import reuse_connections
    with reuse_connections():       # prepare_send opens ~20 short connections; reuse this thread's (schema read once)
        result = send_rules.prepare_send(uid, s2c["selected"], s2c["client_id"],
                                         lang=lang, existing_token=s2c.get("token"),
                                         pronoun=get_pronoun(uid),
                                         template=s2c.get("template", "greet"))
    if not result.get("ok"):
        dropped = result.get("dropped_listing_ids", [])
        if not dropped:
            await q.edit_message_text(result["refusal"]["text_vi"],
                                      reply_markup=menu_button_keyboard())
            return
        s2c["cands"] = [lid for lid in s2c.get("cands", []) if lid not in dropped]
        s2c["selected"] = [lid for lid in s2c.get("selected", []) if lid not in dropped]
        s2c.pop("avl_done", None)                # the choice changed: ask again at the next «Xong»
        ctx.user_data["send2client"] = s2c
        cands = [db.get_listing(lid) for lid in s2c["cands"] if db.get_listing(lid)]
        await _render_picker(q, ctx, uid, c, cands, False)
        return
    s2c["message"] = result["message"]
    s2c["lang"] = lang
    s2c["token"] = result.get("token")
    s2c["reminder"] = result.get("reminder")
    ctx.user_data["send2client"] = s2c
    await _show_composed(q, s2c, c)


async def _show_composed(q, s2c, c):
    lang_label = dict(S2C_LANGS).get(s2c.get("lang"), s2c.get("lang"))
    await q.edit_message_text(
        client_html(s2c["message"])
        + f"\n\n<i>👆 Tin nhắn đã soạn xong ({lang_label})</i>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📋 Copy tin nhắn",
                                  callback_data="send2client:copy")],
            [InlineKeyboardButton("📝 Đổi mẫu", callback_data="send2client:tplmenu")],
            [InlineKeyboardButton("✅ Đã gửi cho khách",
                                  callback_data="send2client:sent")],
            [InlineKeyboardButton("🌐 Đổi ngôn ngữ",
                                  callback_data="send2client:lang:pick")],
            [InlineKeyboardButton("⬅️ Chọn lại",
                                  callback_data=f"send2client:start:{c['id']}")],
        ]))


@_acked
async def s2c_lang(update, ctx):
    """Language screen ("lang:pick") or a language chosen -> compose again."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    act, lang = _parse_s2c_cb(q.data)
    if lang == "pick":
        s2c = ctx.user_data.get("send2client") or {}
        c = await require_owned_client(q, ctx, uid, s2c.get("client_id"), "send2client")
        if not c:
            return
        rows = [[InlineKeyboardButton(label, callback_data=f"send2client:lang:{code}")]
                for code, label in S2C_LANGS]
        rows.append([InlineKeyboardButton("⬅️ Về tin nhắn đã soạn",
                                          callback_data="send2client:back")])
        fallback_name = "khách"
        await q.edit_message_text(
            f"Chọn ngôn ngữ tin nhắn gửi cho <b>{client_html(c.get('name') or fallback_name)}</b> ({len(s2c.get('selected', []))} căn):",
            parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))
        return
    lang = _send_normalize_lang(lang)
    s2c = ctx.user_data.get("send2client")
    if not s2c or not s2c.get("selected"):
        await q.edit_message_text(f"Phiên gửi tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    c = await require_owned_client(q, ctx, uid, s2c["client_id"],
                                   "send2client")
    if not c:
        return
    await _compose(q, ctx, uid, s2c, c, lang)


@_acked
async def s2c_back(update, ctx):
    """Language screen -> the latest composed message again (no new page, no save)."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    s2c = ctx.user_data.get("send2client") or {}
    if not s2c.get("message"):
        await q.edit_message_text(f"Phiên gửi tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    c = await require_owned_client(q, ctx, uid, s2c.get("client_id"), "send2client")
    if not c:
        return
    await _show_composed(q, s2c, c)


@_acked
async def s2c_copy(update, ctx):
    """Send the message as plain text so the broker can copy/forward."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    s2c = ctx.user_data.get("send2client")
    msg = (s2c or {}).get("message")
    if not msg:
        await q.edit_message_text(f"Tin nhắn hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    uid = q.from_user.id
    c = await require_owned_client(q, ctx, uid, (s2c or {}).get("client_id"),
                                   "send2client")
    if not c:
        return
    token = (s2c or {}).get("token")
    if token and not db.share.session_token_usable(token, uid,
                                                   s2c.get("client_id"),
                                                   s2c.get("selected", [])):
        result = send_rules.prepare_send(
            uid, s2c["selected"], s2c["client_id"],
            lang=s2c.get("lang", "vi"), pronoun=get_pronoun(uid))
        if not result.get("ok"):
            await q.edit_message_text(result["refusal"]["text_vi"],
                                      reply_markup=menu_button_keyboard())
            return
        s2c["message"], s2c["token"] = result["message"], result.get("token")
        ctx.user_data["send2client"] = s2c
        await ctx.bot.send_message(q.message.chat_id, s2c["message"])
        await q.message.reply_text(send_rules.DEAD_PAGE_NOTICE)
        return
    # plain text (no HTML) — easy to copy or forward to Zalo/Messenger
    await ctx.bot.send_message(q.message.chat_id, msg)


@_acked
async def s2c_tplmenu(update, ctx):
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    if not (ctx.user_data.get("send2client") or {}).get("selected"):
        await q.edit_message_text(f"Phiên gửi tin hết hạn, {get_pronoun(uid)} làm lại nhé.", reply_markup=menu_button_keyboard())
        return
    await q.edit_message_text("Chọn mẫu tin nhắn:", reply_markup=InlineKeyboardMarkup([
        [InlineKeyboardButton("Mẫu chào", callback_data="send2client:tpl:greet")],
        [InlineKeyboardButton("Mẫu ngắn", callback_data="send2client:tpl:short")],
        [InlineKeyboardButton("Mẫu nhắc xem nhà", callback_data="send2client:tpl:viewing")],
        [InlineKeyboardButton("Quay lại", callback_data="send2client:backtpl")],
    ]))


@_acked
async def s2c_backtpl(update, ctx):
    """Return from the template menu to the composed message."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    s2c = ctx.user_data.get("send2client") or {}
    msg = s2c.get("message")
    if not msg:
        await q.edit_message_text(f"Phiên gửi tin hết hạn, {get_pronoun(uid)} làm lại nhé.", reply_markup=menu_button_keyboard())
        return
    await q.edit_message_text(client_html(msg), parse_mode="HTML", reply_markup=InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Đổi mẫu", callback_data="send2client:tplmenu")],
        [InlineKeyboardButton("📋 Copy tin nhắn", callback_data="send2client:copy")],
        [InlineKeyboardButton("✅ Đã gửi cho khách", callback_data="send2client:sent")],
        [InlineKeyboardButton("🌐 Đổi ngôn ngữ", callback_data="send2client:lang:pick")],
    ]))


@_acked
async def s2c_tpl(update, ctx):
    q = update.callback_query
    _ack(q)
    key = q.data.rsplit(":", 1)[-1]
    s2c = ctx.user_data.get("send2client") or {}
    uid = q.from_user.id
    if not s2c.get("selected"):
        await q.edit_message_text(f"Phiên gửi tin hết hạn, {get_pronoun(uid)} làm lại nhé.", reply_markup=menu_button_keyboard())
        return
    c = await require_owned_client(q, ctx, uid, s2c.get("client_id"), "send2client")
    if not c or key not in send_message.TEMPLATE_KEYS:
        return
    result = send_rules.prepare_send(uid, s2c.get("selected", []), s2c.get("client_id"),
                                     lang=s2c.get("lang", "vi"), existing_token=s2c.get("token"),
                                     template=key, pronoun=get_pronoun(uid))
    if not result.get("ok"):
        dropped = result.get("dropped_listing_ids", [])
        if dropped:
            s2c["cands"] = [lid for lid in s2c.get("cands", []) if lid not in dropped]
            s2c["selected"] = [lid for lid in s2c.get("selected", []) if lid not in dropped]
            ctx.user_data["send2client"] = s2c
            cands = [db.get_listing(lid) for lid in s2c["cands"] if db.get_listing(lid)]
            await _render_picker(q, ctx, uid, c, cands, False)
            return
        await q.edit_message_text(result["refusal"]["text_vi"], reply_markup=menu_button_keyboard())
        return
    s2c.update(message=result["message"], token=result.get("token"), template=key)
    ctx.user_data["send2client"] = s2c
    await q.edit_message_text(client_html(result["message"]), parse_mode="HTML", reply_markup=InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Đổi mẫu", callback_data="send2client:tplmenu")],
        [InlineKeyboardButton("📋 Copy tin nhắn", callback_data="send2client:copy")],
        [InlineKeyboardButton("✅ Đã gửi cho khách", callback_data="send2client:sent")],
        [InlineKeyboardButton("🌐 Đổi ngôn ngữ", callback_data="send2client:lang:pick")],
        [InlineKeyboardButton("⬅️ Chọn lại", callback_data=f"send2client:start:{c['id']}")],
    ]))


def sent_confirm_text(n, cname, client_pn, pn, has_link):
    """Câu xác nhận sau [Đã gửi cho khách] (chủ dự án duyệt 02/12). Có link /s/ thì khách tự đặt lịch trên trang căn và
    bot báo ngay (notify_new_booking), nên nút [Khách đã chọn căn] chỉ còn cho khách trả lời qua Zalo/WhatsApp.
    Không có link (máy chủ chưa có địa chỉ công khai) thì giữ câu cũ: môi giới tự ghi khi khách trả lời."""
    if has_link:
        return (f"Em đã ghi gửi {n} căn cho <b>{cname}</b> ✓. {client_pn.capitalize()} ấy mở link đặt lịch xem "
                f"là em báo {pn} ngay. Nếu {client_pn} ấy trả lời qua Zalo hay WhatsApp, {pn} bấm "
                f"[Khách đã chọn căn] để ghi lại.")
    return (f"Em đã ghi gửi {n} căn cho <b>{cname}</b> ✓. Khi {client_pn} ấy trả lời, "
            f"{pn} bấm [Khách đã chọn căn]. Em sẽ nhắc lại sau 2 ngày.")


@_acked
async def s2c_sent(update, ctx):
    """Step 2 done: record sent listings + arm the 2-day follow-up."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    s2c = ctx.user_data.pop("send2client", None)
    if not s2c or not s2c.get("selected"):
        await q.edit_message_text(f"Phiên gửi tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    c = await require_owned_client(q, ctx, uid, s2c["client_id"])
    if not c:
        return
    if refusal := send_rules.send_refusal(uid, s2c["selected"], s2c["client_id"]):
        dropped = send_rules.dropped_listing_ids(uid, s2c["selected"], s2c["client_id"])
        if not dropped:
            await q.edit_message_text(refusal["text_vi"], reply_markup=menu_button_keyboard())
            return
        s2c["cands"] = [lid for lid in s2c.get("cands", []) if lid not in dropped]
        s2c["selected"] = [lid for lid in s2c.get("selected", []) if lid not in dropped]
        s2c.pop("avl_done", None)                # the choice changed: ask again at the next «Xong»
        ctx.user_data["send2client"] = s2c
        await _render_picker(q, ctx, uid, c,
                             [db.get_listing(lid) for lid in s2c["cands"] if db.get_listing(lid)], False)
        return
    send_rules.record_sent_to_client(uid, s2c["client_id"], s2c["selected"], source="bot",
                                     lang=s2c.get("lang"))
    if not send_rules.public_base_url():
        send_rules.queue_missing_address_notice(uid)
    n = len(s2c["selected"])
    cname = client_html(c.get("name") or "khách")
    client_pn = send_message.client_pronoun(c)
    pn = get_pronoun(uid)
    link = ""
    if s2c.get("token") and send_rules.public_base_url():
        link = "\n🌐 " + send_rules.share_links(send_rules.public_base_url(), s2c["token"], n)["url"]
    await q.edit_message_text(
        sent_confirm_text(n, cname, client_pn, pn, bool(link))
        + link + (f"\n{s2c.get('reminder')}" if s2c.get("reminder") else ""),
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "Khách đã chọn căn",
                callback_data=f"send2client:followup:{c['id']}")],
            [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
        ]))


# ---------------------------------------------------------------- Step 3



@_acked
async def s2c_followup(update, ctx):
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    _act, payload = _parse_s2c_cb(q.data)
    parts = payload.rsplit(":", 1)
    page = int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else 0
    client_id = parts[0] if len(parts) == 2 and parts[1].isdigit() else payload
    message = getattr(q, "message", None)
    question_id = (getattr(message, "chat_id", uid),
                   getattr(message, "message_id", None))
    prior = ctx.user_data.get("send2client") or {}
    if (prior.get("followup_question_id") == question_id
            and prior.get("followup_answered")):
        await q.edit_message_text(
            f"{get_pronoun(uid).capitalize()} đã xử lý mục này trước đó.")
        return
    c = await require_owned_client(q, ctx, uid, client_id, "send2client")
    if not c:
        return
    listings = [db.get_listing(s.get("id")) for s in (c.get("sent_listings") or [])]
    listings = [l for l in listings if l]
    if not listings:
        await q.edit_message_text("Chưa gửi tin nào cho khách này.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Quay lại", callback_data=f"client:{client_id}:0:a:a")]]))
        return
    per_page = 2
    visible = listings[page * per_page:(page + 1) * per_page]
    cname = client_html(c.get("name") or "khách")
    item_lines, rows = [], []
    for idx, l in enumerate(visible):
        number = page * per_page + idx + 1
        brief = listing_line(l).splitlines()[0]
        item_lines.append(f"{number}. {client_html(brief)}")
        rows.append([InlineKeyboardButton(
            f"🏠 {numbered_label(number, brief, MARKED_LABEL_MAX)}",
            callback_data=f"send2client:chose:{l['id']}")])
    rows.append([InlineKeyboardButton("❌ Khách không ưng căn nào", callback_data="send2client:nochoice")])
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"send2client:followup:{client_id}:{page - 1}"))
    if (page + 1) * per_page < len(listings):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"send2client:followup:{client_id}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("⬅️ Quay lại", callback_data=f"client:{client_id}:0:a:a")])
    rows = with_app_hint(rows, webapp_url(f"/clients/{client_id}"), keep_tail=1, force=True)
    if prior.get("followup_question_id") != question_id:
        prior = {"client_id": client_id, "followup": True,
                 "followup_question_id": question_id, "followup_answered": False}
    else:
        prior.update({"client_id": client_id, "followup": True})
    ctx.user_data["send2client"] = prior
    await q.edit_message_text(f"<b>{cname}</b> đã chọn căn nào chưa ạ?\n\n" + "\n".join(item_lines),
                              parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))


@_acked
async def s2c_nochoice(update, ctx):
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    pn = get_pronoun(uid)
    s2c = ctx.user_data.get("send2client")
    if not s2c:
        await q.edit_message_text("Phiên này đã hết hạn.", reply_markup=menu_button_keyboard())
        return
    if s2c.get("followup_answered"):
        await q.edit_message_text(
            f"{pn.capitalize()} đã xử lý mục này trước đó.")
        return
    # Close the session as before: a lingering "send2client" key routes later posts to
    # "other_flow" (bot.py:878).  A second tap then finds no session and writes nothing.
    ctx.user_data.pop("send2client", None)
    c = await require_owned_client(q, ctx, uid, s2c["client_id"])
    if not c:
        return
    db.add_note(s2c["client_id"],
                "Khách không ưng căn nào đã gửi — cần tìm thêm",
                broker_id=uid)
    db.touch_contact(s2c["client_id"], broker_id=uid)
    await q.edit_message_text(
        f"Em đã ghi chú lại ✓ {pn.capitalize()} tìm thêm căn khác"
        f" gửi cho khách nhé!",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "📤 Gửi tin khác",
                callback_data=f"send2client:start:{s2c['client_id']}")],
            [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
        ]))


# ---------------------------------------------------------------- Step 4

@_acked
async def s2c_chose(update, ctx):
    """Client picked a listing -> ask for the viewing datetime."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    act, listing_id = _parse_s2c_cb(q.data)
    s2c = ctx.user_data.get("send2client") or {}
    client_id = s2c.get("client_id")
    c = await require_owned_client(q, ctx, uid, client_id, "send2client") \
        if client_id else None
    if not c:
        if not client_id:
            await q.edit_message_text(f"Thông tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                      reply_markup=menu_button_keyboard())
        return
    if s2c.get("followup_answered"):
        await q.edit_message_text(
            f"{get_pronoun(uid).capitalize()} đã xử lý mục này trước đó.")
        return
    s2c["followup_answered"] = True
    l = db.get_listing(listing_id)
    if not l:
        await q.edit_message_text(f"Thông tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                  reply_markup=menu_button_keyboard())
        return
    if c.get("status") == "cancelled":
        await q.edit_message_text(
            "Khách này đã hủy.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "Mở lại khách",
                    callback_data=f"client:delconfirm:{client_id}:reopen")]]))
        return
    s2c["awaiting_dt"] = listing_id
    ctx.user_data["send2client"] = s2c
    cname = c.get("name") or "khách"
    brief = listing_line(l).splitlines()[0]
    await q.edit_message_text(
        f"{client_html(cname)} chọn căn {client_html(brief)} đúng không ạ? "
        f"{get_pronoun(uid).capitalize()} gõ giờ đi xem (vd: mai 9h).",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "🕓 Lưu căn đã chọn, chưa đặt giờ xem",
                callback_data=f"send2client:chooselater:{listing_id}")],
            [InlineKeyboardButton(
                "❌ Hủy",
                callback_data=f"send2client:choosecancel:{listing_id}")],
        ]))


@_acked
async def s2c_choose_later(update, ctx):
    """Save the selected listing without scheduling a viewing yet."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    _act, listing_id = _parse_s2c_cb(q.data)
    s2c = ctx.user_data.get("send2client") or {}
    client_id = s2c.get("client_id")
    if not client_id or s2c.get("awaiting_dt") != listing_id:
        await q.edit_message_text(
            f"Thông tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
            reply_markup=menu_button_keyboard())
        return
    c = await require_owned_client(q, ctx, uid, client_id, "send2client")
    l = db.get_listing(listing_id)
    if not c or not l:
        if not l:
            ctx.user_data.pop("send2client", None)
            await q.edit_message_text(
                f"Thông tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
                reply_markup=menu_button_keyboard())
        return
    status_result = send_rules.raise_client_status(
        uid, client_id, "pending_viewing")
    if status_result.get("kind") == "client_cancelled":
        await q.edit_message_text(
            "Khách này đã hủy.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "Mở lại khách",
                    callback_data=f"client:delconfirm:{client_id}:reopen")]]))
        return
    db.record_client_choice(client_id, listing_id, broker_id=uid)
    db.link_listing(client_id, listing_id, broker_id=uid)
    db.touch_contact(client_id, broker_id=uid)
    ctx.user_data.pop("send2client", None)
    cname = c.get("name") or "khách"
    brief = listing_line(l).splitlines()[0]
    pn = get_pronoun(uid)
    await q.edit_message_text(
        f"Đã ghi: {client_html(cname)} chọn căn {client_html(brief)} ✓ "
        f"Khi có giờ xem {pn} bấm Đặt lịch nhé.",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📅 Đặt lịch xem",
                                  callback_data=f"vw:c:{client_id}")],
            [InlineKeyboardButton("👀 Xem khách",
                                  callback_data=f"client:{client_id}:0:a:a")],
        ]))


@_acked
async def s2c_choose_cancel(update, ctx):
    """Cancel the pending choice without writing client state."""
    q = update.callback_query
    _ack(q)
    uid = q.from_user.id
    _act, listing_id = _parse_s2c_cb(q.data)
    s2c = ctx.user_data.get("send2client") or {}
    client_id = s2c.get("client_id")
    if not client_id or s2c.get("awaiting_dt") != listing_id:
        await q.edit_message_text(
            f"Thông tin hết hạn, {get_pronoun(uid)} làm lại nhé.",
            reply_markup=menu_button_keyboard())
        return
    ctx.user_data.pop("send2client", None)
    await q.edit_message_text(
        "Đã hủy thao tác. Chưa ghi nhận thông tin.",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("👀 Xem khách",
                                 callback_data=f"client:{client_id}:0:a:a")]]))


async def handle_s2c_datetime(update, ctx, s2c, text):
    """Free-text viewing datetime after the client chose a listing."""
    uid = update.effective_user.id
    t = text.strip()
    if t.lower() in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("send2client", None)
        await update.message.reply_text("Đã hủy đặt lịch ạ.",
                                        reply_markup=menu_button_keyboard())
        return True
    listing_id = s2c.get("awaiting_dt")
    client_id = s2c.get("client_id")
    c = await require_owned_client(update.message, ctx, uid, client_id,
                                   "send2client") if client_id else None
    if not c:
        if not client_id:
            ctx.user_data.pop("send2client", None)
            await update.message.reply_text(f"Phiên hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                            reply_markup=menu_button_keyboard())
        return True
    l = db.get_listing(listing_id) if listing_id else None
    if not l:
        ctx.user_data.pop("send2client", None)
        await update.message.reply_text(f"Phiên hết hạn, {get_pronoun(uid)} làm lại nhé.",
                                        reply_markup=menu_button_keyboard())
        return True
    ts = parse_vn_datetime(t)
    if not ts:
        await update.message.reply_text(
            f"Em chưa hiểu ngày giờ này 😅 {get_pronoun(uid).capitalize()} gõ lại giúp em nhé\n"
            "(vd: \"mai 9h sáng\" / \"thứ 7 2h chiều\" / \"15/11 14:00\")")
        return True
    if ts < time.time():
        await update.message.reply_text(
            f"Giờ này đã qua rồi ạ 😅 {get_pronoun(uid).capitalize()} chọn giờ khác nhé!")
        return True
    ctx.user_data.pop("send2client", None)
    from listings import write_core
    booked = write_core.schedule_viewing(uid, client_id=client_id,
                                         client_name=c.get("name") or "",
                                         listing_ids=[listing_id], scheduled_at=ts)
    if not booked.get("ok"):
        await update.message.reply_text(booked.get("text_vi") or "Không thể đặt lịch này.", reply_markup=menu_button_keyboard())
        return True
    db.record_client_choice(client_id, listing_id, broker_id=uid)
    db.link_listing(client_id, listing_id, broker_id=uid)
    send_rules.raise_client_status(uid, client_id, "scheduled")
    db.touch_contact(client_id, broker_id=uid)
    cname = c.get("name") or "khách"
    brief = listing_line(l).splitlines()[0]
    await update.message.reply_text(
        f"Đã đặt lịch xem ✓\n\n"
        f"👤 {cname}\n"
        f"🏠 {brief}\n"
        f"🕙 {fmt_sched(ts)}",
        reply_markup=menu_button_keyboard())
    return True
