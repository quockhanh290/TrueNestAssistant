"""Listing intake: collection buffer, parsing, confirmation, missing fields."""
from core import confirm_channel as _cc  # CHANNELQ: per-channel card/queue keys
import asyncio
from geo import cities
import html
import inspect
import json
import logging
import os
import random
import re
import secrets
import time
import datetime
from types import SimpleNamespace
import unicodedata
from contextlib import nullcontext

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Message, Update, WebAppInfo
from telegram.error import NetworkError, TimedOut
from telegram.ext import ContextTypes

from core import config
from core.support_exempt import is_support_exempt
import db
from db import listing_history
import db.money as money
import db.listing_rules as listing_rules
from db import listing_defaults
from db import bridge as bridge_db
import db.paste_drafts as paste_drafts
import db.pending_albums as pending_albums
import db.quiet_photos as quiet_store
from db.paste_drafts import buffer_ready
from account import feat_premium
from listings import write_core
from intake import parser as listing_parser
from media import photo_budget
from ai import ai_budget
from ai import listing_ai
from media import photo_rules
from media import listing_photos
from media import photo_store
from intake import bundle70
from intake import review_queue
from intake import pending_ask
from intake import fb_link
from intake.bridge_relay import relay_as
from listings.amenities import AMENITY_LABELS
from intake.normalize import normalize_phone
from tgkit.msg_shape import describe

from tgkit import keyboard_policy
from tgkit.keyboard_policy import numbered_label
from core.utils import (
    ChatRef,
    send_soft_signal,
    menu_button_keyboard, STATUS_EMOJI, STATUS_LABEL, LIST_FILTERS,
    CLIENT_STATUS_EMOJI, CLIENT_STATUS_LABEL,
    COMPLETENESS_FIELDS, completeness_score, freshness_badge, get_pronoun,
    DISTRICT_CODES, PRICE_RANGES, BR_OPTIONS,
    _parse_filter_str, _build_filter_str, _filters_to_search,
    _describe_ui_filters, rel_time, parse_listing_cb,
    _buffers, COLLECT_WINDOW, _media_groups, MEDIA_GROUP_WINDOW,
    _intake_refused_at, album_collecting,
    _addphoto_pending, ADD_PHOTO_WINDOW,
    natural_delay, PROCESSING_HINTS, react_heart,
    maybe_send_hint, maybe_send_hint_to_chat,
    fmt_price, listing_line, _confirm_summary as _base_confirm_summary,
    get_forward_source, forward_origin_ts, strip_forward_noise,
    content_hash_for_listing,
)
from db.brokers import with_pronoun

log = logging.getLogger("linh")


async def _best_effort(label, call, *args, **kwargs):
    """Run decorative Telegram UI without making intake depend on it."""
    try:
        return await call(*args, **kwargs)
    except Exception:
        log.warning("best-effort intake UI failed: %s", label, exc_info=True)
        return None


# PHOTOFIX8 (29/11): text + markup of the cards just sent, so a late album member can fix the photo line in place.
_CARD_SENT = {}
_CARD_SENT_MAX = 300
_CARD_PHOTO_LINE = re.compile("(\U0001F4F8 Ảnh: )\\d+( ảnh)")


def _pending_question_from_state(ctx, uid):
    """Return the exact open onboarding/contact question, including legacy in-memory states."""
    question = ctx.user_data.get("pending_question")
    if question:
        return question
    pn = get_pronoun(uid)
    ob2 = ctx.user_data.get("onboarding2") or {}
    if ob2.get("step") == "phone":
        # PENDSKIP Q1b: the onboarding2 phone step, words of bot.cmd_start's resume of that step
        return f"Số điện thoại của {pn} là gì ạ?\n(để khách liên hệ khi cần — {pn} có thể bỏ qua)"
    ob = ctx.user_data.get("onboarding") or {}
    step = ob.get("step")
    if step == "phone":
        return onboarding_phone_question(pn)[0]
    if step == "pronoun":
        return f"{pn.capitalize()} muốn em gọi là anh hay chị ạ?"
    if step == "dname":
        broker = db.get_broker(uid) or {}
        username = broker.get("username")
        name = f"@{username}" if username else (broker.get("display_name") or broker.get("name") or "").strip()
        return (f"Em gọi {pn} bằng tên Telegram ({name}) nhé, hay {pn} muốn tên khác?" if name
                else f"Em gọi {pn} bằng tên Telegram nhé, hay {pn} muốn tên khác?")
    field = ctx.user_data.get("editing_contact")
    if not field:
        return None
    broker = db.get_broker(uid) or {}
    if field == "phone":
        if broker.get("phone"):
            return (f"SĐT hiện tại của {pn} là {broker['phone']}. "
                    f"{pn.capitalize()} muốn đổi thành số nào ạ? 📱")
        return f"{pn.capitalize()} chưa có SĐT nào. {pn.capitalize()} cho em xin SĐT nhé? 📱"
    return {
        "name": f"{pn.capitalize()} muốn đổi tên thành gì ạ?",
        "zalo": f"Số Zalo mới của {pn} là gì ạ?\n(Gõ “xóa” để Zalo dùng lại SĐT)",
        "facebook": f"{pn.capitalize()} gửi link Facebook hoặc tên FB giúp em nhé? 📘",
    }.get(field)


def mark_pending_reask(ctx, uid):
    """Keep an open question in place while one listing is processed normally."""
    question = _pending_question_from_state(ctx, uid)
    if question:
        if not ctx.user_data.get("onboarding2"):
            ctx.user_data["pending_question"] = question
        ctx.user_data["pending_reask"] = question
        ctx.user_data["pending_reask_uid"] = uid
        pending_ask.sync_state(ctx, uid)     # PENDSKIP: the book decides "asked again once"
    return question


def _pending_reask_text(question, uid):
    from renter.renter_rules import detect_language
    if detect_language(question) == "en":
        lead = "Your post is saved as a draft. One earlier question is still open, please answer it:"
    else:
        pn = get_pronoun(uid)
        lead = f"Em giữ bài này ở nháp rồi ạ. Còn câu em hỏi lúc nãy, {pn} trả lời giúp em nhé:"
    return lead + "\n" + question


async def _send_pending_reask(ctx, chat_id, *, relay_kind="card"):
    question = ctx.user_data.get("pending_reask")
    if not question:
        return False
    uid = ctx.user_data.get("pending_reask_uid", chat_id)
    row = pending_ask.state_row(ctx, uid)
    if row is not None and (row.get("reasked_at") or row.get("skipped_at")):
        # PENDSKIP: asked again once already (or left for later): never a second time
        ctx.user_data.pop("pending_reask", None)
        ctx.user_data.pop("pending_reask_uid", None)
        return False
    text = _pending_reask_text(question, uid)
    markup = pending_ask.skip_markup(row, question) if row else None
    try:
        with relay_as(relay_kind) if bridge_db.active_channel(chat_id) else nullcontext():
            sent = await ctx.bot.send_message(chat_id, text, **({"reply_markup": markup} if markup else {}))
    except Exception:
        log.warning("pending question reask failed", exc_info=True)
        return False
    if row is not None:
        pending_ask.book.mark_reasked(row["id"], asked_msg_id=getattr(sent, "message_id", None))
    if ctx.user_data.get("pending_reask") == question:
        ctx.user_data.pop("pending_reask", None)
        ctx.user_data.pop("pending_reask_uid", None)
    return True


def _album_early_reply_due(ctx, uid, media_group_id):
    """Claim the sole early-gate reply for an album; loose photos remain independent."""
    if not media_group_id:
        return True
    key = f"{uid}:{media_group_id}"
    seen = ctx.user_data.setdefault("album_early_replies", [])
    if key in seen:
        return False
    seen.append(key)
    del seen[:-50]
    return True


async def _send_summary_card(ctx,chat_id, text, *, relay_kind="card", new_post=None, **kwargs):
    """Retry one transient Telegram failure without repeating DB work.

    new_post (PENDSKIP): the listing id when this is the card of a NEW post (not a redraw, not a photo that
    joined the newest post).  Then an open question of an earlier post is asked again once right after the card,
    and a question already asked again is left for later with the C10 line at the end of this card (K2)."""
    plan = pending_ask.plan_after_card(ctx, chat_id, new_post) if new_post else None
    if plan and plan.get("suffix") and isinstance(text, str):
        text = text + plan["suffix"]
    try:
        with relay_as(relay_kind) if bridge_db.active_channel(chat_id) else nullcontext():
            sent = await ctx.bot.send_message(chat_id, text, **kwargs)
    except (TimedOut, NetworkError):
        log.warning("summary card send failed; retrying once", exc_info=True)
        with relay_as(relay_kind) if bridge_db.active_channel(chat_id) else nullcontext():
            sent = await ctx.bot.send_message(chat_id, text, **kwargs)
    message_id = getattr(sent, "message_id", None)
    if message_id is not None and isinstance(text, str) and _CARD_PHOTO_LINE.search(text):
        _CARD_SENT[(chat_id, message_id)] = {
            "text": text, "markup": kwargs.get("reply_markup"), "parse_mode": kwargs.get("parse_mode")}
        while len(_CARD_SENT) > _CARD_SENT_MAX:
            _CARD_SENT.pop(next(iter(_CARD_SENT)))
    if not (plan and await pending_ask.send_reask(ctx, chat_id, chat_id, plan, relay_kind=relay_kind)):
        await _send_pending_reask(ctx, chat_id, relay_kind=relay_kind)
    return sent


async def _refresh_card_photo_count(ctx, uid, listing):
    """PHOTOFIX8: an album member that arrives after the summary card was sent changes the card's
    photo line in place (like the private "got another photo" edit: no new message)."""
    try:
        link = db.latest_summary_card_link(uid, listing["id"])
        saved = link and _CARD_SENT.get((link["chat_id"], link["message_id"]))
        if not saved:
            return False
        count = photo_rules.photo_count(db.get_listing(listing["id"]))
        text = _CARD_PHOTO_LINE.sub(lambda m: f"{m.group(1)}{count}{m.group(2)}", saved["text"])
        if text == saved["text"]:
            return False
        kwargs = {}
        if saved.get("markup") is not None:
            kwargs["reply_markup"] = saved["markup"]
        if saved.get("parse_mode"):
            kwargs["parse_mode"] = saved["parse_mode"]
        await ctx.bot.edit_message_text(text, chat_id=link["chat_id"], message_id=link["message_id"], **kwargs)
        saved["text"] = text
        return True
    except Exception:
        log.warning("card photo count refresh failed", exc_info=True)
        return False


async def _run_intake_task(label, operation, recover):
    """Run one detached intake job and contain unexpected task failures."""
    try:
        return await operation()
    except asyncio.CancelledError:
        raise
    except Exception:
        log.exception("%s failed", label)
        try:
            await recover()
        except Exception:
            log.exception("%s recovery failed", label)
        return None


def _start_photo_store(listing_id, entry_ids=None):
    """Start silent receipt-time storage for canonical listing entries."""
    token = getattr(config, "BOT_TOKEN", "")
    if token:
        photo_store.schedule_new_photos(
            listing_id, token, entry_ids=entry_ids)


# PHOTOFIX6 (Khanh 29/11): what the bot says when a photo without text is HELD quietly.  The old receipt promised
# "em đang đọc tin" although nothing was being read.  vi is sent (the broker bot has no language setting); en twin
# kept beside it for the day it has one.  {pn} = the broker's pronoun (get_pronoun), never "anh/chị".
PHOTO_HOLD_TEXT = {
    "vi": {
        "first": "Đã nhận ảnh của {pn} rồi. {Pn} gửi chữ của bài trong 5 phút thì em ghép ảnh vào bài đó; "
                 "không có chữ em sẽ hỏi {pn} ghép vào căn nào.",
        "more": "Đã nhận thêm ảnh, em đang giữ {n} ảnh. {Pn} gửi chữ của bài trong 5 phút thì em ghép cả {n} ảnh "
                "vào bài đó; không có chữ em sẽ hỏi {pn} ghép vào căn nào.",
        "drop_btn": "Hủy ảnh này",
        "dropped": "Em đã bỏ {n} ảnh rồi ạ, không tạo bài nào.",
        "drop_gone": "Ảnh này đã được xử lý rồi ạ.",
        "waiting_many": "Em đã giữ bài của {pn} rồi 📝 ({target}). {Pn} đang có {waiting} bài chờ ảnh. Ảnh gửi kèm "
                        "chữ của bài nào thì em ghép vào bài đó; ảnh gửi riêng em giữ 5 phút chờ chữ, không có chữ "
                        "em sẽ hỏi {pn} ghép vào bài nào. Bài được giữ trong 5 ngày. "
                        "Nếu không đăng nữa {pn} bấm Hủy bài này nhé.",
    },
    "en": {
        "first": "Got your photo. Send the post text within 5 minutes and I will attach the photo to that post; "
                 "if no text comes I will ask which listing it belongs to.",
        "more": "Got another photo, now holding {n} photos. Send the post text within 5 minutes and I will attach "
                "all {n} to that post; if no text comes I will ask which listing they belong to.",
        "drop_btn": "Drop photos",
        "dropped": "Dropped {n} photo(s); no post was created.",
        "drop_gone": "These photos were already handled.",
        "waiting_many": "I have kept your post ({target}). You have {waiting} posts waiting for photos. A photo sent "
                        "with a post's text goes to that post; a photo sent alone is held 5 minutes for its text, "
                        "then I ask which post it belongs to. Posts are kept 5 days. "
                        "Tap Cancel if you no longer want to post it.",
    },
}


# PHOTOFIX6 E (Khanh 29/11): "Bỏ nháp này" on a draft card reopened from "Mở lại tin nháp".
DRAFT_DROP_TEXT = {
    "vi": {
        "btn": "🗑 Xóa tin nháp",
        "ask": "{Pn} chắc muốn bỏ nháp này không ạ? Em xóa luôn, không lấy lại được.",
        "yes": "Xác nhận xóa",
        "no": "Giữ lại",
        "done": "Em đã bỏ nháp rồi ạ 🗑 Còn {n} tin nháp chưa lưu.",
        "gone": "Tin nháp này không còn tồn tại.",
    },
    "en": {
        "btn": "🗑 Drop draft",
        "ask": "Drop this draft? It is deleted for good.",
        "yes": "Yes, drop it",
        "no": "Keep it",
        "done": "Draft dropped 🗑 {n} unsaved draft(s) left.",
        "gone": "This draft is no longer there.",
    },
}


def _draft_drop_text(uid, key, **kw):
    pn = get_pronoun(uid)
    return DRAFT_DROP_TEXT["vi"][key].format(pn=pn, Pn=pn.capitalize(), **kw)


def _photo_hold_text(uid, key, **kw):
    pn = get_pronoun(uid)
    return PHOTO_HOLD_TEXT["vi"][key].format(pn=pn, Pn=pn.capitalize(), **kw)


async def _ack_photo_batch(uid, state, ctx, chat_id, *, held=False, file_id=None, offer_bill=True):
    """Acknowledge the first photo of one collection unit exactly once.  held=True: the photo waits quietly for
    the post text (FIX5), so the receipt says that instead of "em đang đọc tin" (PHOTOFIX6)."""
    if state.get("photo_ack_sent"):
        return
    state["photo_ack_sent"] = True
    extra = {}   # DEBTGATE: a photo is never offered as a bill
    try:
        if held:
            sent = await ctx.bot.send_message(chat_id, _photo_hold_text(uid, "first"), **extra)
            state["notice_msg"] = getattr(sent, "message_id", None)   # review #6: later photos edit THIS message
            return
        await ctx.bot.send_message(
            chat_id,
            f"Đã nhận ảnh, em đang đọc tin của {get_pronoun(uid)}…", **extra)
    except (NetworkError, TimedOut):
        # MGFIX 14/12: the receipt is a courtesy. Telegram trouble that outlasted the 3 retries must not abort the
        # intake (staging 15/12: the quiet hold never got its timer, so no card ever came to the private chat).
        log.warning("photo receipt not delivered uid=%s chat=%s; intake goes on", uid, chat_id, exc_info=True)


async def ack_text_during_album(uid, buf, ctx, chat_id):
    """Text arrived while this broker's manual album is still collecting:
    send the photo ack once for the album + text pair (RID50 run 2, 6/11)."""
    entries = [e for e in _media_groups.values()
               if e.get("uid") == uid and e.get("photos")
               and e.get("processed_at") is None and not e.get("rejected")
               and not e.get("is_forward") and not e.get("web_target")]
    if any(e.get("photo_ack_sent") for e in entries):
        buf["photo_ack_sent"] = True
    await _ack_photo_batch(uid, buf, ctx, chat_id, offer_bill=False)   # ALBUMBILL
    for e in entries:
        e["photo_ack_sent"] = True


async def _tell_photo_first_wait(uid, state, ctx, chat_id):
    """Ask for text once when a collection unit currently has only photos."""
    if state.get("photo_wait_sent"):
        return
    state["photo_wait_sent"] = True
    await ctx.bot.send_message(
        chat_id,
        f"Em nhận ảnh rồi! Đang đợi text mô tả... 📝\n"
        f"({get_pronoun(uid)} gửi trong 5s nhé, em chờ)")

# Telegram may deliver another member of an already-flushed album late. Keep
# the group-to-target link briefly; after this TTL the same id is ordinary input.
MEDIA_GROUP_LINK_TTL = 60
# A forwarded album that follows a text held for the duplicate question
# joins that held post when it arrives within this many seconds.
DUP_HELD_PHOTO_WINDOW = 60


def _expire_media_group_link(key, entry):
    if _media_groups.get(key) is entry:
        _media_groups.pop(key, None)


async def _tell_album_target_gone(entry, ctx, update=None):
    """Tell the broker once that a late album member could not be retained."""
    if entry.get("target_gone_told"):
        return
    entry["target_gone_told"] = True
    uid = entry["uid"]
    text = (f"Ảnh này em không lưu được vì tin đăng đã bị xóa rồi "
            f"{get_pronoun(uid)} ạ.")
    if update and getattr(update, "message", None):
        await update.message.reply_text(text)
    else:
        await ctx.bot.send_message(entry["chat_id"], text)


def _retarget_materialized_album(uid, draft_id, listing_id):
    """Point live late-album links at the listing made from their draft."""
    for key, entry in list(_media_groups.items()):
        if entry.get("uid") != uid:
            continue
        if draft_id not in (entry.get("draft_id"),
                             entry.get("duplicate_draft_id")):
            continue
        entry["target_kind"] = "listing"
        entry["listing_id"] = listing_id
        media_group_id = entry.get("media_group_id")
        if not media_group_id:
            prefix = f"{uid}:"
            media_group_id = key[len(prefix):] if key.startswith(prefix) else None
        db.remember_album_listing(uid, media_group_id, listing_id)


def _restore_materialized_album(uid, media_group_id, chat_id):
    """Rebuild a recent late-album target after an in-memory restart."""
    link = db.get_album_listing_link(uid, media_group_id)
    if not link:
        return None
    key = f"{uid}:{media_group_id}"
    entry = {
        "photos": [], "caption": "", "uid": uid, "chat_id": chat_id,
        "task": None, "media_group_id": media_group_id,
        "processed_at": db._now(), "target_kind": "listing",
        "listing_id": link["listing_id"], "restored_from_db": True,
    }
    _media_groups[key] = entry
    entry["link_handle"] = asyncio.get_running_loop().call_later(
        MEDIA_GROUP_LINK_TTL, _expire_media_group_link, key, entry)
    return entry


def _remember_materialized_album(entry):
    """Persist an album entry once its intake target is a new listing."""
    if (entry.get("target_kind") == "listing"
            and entry.get("listing_id") and entry.get("media_group_id")):
        db.remember_album_listing(
            entry["uid"], entry["media_group_id"], entry["listing_id"])


async def _append_to_album_target(entry, file_ids, ctx, update=None):
    """Put late members of a flushed forward album into its chosen target."""
    file_ids = list(file_ids or [])
    if not file_ids:
        return []
    uid = entry["uid"]
    kind = entry.get("target_kind")
    if kind == "draft":
        row = db.add_photos_to_draft(uid, entry.get("draft_id"), file_ids)
        if row:
            return file_ids
        await _tell_album_target_gone(entry, ctx, update=update)
        return []
    if kind == "hold":
        photos = db.add_photos_to_hold(uid, entry.get("hold_id"), file_ids)
        return file_ids if photos is not None else []
    if kind == "stray":
        if _extend_stray(ctx, uid, entry.get("listing_id"), file_ids):
            return file_ids
        return []
    if kind == "listing":
        listing = db.get_listing(entry.get("listing_id"))
        if (not listing or listing.get("broker_id") != uid
                or listing.get("status") == "deleted"):
            await _tell_album_target_gone(entry, ctx, update=update)
            return []
        accepted, refused = photo_rules.can_add(
            photo_rules.photo_count(listing), len(file_ids))
        added = file_ids[:accepted]
        if added:
            photos = listing_photos.list_entries(listing)
            for file_id in added:
                photos = listing_photos.add_entry(
                    photos, telegram_file_id=file_id)
            listing_history.update_as_broker(listing["id"], photos=photos)
            _start_photo_store(
                listing["id"],
                [entry["id"] for entry in photos[-len(added):]])
            await _refresh_card_photo_count(ctx, uid, listing)
        if refused and not entry.get("photo_cap_told"):
            sender = update.message.reply_text if update else None
            if sender:
                await sender(photo_rules.REASON_MESSAGES[refused])
            else:
                await ctx.bot.send_message(
                    entry["chat_id"], photo_rules.REASON_MESSAGES[refused])
            entry["photo_cap_told"] = True
        return added
    return []


def _bundle_markup(listing_id, ask):
    """SPLIT70: one button per home type + the "both"/"all" button (+ the mini app tick screen from 3 types)."""
    rows = [[InlineKeyboardButton(label, callback_data=f"b70:{listing_id}:{key}")]
            for label, key in ask["buttons"]]
    if ask["multi"]:
        from urllib.parse import quote
        from core.utils import webapp_url
        rows.append([InlineKeyboardButton(
            bundle70.OPEN_APP_LABEL,
            web_app=WebAppInfo(url=webapp_url(f"/canxem/draft/{quote(str(listing_id), safe='')}")))])
    return InlineKeyboardMarkup(rows)


async def _ask_bundle(ctx, chat_id, uid, listing, confirming, **send_kw):
    """SPLIT70 (Khanh 22/11): a post with several home types gets the one question instead of the summary
    card. True when the question was sent (the card follows the answer)."""
    ask = bundle70.pending_question(uid, listing, get_pronoun(uid))
    if not ask:
        return False
    confirming["bundle70"] = True
    ctx.user_data[_cc.CK()] = confirming
    text = ask["text"] + ("\n\n" + bundle70.TICK_LINE if ask["multi"] else "")
    await _send_summary_card(ctx, chat_id, text, reply_markup=_bundle_markup(listing["id"], ask), **send_kw)
    return True


async def bundle70_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """b70:<listing_id>:<0..n|both|all> - the answer, through the same bundle70.apply the mini app calls."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    listing_id, key = q.data[len("b70:"):].rsplit(":", 1)
    result = bundle70.apply(uid, listing_id, key, source="bot")
    if not result.get("ok"):
        await q.edit_message_text(result.get("text_vi") or "Tin này không còn nữa ạ.",
                                  reply_markup=menu_button_keyboard())
        return
    await q.edit_message_text(result["text_vi"])
    chat_id = q.message.chat_id
    listing = db.get_listing(listing_id)
    current = ctx.user_data.get(_cc.CK())
    base = (dict(current) if current and current.get("listing_id") == listing_id else
            {"listing_id": listing_id, "phone_note": "", "forward_source": "", "field_errors": [],
             "area_notice": "", "awaiting_highlights": False, "reply_to_message_id": None})
    base.update({"bundle70": False, "several_prices_notice": ""})
    copies = [dict(base, listing_id=sid, field_errors=[], bundle70=False) for sid in result.get("sibling_ids") or []]
    queue = ctx.user_data.setdefault(_cc.QK(), [])
    busy = (current and current.get("listing_id") != listing_id and _confirming_still_open(uid, current))
    if busy:
        queue[:0] = [dict(base, field_errors=[])] + copies
        await ctx.bot.send_message(chat_id, "Em để tin này hiện sau khi xác nhận xong tin đang mở nhé.")
        return
    queue[:0] = copies
    if not queue:
        ctx.user_data.pop(_cc.QK(), None)
    ctx.user_data[_cc.CK()] = base
    text, kb = _confirm_summary(listing, get_pronoun(uid), base.get("phone_note", ""),
                                base.get("forward_source", ""), hl_stage=False)
    if base.get("area_notice"):
        text = base["area_notice"] + "\n\n" + text
    sent = await _send_summary_card(ctx, chat_id, text, reply_markup=kb)
    _remember_summary_card(uid, chat_id, listing_id, sent)


_RESUMED_DRAFTS = set()     # PHOTOFIX6 E: drafts reopened from "Mở lại tin nháp"; every redraw of their card keeps the button


def _with_drop_draft_button(listing, keyboard, hl_stage=False):
    lid = (listing or {}).get("id")
    if (keyboard is None or hl_stage or lid not in _RESUMED_DRAFTS
            or (listing or {}).get("status") not in SAVEABLE_STATUSES):
        return keyboard
    return InlineKeyboardMarkup(list(keyboard.inline_keyboard) + [[InlineKeyboardButton(
        DRAFT_DROP_TEXT["vi"]["btn"], callback_data=f"cfm:drop:{lid}")]])


def _confirm_summary(*args, **kwargs):
    """Broker-facing labels for the shared listing summary."""
    text, keyboard = _base_confirm_summary(*args, **kwargs)
    try:   # GROUPPACK: the card of a listing that came from a group says which group (bound to the listing)
        from core import group_intake
        origin = group_intake.listing_origin_line(args[0] if args else kwargs.get("listing"))
    except Exception:
        origin = ""
    if origin:
        text = origin + "\n" + text
    keyboard = _with_drop_draft_button(args[0] if args else kwargs.get("l"), keyboard, kwargs.get("hl_stage", False))
    text = text.replace("🐾 Pet:", "🐾 Thú cưng:")
    text = re.sub(r"📅 Tình trạng: from\s+", "📅 Trống từ ", text)
    try:   # DEFAULTS1 L5: "(mặc định)" on the line of each term a default wrote
        listing = args[0] if args else kwargs.get("listing")
        fields = listing_defaults.defaulted_fields(
            (listing or {}).get("broker_id"), (listing or {}).get("parsed") or {})
    except Exception:
        fields = []
    if fields:
        text = _mark_defaulted_lines(text, fields)
    return text, keyboard


_DEFAULT_LINE_PREFIX = {"deposit_months": "💵 Cọc:", "min_lease_months": "📆 Thuê tối thiểu:",
                        "pet_policy": "🐾 Thú cưng:"}
DEFAULT_MARK = "(mặc định)"


def _mark_defaulted_lines(text, fields):
    lines = text.split("\n")
    for field in fields:
        prefix = _DEFAULT_LINE_PREFIX.get(field)
        if prefix:
            lines = [f"{line} {DEFAULT_MARK}" if line.startswith(prefix) else line for line in lines]
    if "available_from" in fields:
        for i, line in enumerate(lines):
            if line.startswith("📅"):
                lines[i] = f"{line} {DEFAULT_MARK}"
                break
        else:   # a default "now" has no line of its own on the base card
            at = next((i for i, line in enumerate(lines)
                       if i > 1 and (not line or line.startswith(("📸", "✨")))), len(lines))
            lines.insert(at, f"📅 Trống ngay {DEFAULT_MARK}")
    return "\n".join(lines)


def _remember_summary_card(broker_id, chat_id, listing_id, message):
    """Persist the Telegram message that displays one intake summary.

    Upsert by (broker, chat, message): a repeated tap on the same card stays one row, and
    older cards of the same home keep routing replies to it (19/11).
    """
    message_id = getattr(message, "message_id", None)
    db.remember_summary_card_link(broker_id, chat_id, message_id, listing_id)
    return message


async def _resend_restored_confirming(ctx, chat_id, uid):
    """Gửi lại đúng một lần thẻ xác nhận vừa được nạp sau khởi động."""
    confirming = ctx.user_data.get(_cc.CK())
    if (not isinstance(confirming, dict)
            or not confirming.get("restored")
            or confirming.get("resent")):
        return False
    listing_id = confirming.get("listing_id")
    listing = db.get_listing(listing_id)
    if not listing:
        return False
    pn = get_pronoun(uid)
    text, keyboard = _confirm_summary(
        listing, pn, confirming.get("phone_note", ""),
        confirming.get("forward_source", ""), hl_stage=False)
    if confirming.get("several_prices_notice"):
        text = confirming["several_prices_notice"] + "\n\n" + text
    if confirming.get("area_notice"):
        text = confirming["area_notice"] + "\n\n" + text
    if confirming.get("field_errors"):
        text = ("\n".join(confirming["field_errors"]) +
                "\n\nEm vẫn lưu các thông tin hợp lệ vào nháp rồi.\n\n" + text)
    sent = await _send_summary_card(
        ctx, chat_id, text, reply_markup=keyboard)
    _remember_summary_card(uid, chat_id, listing_id, sent)
    confirming["resent"] = True
    await ctx.bot.send_message(
        chat_id,
        f"Thẻ này em chưa lưu từ trước khi em khởi động lại. "
        f"{pn.capitalize()} bấm 'Đúng rồi, lưu tin' hoặc gõ /huy để bỏ nhé!")
    return True


async def _send_current_confirming_card(ctx, chat_id, uid, listing_id, note=""):
    """Render the current waiting-for-save card after its photos changed.

    `note` goes above the summary in the same message (BRIDGEMERGE 28/11: the queue
    sentence rides on the resent card, one bridge message instead of two)."""
    confirming = ctx.user_data.get(_cc.CK()) or {}
    if confirming.get("listing_id") != listing_id:
        return False
    listing = db.get_listing(listing_id)
    if not listing or listing.get("broker_id") != uid:
        return False
    text, keyboard = _confirm_summary(
        listing, get_pronoun(uid), confirming.get("phone_note", ""),
        confirming.get("forward_source", ""), hl_stage=False)
    if note:
        text = note + "\n\n" + text
    sent = await _send_summary_card(
        ctx, chat_id, text, reply_markup=keyboard,
        relay_kind="card" if confirming.get("forward_source") in ("Zalo", "WhatsApp") else "card_tg")
    _remember_summary_card(uid, chat_id, listing_id, sent)
    return True


def _quote_kwargs(message_id, sender):
    """Build deleted-original-safe quote kwargs without breaking strict fakes."""
    if not message_id:
        return {}
    kwargs = {"reply_to_message_id": message_id}
    if isinstance(getattr(sender, "__self__", None), Message):
        return kwargs
    try:
        parameters = inspect.signature(sender).parameters.values()
        if (any(item.kind == inspect.Parameter.VAR_KEYWORD for item in parameters)
                or any(item.name == "allow_sending_without_reply"
                       for item in parameters)):
            kwargs["allow_sending_without_reply"] = True
    except (TypeError, ValueError):
        kwargs["allow_sending_without_reply"] = True
    return kwargs


def _incoming_reply_target(update, uid):
    """Use a real Telegram target for replies to synthetic bridge updates."""
    message = getattr(update, "message", None)
    mid = getattr(message, "message_id", None)
    # feat_bridge._update_ids starts at int(time.time())*1000 (~1.8e12); real Telegram ids are < 2**31.
    if isinstance(mid, int) and mid >= 2 ** 31 and bridge_db.active_channel(uid):
        replied = getattr(message, "reply_to_message", None)
        return getattr(replied, "message_id", None)
    return mid


def _summary_reply_kwargs(broker_id, chat_id, listing_id, sender):
    """Quote the newest card for this home, even if Telegram later loses it."""
    link = db.latest_summary_card_link(broker_id, listing_id, chat_id=chat_id)
    if not link:
        return {}
    return _quote_kwargs(link["message_id"], sender)


def _supplement_prefix(result):
    labels = [listing_rules.listing_field_label(field).lower()
              for field in result.get("updated") or []]
    if not labels:
        return "Em chưa thấy thông tin mới để cập nhật.\n\n"
    if result.get("explicit"):
        return "Em đã đổi " + ", ".join(labels) + " rồi nhé ✓\n\n"
    return "Em cập nhật rồi nhé ✓\n\n"


def _card_notes(ctx, listing_id):
    """BWFIX G (28/11): nhãn "(SĐT của anh)" và nguồn chuyển tiếp của thẻ đang xác nhận căn này; thẻ
    dựng lại sau khi bổ sung/Đổi phải giữ chúng (trước đây truyền chuỗi rỗng nên mất nhãn)."""
    # ZALOFWD 13/12: thẻ Zalo/WhatsApp nằm ở «confirming:<kênh>» (CHANNELQ), không ở «confirming».
    ud = getattr(ctx, "user_data", None) or {}
    for key in (_cc.CK(),) + tuple(_cc.CARD_KEYS):
        confirming = ud.get(key)
        if isinstance(confirming, dict) and confirming.get("listing_id") == listing_id:
            return confirming.get("phone_note", "") or "", confirming.get("forward_source", "") or ""
    return "", ""


def _conflict_value_text(field, value):
    if value in (None, "", []):
        return ""
    if field == "price_vnd":
        return fmt_price(value)
    if isinstance(value, (list, tuple)):
        return ", ".join(str(listing_rules.listing_value_label(field, v)) for v in value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))       # FIXEDIT 13/12 (D): «3», không phải «3.0»
    return str(listing_rules.listing_value_label(field, value))


async def _send_supplement_result(ctx, uid, chat_id, listing_id, result):
    """Render the shared supplement decision for swipe and plain-text paths."""
    listing = result["listing"]
    adopted = await _adopt_quiet_photos(ctx, uid, listing_id)   # FIX5c: held photos belong to the card being edited
    if adopted:
        listing = db.get_listing(listing_id) or listing
    phone_note, fwd_source = _card_notes(ctx, listing_id)
    summary, keyboard = _confirm_summary(
        listing, get_pronoun(uid), phone_note, fwd_source, hl_stage=False)
    quote = _summary_reply_kwargs(
        uid, chat_id, listing_id, ctx.bot.send_message)
    conflicts = result.get("conflicts") or []
    if conflicts:
        conflict = conflicts[0]
        token = db.create_supplement_conflict(
            uid, listing_id, conflict["field"], conflict["value"])
        label = listing_rules.listing_field_label(conflict["field"])
        markup = InlineKeyboardMarkup([[
            InlineKeyboardButton("Đổi", callback_data=f"paste:conflict-change:{token}"),
            InlineKeyboardButton("Giữ", callback_data=f"paste:conflict-keep:{token}"),
        ]])
        # BWFIX G: nói rõ cũ -> mới ("Giá thuê trên thẻ 18tr, tin mới ghi 17tr") để môi giới khỏi đoán.
        old = _conflict_value_text(conflict["field"], ((listing or {}).get("parsed") or {}).get(conflict["field"]))
        new = _conflict_value_text(conflict["field"], conflict["value"])
        pn_cap = get_pronoun(uid).capitalize()
        if old and new:
            question = (f"{label} trên thẻ đang là {old}, tin mới ghi {new} ({old} → {new}). "
                        f"{pn_cap} muốn Đổi hay Giữ ạ?")
        else:
            question = f"{label} đang khác thông tin trên thẻ. {pn_cap} muốn Đổi hay Giữ ạ?"
        sent = await ctx.bot.send_message(chat_id, question, reply_markup=markup, **quote)
        await _notify_adopted_photos(ctx, chat_id, listing_id, adopted)
        return sent
    sent = await _send_summary_card(
        ctx,
        chat_id, _supplement_prefix(result) + summary,
        reply_markup=keyboard, **quote)
    _remember_summary_card(uid, chat_id, listing_id, sent)
    await _notify_adopted_photos(ctx, chat_id, listing_id, adopted)
    return sent


async def _adopt_quiet_photos(ctx, uid, listing_id, refusal=None):
    """FIX5c (TEST8 29/11): a text read as an edit of this card ends the quiet hold: the held photos join the card
    (listing_id) through the same attach as the "which post?" buttons.  Returns the new photo entry ids."""
    entry = _quiet_photos.get(uid)
    if not quiet_photos_waiting(uid):
        return []
    from intake import review_queue
    hold_id = db.hold_photos_for_choice(uid, list(entry["photos"]))
    done = review_queue.attach(uid, hold_id, "listing", listing_id, source="bot")
    if not done.get("ok"):
        log.info("quiet photo hold not adopted uid=%s reason=%s", uid, done.get("reason"))
        paste_drafts.claim_photo_hold(uid, hold_id)
        if refusal is not None:
            refusal.update(done)
        return []            # photo cap / card gone: the hold stays and takes its normal course
    _quiet_photos.pop(uid, None)
    quiet_store.forget_quiet_hold(uid)
    if entry.get("timer"):
        entry["timer"].cancel()
    _start_photo_store(listing_id, done["entry_ids"])
    log.info("quiet photo hold adopted by card uid=%s listing=%s photos=%s", uid, listing_id, done["added"])
    return list(done["entry_ids"])


async def _photo_into_card_being_edited(ctx, uid, chat_id, reply_to, confirming, file_ids):
    """PHOTOFIX6 B (Khanh 29/11, "bấm Sửa = ảnh cho thẻ đang sửa"): the broker tapped Sửa on this summary card
    (listings.edit_pick is armed for it, EDIT_PICK_WINDOW_S, until Lưu / Hủy / the window ends), so a photo (or an
    album, review #1) sent now is for THIS card: it joins the quiet hold if one waits, then the whole hold is
    adopted by the card at once with "Em đã thêm N ảnh" + Bỏ ảnh vừa thêm (FIX5c).  A card at its photo cap says so
    (review #3).  False = not editing, the normal routing goes on."""
    from listings import edit_pick
    pick = edit_pick.live(ctx)
    if not pick or pick.get("listing_id") != confirming.get("listing_id"):
        return False
    await _hold_quiet_photos(uid, ctx, chat_id, list(file_ids), reply_to_message_id=reply_to,
                             photo_ack_sent=True, ack=False)
    refusal = {}
    ids = await _adopt_quiet_photos(ctx, uid, confirming["listing_id"], refusal=refusal)
    if not ids:
        # The card refused (photo cap / card gone): the photos stay in the quiet hold; say so, not silence.
        text = refusal.get("text_vi") or (
            f"Thẻ này đã đủ số ảnh tối đa rồi nên em chưa thêm ảnh vừa gửi được. "
            f"{get_pronoun(uid).capitalize()} bỏ bớt ảnh trong mini app rồi gửi lại giúp em nhé.")
        await _best_effort("photo_cap_notice", ctx.bot.send_message, chat_id, text)
        return True
    await _notify_adopted_photos(ctx, chat_id, confirming["listing_id"], ids)
    return True


async def _notify_adopted_photos(ctx, chat_id, listing_id, entry_ids):
    if not entry_ids:
        return
    markup = _unphoto_markup(ctx, listing_id, entry_ids)
    await _best_effort(
        "adopted_photos_notice", ctx.bot.send_message, chat_id,
        f"Em đã thêm {len(entry_ids)} ảnh vào thẻ này rồi nhé 📸",
        reply_markup=markup)


def _unphoto_markup(ctx, listing_id, entry_ids):
    """The "Bỏ ảnh vừa thêm" button (paste:unphoto) for photos just added to a card.
    Review #2: every notice owns ITS photos (token in the button), so 3 loose photos after Sửa give 3 buttons and
    each one drops only the photo of its own message.  PHOTOFIX7 B: every path that adds photos to a card uses it."""
    book = ctx.user_data.setdefault("adopted_photos", {})
    token = str(ctx.user_data["adopted_photo_seq"] + 1 if ctx.user_data.get("adopted_photo_seq") else 1)
    ctx.user_data["adopted_photo_seq"] = int(token)
    book[f"{listing_id}~{token}"] = list(entry_ids)
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        "Bỏ ảnh vừa thêm", callback_data=f"paste:unphoto:{listing_id}~{token}")]])


async def _undo_adopted_photos(q, ctx, uid, payload):
    """Bỏ ảnh vừa thêm: take the photos of THIS notice back off the card (payload = listing_id~token)."""
    listing_id = payload.split("~", 1)[0]
    listing = db.get_listing(listing_id)
    ids = (ctx.user_data.get("adopted_photos") or {}).pop(payload, None)
    if not listing or listing.get("broker_id") != uid or not ids:
        await q.edit_message_text(
            f"{get_pronoun(uid).capitalize()} bỏ ảnh trong mini app giúp em nhé.")
        return
    entries = listing_photos.list_entries(listing)
    for entry_id in ids:
        entries, _ = listing_photos.delete_entry(entries, entry_id)
    listing_history.update_as_broker(listing_id, photos=entries)
    await q.edit_message_text("Em đã bỏ những ảnh vừa thêm. ✓")


def _form_button(listing_id):
    from core.utils import webapp_url
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        "Mở form bổ sung", web_app=WebAppInfo(url=webapp_url(f"/listings/{listing_id}/edit")))]])


async def _web_wait_text_supplement(ctx, uid, chat_id, listing, text, reply, update=None):
    """BWFIX E (kịch bản 10, 28/11): nháp đang chờ form bổ sung, môi giới gõ chữ ("Sơn Trà, 2 phòng tắm,
    trống ngay"). Đọc chữ bằng bộ đọc trả lời thẻ sẵn có (db.understand_reply); ghi được mục nào thì báo
    và nói mục còn thiếu; không đọc được thì nhắc mở form. Mọi câu kèm nút mở form."""
    listing_id = listing["id"]
    pn = get_pronoun(uid)
    from db import listing_supplements as _sup
    from db.money import has_negative_amount
    if has_negative_amount(text):
        await reply(negative_price_text(uid), reply_markup=_form_button(listing_id))
        return
    # Form là nơi sửa chính: chữ gõ ở đây chỉ ĐIỀN mục còn trống, đọc bằng luật (không AI), không ghi đè
    # mục đã có. Nhờ vậy tin rác có SĐT/giá ("Thu mua laptop... gọi 0905...") không đổi số trên căn
    # (tests/acceptance/intake2/test_intake_matrix.py S18 t_junk).
    parsed = listing.get("parsed") or {}
    candidates = {f: v for f, v in _sup._rule_candidates(text).items() if _sup._is_missing(parsed.get(f))}
    result = {"ok": False}
    if candidates:
        try:
            result = await asyncio.to_thread(
                _sup.apply_listing_supplement, uid, listing_id, text, source="bot",
                allow_explicit_correction=False, candidates=candidates)
            result.update(intent="supplement", fields=candidates)
        except Exception:
            log.exception("web-wait supplement failed")
            result = {"ok": False}
    updated = [f for f in (result.get("updated") or []) if f] if result.get("ok") else []
    if not updated:
        await reply(f"Tin này đang chờ bổ sung trên form. Em chưa đọc ra mục nào trong câu này, "
                    f"{pn} gõ rõ hơn (vd: Sơn Trà, 2 phòng tắm, trống ngay) hoặc bấm Mở form bổ sung "
                    "bên dưới giúp em nhé.",
                    reply_markup=_form_button(listing_id))
        return
    db.reply_log.record_reply(uid, listing_id, text, intent=result.get("intent"),
                              fields=result.get("fields"))
    fresh = db.get_listing(listing_id) or listing
    done = ", ".join(listing_rules.listing_field_label(f).lower() for f in updated)
    missing = listing_rules.critical_missing_fields(fresh)
    if missing:
        rest = ", ".join(listing_rules.listing_field_label(f).lower() for f in missing)
        await reply(f"Em đã ghi: {done}. Căn còn thiếu: {rest}.", reply_markup=_form_button(listing_id))
        return
    # BWFIX3 (10b, 28/11): đủ mục bắt buộc thì đi tiếp đúng bước của chuỗi hỏi mục thiếu (_handle_answer):
    # bỏ trạng thái chờ form và lưu qua _try_final_submit (môi giới đã bấm lưu tin trước đó). Trước đây
    # bot nói "Đã đủ các mục bắt buộc" mà căn vẫn nháp vì không ai gọi bước lưu cuối.
    await reply(f"Em đã ghi: {done}.")
    ctx.user_data.pop("awaiting", None)
    ctx.user_data.pop("optional_followup", None)
    if update is not None:
        await _try_final_submit(update, ctx, uid, listing_id, chat_id, pn,
                                via_callback=not getattr(update, "message", None))


def negative_price_text(uid):
    return (f"Em không nhận giá âm ạ. {get_pronoun(uid).capitalize()} gõ lại giá thuê "
            "mỗi tháng giúp em nhé (VD: 13tr).")


async def handle_summary_card_supplement(update, ctx, listing_id, text):
    """Apply a swipe-replied supplement and render that listing's card."""
    uid = update.effective_user.id
    result = await asyncio.to_thread(
        db.understand_reply, uid, listing_id, text, source="bot", reply_to="card")
    if not result.get("ok"):
        return False
    if result.get("kind") == "negative_price":
        await update.message.reply_text(negative_price_text(uid))
        return True
    if result.get("intent") in ("renter_request", "new_listing"):
        return True
    db.reply_log.record_reply(
        uid, listing_id, text, intent=result.get("intent"),
        fields=result.get("fields"))
    await natural_delay(update)
    await _send_supplement_result(
        ctx, uid, update.message.chat.id, listing_id, result)
    return True


def _keep_paste_buffer(uid, buf, *, reply_to_message_id=None,
                       processing_failed=False):
    """Persist a non-listing collection buffer in the domain store.

    V5d: a post the broker already holds is not a new post, so it is checked here, before the
    5-post cap can park it; every path that keeps a buffer goes through this function. The
    second value is ALREADY_HELD then (the notice says "đang giữ rồi")."""
    photos = list(buf.get("photos") or [])
    same = _held_same_post(uid, buf)
    if same:
        return same, ALREADY_HELD
    return db.keep_buffer(
        uid, buf.get("chat_id") or uid, buf.get("texts") or [], photos,
        forward_source=buf.get("forward_source"),
        forward_origin_key=buf.get("forward_origin_key"),
        guided=buf.get("guided", False),
        reply_to_message_id=reply_to_message_id,
        return_dropped_row=True,
        processing_failed=processing_failed)


def _cap_labels(row, broker_id):
    new = (paste_drafts.photo_target_label(row) if (row.get("raw_text") or "").strip() else "") or "ảnh vừa gửi"
    oldest = paste_drafts.oldest_kept(broker_id)
    old = (paste_drafts.photo_target_label(oldest) if oldest and (oldest.get("raw_text") or "").strip() else "") \
        or "bài gửi trước đó"
    return new, old


def _cap_question(row, broker_id):
    """V5c (Khanh 17/11, chữ A): at five kept posts the 6th is parked and the broker is asked."""
    return review_queue.cap_question_text(row, broker_id)  # CANXEM2: one text for the bot and the web


def _record_cap_message(row, chat_id, message_id, text):
    """CANXEM2: remember which bot message carries the question so the web answer can close it."""
    if row and paste_drafts.is_cap_pending(row):
        try:
            paste_drafts.record_cap_message(row["id"], chat_id, message_id, text)
        except Exception:
            log.debug("cap message not recorded", exc_info=True)


def _cap_markup(row):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Bỏ bài cũ, giữ bài mới", callback_data=f"paste:capyes:{row['id']}")],
        [InlineKeyboardButton("Giữ như cũ, không lưu bài mới", callback_data=f"paste:capno:{row['id']}")]])


ALREADY_HELD = "already_held"


def _buf_from_bridge(buf):
    return bool(buf) and (buf.get("forward_source") in ("Zalo", "WhatsApp"))


def _photo_goes_to_this_post(broker_id, row):
    """Review 29/11 #4: would a loose photo sent now go straight to this kept post (rule A)?"""
    try:
        route = paste_drafts.route_photo(broker_id, ["x"], "")
    except Exception:
        return False
    return route.get("kind") == "attach_recent" and (route.get("row") or {}).get("id") == (row or {}).get("id")


def _kept_notice(row, *, dropped=False, broker_id=None, bridge=False):
    if row and dropped == ALREADY_HELD:
        return _already_held_notice(row, broker_id)
    if row and paste_drafts.is_cap_pending(row):
        return _cap_question(row, broker_id)
    if row and (row.get("raw_text") or "").strip() and row.get("photo_file_ids"):
        # FIX3 (28/11): the post already has its photos; do not ask for "ít nhất 1 ảnh".
        pn = get_pronoun(broker_id)
        label = paste_drafts.photo_target_label(row)
        text = (f"Em đã giữ bài của {pn} rồi 📝 ({label}, {len(row['photo_file_ids'])} ảnh). "
                f"Bài được giữ trong 5 ngày. Nếu không đăng nữa {pn} bấm Hủy bài này nhé.")
    elif row and not (row.get("raw_text") or "").strip():
        text = (f"Em đã nhận ảnh rồi 📝 {get_pronoun(broker_id).capitalize()} gửi giúp em text mô tả căn này, "
                "em sẽ ghép vào và lưu tin ngay. Bài được giữ trong 5 ngày. "
                f"Nếu không đăng nữa {get_pronoun(broker_id)} bấm Hủy bài này nhé.")
    else:
        # Name the kept post (owner popup 06/11), e.g. "ảnh của căn 3PN · ... · 18tr".
        label = paste_drafts.photo_target_label(row) if row else ""
        target = (("" if label.lower().startswith("căn") else "căn ") + label
                  if label else "căn này")
        if bridge:
            pn = get_pronoun(broker_id)
            # PHOTOMERGE 28/11: a late photo is only asked about when this is the ONE
            # text post waiting in its channel (BRIDGEFIX3 section 5); say so truthfully.
            waiting = len(bridge_waiting_posts(
                broker_id, review_queue.channel_of_source((row or {}).get("forward_source"))))
            later = (f"ảnh gửi sau em sẽ hỏi {pn} ghép" if waiting <= 1 else
                     f"{pn} đang có {waiting} bài chờ ảnh nên ảnh gửi sau em sẽ hỏi {pn} "
                     f"ghép vào bài nào")   # TODO-DUYET (BRIDGETEXT C1)
            text = (f"Em đã giữ bài của {pn} rồi 📝 {pn.capitalize()} gửi giúp em ít nhất 1 "
                    f"ảnh của {target}: ảnh tới trong 10 phút em tự ghép vào bài này; "
                    f"{later}, bài được giữ trong 5 ngày. "
                    f"Nếu không đăng nữa {pn} bấm Hủy bài này nhé.")
        elif (broker_id is not None and (waiting := len(paste_drafts.waiting_photo_posts(broker_id))) >= 2
                and not _photo_goes_to_this_post(broker_id, row)):
            # PHOTOFIX6 (review 29/11 #4): with 2+ posts waiting "em sẽ ghép vào" is only true when rule A applies
            # (this post is the newest waiting one, pasted within 10 minutes, the others older); otherwise say what
            # really happens, and keep the post's name as the old sentence did.
            text = _photo_hold_text(broker_id, "waiting_many", waiting=waiting, target=target)
        else:
            text = (f"Em đã giữ bài của {get_pronoun(broker_id)} rồi 📝 {get_pronoun(broker_id).capitalize()} gửi giúp em ít nhất 1 "
                    f"ảnh của {target}, em sẽ ghép vào và lưu tin ngay. Bài được "
                    f"giữ trong 5 ngày. Nếu không đăng nữa {get_pronoun(broker_id)} bấm Hủy bài này nhé.")
    notice = listing_rules.price_read_warning(
        (row or {}).get("raw_text") or "")
    if notice:
        text += "\n" + notice
    return text


def _norm_post_text(text):
    return re.sub(r"[\W_]+", " ", (text or "").lower()).strip()


_SAME_POST_KEYS = ("price_vnd", "bedrooms", "primary_phone", "district", "ward",
                   "street", "building_name", "floor_number", "unit_number")


def _post_identity(text):
    """Các thông tin định danh một căn trong bài dán (giá, PN, SĐT, vị trí, tầng/số căn).
    Sửa vài chữ không đổi chúng; khác tầng/giá/SĐT thì là bài khác."""
    fields = listing_parser.stated_fields(listing_parser.parse_listing(text or ""))
    return tuple(fields.get(k) for k in _SAME_POST_KEYS)


def _held_same_post(uid, buf):
    """Bài đang giữ của môi giới là CÙNG bài với buffer chữ-không-ảnh này: chữ chuẩn hoá giống hệt,
    hoặc (V5b 17/11) sửa vài chữ nhưng giá/PN/SĐT/vị trí/tầng đọc ra y nhau."""
    if buf.get("photos"):
        return None
    joined = " ".join(t for t in (buf.get("texts") or []) if t)
    mine = _norm_post_text(joined)
    if not mine:
        return None
    mine_id = None
    for row in db.list_paste_drafts(uid):
        if row.get("photo_file_ids"):
            continue
        if _norm_post_text(row.get("raw_text")) == mine:
            return row
        if mine_id is None:
            mine_id = _post_identity(joined)
        theirs = _post_identity(row.get("raw_text"))
        if mine_id[0] is not None and mine_id == theirs:
            return row
    return None


def _already_held_notice(row, broker_id):
    label = paste_drafts.photo_target_label(row) or "bài này"
    pn = get_pronoun(broker_id)
    return (f"Bài này em đang giữ rồi: {label}. "
            f"{pn.capitalize()} gửi ảnh là em lưu nhé.")


async def _ask_cap(ctx, chat_id, row, uid, *, reply_to_message_id=None):
    """V5c: the one place that asks the 5-post-cap question for paths that have no receipt to edit."""
    kwargs = {"reply_markup": _cap_markup(row)}
    if reply_to_message_id:
        kwargs.update(_quote_kwargs(reply_to_message_id, ctx.bot.send_message))
    text = _cap_question(row, uid)
    sent = await ctx.bot.send_message(chat_id, text, **kwargs)
    _record_cap_message(row, chat_id, getattr(sent, "message_id", None), text)


async def _tell_guided_kept(ctx, chat_id, row, uid):
    if row and paste_drafts.is_cap_pending(row):
        await _ask_cap(ctx, chat_id, row, uid)
    else:
        await ctx.bot.send_message(
            chat_id, "Em đã giữ phần tin đang nhập thành nháp rồi nhé ✓")


def _kept_markup(row, merge_photo_id=None):
    if paste_drafts.is_cap_pending(row):
        return _cap_markup(row)
    rows = [[InlineKeyboardButton(
        "Hủy bài này", callback_data=f"paste:cancel:{row['id']}")]]
    if merge_photo_id:
        rows.insert(0, [InlineKeyboardButton(
            "Ghép với ảnh đã gửi",
            callback_data=f"paste:merge:{row['id']}:{merge_photo_id}")])
    return InlineKeyboardMarkup(rows)


async def _deliver_kept_notice(uid, buf, ctx, row, text, *, reply_to_message_id=None,
                               merge_photo_id=None):
    """V4: the kept-post notice EDITS the "Em nhận bài..." receipt; a new message only if the edit fails.
    Every place that tells a broker "em đã giữ bài" goes through here (staging 17/11: the
    _flush_after_inner path sent a second message)."""
    kwargs = {"reply_markup": _kept_markup(row, merge_photo_id)}
    receipt_message_id = buf.get("receipt_message_id")
    if receipt_message_id:
        try:
            await ctx.bot.edit_message_text(
                text, chat_id=buf.get("chat_id") or uid,
                message_id=receipt_message_id, **kwargs)
            _record_cap_message(row, buf.get("chat_id") or uid, receipt_message_id, text)
            await _send_pending_reask(ctx, buf.get("chat_id") or uid)
            return
        except Exception:
            log.warning("kept-post receipt edit failed", exc_info=True)
    if reply_to_message_id:
        kwargs.update(_quote_kwargs(reply_to_message_id, ctx.bot.send_message))
    sent = await ctx.bot.send_message(buf.get("chat_id") or uid, text, **kwargs)
    _record_cap_message(row, buf.get("chat_id") or uid, getattr(sent, "message_id", None), text)
    await _send_pending_reask(ctx, buf.get("chat_id") or uid)


async def _keep_and_tell(uid, buf, ctx, *, reply_to_message_id=None,
                         merge_photo_id=None):
    # Quote the broker's own post (owner popup 06/11): with two posts in a row
    # the notice must point at the one being kept.
    reply_to_message_id = reply_to_message_id or buf.get("reply_to_message_id")
    # V5 (17/11): dán lại đúng bài đang giữ -> báo "đang giữ rồi", không tạo bài thứ hai.
    row, dropped = _keep_paste_buffer(
        uid, buf, reply_to_message_id=reply_to_message_id)
    text = _kept_notice(row, dropped=dropped, broker_id=uid, bridge=_buf_from_bridge(buf)) if row else ""
    if row:
        await _deliver_kept_notice(uid, buf, ctx, row, text,
                                   reply_to_message_id=reply_to_message_id,
                                   merge_photo_id=merge_photo_id)
    return row


async def _complete_kept_photo(uid, row, photo_file_ids, ctx, *,
                               photo_ack_sent=False, before_summary=None):
    """Run the normal listing path for one broker-owned kept post."""
    refusal = listing_rules.listing_rate_limit_attempt(
        uid, source="bot", album_key=row.get("id"), subject="Ảnh")
    if refusal:
        if not refusal.get("already_recorded"):
            await ctx.bot.send_message(row["chat_id"], refusal["text_vi"])
        return False
    durable_duplicate = row.get("duplicate_of")
    cached_duplicate = (ctx.user_data.get("paste_duplicate_links") or {}).get(
        row["id"])
    duplicate_of = (cached_duplicate
                    if cached_duplicate == durable_duplicate
                    else durable_duplicate)
    # FIX3 (28/11): the late photos join the photos the post already has (album kept at
    # the cap), deduplicated, in order, within the per-listing photo cap.
    from media.photo_rules import MAX_PHOTOS
    photos = list(dict.fromkeys(
        [p for p in list(row.get("photo_file_ids") or []) + list(photo_file_ids or []) if p]))
    buf = {"texts": [row["raw_text"]], "photos": photos[:MAX_PHOTOS],
           "deadline": row.get("created_at") or 0, "chat_id": row["chat_id"],
           "forward_source": row.get("forward_source"),
           "paste_draft_id": row["id"],
           "duplicate_of": duplicate_of,
           "photo_ack_sent": photo_ack_sent}
    listing_id = await _process_buffer(
        uid, buf, ctx, reply_to_message_id=row.get("reply_to_message_id"),
        before_summary=before_summary)
    if listing_id:
        (ctx.user_data.get("paste_duplicate_links") or {}).pop(row["id"], None)
        _retarget_materialized_album(uid, row["id"], listing_id)
    return listing_id


async def complete_photo_first_text(uid, row, text, ctx, *,
                                    reply_to_message_id=None,
                                    forward_text=False):
    """Complete a durable photo-first draft when its description arrives."""
    refusal = listing_rules.listing_rate_limit_attempt(
        uid, source="bot", album_key=row.get("id"), subject="Tin này")
    if refusal:
        if not refusal.get("already_recorded"):
            await ctx.bot.send_message(row["chat_id"], refusal["text_vi"])
        return False
    buf = {"texts": [text], "photos": list(row.get("photo_file_ids") or []),
           "deadline": row.get("created_at") or 0, "chat_id": row["chat_id"],
           "forward_source": row.get("forward_source"),
           "paste_draft_id": row["id"],
           "strict_photo_relevance": bool(row.get("forward_source") and not forward_text)}
    listing_id = await _process_buffer(
        uid, buf, ctx, check_rental_relevance=True,
        reply_to_message_id=reply_to_message_id)
    if listing_id:
        _retarget_materialized_album(uid, row["id"], listing_id)
    return listing_id


async def ask_old_photo_first_merge(uid, photo_row, text, ctx, *, chat_id,
                                    reply_to_message_id=None):
    """Keep new text separately and ask before using an old photo-first post."""
    text_row, _dropped = _keep_paste_buffer(
        uid, {"texts": [text], "photos": [], "chat_id": chat_id},
        reply_to_message_id=reply_to_message_id)
    if not text_row:
        return None
    if paste_drafts.is_cap_pending(text_row):
        await _ask_cap(ctx, chat_id, text_row, uid, reply_to_message_id=reply_to_message_id)
        return None
    created_at = photo_row.get("created_at") or 0
    hhmm = db.vntime.fmt(created_at, "%H:%M")
    when = f"lúc {hhmm}"
    if db.vntime.fmt(created_at, "%d/%m/%Y") != db.vntime.fmt(
            time.time(), "%d/%m/%Y"):
        when += " ngày " + db.vntime.fmt(created_at, "%d/%m")
    pn = get_pronoun(uid)
    markup = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            "Ghép", callback_data=(
                f"paste:merge:{text_row['id']}:{photo_row['id']}")),
        InlineKeyboardButton(
            "Không", callback_data=(
                f"paste:nomerge:{text_row['id']}:{photo_row['id']}")),
    ]])
    await ctx.bot.send_message(
        chat_id, f"Ghép với ảnh {pn} gửi {when}?", reply_markup=markup,
        **_quote_kwargs(reply_to_message_id, ctx.bot.send_message))
    return text_row


def _stray_entries(ctx):
    """Return per-listing stray questions, migrating the legacy latest entry."""
    entries = ctx.user_data.get("stray_photos")
    if not isinstance(entries, dict):
        entries = {}
    latest = ctx.user_data.get("stray_photo")
    if latest and latest.get("listing_id") is not None:
        listing_id = latest["listing_id"]
        if not any(str(key) == str(listing_id) for key in entries):
            entries[listing_id] = latest
    if entries:
        ctx.user_data["stray_photos"] = entries
    return entries


def _stray_for_listing(ctx, listing_id):
    for key, entry in _stray_entries(ctx).items():
        if str(key) == str(listing_id):
            return entry
    return None


def _store_stray(ctx, listing_id, file_ids, *, caption, chat_id, uid=None, forward_source=""):
    """Append to one listing's question, or create a new latest question.

    CANXEM 08/11: the question also lives in ``paste_photo_holds`` (5 days, shown on the
    Cần xem screen, survives a restart). That row decides whether the question is new; the
    copy in ``ctx.user_data`` is kept for the in-chat flow.
    """
    entries = _stray_entries(ctx)
    existing = _stray_for_listing(ctx, listing_id)
    hold, db_created = None, None
    if uid is not None:
        hold, db_created = paste_drafts.store_stray_photos(
            uid, listing_id, list(file_ids), caption=caption or "", chat_id=chat_id,
            forward_source=forward_source)
    created_now = (not existing) if db_created is None else db_created
    if existing and not created_now:
        existing.setdefault("file_ids", [existing.get("file_id")])
        existing["file_ids"].extend(file_ids)
        if caption:
            previous = existing.get("caption") or ""
            existing["caption"] = (f"{previous}\n{caption}"
                                   if previous else caption)
        if hold:
            existing["hold_id"] = hold["id"]
        return existing, False
    if existing:
        entries.pop(next(k for k, v in entries.items() if v is existing), None)
    file_ids = list(file_ids)
    entry = {
        "file_id": file_ids[0], "file_ids": file_ids, "caption": caption,
        "listing_id": listing_id, "chat_id": chat_id,
    }
    if hold:
        entry["hold_id"] = hold["id"]
        if not created_now:   # the question was already asked; this chat just lost its copy
            entry["file_ids"] = list(hold["photo_file_ids"])
    entries[listing_id] = entry
    ctx.user_data["stray_photos"] = entries
    ctx.user_data["stray_photo"] = entry
    return entry, created_now


def _extend_stray(ctx, uid, listing_id, file_ids):
    """Add late photos to a loose-photo question (row first, then the chat copy)."""
    file_ids = list(file_ids)
    stray = _stray_for_listing(ctx, listing_id)
    on_row = paste_drafts.add_photos_to_stray(uid, listing_id, file_ids) is not None
    if stray:
        stray.setdefault("file_ids", [stray.get("file_id")])
        stray["file_ids"].extend(file_ids)
    return bool(stray) or on_row


def _take_stray(ctx, listing_id=None):
    """Consume only the selected question; a missing id means legacy latest."""
    entries = _stray_entries(ctx)
    selected = None
    selected_key = None
    if listing_id is None:
        selected = ctx.user_data.get("stray_photo")
        if selected:
            for key, entry in entries.items():
                if entry is selected:
                    selected_key = key
                    break
            if selected_key is None:
                wanted = selected.get("listing_id")
                for key in entries:
                    if str(key) == str(wanted):
                        selected_key = key
                        break
    else:
        for key, entry in entries.items():
            if str(key) == str(listing_id):
                selected_key, selected = key, entry
                break
    if selected is None or selected_key is None:
        return None
    entries.pop(selected_key, None)
    if entries:
        ctx.user_data["stray_photos"] = entries
        ctx.user_data["stray_photo"] = next(reversed(entries.values()))
    else:
        ctx.user_data.pop("stray_photos", None)
        ctx.user_data.pop("stray_photo", None)
    return selected


# CANXEM2: counted by the same groups as the Cần xem screen (review_queue.GROUPS), "Ảnh lạc" is two groups.
_CANCELLABLE_HELD_GROUPS = ("hold", "photohold", "straypick", "strayattach")


def _held_group_names():
    return {g: review_queue.GROUP_NAMES[g][0].lower() + review_queue.GROUP_NAMES[g][1:]
            for g in _CANCELLABLE_HELD_GROUPS}


def _cancellable_held(uid, group=None):
    """Tin chờ có thể hủy hàng loạt: bài/ảnh đang giữ, ảnh chờ chọn bài, ảnh thêm cho căn đã lưu. Không gồm
    căn nháp đã lưu, câu hỏi tin trùng và câu hỏi 5 bài (các loại đó có đường xử lý riêng)."""
    return [i for i in review_queue.list_items(uid)
            if i.get("group") in _CANCELLABLE_HELD_GROUPS and (group is None or i.get("group") == group)]


async def offer_cancel_all_held(ctx, uid, chat_id):
    """Sau /huy: còn tin chờ thì hiện số + nút hủy tất cả (có hỏi lại trước khi xoá)."""
    held = _cancellable_held(uid)
    n = len(held)
    if not n or chat_id is None:
        return 0
    names = _held_group_names()
    parts = [f"{sum(1 for i in held if i.get('group') == k)} {name}"
             for k, name in names.items() if any(i.get("group") == k for i in held)]
    rows = []
    if len(parts) > 1:  # quick action per reason (Khanh 17/11)
        for k, name in names.items():
            c = sum(1 for i in held if i.get("group") == k)
            if c:
                rows.append([InlineKeyboardButton(f"Hủy {c} {name}", callback_data=f"paste:cancelkind:{k}")])
    rows.append([InlineKeyboardButton(f"Hủy tất cả {n} tin", callback_data=f"paste:cancelall:{n}")])
    await ctx.bot.send_message(
        chat_id,
        f"📥 Còn {n} tin chờ em đang giữ: " + ", ".join(parts) + ".",
        reply_markup=InlineKeyboardMarkup(rows))
    return n


def _cancel_question(uid):
    return (f"{get_pronoun(uid).capitalize()} chắc muốn bỏ bài đang giữ này không ạ? "
            "Em xóa luôn, không lấy lại được.")


async def kept_paste_callback(update, ctx):
    """Handle durable kept-post choice/cancel callbacks by id and owner."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    action, payload = q.data[len("paste:"):].split(":", 1)
    if action in ("curyes", "curno"):
        listing_id, marker, hold_tail = payload.partition(":ph:")
        hold_id = "ph:" + hold_tail if marker else ""
        if action == "curyes":
            await _attach_held_to_listing(q, uid, listing_id, hold_id, approved=True)
            return
        if hold_id and db.take_held_photos(uid, hold_id):
            await q.edit_message_text("Em đã bỏ ảnh này.")
        else:
            await q.edit_message_text(_photo_hold_gone_text(uid, hold_id))
        return
    if action == "photoback":
        await _photos_back_to_old_post(q, ctx, uid, payload)
        return
    if action in ("conflict-change", "conflict-keep"):
        changed = action == "conflict-change"
        result = db.resolve_supplement_conflict(
            uid, payload, change=changed, source="bot")
        if not result.get("ok"):
            await q.edit_message_text("Câu hỏi này đã hết hạn hoặc đã được trả lời rồi ạ.")
            return
        listing_id = result["listing_id"]
        db.reply_log.attach_button(
            uid, listing_id, "Đổi" if changed else "Giữ")
        listing = db.get_listing(listing_id)
        if not listing:
            await q.edit_message_text("Tin này không còn nữa.")
            return
        phone_note, fwd_source = _card_notes(ctx, listing_id)
        text, markup = _confirm_summary(
            listing, get_pronoun(uid), phone_note, fwd_source, hl_stage=False)
        label = listing_rules.listing_field_label(result["field"]).lower()
        prefix = (f"Em đã đổi {label} rồi nhé ✓" if changed
                  else f"Em giữ nguyên {label} trên thẻ nhé ✓")
        await q.edit_message_text(prefix + "\n\n" + text, reply_markup=markup)
        _remember_summary_card(uid, q.message.chat_id, listing_id, q.message)
        return
    if action == "pg":
        hold_id, _, offset = payload.rpartition(":")
        entry = _CHOICE_PAGES.get(hold_id)
        if not entry:
            # PRODFIX K4: after a restart the page lives only in the DB, next
            # to the still-held photos; rebuild it from there.
            try:
                entry = paste_drafts.hold_choice(uid, hold_id)
            except Exception:
                log.warning("photo choice page not readable", exc_info=True)
        if not entry:
            await q.edit_message_text(
                "Danh sách này đã cũ rồi ạ, gửi lại ảnh giúp em nhé.")
            return
        buttons, _ = _choice_window(entry, int(offset) if offset.isdigit() else 0)
        await q.edit_message_reply_markup(
            reply_markup=InlineKeyboardMarkup(buttons))
        return
    if action == "list":
        listing_id, marker, hold_tail = payload.partition(":ph:")
        hold_id = "ph:" + hold_tail if marker else ""
        await _attach_held_to_listing(q, uid, listing_id, hold_id)
        return
    if action == "notthis":
        await _undo_recent_attach(q, ctx, uid, payload)
        return
    if action == "unphoto":
        await _undo_adopted_photos(q, ctx, uid, payload)
        return
    if action in ("capyes", "capno"):
        accept = action == "capyes"
        done = paste_drafts.resolve_cap_pending(uid, payload, accept)
        if not done:
            await q.edit_message_text("Câu hỏi này đã hết hạn hoặc đã được trả lời rồi ạ.")
            return
        here = (getattr(q.message, "chat_id", None) or uid, getattr(q.message, "message_id", None))
        await close_duplicate_messages(
            ctx.bot, done.get("messages"),
            review_queue.CAP_CLOSED_YES if accept else review_queue.CAP_CLOSED_NO, skip=here)
        pn = get_pronoun(uid)
        held_dup = (ctx.user_data.get("cap_duplicate") or {}).pop(payload, None)
        if not accept:
            new = _cap_labels(done["refused"], uid)[0]
            await q.edit_message_text(
                f"Dạ, em giữ nguyên {paste_drafts.PASTE_DRAFT_MAX} bài cũ và chưa lưu bài mới ({new}). "
                f"{pn.capitalize()} gửi ảnh cho một bài đang chờ, hoặc bấm Hủy bài này ở bài không cần nữa, "
                "rồi dán lại bài mới cho em nhé.")
            return
        row, dropped = done["row"], done["dropped"]
        old = (paste_drafts.photo_target_label(dropped) if dropped and (dropped.get("raw_text") or "").strip()
               else "") or "bài gửi trước đó"
        head = f"Em đã bỏ bài cũ ({old}) và giữ bài mới"
        if held_dup and held_dup.get("duplicate"):
            # FIX3 (28/11): the kept post is a duplicate: say what was kept, then ask the
            # same-post / duplicate question it skipped while parked (not "gửi ít nhất 1 ảnh").
            label = _cap_labels(row, uid)[0]
            n = len(row.get("photo_file_ids") or [])
            await q.edit_message_text(
                f"{head}: {label}" + (f" ({n} ảnh)" if n else "") + " ✓")
            await _ask_held_duplicate(
                ctx, uid, row.get("chat_id") or uid, row, held_dup["duplicate"],
                forward_source=held_dup.get("forward_source") or "",
                had_photos=bool(held_dup.get("had_photos")))
            return
        text = _kept_notice(row, broker_id=uid)
        if (row.get("raw_text") or "").strip() and not row.get("photo_file_ids"):
            label = _cap_labels(row, uid)[0]
            text = (f"{head}: {label} 📝 {pn.capitalize()} gửi giúp em ít nhất 1 ảnh của căn này, "
                    "em sẽ ghép vào và lưu tin ngay. Bài được giữ trong 5 ngày. "
                    f"Nếu không đăng nữa {pn} bấm Hủy bài này nhé.")
        else:
            text = head + " ✓\n" + text
        await q.edit_message_text(text, reply_markup=_kept_markup(row))
        return
    if action == "cancel":
        # TTL5: the button only asks; nothing is deleted until "Có, bỏ" (same rule as the
        # mini app, which asks through PF.confirm).
        if not paste_drafts.get_paste_draft(payload, broker_id=uid):
            await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.")
            return
        ctx.user_data.setdefault("_cancel_kb", {})[payload] = getattr(q.message, "reply_markup", None)
        base = getattr(q.message, "text", None) or ""
        await q.edit_message_text(
            base + "\n\n" + _cancel_question(uid),
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("Có, bỏ", callback_data=f"paste:cancelyes:{payload}"),
                InlineKeyboardButton("Giữ lại", callback_data=f"paste:cancelno:{payload}")]]))
        return
    if action == "cancelyes":
        ctx.user_data.get("_cancel_kb", {}).pop(payload, None)
        done = review_queue.cancel(uid, "hold", payload, source="bot")
        # 17/11: ask Telegram to drop the keyboard explicitly - a finished question keeps no button.
        await q.edit_message_text(
            "Đã hủy bài này rồi nhé." if done.get("ok")
            else "Bài này đã hết hạn hoặc đã được xử lý.",
            reply_markup=InlineKeyboardMarkup([]))
        return
    if action in ("rentdrop", "rentkeep"):
        # FIX3 (28/11): answer to "Bài … đang chờ ảnh, chưa thành căn. Anh bỏ bài này nhé?"
        # (listings/feat_rented_msg.compose_draft). The question already asked, so one tap drops it.
        row = paste_drafts.get_paste_draft(payload, broker_id=uid)
        if not row:
            await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.",
                                      reply_markup=InlineKeyboardMarkup([]))
            return
        from listings.feat_rented_msg import draft_label
        label = draft_label(row)
        if action == "rentkeep":
            await q.edit_message_text(
                f"Em sẽ tiếp tục giữ tin {label} để chờ bổ sung ảnh.", reply_markup=InlineKeyboardMarkup([]))
            return
        done = review_queue.cancel(uid, "hold", payload, source="bot")
        await q.edit_message_text(
            f"Đã bỏ bài {label} rồi nhé." if done.get("ok")
            else "Bài này đã hết hạn hoặc đã được xử lý.",
            reply_markup=InlineKeyboardMarkup([]))
        return
    if action == "cancelno":
        row = paste_drafts.get_paste_draft(payload, broker_id=uid)
        if not row:
            await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.")
            return
        saved = ctx.user_data.get("_cancel_kb", {}).pop(payload, None)
        text = getattr(q.message, "text", None) or ""
        marker = "\n\n" + _cancel_question(uid)
        if text.endswith(marker):
            text = text[:-len(marker)]
        await q.edit_message_text(text, reply_markup=saved or _kept_markup(row))
        return
    if action == "cancelall":
        # V8 (đi thử 16/11): chỉ hỏi; chưa xoá gì cho tới khi bấm "Có, hủy".
        n = len(_cancellable_held(uid))
        if not n:
            await q.edit_message_text("Không còn tin chờ nào để hủy ạ.")
            return
        question_key = "all"  # newest /huy question of this person wins
        ctx.user_data.setdefault("_cancel_held_questions", {})[question_key] = [
            (item["kind"], item["id"]) for item in _cancellable_held(uid)]
        await q.edit_message_text(
            f"{get_pronoun(uid).capitalize()} chắc muốn hủy {n} tin chờ không ạ? "
            "Em xóa luôn, không lấy lại được. Căn nháp đã lưu thì em không đụng tới.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(f"Có, hủy {n} tin", callback_data=f"paste:cancelallyes:{n}"),
                InlineKeyboardButton("Giữ lại", callback_data="paste:cancelallno:0")]]))
        return
    if action in ("cancelkind", "cancelkindyes") and payload in _CANCELLABLE_HELD_GROUPS:
        names = _held_group_names()
        items = _cancellable_held(uid, payload)
        if not items:
            await q.edit_message_text("Không còn tin nào trong nhóm này.")
            return
        if action == "cancelkind":
            question_key = payload
            ctx.user_data.setdefault("_cancel_held_questions", {})[question_key] = [
                (item["kind"], item["id"]) for item in items]
            await q.edit_message_text(
                f"{get_pronoun(uid).capitalize()} chắc muốn hủy {len(items)} {names[payload]} không ạ? "
                "Em xóa luôn, không lấy lại được.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton(f"Có, hủy {len(items)}", callback_data=f"paste:cancelkindyes:{payload}"),
                    InlineKeyboardButton("Giữ lại", callback_data="paste:cancelallno:0")]]))
            return
        question_key = payload
        snapshot = ctx.user_data.get("_cancel_held_questions", {}).pop(question_key, None)
        if snapshot is None:
            await q.edit_message_text(
                f"Câu hỏi này đã cũ hoặc đã xử lý rồi ạ. {get_pronoun(uid).capitalize()} gõ /huy để xem lại các tin chờ nhé.")
            return
        done = sum(1 for kind, item_id in snapshot
                   if review_queue.cancel(uid, kind, item_id, source="bot").get("ok"))
        await q.edit_message_text(f"Em đã hủy {done} {names[payload]} rồi nhé.")
        return
    if action == "cancelallyes":
        question_key = "all"  # newest /huy question of this person wins
        snapshot = ctx.user_data.get("_cancel_held_questions", {}).pop(question_key, None)
        if snapshot is None:
            await q.edit_message_text(
                f"Câu hỏi này đã cũ hoặc đã xử lý rồi ạ. {get_pronoun(uid).capitalize()} gõ /huy để xem lại các tin chờ nhé.")
            return
        done = 0
        for kind, item_id in snapshot:
            if review_queue.cancel(uid, kind, item_id, source="bot").get("ok"):
                done += 1
        await q.edit_message_text(
            f"Em đã hủy {done} tin chờ rồi nhé." if done
            else "Không còn tin chờ nào để hủy ạ.")
        return
    if action == "cancelallno":
        ctx.user_data.pop("_cancel_held_questions", None)
        await q.edit_message_text("Em sẽ giữ nguyên các tin đang chờ.")
        return
    if action == "dropph":
        # PHOTOFIX6 D: "Bỏ ảnh này": delete the held photos of this question, create nothing.
        claimed = paste_drafts.claim_photo_hold(uid, payload)
        pending = ctx.user_data.get("photo_ask")
        if pending and pending.get("hold_id") == payload:
            ctx.user_data.pop("photo_ask", None)
        if not claimed:
            await q.edit_message_text(_photo_hold_gone_text(uid, payload))
            return
        log.info("photo hold dropped by broker uid=%s photos=%s", uid, len(claimed.get("photo_file_ids") or []))
        await q.edit_message_text(_photo_hold_text(uid, "dropped", n=len(claimed.get("photo_file_ids") or [])))
        return
    if action == "new":
        made = review_queue.make_new(
            uid, payload, source="bot", chat_id=q.message.chat_id)
        if not made.get("ok"):
            await q.edit_message_text(
                _photo_hold_gone_text(uid, payload) if payload.startswith("ph:")
                else "Bài này đã hết hạn hoặc đã được xử lý.")
            return
        row = made["row"]
        await q.edit_message_text(_kept_notice(row, broker_id=uid),
                                  reply_markup=_kept_markup(row))
        return
    if action == "nofix":
        fixes = ctx.user_data.get("renter_fixes") or {}
        if fixes.pop(payload, None) is None:
            await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.")
            return
        await q.edit_message_text(NOT_A_FIX_TEXT)
        return
    if action == "fix":
        fixes = ctx.user_data.get("renter_fixes") or {}
        pending = fixes.pop(payload, None)
        confirming = ctx.user_data.get(_cc.CK()) or {}
        if not pending:
            await q.edit_message_text(
                "Bài này đã hết hạn hoặc đã được xử lý.")
            return
        listing_id = pending.get("listing_id")
        if listing_id:
            if (confirming.get("listing_id") != listing_id
                    or not db.get_listing(listing_id)):
                await q.edit_message_text(
                    "Bài này đã hết hạn hoặc đã được xử lý.")
                return
            await _continue_confirm_correction(
                update, ctx, confirming, pending["text"], q.message.chat_id,
                force_correction=True)
            return
        buf = _buffers.get(uid)
        if (not buf or id(buf) != pending.get("buffer_marker")):
            await q.edit_message_text(
                "Bài này đã hết hạn hoặc đã được xử lý.")
            return
        buf.setdefault("texts", []).append(pending["text"])
        buf["check_rental_relevance"] = False
        buf["deadline"] = time.time() + COLLECT_WINDOW  # ui-timer
        _wake_flush(uid, ctx, buf)
        await q.edit_message_text("Em đã ghép nội dung chỉnh sửa vào tin đang tiếp nhận. ✓")
        return
    if action == "cur":
        listing_id, marker, hold_tail = payload.partition(":ph:")
        hold_id = "ph:" + hold_tail if marker else payload
        if not marker:
            listing_id = (ctx.user_data.get(_cc.CK()) or {}).get(
                "listing_id")
        current_listing_id = (ctx.user_data.get(_cc.CK()) or {}).get(
            "listing_id")
        if current_listing_id != listing_id:
            # PHOTOBTN 30/11: the waiting card was saved or replaced since, but the photo still waits in the
            # hold: the button does its own job (add to that listing), same as the "list" button.
            # Khanh 01/12 (spec mục 6): a late tap on a card that is no longer waiting asks Có/Không first; the
            # answer is the same with or without the session remembering the question.
            if marker:
                await _ask_late_cur_yes_no(q, ctx, uid, listing_id, hold_id)
                return
            await q.edit_message_text(
                "Bài này đã hết hạn hoặc đã được xử lý.")
            return
        listing = db.get_listing(listing_id)
        if not listing or listing.get("broker_id") != uid:
            await q.edit_message_text(
                "Bài này đã hết hạn hoặc đã được xử lý.")
            return
        pending = db.peek_held_photos(uid, hold_id)
        if not pending:
            await q.edit_message_text(_photo_hold_gone_text(uid, hold_id))
            return
        accepted, refused = photo_rules.can_add(
            photo_rules.photo_count(listing), len(pending))
        if not accepted:
            markup, body = _remaining_photo_choice(uid, listing_id, hold_id)
            await q.edit_message_text(
                "Tin đã đủ giới hạn 20 ảnh; số ảnh thêm được: 0."
                + (f"\n{body}" if body else ""),
                reply_markup=markup)
            return
        db.take_held_photos(uid, hold_id)
        photos = listing_photos.list_entries(listing)
        for file_id in pending[:accepted]:
            photos = listing_photos.add_entry(
                photos, telegram_file_id=file_id)
        listing_history.update_as_broker(listing["id"], photos=photos)
        _start_photo_store(
            listing["id"], [entry["id"] for entry in photos[-accepted:]])
        if refused:
            rest_hold_id = db.hold_photos_for_choice(uid, pending[accepted:])
            markup, body = _remaining_photo_choice(uid, listing_id, rest_hold_id)
            await q.edit_message_text(
                f"Đã thêm {accepted} ảnh. Tin đã đủ giới hạn 20 ảnh; "
                f"còn {len(pending) - accepted} ảnh chưa thêm."
                + (f"\n{body}" if body else ""),
                reply_markup=markup)
            return
        # PHOTOFIX7 B: photos put on the waiting card from the question can be taken back off it.
        await q.edit_message_text(
            f"Đã thêm {accepted} ảnh vào tin đang xác nhận ✓",
            reply_markup=_unphoto_markup(
                ctx, listing["id"], [entry["id"] for entry in photos[-accepted:]]))
        return
    if action in ("merge", "nomerge"):
        if not payload.startswith("pd:") or ":pd:" not in payload[3:]:
            await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.")
            return
        first, second = payload[3:].split(":pd:", 1)
        text_row = db.get_paste_draft("pd:" + first, broker_id=uid)
        photo_row = db.get_paste_draft("pd:" + second, broker_id=uid)
        if (not text_row or not photo_row
                or not (text_row.get("raw_text") or "").strip()
                or not photo_row.get("photo_file_ids")):
            await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.")
            return
        if action == "nomerge":
            await q.edit_message_text(
                _kept_notice(text_row, broker_id=uid),
                reply_markup=_kept_markup(text_row))
            return
        await q.edit_message_text(
            f"⏳ Em đang ghép ảnh vào tin {get_pronoun(uid)} đã chọn…")
        completed = await _complete_kept_photo(
            uid, text_row, photo_row["photo_file_ids"], ctx)
        if completed:
            db.delete_paste_draft(photo_row["id"], broker_id=uid)
        return
    draft_id, marker, hold_tail = payload.partition(":ph:")
    hold_id = "ph:" + hold_tail if marker else ""
    row = db.get_paste_draft(draft_id, broker_id=uid)
    if not row:
        await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.")
        return
    refusal = listing_rules.listing_rate_limit_attempt(
        uid, source="bot", album_key=hold_id or row["id"], subject="Ảnh")
    if refusal:
        # The cap prevents conversion to a listing, not durable attachment to
        # the already-kept draft.  Move the held photos only after the gate
        # decision so a failed conversion never discards them.
        pending = db.take_held_photos(uid, hold_id) if hold_id else None
        if pending:
            db.add_photos_to_draft(uid, row["id"], pending)
        if not refusal.get("already_recorded"):
            await q.edit_message_text(refusal["text_vi"])
        return
    pending = db.take_held_photos(uid, hold_id) if hold_id else None
    if not pending:
        await q.edit_message_text(_photo_hold_gone_text(uid, hold_id))
        return
    await q.edit_message_text(f"⏳ Em đang ghép ảnh vào tin {get_pronoun(uid)} đã chọn…")
    await _complete_kept_photo(uid, row, pending, ctx)


def _photo_hold_gone_text(uid, hold_id):
    """A loose photo whose hold is gone: "expired" only when the hold really passed its 5 days (row still there);
    otherwise another button already handled the photo (Khanh 30/11)."""
    if hold_id and db.photo_hold_expired(uid, hold_id):
        return "Bài này đã hết hạn hoặc đã được xử lý."
    return "Ảnh này em đã xử lý rồi ạ."


async def _ask_late_cur_yes_no(q, ctx, uid, listing_id, hold_id):
    listing = db.get_listing(listing_id)
    pending = db.peek_held_photos(uid, hold_id) if hold_id else None
    if not listing or listing.get("broker_id") != uid or not pending:
        await q.edit_message_text(_photo_hold_gone_text(uid, hold_id))
        return
    pn = get_pronoun(uid)
    await q.edit_message_text(
        f"Căn «{paste_drafts.photo_target_label(listing)}» đã được lưu. {pn.capitalize()} có muốn thêm ảnh này "
        "vào căn đó không ạ?",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("Có", callback_data=f"paste:curyes:{listing_id}:{hold_id}"),
            InlineKeyboardButton("Không", callback_data=f"paste:curno:{listing_id}:{hold_id}")]]))


async def _attach_held_to_listing(q, uid, listing_id, hold_id, *, approved=False):
    """Add the held photos of a loose-photo question to a listing of this broker (buttons "list" and a late "cur")."""
    listing = db.get_listing(listing_id)
    done = (review_queue.attach(uid, hold_id, "listing", listing_id, source="bot")
            if hold_id else {"ok": False, "reason": "gone"})
    if not done.get("ok"):
        await q.edit_message_text(
            done.get("text_vi") if done.get("reason") == "photo_cap" and done.get("text_vi")
            else _photo_hold_gone_text(uid, hold_id))
        return
    _start_photo_store(listing_id, done["entry_ids"])
    label = paste_drafts.photo_target_label(listing)
    await q.edit_message_text(
        f"Em đã thêm {done['added']} ảnh vào căn «{label}» rồi nhé 📸" if approved
        else f"Đã thêm {done['added']} ảnh vào {label} ✓")


def _sent_ts(msg):
    """Telegram's send time of this message (None if absent)."""
    date = getattr(msg, "date", None)
    try:
        return date.timestamp() if date is not None else None
    except (AttributeError, TypeError, ValueError, OSError):
        return None


def _forward_state(ctx, msg, kind, **values):
    state = {"kind": kind, "source": get_forward_source(msg),
             "origin_ts": forward_origin_ts(msg), "at": db._now(),
             "sent_at": _sent_ts(msg)}
    state.update(values)
    ctx.user_data["forward_join"] = state
    return state


def _forward_person_origin_key(msg):
    """Return the stable person identity exposed by Telegram forwarding."""
    origin = getattr(msg, "forward_origin", None)
    origin_type = getattr(origin, "type", None)
    if origin_type == "user":
        sender = getattr(origin, "sender_user", None)
        sender_id = getattr(sender, "id", None)
        return f"user:{sender_id}" if sender_id is not None else None
    if origin_type == "hidden_user":
        name = getattr(origin, "sender_user_name", None)
        return f"hidden:{name}" if name else None
    sender = getattr(msg, "forward_from", None)
    sender_id = getattr(sender, "id", None)
    if sender_id is not None:
        return f"user:{sender_id}"
    hidden_name = getattr(msg, "forward_sender_name", None)
    return f"hidden:{hidden_name}" if hidden_name else None


def refusal_text(uid, reason):
    """The standard non-rental refusal sentence; recruitment posts get their own."""
    if reason == listing_parser.JOB_REASON:
        return "Tin này em thấy là tin tuyển dụng, em chỉ nhận tin cho thuê nhé 😅"
    return (f"Tin này em thấy {reason}, nên chưa thể nhận 😅\n"
            f"{get_pronoun(uid).capitalize()} gửi bài cho thuê giúp em nhé!")


async def _forward_relevance_refusal(update, ctx, uid, text):
    kind, reason = listing_parser.intake_verdict(text)
    if kind == "listing":
        _intake_refused_at.pop(uid, None)
        return False
    if kind == "renter_request":
        await send_renter_suggestion(update, ctx, uid, text)
        return True
    message = refusal_text(uid, reason)
    if get_forward_source(update.message) in ("Zalo", "WhatsApp"):
        # WAFIX3 C1 (OFFTOPICLANG 16/11): over the bridge a text in another language gets the same fixed sentence
        # in ITS language as when typed on Telegram; Vietnamese keeps the generic refusal (pinned 28/11).
        from moderation import broker_offtopic
        from renter.renter_rules import detect_language
        lang = detect_language(text)
        if lang and lang != "vi" and broker_offtopic.is_offtopic(text):
            message = broker_offtopic.redirect_text(lang)
    await ctx.bot.send_message(
        update.message.chat.id,
        message,
        reply_markup=menu_button_keyboard(),
        reply_to_message_id=update.message.message_id)
    if db.refusal_opens_photo_window(text, reason):
        _intake_refused_at[uid] = time.time()
    else:
        _intake_refused_at.pop(uid, None)
    return True


async def send_renter_suggestion(update, ctx, uid, text, *, confirming=None):
    """Offer the existing client paste flow for the latest renter request."""
    await _send_renter_suggestion_to_chat(
        ctx, uid, update.message.chat.id, text,
        reply_to_message_id=_incoming_reply_target(update, uid),
        confirming=confirming)


async def _send_renter_suggestion_to_chat(
        ctx, uid, chat_id, text, *, reply_to_message_id=None,
        confirming=None):
    """Send the single renter-request action from buffered intake paths."""
    if db.refusal_opens_photo_window(text, "là nhu cầu tìm thuê nhà"):
        _intake_refused_at[uid] = time.time()
    # BTNBIND: one slot per message (last 8), keyed by a token carried in the button.
    post_token = secrets.token_hex(4)
    posts = ctx.user_data.setdefault("renter_posts", {})
    posts[post_token] = text
    ctx.user_data["renter_posts"] = dict(list(posts.items())[-8:])
    buttons = [InlineKeyboardButton(
        "Thêm khách", callback_data=f"clients:frompost:{post_token}")]
    if confirming and confirming.get("listing_id"):
        token = secrets.token_hex(4)
        fixes = ctx.user_data.setdefault("renter_fixes", {})
        fixes[token] = {"text": text,
                        "listing_id": confirming["listing_id"]}
        ctx.user_data["renter_fixes"] = dict(list(fixes.items())[-5:])
        buttons.append(InlineKeyboardButton(
            "Đây là nội dung sửa tin", callback_data=f"paste:fix:{token}"))
    t_send0 = time.time()
    await ctx.bot.send_message(
        chat_id,
        f"Tin này có vẻ là nhu cầu tìm nhà. {get_pronoun(uid).capitalize()} muốn thêm khách từ nội dung này không?",
        reply_markup=InlineKeyboardMarkup([buttons]),
        **({"reply_to_message_id": reply_to_message_id}
           if reply_to_message_id else {}))
    # V6.6 (i): timing mark only (the log line carries its own timestamp; "intake text" is the receipt mark).
    log.info("client-request reply sent uid=%s send_ms=%s", uid, int((time.time() - t_send0) * 1000))


NOT_A_FIX_TEXT = "Dạ, em không ghép câu đó vào tin nhé."


async def send_intake_fix_question(update, ctx, uid, text, *, confirming=None,
                                   buffer=None):
    """Hold ambiguous long prose until the broker explicitly calls it a fix."""
    token = secrets.token_hex(4)
    fixes = ctx.user_data.setdefault("renter_fixes", {})
    pending = {"text": text}
    if confirming and confirming.get("listing_id"):
        pending["listing_id"] = confirming["listing_id"]
    elif buffer is not None:
        pending["buffer_marker"] = id(buffer)
    else:
        return False
    fixes[token] = pending
    ctx.user_data["renter_fixes"] = dict(list(fixes.items())[-5:])
    await ctx.bot.send_message(
        update.message.chat.id,
        f"Em chưa ghép câu này vào tin. {get_pronoun(uid).capitalize()} xác nhận nếu đây là nội dung sửa nhé.",
        # BRIDGECLIENT2 (4) (Khanh 29/11): "Không phải" answers the ask (on the bridge it is "2").
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("Đây là nội dung sửa tin", callback_data=f"paste:fix:{token}"),
            InlineKeyboardButton("Không phải", callback_data=f"paste:nofix:{token}")]]),
        **({"reply_to_message_id": target}
           if (target := _incoming_reply_target(update, uid)) else {}))
    return True


async def send_repeat_received(update, ctx, uid):
    """Acknowledge a bot intake repeat without the old duplicate punishment."""
    await ctx.bot.send_message(
        update.message.chat.id,
        f"{get_pronoun(uid).capitalize()} đã gửi nội dung này trước đó. Em đã nhận được nội dung. ✓",
        **({"reply_to_message_id": target}
           if (target := _incoming_reply_target(update, uid)) else {}))


def _listing_open_keyboard(listing_id, label="👀 Xem căn"):
    from core.utils import webapp_url
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        label, web_app=WebAppInfo(url=webapp_url(f"/listings/{listing_id}")))]])


async def send_same_post_waiting(update, ctx, uid, same):
    """Q7: acknowledge another copy without retaining or re-asking it."""
    old = db.get_listing(same.get("id")) or same
    label = listing_rules.listing_display_name(old.get("parsed") or {})
    pn = get_pronoun(uid)
    await ctx.bot.send_message(
        update.message.chat.id,
        f"Em đang chờ {pn} trả lời ở câu hỏi phía trên về căn <b>{html.escape(label)}</b> nhé ☝️",
        parse_mode="HTML", reply_markup=_listing_open_keyboard(old["id"]),
        **({"reply_to_message_id": target}
           if (target := _incoming_reply_target(update, uid)) else {}))


async def _join_dup_text_held(ctx, uid, chat_id, file_ids):
    """BWFIX A: ảnh không chữ tới trong DUP_HELD_PHOTO_WINDOW sau một bài chữ vừa bị nhận là
    trùng (câu hỏi «đã đăng thành căn…» còn mở) thì ghép vào bài trùng đó, không vào bài khác."""
    state = ctx.user_data.get("dup_text_held")
    if not state or db._now() - (state.get("at") or 0) > DUP_HELD_PHOTO_WINDOW:
        return False
    dc = ctx.user_data.get("dup_check") or {}
    if dc.get("draft_id") != state.get("draft_id") or dc.get("answered"):
        ctx.user_data.pop("dup_text_held", None)
        return False
    row = db.add_photos_to_draft(uid, state["draft_id"], list(file_ids))
    if not row:
        ctx.user_data.pop("dup_text_held", None)
        return False
    await _store_held_photo_hashes(uid, state["draft_id"], list(file_ids))
    state["at"] = db._now()
    if not state.get("told"):
        state["told"] = True
        pn = get_pronoun(uid)
        await ctx.bot.send_message(
            chat_id, f"Em đã ghép ảnh vào bài này rồi 📸 {pn.capitalize()} chọn "
                     f"giúp em cách xử lý tin trùng ở trên nhé.")
    return True


async def _store_held_photo_hashes(uid, draft_id, file_ids, known=None):
    """DUPHASH 02/12: keep the photo hashes of a held duplicate post on the draft, so the
    duplicate question (bot and mini app) counts photos the old home already has as "đã có"."""
    if not file_ids:
        return
    hashes = {f: v for f, v in (known or {}).items() if f in set(file_ids)}
    missing = [f for f in file_ids if f not in hashes]
    if missing:
        hashes.update(await _duplicate_photo_hashes(missing))
    try:
        paste_drafts.add_paste_draft_photo_hashes(uid, draft_id, hashes)
    except Exception:
        log.warning("could not store held photo hashes", exc_info=True)


async def hold_duplicate_intake(update, ctx, uid, text, photos, duplicate,
                                *, forward_source="", album_key=None, photo_hashes=None):
    """Persist a complete intake unit, then use the normal duplicate prompt."""
    row, _dropped = db.create_paste_draft(
        uid, update.message.chat.id, text, list(photos or []),
        source="duplicate_hold",
        forward_source=forward_source,
        reply_to_message_id=_incoming_reply_target(update, uid))
    if row and paste_drafts.is_cap_pending(row):
        # FIX3 (28/11): the post parked by the cap is still a duplicate. Remember the
        # duplicate so "bỏ bài cũ" can ask the same-post / duplicate question afterwards.
        ctx.user_data.setdefault("cap_duplicate", {})[row["id"]] = {
            "duplicate": duplicate, "forward_source": forward_source,
            "had_photos": bool(photos)}
        await _ask_cap(ctx, update.message.chat.id, row, uid,
                       reply_to_message_id=_incoming_reply_target(update, uid))
        row = None
    if not row:
        if album_key:
            _mark_album_rejected(album_key, uid)
        return None
    await _store_held_photo_hashes(uid, row["id"], list(photos or []), photo_hashes)
    await _ask_held_duplicate(
        ctx, uid, update.message.chat.id, row, duplicate,
        forward_source=forward_source, had_photos=bool(photos),
        reply_to_message_id=_incoming_reply_target(update, uid))
    return row["id"]


async def _ask_held_duplicate(ctx, uid, chat_id, row, duplicate, *, forward_source="",
                              had_photos=False, reply_to_message_id=None):
    """Ask the duplicate / same-post question for one held paste draft."""
    async def _say(text_out, kb=None):
        return await ctx.bot.send_message(
            chat_id, text_out, parse_mode="HTML",
            reply_markup=kb,
            **({"reply_to_message_id": reply_to_message_id}
               if reply_to_message_id else {}))

    await _ask_duplicate_confirm(
        _say, ctx, row["id"], duplicate, get_pronoun(uid),
        chat_id, uid, forward_source=forward_source,
        held_kind="paste_draft")
    if not had_photos:
        # BWFIX A (kịch bản 9, 28/11): chữ của bài trùng tới trước, ảnh của nó tới ngay sau.
        # Ảnh đó thuộc bài trùng này, không được rơi vào bài khác đang chờ ảnh.
        ctx.user_data["dup_text_held"] = {"draft_id": row["id"], "at": db._now()}


def _photo_route_context(ctx, uid, file_ids, *, recent_listing=False):
    confirming = ctx.user_data.get(_cc.CK())
    awaiting = ctx.user_data.get("awaiting")
    guided = ctx.user_data.get("guided")
    buf = _buffers.get(uid)
    texts = list((buf or {}).get("texts") or [])
    photos = list((buf or {}).get("photos") or [])
    mode = ("full" if texts and photos else "text" if texts else
            "photo" if photos else None)
    return {
        "pending_listing": bool(confirming),
        "field_answer": False,
        "highlights_stage": bool(
            confirming and confirming.get("awaiting_highlights")),
        "guided": bool(guided),
        "guided_photo_step": bool(guided and
            GUIDED_STEPS[guided["step"]] == "photos"),
        "basket_open": bool(buf and not buf.get("guided")),
        "basket_mode": mode,
        "basket_texts": texts,
        "basket_photos": photos,
        "allow_search": False,
        "accept_context": bool(
            confirming or awaiting or guided or ctx.user_data.get("adding_photos")
            or ctx.user_data.get("web_photo_target")
            or mode or recent_listing),
        "photo_file_ids": list(file_ids or []),
        "existing_units": ([{"text": "\n".join(texts), "photos": photos}]
                           if texts else []),
    }


async def route_photo_intake(update, ctx, uid, caption, file_ids, *,
                             forwarded=False, album_key=None,
                             recent_listing=False):
    """Run the shared router for one complete captioned photo unit.

    Return True when the unit was fully handled, False when its open context
    (attach, answer, or join) still owns it.
    """
    if not (caption or "").strip():
        return False
    context = _photo_route_context(
        ctx, uid, file_ids, recent_listing=recent_listing)
    action, reason = paste_drafts.route_intake(
        caption, uid, context, forwarded=forwarded, has_photos=True)
    should_hash = False
    if file_ids and action == "duplicate_ask" and isinstance(reason, dict)             and reason.get("kind") == "different_photos"             and listing_rules.post_is_full_post(caption):
        should_hash = True  # REFWD-10P: compare by hash, not file_id
    if forwarded and file_ids and listing_rules.post_is_full_post(caption):
        if action == "duplicate_ask" and reason.get("match_by") in ("fields", "text"):
            should_hash = True
        elif action == "new_post":
            parsed = listing_parser.stated_fields(listing_parser.parse_listing(caption))
            broad = dict(parsed)
            broad.pop("price_vnd", None)
            should_hash = bool(db.find_potential_duplicates(uid, broad))
    if (not forwarded and file_ids and action == "new_post"
            and listing_rules.post_is_full_post(caption)):
        # DUPEXP 21/11: a hand-pasted album whose text is a post already saved is hashed first, so
        # the same-post check compares photos by hash instead of seeing an unknown picture.
        should_hash = should_hash or bool(db.find_same_post(uid, raw_text=caption))
    if should_hash:
        context["photo_hashes"] = await _duplicate_photo_hashes(file_ids)
        action, reason = paste_drafts.route_intake(
            caption, uid, context, forwarded=forwarded, has_photos=True)
    if action == "context":
        return False
    if action == "repeat":
        if album_key:
            _mark_album_rejected(album_key, uid)
        await send_repeat_received(update, ctx, uid)
        return True
    if action in ("duplicate_ask", "same_post"):
        listing_id = await hold_duplicate_intake(
            update, ctx, uid, caption, file_ids, reason,
            forward_source=(get_forward_source(update.message)
                            if forwarded else ""),
            album_key=album_key, photo_hashes=context.get("photo_hashes"))
        if album_key and listing_id:
            entry = _media_groups.get(album_key)
            if entry and not entry.get("rejected"):
                entry["duplicate_draft_id"] = listing_id
        return True
    if action == "same_post_waiting":
        if album_key:
            _mark_album_rejected(album_key, uid)
        await send_same_post_waiting(update, ctx, uid, reason)
        return True
    if action == "fixask":
        await send_intake_fix_question(
            update, ctx, uid, caption,
            confirming=ctx.user_data.get(_cc.CK()),
            buffer=_buffers.get(uid))
        return True
    if action == "renter_request":
        if album_key:
            _mark_album_rejected(album_key, uid)
        if ctx.user_data.get("guided"):
            await stop_guided_for_new_intake(uid, ctx, update.message.chat.id)
        await send_renter_suggestion(
            update, ctx, uid, caption,
            confirming=ctx.user_data.get(_cc.CK()))
        return True
    if action == "refuse":
        if album_key:
            _mark_album_rejected(album_key, uid)
        if ctx.user_data.get("guided"):
            await stop_guided_for_new_intake(uid, ctx, update.message.chat.id)
        await send_intake_refusal(
            update, ctx, uid, caption, reason, strike=not forwarded)
        return True
    if action != "new_post":
        return False
    _intake_refused_at.pop(uid, None)
    if not await _allow_new_listing(
            ctx, uid, update.message.chat.id, album_key=album_key,
            subject="Ảnh"):
        if album_key:
            _mark_album_rejected(album_key, uid)
        return True
    if ctx.user_data.get("guided"):
        await stop_guided_for_new_intake(uid, ctx, update.message.chat.id)
    old = _buffers.get(uid)
    if old and not old.get("guided"):
        await _detach_and_flush_buffer(uid, old, ctx)
    ctx.user_data.pop("awaiting", None)
    ctx.user_data.pop("optional_followup", None)
    ctx.user_data.pop("adding_photos", None)
    listing_id = await _process_buffer(
        uid, {"texts": [caption], "photos": list(file_ids),
              "deadline": time.time(),  # ui-timer
              "chat_id": update.message.chat.id,
              "forward_source": (get_forward_source(update.message)
                                 if forwarded else None)},
        ctx, reply_to_message_id=getattr(update.message, "message_id", None),
        check_rental_relevance=True)
    if forwarded and listing_id:
        _forward_state(
            ctx, update.message, "closed" if album_key else "open",
            listing_id=listing_id)
    return True


async def send_intake_refusal(update, ctx, uid, text, reason, *, strike):
    """Render the established non-rental refusal, optionally recording spam."""
    if db.refusal_opens_photo_window(text, reason):
        _intake_refused_at[uid] = time.time()
    else:
        _intake_refused_at.pop(uid, None)
    action = (db.maybe_strike_for_repeated_event(uid, "spam_content")
              if strike and reason != listing_parser.JOB_REASON else None)
    await natural_delay(update)
    if action:
        message = db.spam_violation_message(
            action, "spam_content", text, uid)
    else:
        message = refusal_text(uid, reason)
    await ctx.bot.send_message(
        update.message.chat.id, message,
        reply_markup=menu_button_keyboard(),
        **({"reply_to_message_id": target}
           if (target := _incoming_reply_target(update, uid)) else {}))


async def maybe_offtopic_redirect(update, ctx, uid, text):
    """SEC3b: an off-topic text gets one fixed redirect (no AI), a strike only when it repeats.
    Returns True when the text was handled here."""
    from moderation import broker_offtopic
    from core import group_intake
    if group_intake.is_relayed() and broker_offtopic.is_offtopic(text):
        log.info("group intake: off-topic text dropped silently uid=%s", uid)   # GROUPINTAKE: no off-topic line
        return True
    if not group_intake.is_relayed() and broker_offtopic.asks_viewing_schedule(text):
        # ASKVIEWINGS (06/12): a question about the broker's own viewings gets his viewing list (/viewings), not the
        # help menu (accented) nor the off-topic redirect (unaccented).  No strike, no off-topic event, no AI.
        from broker_clients import feat_viewings
        await natural_delay(update)
        await feat_viewings.send_viewings_answer(
            update, ctx, uid,
            **({"reply_to_message_id": target}
               if (target := _incoming_reply_target(update, uid)) else {}))
        return True
    if not broker_offtopic.is_offtopic(text):
        if broker_offtopic.wants_help_menu(text):
            # SEC4 7 / SEC5 2.2: a how-to question gets the help menu: no strike, no off-topic event, no AI
            import bot
            from core.utils import get_pronoun
            from account import feat_menu
            await natural_delay(update)
            await ctx.bot.send_message(
                update.message.chat.id,
                bot.HELP_TEXT.format(pn=get_pronoun(uid), cmds=feat_menu.help_command_line()),
                parse_mode="HTML", reply_markup=bot._help_keyboard(),
                **({"reply_to_message_id": target}
                   if (target := _incoming_reply_target(update, uid)) else {}))
            return True
        return False
    if db.refusal_opens_photo_window(text, listing_parser.intake_verdict(text)[1]):
        _intake_refused_at[uid] = time.time()
    else:
        _intake_refused_at.pop(uid, None)
    action = db.offtopic_strike(uid)
    # OFFTOPICLANG (Khanh 16/11), changed by Khanh 11/12: typed text -> the language picked in the app (ui_lang)
    # -> vi.  The Telegram language_code is no longer read (a Vietnamese broker with an English Telegram got one
    # English sentence in an all-Vietnamese chat).
    lang = _line_language(update, text, uid)
    message = (db.spam_violation_message(action, "offtopic", text, uid) if action
               else broker_offtopic.redirect_text(lang))
    from renter.renter_rules import unsupported_language_notice
    if not action and unsupported_language_notice(text):  # LANGFIX: language none of the five covers
        message = unsupported_language_notice(text) + "\n\n" + message
    await natural_delay(update)
    await ctx.bot.send_message(
        update.message.chat.id, message,
        reply_markup=menu_button_keyboard(),
        **({"reply_to_message_id": target}
           if (target := _incoming_reply_target(update, uid)) else {}))
    return True


def _line_language(update, text, uid=None):
    """OFFTOPICLANG (Khanh 11/12): the language of the typed text, then the broker's app language (ui_lang,
    'vi' or 'en'), then 'vi'.  The Telegram language_code is not used."""
    from renter.renter_rules import detect_language
    from core.broker_lang import broker_lang
    if uid is None:
        uid = getattr(getattr(update, "effective_user", None), "id", None)
    return detect_language(text) or broker_lang(uid) or "vi"


async def redirect_beside_post(update, ctx, uid, text):
    """SEC-R20 Q1 / Q5 (Khanh 20/11): a hand-typed off-topic line next to a valid post.  The post stays as it is,
    the line is not joined to it; one reply that acknowledges the post and refuses the line (5 languages).  No strike
    and no off-topic event: the broker is posting a real home.  Always returns True."""
    from moderation import broker_offtopic
    from core import group_intake
    if group_intake.is_relayed():
        return True     # GROUPINTAKE: no off-topic line for a post from a group
    from renter.renter_rules import unsupported_language_notice
    message = broker_offtopic.redirect_beside_text(_line_language(update, text, uid))
    if unsupported_language_notice(text):
        message = unsupported_language_notice(text) + "\n\n" + message
    await natural_delay(update)
    await ctx.bot.send_message(
        update.message.chat.id, message,
        reply_markup=menu_button_keyboard(),
        **({"reply_to_message_id": target}
           if (target := _incoming_reply_target(update, uid)) else {}))
    return True


async def send_offtopic_note(ctx, chat_id, uid):
    """SEC-R20 Q2: one message held a post AND an off-topic question.  The post got its card; now the same reply as
    for a separate line.  Once only."""
    from moderation import broker_offtopic
    lang = ctx.user_data.pop("offtopic_note", None)
    from core import group_intake
    if lang and not group_intake.is_relayed():   # GROUPINTAKE: no off-topic line for a post from a group
        await _best_effort("off-topic note", ctx.bot.send_message, chat_id,
                           broker_offtopic.redirect_beside_text(lang), reply_markup=menu_button_keyboard())


async def _allow_new_listing(ctx, uid, chat_id, *, album_key=None,
                             subject="Tin này"):
    refusal = listing_rules.listing_rate_limit_attempt(
        uid, source="bot", album_key=album_key, subject=subject)
    if refusal:
        if not refusal.get("already_recorded"):
            await ctx.bot.send_message(
                chat_id, refusal["text_vi"],
                reply_markup=menu_button_keyboard())
        return False
    return True


async def _detach_and_flush_buffer(uid, buf, ctx):
    """Release ownership before processing so its timer cannot flush twice."""
    if _buffers.get(uid) is buf:
        _buffers.pop(uid, None)
    if buffer_ready(buf.get("texts"), buf.get("photos"),
                    guided=buf.get("guided", False)):
        await _process_buffer(
            uid, buf, ctx,
            check_rental_relevance=buf.get(
                "check_rental_relevance", False))
    elif db.should_keep_buffer(
            buf.get("texts"), buf.get("photos"),
            guided=buf.get("guided", False)):
        await _keep_and_tell(
            uid, buf, ctx,
            reply_to_message_id=buf.get("reply_to_message_id"))


def _mark_album_rejected(key, uid):
    rejected = {"rejected": True, "photos": [], "uid": uid,
                "task": None}
    _media_groups[key] = rejected
    rejected["link_handle"] = asyncio.get_running_loop().call_later(
        MEDIA_GROUP_LINK_TTL, _expire_media_group_link, key, rejected)


def _log_album_route(entry, key, route):
    """Write the single route audit line for one manual album."""
    if entry.get("route_logged"):
        return
    entry["route_logged"] = True
    log.info("intake album route uid=%s key=%s route=%s photos=%s",
             entry.get("uid"), key, route, len(entry.get("photos") or []))


async def _start_forward_photo_draft(update, ctx, uid, file_ids, *, is_album):
    buf = {"texts": [], "photos": list(file_ids), "chat_id": update.message.chat.id,
           "forward_source": get_forward_source(update.message)}
    row = await _keep_and_tell(
        uid, buf, ctx, reply_to_message_id=update.message.message_id)
    if row:
        _forward_state(ctx, update.message, "photos", draft_id=row["id"],
                       album=is_album)
    return row


# Every "which post gets this photo" question contains this phrase.
PHOTO_CHOICE_MARK = "muốn ghép ảnh này vào"


def is_photo_choice_question(text):
    return PHOTO_CHOICE_MARK in (text or "")


def photo_choice_nudge(uid):
    """Answer for text typed as a reply to a photo-choice question."""
    return (f"{get_pronoun(uid).capitalize()} bấm chọn bài cho ảnh ở các nút "
            "phía trên giúp em nhé 👆")


NOT_THIS_POST = "Không phải bài này"


async def _attach_recent_photos(uid, row, photo_file_ids, ctx, chat_id, *,
                                photo_ack_sent=False):
    """Give late photos to the post just pasted, with a button to undo."""
    label = paste_drafts.photo_target_label(row)
    listing_id = await _complete_kept_photo(
        uid, row, photo_file_ids, ctx, photo_ack_sent=photo_ack_sent)
    if not listing_id:
        return listing_id
    _note_moveable_photos(ctx, listing_id, photo_file_ids)   # Khanh 01/12: text of a new home within 2 min takes them
    await _best_effort(
        "attach_recent_notice", ctx.bot.send_message, chat_id,
        f"Em ghép ảnh vào bài vừa dán{(' (' + label + ')') if label else ''} rồi nhé.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
            NOT_THIS_POST, callback_data=f"paste:notthis:{listing_id}")]]))
    return listing_id


async def _undo_recent_attach(q, ctx, uid, listing_id):
    """Put an auto-attached post back in the kept list and ask where the photos go."""
    listing = db.get_listing(listing_id)
    if (not listing or listing.get("broker_id") != uid
            or listing.get("status") != "draft"):
        await q.edit_message_text(
            "Tin này đã lưu hoặc không còn nữa, "
            f"{get_pronoun(uid)} đổi ảnh trong mini app giúp em nhé.")
        return
    photos = [entry["telegram_file_id"]
              for entry in listing_photos.list_entries(listing)
              if entry.get("telegram_file_id")]
    chat_id = q.message.chat_id
    card = db.latest_summary_card_link(uid, listing_id, chat_id=chat_id)
    if not db.discard_unsubmitted_draft(listing_id, uid):
        await q.edit_message_text("Tin này đã được xử lý.")
        return
    _cc.drop_listing(ctx.user_data, listing_id)   # CHANNELQ: whichever channel held it
    deleter = getattr(ctx.bot, "delete_message", None)
    if card and card.get("message_id") and deleter:
        await _best_effort("undo_card_delete", deleter, chat_id, card["message_id"])
    restored, _ = db.create_paste_draft(
        uid, chat_id, raw_text=listing.get("raw_text") or "", source="text",
        forward_source=listing.get("forward_source"))
    # Review #5: "Không phải bài này" is a refusal; this post must not be "the newest post within 10 minutes" again.
    paste_drafts.mark_photo_declined(restored["id"])
    if paste_drafts.is_cap_pending(restored):
        await q.edit_message_text(_cap_question(restored, uid), reply_markup=_cap_markup(restored))
        _record_cap_message(restored, chat_id, getattr(q.message, "message_id", None), _cap_question(restored, uid))
        return
    others = [row for row in db.list_paste_drafts(uid)
              if row["id"] != restored["id"]
              and (row.get("raw_text") or "").strip()
              and row.get("source") != "duplicate_hold"
              and not row.get("photo_file_ids")]
    hold_id = db.hold_photos_for_choice(uid, photos)
    targets = paste_drafts.photo_choice_targets(others)
    buttons, body = _photo_choice_rows(targets, hold_id, new_button=True, drop_button=True)
    await q.edit_message_text(
        f"{get_pronoun(uid).capitalize()} muốn ghép ảnh này vào căn/bài nào ạ?"
        + (f"\n{body}" if body else ""),
        reply_markup=InlineKeyboardMarkup(buttons))


_CHOICE_PAGES = {}
_CHOICE_PAGES_MAX = 300
PHOTO_CHOICE_MORE_HINT = "Bấm ▸ để xem nút của các bài tiếp theo."


def _choice_window(entry, offset):
    """Buttons for one page of a photo choice, always within BTN6."""
    items, fixed = entry["items"], entry["fixed"]
    bill = entry.get("bill")   # BILLBTN2: the "this is a bill" button, on every page, counted in BTN6
    extra = 1 if bill else 0
    paged = len(items) + len(fixed) + extra > keyboard_policy.MAX_BUTTONS
    per_page = ((keyboard_policy.MAX_BUTTONS - len(fixed) - extra - 1)
                if paged else len(items))
    offset = offset if 0 <= offset < len(items) else 0
    shown = items[offset:offset + per_page]
    buttons = [[InlineKeyboardButton(text, callback_data=cb)]
               for text, cb in shown]
    buttons.extend([InlineKeyboardButton(text, callback_data=cb)]
                   for text, cb in fixed)
    if bill:
        buttons.append([InlineKeyboardButton(bill[0], callback_data=bill[1])])
    if paged:
        nxt = offset + per_page
        nxt = nxt if nxt < len(items) else 0
        buttons.append([InlineKeyboardButton(
            "▸", callback_data=f"paste:pg:{entry['hold_id']}:{nxt}")])
    return buttons, paged


def _photo_choice_rows(targets, hold_id, action_for=lambda target: "pick",
                       new_button=False, drop_button=False, bill=None):
    """BTNFIT: one button per target numbered "1. name", plus the matching
    numbered text lines.  No app screen picks a draft yet, so the full label
    lives in the message text and the button is only the number + a short
    name (kind (a): numbered list).

    BTNFIT3: the text always lists every post; when the buttons would pass
    BTN6 only a window of them is shown and a "▸" button pages through the
    rest (``paste:pg``), so every post stays pickable."""
    items, body = [], []
    for number, target in enumerate(targets, start=1):
        items.append((numbered_label(number, target["label"]),
                      f"paste:{action_for(target)}:{target['id']}:{hold_id}"))
        body.append(f"{number}. {target['label']}")
    fixed = ([("Căn mới", f"paste:new:{hold_id}")] if new_button else [])
    extra = 1 if bill else 0
    already_paged = len(items) + len(fixed) + extra > keyboard_policy.MAX_BUTTONS
    if drop_button and (already_paged or len(items) + len(fixed) + extra < keyboard_policy.MAX_BUTTONS):
        # PHOTOFIX6 D (Khanh 29/11): the broker can throw the photos away without making a post; the button never
        # pushes a question that fits BTN6 into paging (test_btnfit4: exactly 6 posts stay unpaged, no drop button).
        fixed.append((PHOTO_HOLD_TEXT["vi"]["drop_btn"], f"paste:dropph:{hold_id}"))
    entry = {"hold_id": hold_id, "items": items, "fixed": fixed}
    if bill:
        entry["bill"] = list(bill)
    buttons, paged = _choice_window(entry, 0)
    if paged:
        _CHOICE_PAGES[str(hold_id)] = entry
        while len(_CHOICE_PAGES) > _CHOICE_PAGES_MAX:
            _CHOICE_PAGES.pop(next(iter(_CHOICE_PAGES)))
        try:  # PRODFIX K4: survive a restart while the photos are held
            paste_drafts.save_hold_choice(hold_id, entry)
        except Exception:
            log.warning("photo choice page not saved", exc_info=True)
        body.append(PHOTO_CHOICE_MORE_HINT)
    return buttons, "\n".join(body)


async def _ask_forward_text_choice(update, ctx, uid, rows, file_ids):
    hold_id = db.hold_photos_for_choice(uid, file_ids)
    # BTNFIT2: the message lists "n. label" for every post; the button only
    # carries the number + short name.
    buttons, body = _photo_choice_rows(
        paste_drafts.photo_choice_targets(rows), hold_id, new_button=True)
    sent = await update.message.reply_text(
        f"{get_pronoun(uid).capitalize()} muốn ghép ảnh này vào bài nào ạ?"
        + (f"\n{body}" if body else ""),
        reply_markup=InlineKeyboardMarkup(buttons))
    _arm_photo_question_timeout(ctx, uid, getattr(getattr(update.message, "chat", None), "id", None) or uid,
                                getattr(sent, "message_id", None), hold_id)
    _forward_state(ctx, update.message, "held", hold_id=hold_id)


BRIDGEJOIN_STALE_TEXT = "Mục này đã được xử lý rồi ạ."


async def bridge_join_callback(update, ctx):
    """Resolve the durable F10 yes/no suggestion from Telegram or a bridge tap."""
    q = update.callback_query
    data = q.data or ""
    if data.startswith("editval:bridgejoin:"):
        data = data[len("editval:"):]
    parts = data.split(":", 2)
    # NUTBOT 08/12: no branch answered the query -> spinner until Telegram gave up; answer once per path
    if len(parts) != 3 or parts[1] not in ("yes", "no", "pick"):
        await q.answer(BRIDGEJOIN_STALE_TEXT)
        return
    answer, hold_id = parts[1], parts[2]
    pick_idx = None
    if answer == "pick":    # BRIDGETEXT C1: "editval:bridgejoin:pick:<hold>:<n>" names one of the waiting posts
        hold_id, _, raw_idx = hold_id.rpartition(":")
        if not raw_idx.isdigit():
            await q.answer(BRIDGEJOIN_STALE_TEXT)
            return
        pick_idx = int(raw_idx)
    uid = q.from_user.id
    choice = paste_drafts.hold_choice(uid, hold_id) or {}
    if pick_idx is not None:
        targets = choice.get("targets") or []
        if pick_idx >= len(targets):
            await q.answer(BRIDGEJOIN_STALE_TEXT)
            return
        choice = {**choice, "target": targets[pick_idx]}
        answer = "yes"
    await q.answer()        # before the photo merge (reads the post + photos)
    target = choice.get("target") or {}
    hold = paste_drafts.get_photo_hold(uid, hold_id)
    if not hold:
        await q.edit_message_text("Mục này đã được xử lý rồi ạ.")
        return
    if answer == "no":
        with relay_as("review_sent"):
            await ctx.bot.send_message(
                uid,
                f"Dạ, em đã đưa {len(hold.get('photo_file_ids') or [])} ảnh này vào mục Cần xem trong TrueNest để {get_pronoun(uid)} ghép.")
        await q.edit_message_reply_markup(reply_markup=None)
        return
    if choice.get("mode") == "text_to_photos":
        row = db.get_paste_draft(choice.get("text_draft_id"), broker_id=uid)
        if not row:
            await q.edit_message_text("Bài được gợi ý không còn nữa ạ.")
            return

        async def tell_text_join(_listing_id=None):
            with relay_as("photo_merged"):
                await ctx.bot.send_message(
                    uid,
                    f"Đã ghép {choice.get('photo_count') or 0} ảnh vào bài {choice.get('label') or 'vừa nhận'}.")

        listing_id = await _complete_kept_photo(
            uid, row, list(hold.get("photo_file_ids") or []), ctx,
            before_summary=tell_text_join)
        if listing_id:
            paste_drafts.claim_photo_hold(uid, hold_id)
            await q.edit_message_reply_markup(reply_markup=None)
        return
    if target.get("target_kind") != "hold":
        result = review_queue.attach(uid, hold_id, target.get("target_kind"),
                                     target.get("target_id"), source="bot")
        if not result.get("ok"):
            await q.edit_message_text("Mục này đã được xử lý rồi ạ.")
            return
        with relay_as("photo_merged"):
            await ctx.bot.send_message(
                uid, f"Đã ghép {choice.get('photo_count') or 0} ảnh vào bài {target.get('label') or 'đã chọn'}.")
        await _send_current_confirming_card(
            ctx, uid, uid, result.get("listing_id"))
        await q.edit_message_reply_markup(reply_markup=None)
        return
    row = db.get_paste_draft(target.get("target_id"), broker_id=uid)
    if not row:
        await q.edit_message_text("Bài được gợi ý không còn nữa ạ.")
        return
    listing_id = await _complete_kept_photo(
        uid, row, list(hold.get("photo_file_ids") or []), ctx)
    if listing_id:
        paste_drafts.claim_photo_hold(uid, hold_id)
        with relay_as("photo_merged"):
            await ctx.bot.send_message(
                uid, f"Đã ghép {choice.get('photo_count') or 0} ảnh vào bài {target.get('label') or 'đã chọn'}.")
        await q.edit_message_reply_markup(reply_markup=None)


def _late_photo_drafts(uid, confirming):
    """Kept text-only posts eligible for a summary-waiting photo choice."""
    listing = db.get_listing((confirming or {}).get("listing_id"))
    return paste_drafts.late_photo_choice_drafts(
        db.list_paste_drafts(uid), listing)


def _summary_photo_targets(ctx, uid, confirming):
    current = db.get_listing((confirming or {}).get("listing_id"))
    queued = [db.get_listing(item.get("listing_id"))
              for item in (ctx.user_data.get(_cc.QK()) or [])]
    return paste_drafts.summary_photo_targets(
        current, [item for item in queued if item], db.list_paste_drafts(uid))


async def _ask_summary_photo_choice(
        ctx, uid, chat_id, targets, file_ids, *, reply_to_message_id=None):
    hold_id = db.hold_photos_for_choice(uid, file_ids)
    current_listing_id = (ctx.user_data.get(_cc.CK()) or {}).get(
        "listing_id")
    buttons, body = _photo_choice_rows(
        targets, hold_id,
        lambda target: ("cur" if (target["kind"] == "listing"
                                  and target["id"] == current_listing_id)
                        else "list" if target["kind"] == "listing" else "pick"),
        new_button=True)
    kwargs = _quote_kwargs(reply_to_message_id, ctx.bot.send_message)
    sent = await ctx.bot.send_message(
        chat_id,
        f"{get_pronoun(uid).capitalize()} muốn ghép ảnh này vào căn/bài nào ạ?\n{body}",
        reply_markup=InlineKeyboardMarkup(buttons), **kwargs)
    _arm_photo_question_timeout(ctx, uid, chat_id, getattr(sent, "message_id", None), hold_id)


async def _ask_photo_choice_grouped(ctx, uid, chat_id, targets, file_id, *, reply_to_message_id=None,
                                    action_for=None, new_button=False):
    """SEC-R20 Q10/Q11 (tgweb 20/11): a loose photo that needs "which post?" -> the receipt goes out at once (once per
    group), a photo arriving while the question is still open joins that hold (the question says "N ảnh"), and one
    tap places the whole group.  Used by the summary-time path and the kept-post path alike."""
    pn = get_pronoun(uid).capitalize()
    pending = ctx.user_data.get("photo_ask")
    # FIX5b: only a question asked within QUIET_PHOTO_WINDOW takes the photo; a stale one gets a new question.
    joined = (db.add_photos_to_hold(uid, pending["hold_id"], [file_id])
              if pending and _photo_ask_fresh(uid, ctx) else None)
    if joined is not None:
        if pending.get("message_id"):
            await _best_effort(
                "photo_ask_count", lambda *a, **k: ctx.bot.edit_message_text(*a, **k),
                f"{pn} muốn ghép {len(joined)} ảnh này vào căn/bài nào ạ?\n{pending['body']}",
                chat_id=pending["chat_id"], message_id=pending["message_id"], reply_markup=pending["markup"])
            _arm_photo_question_timeout(ctx, uid, pending["chat_id"], pending["message_id"], pending["hold_id"])
        return
    await _ack_photo_batch(uid, {}, ctx, chat_id)
    hold_id = db.hold_photos_for_choice(uid, [file_id])
    kw = {"new_button": True} if new_button else {}
    buttons, body = (_photo_choice_rows(targets, hold_id, action_for, **kw) if action_for
                     else _photo_choice_rows(targets, hold_id, **kw))
    markup = InlineKeyboardMarkup(buttons)
    sent = await ctx.bot.send_message(
        chat_id, f"{pn} muốn ghép ảnh này vào căn/bài nào ạ?\n{body}", reply_markup=markup,
        **_quote_kwargs(reply_to_message_id, ctx.bot.send_message))
    ctx.user_data["photo_ask"] = {"hold_id": hold_id, "chat_id": chat_id, "body": body, "markup": markup,
                                  "message_id": getattr(sent, "message_id", None), "at": time.time()}
    _arm_photo_question_timeout(ctx, uid, chat_id, getattr(sent, "message_id", None), hold_id)


def _remaining_photo_choice(uid, listing_id, hold_id):
    """Offer every alternate destination for photos that did not fit.

    Returns (markup, body); ``body`` is the numbered "n. label" list that the
    message must show next to the numbered buttons (BTNFIT2)."""
    rows = _late_photo_drafts(uid, {"listing_id": listing_id})
    buttons, body = _photo_choice_rows(
        paste_drafts.photo_choice_targets(rows), hold_id, new_button=True)
    return InlineKeyboardMarkup(buttons), body


def _remaining_photo_choice_markup(uid, listing_id, hold_id):
    return _remaining_photo_choice(uid, listing_id, hold_id)[0]


async def _ask_forward_recent_listing(update, ctx, uid, listing, file_ids):
    entry, created = _store_stray(
        ctx, listing["id"], file_ids, caption="",
        chat_id=update.message.chat.id, uid=uid)
    label = listing_rules.listing_display_name(listing.get("parsed") or {})
    # PHOTOFIX7 A(1): a forwarded photo joining the open question updates its count instead of staying silent.
    await _show_stray_question(ctx, uid, update.message.chat.id, entry, label,
                               update.message.reply_text, edit=not created)
    _forward_state(ctx, update.message, "stray", listing_id=listing["id"])


def _stray_question_text(uid, label, count):
    """PHOTOFIX7 A: the loose-photo question names how many photos wait in it (one photo keeps the old text)."""
    pn = get_pronoun(uid)
    if count <= 1:
        return f"Ảnh này cho tin <b>{html.escape(label)}</b> phải không {pn}? 🤔"
    # L5-E (photofix8-1, Khanh duyệt 30/11): nhiều ảnh dùng câu mới, 1 ảnh giữ câu cũ.
    return f"{count} ảnh này là của tin <b>{html.escape(label)}</b> phải không {pn}?"


def _stray_question_markup(listing_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Đúng rồi", callback_data=f"stray:yes:{listing_id}")],
        [InlineKeyboardButton("📝 Tin mới", callback_data=f"stray:new:{listing_id}")],
    ])


async def _show_stray_question(ctx, uid, chat_id, entry, label, reply, *, edit):
    """Ask (or, edit=True, update in place) the 'Ảnh này cho tin X phải không?' question of one stray entry.
    The message id and time are kept on the entry, so a later photo edits this message and a later post text
    (join_stray_photos) can close it."""
    hold = paste_drafts.stray_hold_for_listing(uid, entry["listing_id"])
    count = len((hold or {}).get("photo_file_ids") or entry.get("file_ids") or [])
    text = _stray_question_text(uid, label, count)
    markup = _stray_question_markup(entry["listing_id"])
    mid = entry.get("message_id")
    editor = getattr(ctx.bot, "edit_message_text", None)
    if edit and mid and editor:
        try:
            await editor(chat_id=entry.get("chat_id") or chat_id, message_id=mid, text=text,
                         parse_mode="HTML", reply_markup=markup)
            log.info("stray question updated uid=%s listing=%s photos=%s", uid, entry["listing_id"], count)
            if hold:
                _arm_photo_question_timeout(ctx, uid, entry.get("chat_id") or chat_id, mid, hold["id"],
                                            stray_listing_id=entry["listing_id"])
            return
        except Exception:
            log.info("stray question not editable, asking again", exc_info=True)
    sent = await reply(text, parse_mode="HTML", reply_markup=markup)
    entry["message_id"] = getattr(sent, "message_id", None)
    entry["chat_id"] = entry.get("chat_id") or chat_id
    if hold:
        _arm_photo_question_timeout(ctx, uid, entry["chat_id"], entry["message_id"], hold["id"],
                                    stray_listing_id=entry["listing_id"])


def _bridge_same_lot(ctx, message_id, kind):
    """Return the live split-batch marker for one synthetic bridge update."""
    marker = ctx.user_data.get("bridge_same_lot") or {}
    if time.time() > float(marker.get("expires_at") or 0):
        ctx.user_data.pop("bridge_same_lot", None)
        return None
    if kind == "text" and marker.get("text_message_id") == message_id:
        return marker
    if kind == "photo" and message_id in (marker.get("photo_message_ids") or []):
        return marker
    return None


def _finish_bridge_same_lot(ctx, message_id):
    marker = ctx.user_data.get("bridge_same_lot") or {}
    anchors = list(marker.get("photo_message_ids") or [])
    if message_id in anchors:
        anchors.remove(message_id)
    if anchors:
        marker["photo_message_ids"] = anchors
    else:
        ctx.user_data.pop("bridge_same_lot", None)


def _same_bridge_source_lot(uid, bridge_source, incoming_message_id, candidate):
    """True when split text/photo Telegram messages came from one bridge batch."""
    channel = str(bridge_source or "").lower()
    incoming = bridge_db.source_for_message(uid, channel, incoming_message_id)
    target_mid = (candidate.get("row") or {}).get("reply_to_message_id")
    target = bridge_db.source_for_message(uid, channel, target_mid)
    return bool(incoming and target
                and incoming.get("src_ref") == target.get("src_ref"))


def _waiting_holds(candidates):
    """Text-only kept posts among bridge join candidates (the late-photo ask targets)."""
    return [c for c in candidates if c["target_kind"] == "hold"
            and not (c["row"].get("photo_file_ids") or [])]


def bridge_waiting_posts(broker_id, channel, now=None):
    """PHOTOMERGE 28/11: the posts a late photo of ``channel`` would be asked about.
    One source for the photo decision and for the promises made before the photo."""
    return _waiting_holds(review_queue.bridge_join_candidates(
        broker_id, time.time() if now is None else now, channel=channel))


async def _bridge_stray_ask(ctx, uid, chat_id, file_ids, candidates, bridge_source):
    """WAFIX4 (4): a loose bridge photo that joins no post of its channel, while a listing of that same
    channel was made in the last 2 hours, gets the Telegram question "Ảnh này cho tin X phải không?"
    (_handle_single_photo, stray) instead of going straight to "Cần xem".  Same-channel only
    (BRIDGEFIX3: a listing of another / unknown channel is never a target).  True when asked."""
    listing = next((c["row"] for c in candidates
                    if c["target_kind"] == "listing" and c["gap_s"] < 7200), None)
    if not listing:
        return False
    label = listing_rules.listing_display_name(listing.get("parsed") or {})
    entry, created = _store_stray(ctx, listing["id"], list(file_ids), caption="",
                                  chat_id=chat_id, uid=uid, forward_source=bridge_source)

    async def reply(text, **kw):
        return await ctx.bot.send_message(chat_id, text, **kw)

    await _show_stray_question(ctx, uid, chat_id, entry, label, reply, edit=not created)
    return True


def _merge_bridge_photo_hold(uid, hold_id, bridge_source):
    """WAFIX4 (4) R14.2: put this bridge photo hold into the previous loose-photo hold of the same channel
    (<= BRIDGE_JOIN_SUGGEST_S, no question on it), so photo, photo, text is one post as on Telegram.
    Returns the merged photo count, or None when there is nothing to merge into."""
    from intake import bridge_relay
    now = time.time()
    mine = paste_drafts.get_photo_hold(uid, hold_id)
    if not mine:
        return None
    older = [row for row in paste_drafts.list_photo_holds(uid, now=now)
             if row.get("id") != hold_id
             and row.get("forward_source") == bridge_source
             and not row.get("suggested_listing_id")
             and not (row.get("choice") or row.get("choice_json"))
             and 0 <= now - float(row.get("created_at") or 0) <= bridge_relay.BRIDGE_JOIN_SUGGEST_S]
    if not older:
        return None
    target = max(older, key=lambda row: float(row.get("created_at") or 0))
    photos = paste_drafts.add_photos_to_hold(uid, target["id"], list(mine.get("photo_file_ids") or []))
    if photos is None:
        return None
    paste_drafts.claim_photo_hold(uid, hold_id)
    return len(photos)


async def _route_bridge_photos(ctx, uid, chat_id, file_ids, bridge_source,
                               reply_to_message_id):
    """F10 decision shared by single photos and debounced albums."""
    # CHANNELQ: the bridge job calls this without an update; the photos act in their channel.
    with _cc.work_scope(_cc.of_source(bridge_source)):
        return await _route_bridge_photos_in_channel(
            ctx, uid, chat_id, file_ids, bridge_source, reply_to_message_id)


async def _route_bridge_photos_in_channel(ctx, uid, chat_id, file_ids, bridge_source,
                                          reply_to_message_id):
    from intake import bridge_relay
    same_lot = _bridge_same_lot(ctx, reply_to_message_id, "photo")
    # WAFIX4 (1): photos right after a post held on the duplicate question join that post, as typed (BWFIX A).
    if await _join_dup_text_held(ctx, uid, chat_id, file_ids):
        return True
    # BRIDGEFIX3: only posts of the photo's own channel are join targets.
    photo_ch = review_queue.channel_of_source(bridge_source)
    candidates = review_queue.bridge_join_candidates(uid, time.time(), channel=photo_ch)
    sure = [c for c in candidates
            if c["gap_s"] <= bridge_relay.BRIDGE_JOIN_SURE_S]
    recent = [c for c in candidates
              if c["gap_s"] <= bridge_relay.BRIDGE_JOIN_SUGGEST_S]
    # Persist first: an exception in parsing/card rendering must never lose the
    # bridge photos when the outbox worker drops its failed notification.
    hold_id = db.hold_photos_for_choice(
        uid, file_ids, forward_source=bridge_source)
    if len(sure) == 1:
        candidate = sure[0]
        same_lot = (same_lot or _same_bridge_source_lot(
            uid, bridge_source, reply_to_message_id, candidate))

        async def tell_merged(_listing_id=None, entry_ids=None):
            if same_lot:
                return
            # WAFIX5 R14.3: as on Telegram (PHOTOFIX7 B), photos put on a home can be taken back off it.
            markup = _unphoto_markup(ctx, _listing_id, entry_ids) if (_listing_id and entry_ids) else None
            with relay_as("photo_merged"):
                await ctx.bot.send_message(
                    chat_id,
                    f"Đã ghép {len(file_ids)} ảnh vào bài {candidate['label']}.",
                    reply_to_message_id=reply_to_message_id, reply_markup=markup)

        try:
            listing_id = None
            if candidate["target_kind"] == "hold":
                target = db.get_paste_draft(
                    candidate["target_id"], broker_id=uid)
                if target:
                    listing_id = await _complete_kept_photo(
                        uid, target, file_ids, ctx, before_summary=tell_merged)
                    if listing_id:
                        # WAFIX4 (5): as typed (_flush_late_photos), the text of another home right after takes them.
                        _note_moveable_photos(ctx, listing_id, file_ids, channel=bridge_source)
            else:
                result = review_queue.attach(
                    uid, hold_id, "listing", candidate["target_id"],
                    source="bot")
                if result.get("ok"):
                    await tell_merged(result.get("listing_id"), result.get("entry_ids"))
                    listing_id = result.get("listing_id")
                    await _send_current_confirming_card(
                        ctx, chat_id, uid, listing_id)
            if listing_id:
                paste_drafts.claim_photo_hold(uid, hold_id)
                if same_lot:
                    _finish_bridge_same_lot(ctx, reply_to_message_id)
                log.info("bridge join gap_s=%s level=sure photo_ch=%s target_ch=%s",
                         candidate["gap_s"], photo_ch, photo_ch)
                return True
        except Exception:
            log.exception("bridge join failed; photos kept for review")
            with relay_as("review_sent"):
                await ctx.bot.send_message(
                    chat_id,
                    f"Em chưa chắc {len(file_ids)} ảnh này thuộc bài nào, đã đưa vào mục Cần xem trong TrueNest để {get_pronoun(uid)} ghép.",
                    reply_to_message_id=reply_to_message_id)
            return True
    if len(recent) >= 2:
        choice = {"target": {key: recent[0][key] for key in
                              ("target_kind", "target_id", "label", "gap_s")},
                  "photo_count": len(file_ids)}
        paste_drafts.save_hold_choice(hold_id, choice)
        title = (recent[0]["label"] or "bài gần nhất")[:40]
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("Có", callback_data=f"editval:bridgejoin:yes:{hold_id}")],
            [InlineKeyboardButton("Không", callback_data=f"editval:bridgejoin:no:{hold_id}")],
        ])
        with relay_as("join_ask"):
            await ctx.bot.send_message(
                chat_id, f"Ghép {len(file_ids)} ảnh này vào bài «{title}»?",
                reply_markup=markup,
                reply_to_message_id=recent[0]["row"].get("reply_to_message_id"))
        log.info("bridge join gap_s=%s level=suggest photo_ch=%s target_ch=%s",
                 recent[0]["gap_s"], photo_ch, photo_ch)
        return True
    # BRIDGEFIX3 section 5: a late photo (> 10 min) and exactly one text-only post
    # kept in the same channel -> ask yes/no instead of dropping it into Cần xem.
    late = _waiting_holds(candidates)
    if len(late) == 1 and not sure and not recent:
        candidate = late[0]
        choice = {"target": {key: candidate[key] for key in
                              ("target_kind", "target_id", "label", "gap_s")},
                  "photo_count": len(file_ids)}
        paste_drafts.save_hold_choice(hold_id, choice)
        title = (candidate["label"] or "bài đang giữ")[:40]
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("Có", callback_data=f"editval:bridgejoin:yes:{hold_id}")],
            [InlineKeyboardButton("Không", callback_data=f"editval:bridgejoin:no:{hold_id}")],
        ])
        with relay_as("join_ask"):
            await ctx.bot.send_message(
                chat_id, f"Ghép {len(file_ids)} ảnh này vào bài «{title}»?",
                reply_markup=markup,
                reply_to_message_id=candidate["row"].get("reply_to_message_id"))
        log.info("bridge join gap_s=%s level=suggest photo_ch=%s target_ch=%s",
                 candidate["gap_s"], photo_ch, photo_ch)
        return True
    if len(late) >= 2 and not sure and not recent:
        # BRIDGETEXT C1 (Khanh 03/12): 2+ text posts wait in this channel -> ask which post the photo is for
        # (typed number), instead of sending it to Cần xem.  TODO-DUYET: question wording.
        targets = [{key: c[key] for key in ("target_kind", "target_id", "label", "gap_s")} for c in late[:8]]
        paste_drafts.save_hold_choice(hold_id, {"targets": targets, "photo_count": len(file_ids)})
        pn = get_pronoun(uid)
        rows = [[InlineKeyboardButton(numbered_label(i + 1, t["label"] or "bài đang giữ"),
                                      callback_data=f"editval:bridgejoin:pick:{hold_id}:{i}")]
                for i, t in enumerate(targets)]
        rows.append([InlineKeyboardButton("Không tin nào", callback_data=f"editval:bridgejoin:no:{hold_id}")])
        with relay_as("join_ask"):
            await ctx.bot.send_message(
                chat_id, f"{len(file_ids)} ảnh này là của bài nào {pn}?",
                reply_markup=InlineKeyboardMarkup(rows),
                reply_to_message_id=reply_to_message_id)
        log.info("bridge join level=pick_ask posts=%s photo_ch=%s", len(targets), photo_ch)
        return True
    try:
        if await _bridge_stray_ask(ctx, uid, chat_id, file_ids, candidates, bridge_source):
            paste_drafts.claim_photo_hold(uid, hold_id)
            log.info("bridge join level=stray_ask photo_ch=%s target_ch=%s", photo_ch, photo_ch)
            return True
    except Exception:
        log.exception("bridge stray question failed; photos kept for review")
    # WAFIX4 (4) R14.2: loose photos of one channel in a row wait as ONE item, so the post text
    # that follows takes them all (handle_forward_text joins a single waiting item), as typed.
    held_n = _merge_bridge_photo_hold(uid, hold_id, bridge_source) or len(file_ids)
    with relay_as("review_sent"):
        await ctx.bot.send_message(
            chat_id,
            f"Em chưa chắc {held_n} ảnh này thuộc bài nào, đã đưa vào mục Cần xem trong TrueNest để {get_pronoun(uid)} ghép.",
            reply_to_message_id=reply_to_message_id)
    log.info("bridge join gap_s=%s level=review photo_ch=%s target_ch=%s",
             candidates[0]["gap_s"] if candidates else None, photo_ch,
             photo_ch if candidates else "none")
    return True


async def _route_forward_loose(update, ctx, uid, file_ids, *, is_album):
    msg = update.message
    state = ctx.user_data.get("forward_join")
    if (state and state.get("kind") == "dup_held"
            and state.get("source") == get_forward_source(msg)
            and db._now() - (state.get("at") or 0) <= DUP_HELD_PHOTO_WINDOW):
        # Text forwarded first is waiting on the duplicate question: its
        # album joins that held post instead of starting a photo-only one.
        dc = ctx.user_data.get("dup_check") or {}
        if dc.get("draft_id") == state.get("draft_id") and not dc.get("answered"):
            row = db.add_photos_to_draft(uid, state["draft_id"], file_ids)
            if row:
                _forward_state(ctx, msg, "dup_held", draft_id=row["id"])
                pn = get_pronoun(uid)
                await update.message.reply_text(
                    f"Em đã ghép ảnh vào bài này rồi 📸 {pn.capitalize()} chọn "
                    f"giúp em cách xử lý tin trùng ở trên nhé.")
                return
    origin = getattr(msg, "forward_origin", None)
    forwarded_by_person = (
        getattr(origin, "type", None) in ("user", "hidden_user")
        or getattr(msg, "forward_from", None) is not None
        or bool(getattr(msg, "forward_sender_name", None)))
    person_origin_key = _forward_person_origin_key(msg)
    matching_text_rows = paste_drafts.matching_forward_text_drafts(
        uid, person_origin_key) if forwarded_by_person and is_album else []
    action = db.forward_photo_action(
        state, is_album=is_album, source=get_forward_source(msg),
        origin_ts=forward_origin_ts(msg),
        album_starts_new=forwarded_by_person,
        has_matching_text_draft=bool(matching_text_rows), sent_at=_sent_ts(msg))

    # Ordinary Telegram forwards keep the established state-driven join.  The
    # bridge-only candidate picker below must not leak into this path.
    all_text_rows = [
        row for row in db.list_paste_drafts(uid)
        if (row.get("raw_text") or "").strip()]
    if action == "join_text":
        row = db.get_paste_draft(state.get("draft_id"), broker_id=uid)
        if row:
            listing_id = await _complete_kept_photo(uid, row, file_ids, ctx)
            if listing_id:
                _forward_state(ctx, msg, "closed" if is_album else "open",
                               listing_id=listing_id)
                if get_forward_source(msg) in ("Zalo", "WhatsApp"):
                    # WAFIX4 (5): as typed, the text of another home right after takes these photos.
                    _note_moveable_photos(ctx, listing_id, file_ids, channel=get_forward_source(msg))
            return
        action = "route"
    if action == "add_draft":
        row = db.add_photos_to_draft(uid, state.get("draft_id"), file_ids)
        if row:
            _forward_state(ctx, msg, "photos", draft_id=row["id"], album=False)
            await update.message.reply_text("📸 Em đã nhận thêm ảnh cho tin đăng này.")
            return
        action = "route"
    if action == "attach_open":
        listing = db.get_listing(state.get("listing_id"))
        if listing and listing.get("broker_id") == uid:
            accepted, refused = photo_rules.can_add(
                photo_rules.photo_count(listing), len(file_ids))
            if accepted:
                entries = listing_photos.list_entries(listing)
                for file_id in file_ids[:accepted]:
                    entries = listing_photos.add_entry(entries, telegram_file_id=file_id)
                listing_history.update_as_broker(listing["id"], photos=entries)
                _start_photo_store(
                    listing["id"],
                    [entry["id"] for entry in entries[-accepted:]])
                _forward_state(ctx, msg, "open", listing_id=listing["id"])
            if refused and not state.get("photo_cap_told"):
                await update.message.reply_text(photo_rules.REASON_MESSAGES[refused])
                state["photo_cap_told"] = True
            return
        action = "route"
    if action == "extend_hold":
        photos = db.add_photos_to_hold(uid, state.get("hold_id"), file_ids)
        if photos is not None:
            _forward_state(ctx, msg, "held", hold_id=state["hold_id"])
            return
        action = "route"
    if action == "extend_stray":
        if _extend_stray(ctx, uid, state.get("listing_id"), file_ids):
            _forward_state(ctx, msg, "stray", listing_id=state["listing_id"])
            return
        action = "route"
    if (action == "start"
            and get_forward_source(msg) not in ("Zalo", "WhatsApp")):
        await _start_forward_photo_draft(update, ctx, uid, file_ids,
                                         is_album=is_album)
        return

    bridge_source = get_forward_source(msg)
    if bridge_source in ("Zalo", "WhatsApp"):
        await _route_bridge_photos(
            ctx, uid, msg.chat.id, file_ids, bridge_source, msg.message_id)
        return

    text_rows = matching_text_rows or all_text_rows
    if text_rows:
        await _ask_forward_text_choice(update, ctx, uid, text_rows, file_ids)
        return
    recent = db.list_broker_listings(
        uid, limit=1, statuses=["submitted", "draft", "pending_info",
                                "rented", "expired"])
    if recent and db._now() - (recent[0].get("created_at") or 0) < 7200:
        await _ask_forward_recent_listing(update, ctx, uid, recent[0], file_ids)
        return
    await _start_forward_photo_draft(update, ctx, uid, file_ids,
                                     is_album=is_album)

_BOT_FIELD_LABELS = listing_rules.LISTING_FIELD_LABELS_VI


def bot_field_error_message(error, value=None, broker_id=None):
    """Vietnamese retry prompt for a DB listing ``FieldError``."""
    suggested = None
    if error.reason in ("price_maybe_millions", "price_maybe_thousands"):
        suggested = error.suggested_value
    return listing_rules.listing_error_text(error.field, error.reason, suggested,
                                            broker_id=broker_id)


def _dropped_field_messages(dropped, values, broker_id=None):
    messages = []
    from db.listings import _check_parsed_value
    for field in dropped:
        value = (values or {}).get(field)
        try:
            _check_parsed_value(field, value)
        except db.FieldError as exc:
            messages.append(bot_field_error_message(exc, value, broker_id=broker_id))
        else:
            messages.append(
                f"{_BOT_FIELD_LABELS.get(field, field)} chưa hợp lệ. "
                f"{get_pronoun(broker_id).capitalize()} nhập lại giúp em nhé.")
    return messages


def _try_bot_field_update(listing_id, field, value):
    """Strict single-field write converted to a broker-facing retry prompt."""
    try:
        db.update_listing_field(listing_id, field, value,
                                changed_by="broker")
    except db.FieldError as exc:
        return bot_field_error_message(exc, value)
    return None

async def on_new_listing_prompt(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """User tapped 📝 Gửi tin mới — ask whether they have a listing ready
    or want guided step-by-step help."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    refusal = listing_rules.listing_rate_limit_attempt(uid, source="bot")
    if refusal:
        await q.edit_message_text(
            refusal["text_vi"],
            reply_markup=menu_button_keyboard(),
        )
        return
    # clear any stale guided state
    ctx.user_data.pop("guided", None)
    await natural_delay(update)
    await q.edit_message_text(
        f"{get_pronoun(uid).capitalize()} muốn tạo tin đăng theo cách nào ạ?",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✍️ Nhập từ đầu (em hỏi từng bước)",
                                  callback_data="guided:mode:guided")],
            [InlineKeyboardButton("📋 Nhập từ tin có sẵn",
                                  callback_data="guided:mode:free")],
        ]),
    )


def _ai_reads_enabled():
    return (db.settings.get("LISTING_AI")
            and bool(os.environ.get("ANTHROPIC_API_KEY", "").strip()))


def _maybe_prefetch_ai(buf):
    """AIEARLY 07/11 (owner popup): start the AI read while the collect window
    runs, so the card does not wait 5 s + the AI.  Same text = one call."""
    try:
        raw = "\n".join(buf.get("texts") or [])
        if not raw.strip() or buf.get("ai_prefetched") == raw:
            return
        if not _ai_reads_enabled():
            return
        kind, _reason = listing_parser.intake_verdict(
            raw, photo_context=bool(buf.get("photos")))
        if kind in ("renter_request", "not_rental"):
            return
        buf["ai_prefetched"] = raw
        task = asyncio.get_running_loop().create_task(
            asyncio.to_thread(listing_ai.prefetch, raw))
        buf.setdefault("_ai_prefetch_tasks", []).append(task)
    except Exception:
        log.exception("AI prefetch not started")


async def ask_late_photo_choice(update, ctx, uid, text, buf):
    """SEC-R20 H7-3-11 (Khanh 20/11): photos wait one window for a kept post to take them; a NEW post typed inside
    it makes two candidates (the kept post and this one, both without photos), so the bot asks which one the photos
    belong to and creates nothing until the broker taps.  Returns False when the text could not be kept."""
    _buffers.pop(uid, None)
    row_new, _dropped = _keep_paste_buffer(
        uid, {"texts": [text], "photos": [], "chat_id": buf["chat_id"]},
        reply_to_message_id=_incoming_reply_target(update, uid))
    old = db.get_paste_draft(buf["late_target"]["id"]) if hasattr(db, "get_paste_draft") else buf["late_target"]
    rows = [r for r in (old or buf["late_target"], row_new) if r]
    if len({r["id"] for r in rows}) < 2:
        return False
    hold_id = db.hold_photos_for_choice(uid, buf["photos"])
    targets = paste_drafts.photo_choice_targets(rows)
    buttons, body = _photo_choice_rows(targets, hold_id)
    sent = await ctx.bot.send_message(
        buf["chat_id"],
        f"{get_pronoun(uid).capitalize()} muốn ghép ảnh này vào căn/bài nào ạ?\n{body}",
        reply_markup=InlineKeyboardMarkup(buttons))
    _arm_photo_question_timeout(ctx, uid, buf["chat_id"], getattr(sent, "message_id", None), hold_id)
    return True


# Khanh 01/12 (docs/design/photo-latest-post-2026-12-01.md): a captionless photo (or album) that comes within 10
# minutes of the broker's LATEST post goes into that post AT ONCE, even with a summary card waiting (reverses the
# FIX5b "hold quietly 5 minutes" of the card case).  The latest post is the newest of: the waiting card, the queued
# cards, the kept text posts.  A latest post that is already PUBLISHED does not take it (the old yes/no question).
PHOTO_MOVE_WINDOW = 120            # text of a NEW home within 2 minutes of the photo takes the photo (Khanh 01/12)
PHOTO_BACK_TTL = 24 * 3600            # a "Trả ảnh về bài cũ" entry lives 24 h


def _latest_post_for_photo(ctx, uid, confirming):
    """("card" | "queued" | "draft", row) for the post a captionless photo belongs to right now, else None
    (no post, older than LATE_PHOTO_AUTO_WINDOW, the newest post is published or was refused with "Không phải bài này")."""
    now = db._now()
    cands = []
    card = db.get_listing((confirming or {}).get("listing_id"))
    if card:
        cands.append(("card", card))
    for item in ctx.user_data.get(_cc.QK()) or []:
        queued = db.get_listing(item.get("listing_id"))
        if queued and not any(queued["id"] == c[1]["id"] for c in cands):
            cands.append(("queued", queued))
    for row in db.list_paste_drafts(uid):
        if (row.get("raw_text") or "").strip() and row.get("source") != "duplicate_hold":
            cands.append(("draft", row))
    if not cands:
        return None
    best = cands[0]
    for cand in cands[1:]:
        if (cand[1].get("created_at") or 0) >= (best[1].get("created_at") or 0):
            best = cand
    created = best[1].get("created_at") or 0
    if now - created > paste_drafts.LATE_PHOTO_AUTO_WINDOW or best[1].get("photo_declined"):
        return None
    ids = {c[1]["id"] for c in cands}
    recent = db.list_broker_listings(uid, limit=1, statuses=["submitted", "draft", "pending_info", "rented", "expired"])
    if recent and recent[0]["id"] not in ids and (recent[0].get("created_at") or 0) > created:
        return None                # the newest post is already published: the yes/no question stays
    return best


async def _photo_into_latest_post(ctx, uid, chat_id, photos, confirming, *, update=None, single=False,
                                  photo_ack_sent=False, reply_to=None):
    """Khanh 01/12: route a captionless photo/album while a summary card waits.  Returns None (no rule applies, the
    caller goes on), "card" (the waiting card is the latest post: the caller adds it to the card as before) or
    "handled" (done here, the broker was told)."""
    if quiet_photos_waiting(uid):
        return None
    latest = _latest_post_for_photo(ctx, uid, confirming)
    if not latest:
        return None
    kind, row = latest
    if kind == "card":
        return "card"
    if kind == "draft":
        existing = _buffers.get(uid)
        if existing:
            if (existing.get("late_target") and not any(t.strip() for t in existing["texts"])
                    and existing["late_target"].get("id") == row["id"]):
                existing["photos"].extend(photos)           # a second photo inside the 5 s window: the same unit
                existing["deadline"] = time.time() + COLLECT_WINDOW
                _wake_flush(uid, ctx, existing)
                return "handled"
            return None
        route = {"kind": "attach_recent", "row": row, "rows": [row]}
        if single:
            await _ack_photo_batch(uid, {}, ctx, chat_id, file_id=photos[0])
            photo_ack_sent = True
        await _hold_late_photos(uid, ctx, chat_id, list(photos), route, photo_ack_sent=photo_ack_sent,
                                offer_bill=single)
        return "handled"
    # a queued card (its post already became a summary behind the waiting one)
    hold_id = db.hold_photos_for_choice(uid, list(photos))
    done = review_queue.attach(uid, hold_id, "listing", row["id"], source="bot")
    pn = get_pronoun(uid)
    if not done.get("ok"):
        await ctx.bot.send_message(
            chat_id, done.get("text_vi") or f"Em chưa ghép được ảnh vào bài này, {pn} thử lại giúp em nhé.")
        return "handled"
    _start_photo_store(row["id"], done["entry_ids"])
    label = paste_drafts.photo_target_label(db.get_listing(row["id"]) or row)
    text = f"Em đã thêm {done['added']} ảnh vào bài {label} rồi nhé 📸"
    if done.get("text_vi"):
        text += "\n" + done["text_vi"]
    await ctx.bot.send_message(chat_id, text, reply_markup=_unphoto_markup(ctx, row["id"], done["entry_ids"]))
    _note_moveable_photos(ctx, row["id"], list(photos)[:done["added"]])
    return "handled"


def _note_moveable_photos(ctx, listing_id, photos, channel=None):
    """Remember the photos just put into a post: text of ANOTHER home within PHOTO_MOVE_WINDOW takes them over.
    channel (WAFIX4): 'Zalo'/'WhatsApp' when the photos came over that bridge; only text of the same channel moves them."""
    old = ctx.user_data.get("photo_moveable") or {}
    kept = list(old.get("photos") or []) if old.get("listing_id") == listing_id else []
    ctx.user_data["photo_moveable"] = {"listing_id": listing_id, "photos": kept + list(photos), "at": db._now(),
                                       "channel": channel}


def _moveable_state(ctx, uid):
    st = ctx.user_data.get("photo_moveable")
    if not st:
        return None
    if db._now() - (st.get("at") or 0) > PHOTO_MOVE_WINDOW:
        ctx.user_data.pop("photo_moveable", None)
        return None
    listing = db.get_listing(st["listing_id"])
    if not listing or listing.get("broker_id") != uid or listing.get("status") != "draft":
        ctx.user_data.pop("photo_moveable", None)
        return None
    return {**st, "listing": listing}


_HOME_KEYS = ("primary_phone", "district", "street", "building_name", "bedrooms", "property_type")


def _text_names_another_home(text, listing):
    """True when the text states an identity field (phone, district, street, building, bedrooms, type) that differs
    from the listing's.  A price fix or text that names nothing of these is the same home (an edit)."""
    stated = listing_parser.stated_fields(listing_parser.parse_listing(text))
    parsed = listing.get("parsed") or {}
    for key in _HOME_KEYS:
        new, old = stated.get(key), parsed.get(key)
        if new in (None, "") or old in (None, ""):
            continue
        if key in ("district", "street", "building_name"):
            if listing_rules._place_key(new) != listing_rules._place_key(old):
                return True
        elif key == "primary_phone":
            if normalize_phone(str(new)) != normalize_phone(str(old)):
                return True
        elif str(new).strip().lower() != str(old).strip().lower():
            return True
    return False


def moved_text_takes_photos(ctx, uid, text, channel=None):
    """bot.on_text gate: photos went into a post <= PHOTO_MOVE_WINDOW ago and this text is the post of ANOTHER home.
    channel: the bridge the text came over (None = typed on Telegram); photos move only within one channel."""
    st = _moveable_state(ctx, uid)
    if not st or st.get("channel") != channel:
        return False
    if not (paste_drafts.intake_route(text, photo_context=True)[0] == "new_post"
            or listing_rules.photo_first_text_is_post(text, st["listing"])):
        return False
    return _text_names_another_home(text, st["listing"])


async def move_recent_photos(update, ctx, uid, text, *, forward_source=None):
    """Khanh 01/12: photo first, text of a new home right after -> the photos leave the old post for the new one, and
    the broker is told once (with "Trả ảnh về bài cũ").  forward_source (WAFIX4): the text came over the bridge."""
    st = _moveable_state(ctx, uid)
    if not st:
        return False
    old = st["listing"]
    photos = [p for p in st["photos"] if p]
    entries = listing_photos.list_entries(old)
    gone = [e for e in entries if e.get("telegram_file_id") in photos]
    if not gone:
        ctx.user_data.pop("photo_moveable", None)
        return False
    for entry in gone:
        entries, _ = listing_photos.delete_entry(entries, entry["id"])
    listing_history.update_as_broker(old["id"], photos=entries)
    ctx.user_data.pop("photo_moveable", None)
    old_label = paste_drafts.photo_target_label(old)
    if forward_source:   # WAFIX4: a bridge post keeps its channel
        handled = False
    else:
        recent = db.list_broker_listings(
            uid, limit=1, statuses=["submitted", "draft", "pending_info", "rented", "expired"])
        handled = await route_photo_intake(update, ctx, uid, text, photos, recent_listing=bool(recent))
    if not handled:
        await _post_text_with_photos(update, ctx, uid, text, photos, forward_source=forward_source)
    new_label = paste_drafts.photo_target_label({"raw_text": text})
    token = secrets.token_hex(4)
    ctx.user_data.setdefault("photo_back", {})[token] = {
        "listing_id": old["id"], "photos": photos, "at": time.time()}
    pn = get_pronoun(uid)
    await ctx.bot.send_message(
        update.message.chat.id,
        f"Em đã chuyển {len(photos)} ảnh vừa gửi sang bài mới «{new_label}», vì chữ của bài này tới ngay sau ảnh. "
        f"Nếu ảnh thuộc bài cũ «{old_label}», {pn} bấm «Trả ảnh về bài cũ».",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
            "Trả ảnh về bài cũ", callback_data=f"paste:photoback:{token}")]]))
    return True


async def _photos_back_to_old_post(q, ctx, uid, token):
    """"Trả ảnh về bài cũ": take the moved photos off the post that took them and put them back on the old one."""
    pending = (ctx.user_data.get("photo_back") or {}).pop(token, None)
    old = db.get_listing(pending["listing_id"]) if pending else None
    if (not pending or not old or old.get("broker_id") != uid
            or time.time() - (pending.get("at") or 0) > PHOTO_BACK_TTL):
        await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.")
        return
    photos = list(pending["photos"])
    on_old = {e.get("telegram_file_id") for e in listing_photos.list_entries(old)}
    if all(p in on_old for p in photos):      # a restart restored the state from before the first tap
        await q.edit_message_text("Bài này đã hết hạn hoặc đã được xử lý.")
        return
    for listing in db.list_broker_listings(uid, limit=20, statuses=["draft", "pending_info", "submitted"]):
        if listing["id"] == old["id"]:
            continue
        entries = listing_photos.list_entries(listing)
        hit = [e for e in entries if e.get("telegram_file_id") in photos]
        if hit:
            for entry in hit:
                entries, _ = listing_photos.delete_entry(entries, entry["id"])
            listing_history.update_as_broker(listing["id"], photos=entries)
    entries = listing_photos.list_entries(old)
    added = []
    for file_id in photos:
        entries = listing_photos.add_entry(entries, telegram_file_id=file_id)
        added.append(entries[-1]["id"])
    listing_history.update_as_broker(old["id"], photos=entries)
    _start_photo_store(old["id"], added)
    await q.edit_message_text(
        f"Em đã trả {len(photos)} ảnh về bài cũ «{paste_drafts.photo_target_label(old)}» rồi nhé ✓")


async def _hold_late_photos(uid, ctx, chat_id, photos, route, *, photo_ack_sent=False, offer_bill=True):
    """SEC-R20 H7-3-11 (Khanh 20/11, rule 5/11): photos that would attach to a kept post wait one collection window
    first.  A post typed inside it goes WITH these photos (the broker sent photos, then the next post); with no text
    the window ends and the photos attach to the kept post as before (LATEPHOTO)."""
    buf = {"texts": [], "photos": list(photos), "deadline": time.time() + COLLECT_WINDOW, "chat_id": chat_id,
           "album": True, "late_target": route["row"], "late_kind": route["kind"],
           "photo_ack_sent": photo_ack_sent}
    _buffers[uid] = buf
    await _ack_photo_batch(uid, buf, ctx, chat_id, offer_bill=offer_bill)   # PHOTOACK: the receipt never waits for the window
    asyncio.create_task(_flush_after(uid, ctx, buf))


# FIX5 (Khanh 29/11, "cho 5' thôi"): a photo without text that would ASK "which post?" is held quietly first.  The
# text of a post from the same broker within this window takes it (one post, card as for photo + caption); with no
# such text the window ends and the old question is asked.  Memory only: a restart inside the window loses the hold.
QUIET_PHOTO_WINDOW = 5 * 60
_quiet_photos = {}                # uid -> {"photos", "chat_id", "at", "reply_to", "timer", "photo_ack_sent"}


# L5-E (Khanh quyết 30/11): a "which post?" photo question (loose photo or stray photo) nobody taps in 30 minutes
# loses its buttons.  The photos are already a "Ảnh chờ chọn bài" row of Cần xem (paste_photo_holds, 5 days, listed
# by review_queue._collect), so nothing is sent and no reminder goes out.  Memory timer like the quiet hold: a
# restart inside the 30 minutes leaves the buttons on the old question (they still work, the row is durable).
# FIX4-4 (30/11): the deadline is stored on the hold row; bot._post_init calls restore_photo_question_timers.
PHOTO_QUESTION_WAIT = 30 * 60
_question_timers = {}             # (uid, hold_id) -> asyncio TimerHandle


def _arm_photo_question_timeout(ctx, uid, chat_id, message_id, hold_id, *, stray_listing_id=None,
                                wait=None, persist=True):
    """(Re)start the 30-minute timer of one photo question message.  FIX4-4: the deadline is also written on the hold
    row (paste_photo_holds.question_due), so ``restore_photo_question_timers`` can finish the job after a restart."""
    if not (message_id and hold_id):
        return
    wait = PHOTO_QUESTION_WAIT if wait is None else wait
    key = (uid, str(hold_id))
    old = _question_timers.pop(key, None)
    if old is not None:
        old.cancel()
    if persist:
        try:
            paste_drafts.set_photo_question_due(uid, hold_id, chat_id, message_id, wait, stray_listing_id)
        except Exception:
            log.exception("photo question deadline not stored uid=%s hold=%s", uid, hold_id)
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    _question_timers[key] = loop.call_later(
        wait,
        lambda: loop.create_task(_photo_question_timed_out(
            ctx, uid, chat_id, message_id, hold_id, stray_listing_id=stray_listing_id)))


def _forget_photo_question_due(uid, hold_id):
    try:
        paste_drafts.clear_photo_question_due(uid, hold_id)
    except Exception:
        log.exception("photo question deadline not cleared uid=%s hold=%s", uid, hold_id)


def _clear_photo_question_timeout(uid, hold_id):
    handle = _question_timers.pop((uid, str(hold_id)), None)
    if handle is not None:
        handle.cancel()
    _forget_photo_question_due(uid, hold_id)


async def restore_photo_question_timers(bot, ctx_factory):
    """FIX4-4 (L5-E after a restart): a deadline already past -> take the buttons off now; one still ahead -> arm the
    timer again for the time left.  The deadline lives on the hold row, so nothing depends on the old process."""
    for row in paste_drafts.list_photo_questions_due():
        uid, hold_id = row["broker_id"], row["id"]
        if (uid, str(hold_id)) in _question_timers:
            continue
        try:
            ctx = ctx_factory(uid)
            chat_id, message_id = row.get("question_chat_id") or uid, row["question_message_id"]
            stray = row.get("question_stray") or None
            left = row["question_left"]
            if left <= 0:
                await _photo_question_timed_out(ctx, uid, chat_id, message_id, hold_id, stray_listing_id=stray)
            else:
                _arm_photo_question_timeout(ctx, uid, chat_id, message_id, hold_id, stray_listing_id=stray,
                                            wait=left, persist=False)
        except Exception:
            log.exception("could not restore a photo question timer uid=%s hold=%s", uid, hold_id)


async def _photo_question_timed_out(ctx, uid, chat_id, message_id, hold_id, *, stray_listing_id=None):
    """30 minutes without a tap: take the buttons off the old question; the photos wait in Cần xem."""
    _question_timers.pop((uid, str(hold_id)), None)
    _forget_photo_question_due(uid, hold_id)
    if not paste_drafts.get_photo_hold(uid, hold_id):
        return                    # answered, dropped or expired meanwhile: nothing to do
    pending = ctx.user_data.get("photo_ask")
    if pending and pending.get("hold_id") == hold_id:
        ctx.user_data.pop("photo_ask", None)
    if stray_listing_id is not None:
        _take_stray(ctx, stray_listing_id)
    editor = getattr(ctx.bot, "edit_message_reply_markup", None)
    if editor:
        await _best_effort("photo_question_timeout", editor,
                           chat_id=chat_id, message_id=message_id, reply_markup=None)
    log.info("photo question timed out uid=%s hold=%s: buttons removed, photos stay in Cần xem", uid, hold_id)


def _photo_ask_open(uid, ctx):
    """Q11: a loose-photo question is still open (its hold not answered/expired), so a new photo joins it."""
    pending = ctx.user_data.get("photo_ask")
    return bool(pending and db.add_photos_to_hold(uid, pending["hold_id"], []) is not None)


def _photo_ask_fresh(uid, ctx, now=None):
    """FIX5b (TEST7 29/11): Q11 "photos in a row are one question" holds only for a question asked within
    QUIET_PHOTO_WINDOW.  An older question (kept 5 days, never answered) no longer swallows a new photo: TEST7 ca 3
    showed the photo silently joining a question from the day before, so no question and no post ever came."""
    pending = ctx.user_data.get("photo_ask")
    if not pending:
        return False
    now = time.time() if now is None else now
    if now - (pending.get("at") or 0) > QUIET_PHOTO_WINDOW:
        return False
    return _photo_ask_open(uid, ctx)


def _quiet_photo_first(uid, ctx, route):
    """FIX5b: True when a loose photo without text waits quietly for the post text instead of asking "which post?"
    or attaching to a kept post.  route kind: "ask" (kept posts, or the summary card + another post), anything else
    (no question would be asked).  LATEPHOTO / PNP stay: ONE kept post waiting (attach, attach_recent) still takes
    the photo after the 5-second window (open question for Khanh: photo then text with one old kept post)."""
    from core import group_intake
    if quiet_photos_waiting(uid) or group_intake.releasing_held_photo():
        return True
    if route.get("kind") == "ask":
        return not _photo_ask_fresh(uid, ctx)
    return False


def quiet_photos_waiting(uid, now=None):
    entry = _quiet_photos.get(uid)
    now = time.time() if now is None else now
    return bool(entry and entry["photos"] and now - entry["at"] <= QUIET_PHOTO_WINDOW)


async def _update_hold_notice(ctx, chat_id, entry, text):
    """Review 29/11 #6: one notice per quiet hold; a photo that joins edits it (count), no new message each photo."""
    mid = entry.get("notice_msg")
    editor = getattr(ctx.bot, "edit_message_text", None)
    if mid and editor:
        try:
            await editor(chat_id=chat_id, message_id=mid, text=text)
            return
        except Exception:
            log.info("quiet hold notice not editable, sending a new one", exc_info=True)
    try:
        sent = await ctx.bot.send_message(chat_id, text)
    except (NetworkError, TimedOut):   # MGFIX 14/12: a lost notice never loses the photos
        log.warning("quiet hold notice not delivered chat=%s", chat_id, exc_info=True)
        return
    entry["notice_msg"] = getattr(sent, "message_id", None)


async def _hold_quiet_photos(uid, ctx, chat_id, photos, *, reply_to_message_id=None, photo_ack_sent=False,
                             ack=True, offer_bill=True):
    """Hold loose photos (no question) for QUIET_PHOTO_WINDOW; later loose photos join the same hold.
    ack=False: the caller says its own line (the Sửa path adopts the hold at once)."""
    entry = _quiet_photos.get(uid)
    if entry is not None and quiet_photos_waiting(uid):
        entry["photos"].extend(photos)
        quiet_store.save_quiet_hold(uid, entry["photos"], chat_id=entry["chat_id"], reply_to=entry.get("reply_to"),
                                    ack_sent=entry.get("photo_ack_sent", False), held_at=entry["at"])
        log.info("quiet photo hold joined uid=%s photos=%s", uid, len(entry["photos"]))
        if ack:
            # PHOTOFIX6 C: a photo that joins a hold was silent; now it is acknowledged (and logged above).
            await _update_hold_notice(ctx, chat_id, entry, _photo_hold_text(uid, "more", n=len(entry["photos"])))
        return
    if entry is not None and entry.get("timer"):
        entry["timer"].cancel()
    entry = {"photos": list(photos), "chat_id": chat_id, "at": time.time(),
             "reply_to": reply_to_message_id, "photo_ack_sent": photo_ack_sent, "timer": None}
    _quiet_photos[uid] = entry
    quiet_store.save_quiet_hold(uid, entry["photos"], chat_id=chat_id, reply_to=reply_to_message_id,
                                ack_sent=photo_ack_sent, held_at=entry["at"])
    log.info("quiet photo hold uid=%s photos=%s", uid, len(entry["photos"]))
    if ack:
        await _ack_photo_batch(uid, entry, ctx, chat_id, held=True, offer_bill=offer_bill)   # PHOTOACK: receipt at once, no question
    loop = asyncio.get_running_loop()
    entry["timer"] = loop.call_later(
        QUIET_PHOTO_WINDOW, lambda: loop.create_task(_quiet_photos_expired(uid, ctx, entry)))


async def restore_quiet_photos(bot, ctx_factory):
    """FIX5c: at start-up, put back the quiet holds the last stop cut off.  A hold still inside its 5 minutes goes on
    waiting for the rest of them; an older one is routed at once as if its window had just ended (the old question)."""
    now = time.time()
    loop = asyncio.get_running_loop()
    for row in quiet_store.load_quiet_holds():
        uid = row["broker_id"]
        if not row["photo_file_ids"] or uid in _quiet_photos:
            quiet_store.forget_quiet_hold(uid)
            continue
        try:
            ctx = ctx_factory(uid)
            entry = {"photos": list(row["photo_file_ids"]), "chat_id": row.get("chat_id") or uid, "at": row["held_at"],
                     "reply_to": row.get("reply_to"), "photo_ack_sent": bool(row.get("ack_sent")), "timer": None}
            _quiet_photos[uid] = entry
            left = max(0.0, QUIET_PHOTO_WINDOW - (now - row["held_at"]))
            log.info("quiet photo hold restored uid=%s photos=%s left=%.0fs", uid, len(entry["photos"]), left)
            entry["timer"] = loop.call_later(
                left, lambda u=uid, c=ctx, e=entry: loop.create_task(_quiet_photos_expired(u, c, e)))
        except Exception:
            log.exception("could not restore a quiet photo hold")


async def _quiet_photos_expired(uid, ctx, entry):
    """No post text came in the window: route the photos as before FIX5 (question, late photo, photo-first)."""
    if _quiet_photos.get(uid) is not entry:
        return
    _quiet_photos.pop(uid, None)
    quiet_store.forget_quiet_hold(uid)
    photos, chat_id = entry["photos"], entry["chat_id"]
    log.info("quiet photo hold expired uid=%s photos=%s", uid, len(photos))
    confirming = ctx.user_data.get(_cc.CK())
    if confirming and not _buffers.get(uid):
        # FIX5b: the summary card was on screen (on_photo 0b): the same A-or-B question as before, with "Căn mới".
        targets = _summary_photo_targets(ctx, uid, confirming)
        if len(targets) >= 2:
            current_id = confirming.get("listing_id")
            await _ask_quiet_photo_choice(
                uid, ctx, entry, targets,
                lambda target: ("cur" if (target["kind"] == "listing" and target["id"] == current_id)
                                else "list" if target["kind"] == "listing" else "pick"))
            return
    route = db.route_photo(uid, photos, "")
    if route["kind"] == "attach_recent" and len(paste_drafts.waiting_photo_posts(uid)) > 1:
        # PHOTOFIX6 A applies to a photo that just arrived; a hold that ran out its 5 minutes keeps the old question.
        route = {"kind": "ask", "rows": route["rows"]}
    if route["kind"] in ("attach", "attach_recent") and not _buffers.get(uid):
        await _hold_late_photos(uid, ctx, chat_id, photos, route, photo_ack_sent=True)
        return
    if route["kind"] == "join_photo_first":
        db.add_photos_to_draft(uid, route["row"]["id"], photos)
        await ctx.bot.send_message(chat_id, "📸 Em đã nhận thêm ảnh cho tin đăng này.")
        return
    if route["kind"] == "ask":
        # L5-E (Khanh quyết 30/11): the kept-post question (no summary card) also gets "Căn mới", as the card case
        # does; paste:new opens a new post from these photos (review_queue.make_new).
        await _ask_quiet_photo_choice(uid, ctx, entry, paste_drafts.photo_choice_targets(route["rows"]),
                                      lambda target: "pick", new_button=True)
        return
    _keep_paste_buffer(uid, {"texts": [], "photos": photos, "chat_id": chat_id})


async def _ask_quiet_photo_choice(uid, ctx, entry, targets, action_for, *, new_button=True):
    """FIX5 rule (Khanh 29/11): after the quiet window the question is asked WITH "Căn mới".  It is a new question
    (a stale one never takes these photos); photos arriving while it is fresh join it (Q11)."""
    photos, chat_id = entry["photos"], entry["chat_id"]
    hold_id = db.hold_photos_for_choice(uid, photos)
    buttons, body = _photo_choice_rows(
        targets, hold_id, action_for, new_button=new_button, drop_button=True)
    markup = InlineKeyboardMarkup(buttons)
    pn = get_pronoun(uid).capitalize()
    sent = await ctx.bot.send_message(
        chat_id, f"{pn} muốn ghép ảnh này vào căn/bài nào ạ?\n{body}", reply_markup=markup,
        **_quote_kwargs(entry.get("reply_to"), ctx.bot.send_message))
    ctx.user_data["photo_ask"] = {"hold_id": hold_id, "chat_id": chat_id, "body": body, "markup": markup,
                                  "message_id": getattr(sent, "message_id", None), "at": time.time()}
    _arm_photo_question_timeout(ctx, uid, chat_id, getattr(sent, "message_id", None), hold_id)


async def join_quiet_photos(update, ctx, uid, text):
    """The broker's post text inside the window: it goes WITH the held photos, as a photo + caption would.
    False (photos still held) when the text is not a new post for the shared router."""
    entry = _quiet_photos.get(uid)
    if not quiet_photos_waiting(uid):
        return False
    _quiet_photos.pop(uid, None)
    recent = db.list_broker_listings(
        uid, limit=1, statuses=["submitted", "draft", "pending_info", "rented", "expired"])
    if recent and db._now() - (recent[0].get("created_at") or 0) >= 7200:
        recent = []
    log.info("quiet photo hold joined text uid=%s photos=%s", uid, len(entry["photos"]))
    if await route_photo_intake(update, ctx, uid, text, list(entry["photos"]), recent_listing=bool(recent)):
        quiet_store.forget_quiet_hold(uid)
        if entry.get("timer"):
            entry["timer"].cancel()
        return True
    if listing_rules.photo_first_text_is_post(text, _quiet_card(ctx)):
        # FIX5b: a short post ("Studio Nguyễn Văn Thoại 6,5tr") the shared router leaves to the open context (the
        # card would read it as a price edit): it is the post of the held photos, collected like photo + caption.
        quiet_store.forget_quiet_hold(uid)
        if entry.get("timer"):
            entry["timer"].cancel()
        await _post_text_with_photos(update, ctx, uid, text, entry["photos"])
        return True
    _quiet_photos[uid] = entry
    return False


async def _post_text_with_photos(update, ctx, uid, text, photos, *, forward_source=None):
    """A short post text that takes held photos: collected like photo + caption (FIX5b tail, shared by PHOTOFIX7).
    forward_source 'Zalo'/'WhatsApp' (WAFIX4): the post came over that bridge, its card stays in that channel."""
    chat_id = update.message.chat.id
    if not await _allow_new_listing(ctx, uid, chat_id, subject="Ảnh"):
        return
    buf = _buffers.get(uid)
    if buf:
        await _detach_and_flush_buffer(uid, buf, ctx)
    next_buf = {"texts": [text], "photos": list(photos), "deadline": time.time(),  # ui-timer
                "chat_id": chat_id, "photo_ack_sent": True}
    if forward_source:
        next_buf["forward_source"] = forward_source
    await _process_buffer(uid, next_buf, ctx, check_rental_relevance=True,
                          **({"reply_to_message_id": update.message.message_id} if forward_source else {}))


def _open_stray_question(uid, now=None, channel=None):
    """PHOTOFIX7 A(2): the 'Ảnh này cho tin X phải không?' question asked within QUIET_PHOTO_WINDOW, else None.
    An older one (kept 5 days for Cần xem) never takes a new post's text (same window as FIX5b's old question)."""
    hold = paste_drafts.fresh_stray_hold(uid, QUIET_PHOTO_WINDOW, now=now)
    # NOCROSSJOIN 27/11 (WAFIX4): only text of the photos' own channel ('' / None = typed on Telegram) takes them.
    if hold and (hold.get("forward_source") or None) != (channel or None):
        return None
    return hold


def stray_text_takes_photos(uid, text):
    """bot.on_text gate (PHOTOFIX7 A(2)): a stray question is open and this text is ANOTHER home's post (price and
    a street/building other than the asked listing's, or a full post: listing_rules.photo_first_text_is_post).
    A price fix or the same street keeps the question as it was."""
    hold = _open_stray_question(uid)
    if not hold:
        return False
    return listing_rules.photo_first_text_is_post(text, db.get_listing(hold["suggested_listing_id"]))


async def join_stray_photos(update, ctx, uid, text):
    """PHOTOFIX7 A(2): the photos of the open stray question go with the new post; the question is closed."""
    hold = _open_stray_question(uid)
    if not hold:
        return False
    taken = review_queue.take_stray(uid, hold["id"])
    if not taken.get("ok"):
        return False
    listing_id = hold["suggested_listing_id"]
    entry = _take_stray(ctx, listing_id) or {}
    photos = list(taken["hold"].get("photo_file_ids") or [])
    chat_id = update.message.chat.id
    log.info("stray question joined post text uid=%s listing=%s photos=%s", uid, listing_id, len(photos))
    closed = f"Em đã ghép {len(photos)} ảnh vào tin mới {get_pronoun(uid)} vừa gửi ✓"   # photofix8-2
    mid = entry.get("message_id")
    editor = getattr(ctx.bot, "edit_message_text", None)
    if mid and editor:
        await _best_effort("stray_closed", editor, chat_id=entry.get("chat_id") or chat_id,
                           message_id=mid, text=closed)
    recent = db.list_broker_listings(
        uid, limit=1, statuses=["submitted", "draft", "pending_info", "rented", "expired"])
    if recent and db._now() - (recent[0].get("created_at") or 0) >= 7200:
        recent = []
    if await route_photo_intake(update, ctx, uid, text, photos, recent_listing=bool(recent)):
        return True
    await _post_text_with_photos(update, ctx, uid, text, photos)
    return True


def _quiet_card(ctx):
    confirming = ctx.user_data.get(_cc.CK())
    return db.get_listing(confirming.get("listing_id")) if confirming else None


def quiet_text_takes_photos(ctx, uid, text):
    """bot.on_text gate: photos are held quietly and this text is the post that takes them (FIX5/FIX5b)."""
    if not quiet_photos_waiting(uid):
        return False
    return (paste_drafts.intake_route(text, photo_context=True)[0] == "new_post"
            or listing_rules.photo_first_text_is_post(text, _quiet_card(ctx)))


async def _flush_late_photos(uid, buf, ctx):
    """The window ended with no post text: give the photos to the kept post."""
    row, photos = buf["late_target"], buf["photos"]
    if buf.get("late_kind") == "attach_recent":
        return await _attach_recent_photos(uid, row, photos, ctx, buf["chat_id"],
                                           photo_ack_sent=buf.get("photo_ack_sent", False))
    listing_id = await _complete_kept_photo(uid, row, photos, ctx, photo_ack_sent=buf.get("photo_ack_sent", False))
    if listing_id:
        _note_moveable_photos(ctx, listing_id, photos)   # Khanh 01/12: text of a new home within 2 min takes them
    return listing_id


async def _flush_after_inner(uid, ctx, expected_buf=None):
    # Wait until the buffer deadline passes (extended by each new photo/text).
    # Fixes: broker sending photos one-by-one slowly would get split listings.
    target = expected_buf if expected_buf is not None else _buffers.get(uid)
    while True:
        buf = _buffers.get(uid)
        if not buf or buf is not target:
            return
        now = time.time()
        wait = buf["deadline"] - now
        if wait <= 0:
            break
        _maybe_prefetch_ai(buf)
        # Text during an album: the album may pull the deadline in to text + 2 s,
        # so look again every 0.5 s.  Otherwise every 1 s, so a text that grows
        # during the window is read early again (AIEARLY 07/11).  Wake just
        # after the deadline, not 0.5 s late.
        step = 0.5 if buf.get("text_during_album") else 1
        await asyncio.sleep(min(wait + 0.05, step))
    buf = _buffers.get(uid)
    if buf is not target:
        return
    # A manual album can begin just before the text basket expires but only
    # become routable after its own quiet window.  Let that album merge first.
    original_deadline = buf.get("deadline", time.time())
    # Bounded by step count as well as by the clock: a stalled or frozen clock
    # must never turn this wait into a busy loop (20 x 0.5 s = the same 10 s).
    hold_steps = 0
    while (album_collecting(uid) and time.time() < original_deadline + 10
           and hold_steps < 20):
        hold_steps += 1
        buf["album_hold"] = True
        await asyncio.sleep(0.5)
        if _buffers.get(uid) is not target:
            return
        buf = _buffers.get(uid)
    if album_collecting(uid):
        log.info("basket hold timeout uid=%s", uid)
    buf = _buffers.get(uid)
    if buf is not target:
        return
    if buf and buf.get("web_photo_target"):
        _buffers.pop(uid, None)
        await _flush_web_photo_target(uid, buf, ctx)
        return
    if buf and buf.get("late_target") and not any(t.strip() for t in buf["texts"]):
        _buffers.pop(uid, None)
        await _flush_late_photos(uid, buf, ctx)
        return
    if not buf or (not buf["texts"] and not buf["photos"]):
        if buf and buf.get("guided"):
            # Guided photo step: picking photos often takes longer than
            # 5s (and "no photos" has its own button). Keep the buffer so
            # the photos still land in the guided flow; the first one that
            # arrives restarts the timer (_wake_flush).
            buf["idle"] = True
            return
        _buffers.pop(uid, None)
        return
    if buffer_ready(buf.get("texts"), buf.get("photos"),
                    guided=buf.get("guided", False)):
        _buffers.pop(uid, None)
        await _process_buffer(uid, buf, ctx,
                              allow_no_photo_draft=buf.get("allow_no_photo_draft", False),
                              check_rental_relevance=buf.get("check_rental_relevance", False))
        return
    # An incomplete manual collection becomes a durable kept post at the end
    # of its window and leaves RAM exactly once.
    incomplete = db.should_keep_buffer(
        buf.get("texts"), buf.get("photos"), guided=buf.get("guided", False))
    if incomplete:
        if _buffers.get(uid) is not buf:
            return
        _buffers.pop(uid, None)
        row = None
        dropped = False
        reply_to_message_id = buf.get("reply_to_message_id")
        row, dropped = _keep_paste_buffer(
            uid, buf, reply_to_message_id=reply_to_message_id)
        if row:
            buf["paste_draft_id"] = row["id"]
            buf["paste_draft_dropped"] = dropped
        if row:
            await _deliver_kept_notice(
                uid, buf, ctx, row,
                _kept_notice(row, dropped=dropped, broker_id=uid, bridge=_buf_from_bridge(buf)),
                reply_to_message_id=reply_to_message_id)
            return
        if uid not in _buffers:
            _buffers[uid] = buf
    n_photos = len(buf["photos"])
    n_texts = len([t for t in buf["texts"] if t.strip()])
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    parts = []
    if n_texts:
        parts.append(f"{n_texts} đoạn text")
    if n_photos:
        parts.append(f"{n_photos} ảnh")
    desc = " + ".join(parts) or "trống"
    try:
        await ctx.bot.send_message(
            buf["chat_id"],
            f"Em nhận được {desc} rồi. {get_pronoun(uid).capitalize()} gửi đủ chưa ạ? 🤔",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ Đủ rồi, xử lý đi",
                                      callback_data="buf:done")],
                [InlineKeyboardButton("📸 Đợi em gửi thêm",
                                      callback_data="buf:more")],
            ]))
    except Exception:
        if _buffers.get(uid) is target:
            _buffers.pop(uid, None)
            await _process_buffer(
                uid, target, ctx,
                allow_no_photo_draft=target.get(
                    "allow_no_photo_draft", False),
                check_rental_relevance=target.get(
                    "check_rental_relevance", False))


async def _recover_failed_buffer(uid, buf, ctx):
    """Keep a popped intake basket durably and tell its broker once."""
    if not buf:
        return
    row = None
    if not buf.get("listing_id"):
        row, _dropped = _keep_paste_buffer(
            uid, buf,
            reply_to_message_id=buf.get("reply_to_message_id"),
            processing_failed=True)
    if row and paste_drafts.is_cap_pending(row):
        await _ask_cap(ctx, buf.get("chat_id") or uid, row, uid)
        return None
    await ctx.bot.send_message(
        buf.get("chat_id") or uid,
        (f"Em chưa xử lý được bài này, nhưng đã giữ lại nội dung và ảnh rồi. "
         f"{get_pronoun(uid).capitalize()} thử lại sau giúp em nhé."))
    return row


async def _flush_after(uid, ctx, expected_buf=None):
    """Detached buffer flush that never leaks an unexpected exception."""
    with _cc.work_scope(_buffer_channel(uid, expected_buf)):   # CHANNELQ
        target = expected_buf if expected_buf is not None else _buffers.get(uid)
        return await _run_intake_task(
            "intake buffer flush",
            lambda: _flush_after_inner(uid, ctx, expected_buf),
            lambda: _recover_failed_buffer(uid, target, ctx))


def _buffer_channel(uid, buf=None):
    """CHANNELQ: the channel whose basket a timer flushes. The timer task normally
    inherits it from the update that opened the basket; a caller without that context
    (restart recovery) names the basket, or the broker has exactly one open basket."""
    if buf is not None:
        held = next((key for key, value in dict.items(_buffers) if value is buf), None)
        if isinstance(held, tuple):
            return held[1]
        if held is not None:
            return "telegram"
        return _cc.of_source(buf.get("forward_source"))
    if _buffers.get(uid) is not None:
        return _cc.origin()
    open_in = [key[1] for key in dict.keys(_buffers)
               if isinstance(key, tuple) and key[0] == uid]
    return open_in[0] if len(open_in) == 1 else _cc.origin()


def _wake_flush(uid, ctx, buf):
    """Something was added to a buffer whose timer had stopped while it was
    still empty (guided photo step) -- start the 'đủ chưa?' timer again."""
    if buf.pop("idle", False):
        asyncio.create_task(_flush_after(uid, ctx, buf))


async def buf_confirm_done(update, ctx):
    """Broker confirmed buffer is complete — process it."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    buf = _buffers.pop(uid, None)
    if not buf:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} gửi lại giúp em nhé 😅")
        return
    gd = ctx.user_data.get("guided")
    if gd and buf.get("guided") and GUIDED_STEPS[gd["step"]] == "photos":
        # guided photo step done — keep photos, move to description step
        gd["answers"]["photos"] = buf["photos"]
        gd["step"] = GUIDED_STEPS.index("description")
        await q.edit_message_text("Đã nhận đủ ảnh. ✓")
        await _guided_show(update, ctx, edit=False)
        return
    await q.edit_message_text("Ok, em đang xử lý... ⏳")
    await _process_buffer(
        uid, buf, ctx,
        check_rental_relevance=buf.get("check_rental_relevance", False))


async def buf_confirm_more(update, ctx):
    """Broker wants to send more — extend deadline by 30s."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    buf = _buffers.get(uid)
    if not buf:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} gửi lại giúp em nhé 😅")
        return
    buf["deadline"] = time.time() + 30
    await q.edit_message_text(
        f"{get_pronoun(uid)} cứ gửi tiếp nhé, em sẽ chờ thêm 30s 📥")
    asyncio.create_task(_flush_after(uid, ctx, buf))


def _stray_hold_for_callback(uid, listing_id):
    """The open loose-photo question a stray:* button points at (row, not chat memory)."""
    if listing_id:
        return paste_drafts.stray_hold_for_listing(uid, listing_id)
    return paste_drafts.latest_stray_hold(uid)


async def stray_confirm_yes(update, ctx, listing_id=None):
    """Stray photo belongs to the suggested recent listing — attach it."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    hold = _stray_hold_for_callback(uid, listing_id)
    _take_stray(ctx, listing_id)              # the chat copy goes either way
    if not hold:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} gửi lại giúp em nhé 😅")
        return
    listing_id = hold["suggested_listing_id"]
    done = review_queue.attach(uid, hold["id"], "listing", listing_id, source="bot")
    if not done.get("ok"):
        if done.get("reason") == "bad_target":
            await q.edit_message_text("Tin này không còn nữa 😅")
        elif done.get("reason") == "photo_cap" and done.get("text_vi"):
            await q.edit_message_text(done["text_vi"])
        else:
            await q.edit_message_text(
                f"Hết hạn rồi, {get_pronoun(uid)} gửi lại giúp em nhé 😅")
        return
    _start_photo_store(listing_id, done["entry_ids"])
    cap_note = f"\n{done['text_vi']}" if done.get("text_vi") else ""
    await q.edit_message_text(
        f"Đã thêm ảnh vào tin rồi {get_pronoun(uid)} ✓ 📸 "
        f"(tổng {done['total']} ảnh){cap_note}")


async def start_photos_for_listing(update, ctx, uid, listing_id):
    """Arm the next incoming photos for an owned pending web listing."""
    listing = db.get_listing(listing_id)
    if (not listing or listing.get("broker_id") != uid
            or listing.get("status") == "deleted"):
        await update.message.reply_text(f"Không tìm thấy tin này hoặc tin không thuộc về {get_pronoun(uid)}.")
        return
    p = listing.get("parsed") or {}
    label = listing_rules.listing_display_name(p)
    await _disarm_web_photo_target(ctx, uid)
    # The deadline is checked on every incoming photo; no second collection
    # timer is needed alongside the normal COLLECT_WINDOW buffer timer.
    target = {"listing_id": listing_id, "expires_at": time.time() + 600}
    ctx.user_data["web_photo_target"] = target
    await update.message.reply_text(
        f"Đang chờ ảnh cho tin <b>{html.escape(str(label))}</b>. {get_pronoun(uid).capitalize()} gửi ảnh ngay nhé 📸",
        parse_mode="HTML")


async def _disarm_web_photo_target(ctx, uid=None):
    """Cancel a web-photo handoff and any not-yet-flushed batch."""
    target = ctx.user_data.pop("web_photo_target", None)
    if uid is not None:
        buf = _buffers.get(uid)
        if buf and buf.get("web_photo_target"):
            _buffers.pop(uid, None)


async def disarm_web_photo_target_on_command(update, ctx):
    """Commands are an explicit exit from the mini-app photo handoff."""
    await _disarm_web_photo_target(ctx, update.effective_user.id)


async def _flush_web_photo_target(uid, buf, ctx):
    """Commit one deep-link photo batch through the normal pending-info path."""
    target = ctx.user_data.get("web_photo_target")
    if not target or target.get("listing_id") != buf.get("listing_id"):
        return
    await _disarm_web_photo_target(ctx, uid)
    listing = db.get_listing(buf["listing_id"])
    if (not listing or listing.get("broker_id") != uid
            or listing.get("status") == "deleted"):
        await ctx.bot.send_message(buf["chat_id"], "Tin này không còn nữa.")
        return
    await _handle_photo_answer(
        None, ctx, {"listing_id": listing["id"], "field": "photos",
                    "remaining": []}, list(buf["photos"]),
        "\n".join(x for x in buf.get("texts", []) if x))


async def stray_confirm_new(update, ctx, listing_id=None):
    """Stray photo is for a new listing — start a fresh buffer."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    hold = _stray_hold_for_callback(uid, listing_id)
    _take_stray(ctx, listing_id)              # the chat copy goes either way
    if not hold:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} gửi lại giúp em nhé 😅")
        return
    if not (hold.get("caption") or "").strip():
        # Owner 8/11 (Q4): photos with no text wait for their text like any photo-first post
        # (same as the mini app's "Tạo tin mới"); no 5-second basket.
        made = review_queue.make_new(
            uid, hold["id"], source="bot", chat_id=q.message.chat_id)
        if not made.get("ok"):
            await q.edit_message_text(
                f"Hết hạn rồi, {get_pronoun(uid)} gửi lại giúp em nhé 😅")
            return
        await q.edit_message_text(
            _kept_notice(made["row"], dropped=made["dropped"], broker_id=uid),
            reply_markup=_kept_markup(made["row"]))
        return
    taken = review_queue.take_stray(uid, hold["id"])
    if not taken.get("ok"):
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} gửi lại giúp em nhé 😅")
        return
    sp = taken["hold"]
    from core.utils import _buffers, COLLECT_WINDOW
    old_buf = _buffers.pop(uid, None)
    buf = {"texts": [sp["caption"]] if sp.get("caption") else [],
           "photos": list(sp.get("photo_file_ids") or []),
           "deadline": time.time() + COLLECT_WINDOW,
           "chat_id": sp.get("chat_id") or q.message.chat_id,
           "check_rental_relevance": bool(sp.get("caption"))}
    _buffers[uid] = buf
    await q.edit_message_text(
        f"Tin đăng mới nhé! {get_pronoun(uid).capitalize()} gửi thêm nội dung hoặc ảnh giúp em 📥 (em chờ 5s)")
    asyncio.create_task(_flush_after(uid, ctx, buf))
    if (not old_buf or old_buf.get("guided")
            or old_buf.get("web_photo_target")):
        return
    try:
        if buffer_ready(old_buf.get("texts"), old_buf.get("photos"),
                        guided=False):
            await _process_buffer(
                uid, old_buf, ctx,
                allow_no_photo_draft=old_buf.get(
                    "allow_no_photo_draft", False),
                check_rental_relevance=old_buf.get(
                    "check_rental_relevance", False))
        elif db.should_keep_buffer(
                old_buf.get("texts"), old_buf.get("photos"), guided=False):
            await _keep_and_tell(uid, old_buf, ctx)
    except Exception:
        log.warning("old stray buffer processing failed", exc_info=True)
        await ctx.bot.send_message(
            old_buf.get("chat_id") or uid,
            f"Em chưa xử lý được phần trước, {get_pronoun(uid)} gửi lại giúp em nhé.")


# ---------------------------------------------------------------- full pre-save confirmation

def _pending_forward_album(uid, msg, fwd_source):
    """Return the live forwarded album that this forwarded text completes."""
    for entry in reversed(list(_media_groups.values())):
        if (entry.get("uid") != uid or not entry.get("task")
                or not entry.get("is_forward") or entry.get("caption")):
            continue
        action = db.forward_text_action(
            entry.get("forward_join"), source=fwd_source,
            origin_ts=forward_origin_ts(msg), sent_at=_sent_ts(msg))
        if action == "complete_photos":
            return entry
    return None


FORWARD_ALBUM_WAIT = 8

# SILENCE A2/A3 (Khanh 01/12): the broker bot is Vietnamese only (no language setting), so one vi copy each.
AI_BUDGET_NOTICE = "⏳ Hôm nay em đọc bài bằng cách đơn giản hơn, {pn} kiểm lại thông tin giúp em nhé."
AI_DEGRADED_NOTICE = "⏳ Em đang đọc chậm hơn bình thường, {pn} kiểm lại thông tin giúp em nhé."
READING_RECEIPT_TEXT = "Em nhận bài{fwd_note} của {pn} rồi 📥 Em đang đọc..."
JOINED_TEXT_NOTICE = "Em ghép chữ này vào bài đang gom 📎"


def reading_receipt_text(uid, forward_source=None):
    """The one 'Em nhận bài … Em đang đọc' sentence (typed text, forward, album, basket) so every route reads alike."""
    fwd_note = f" (chuyển tiếp từ {forward_source})" if forward_source else ""
    return READING_RECEIPT_TEXT.format(fwd_note=fwd_note, pn=get_pronoun(uid))


async def tell_text_joined(ctx, chat_id, state=None, fwd_source=None):
    """SILENCE A3: text appended to an open basket / pending album got only a heart, and the heart is dropped
    when the send budget is short.  One plain line, best effort, never raises.  Silent when the unit already
    told the broker (photo ack / waiting-for-text line) or comes from the Zalo/WhatsApp bridge (LANEFAIR)."""
    state = state or {}
    if (fwd_source or state.get("forward_source")) in ("Zalo", "WhatsApp"):
        return
    if state.get("photo_ack_sent") or state.get("photo_wait_sent") or state.get("receipt_message_id"):
        return
    await _best_effort("joined notice", ctx.bot.send_message, chat_id, JOINED_TEXT_NOTICE)


async def _wait_forward_album_in_progress(uid):
    """FWDRACE (btn10 07/11): the album's 2 s debounce ended and it is being
    saved (draft row, then the notice, then the forward_join hint).  A text
    arriving in that gap saw no live album and no hint yet and became a second
    post.  Wait for the save so the text joins the photos."""
    tasks = [entry["flush_task"] for entry in list(_media_groups.values())
             if entry.get("uid") == uid and entry.get("is_forward")
             and entry.get("processing") and not entry.get("caption")
             and entry.get("flush_task") is not None
             and entry["flush_task"] is not asyncio.current_task()
             and not entry["flush_task"].done()]
    if tasks:
        await asyncio.wait(tasks, timeout=FORWARD_ALBUM_WAIT)


async def handle_forward_text(update, ctx, uid, text, fwd_source):
    """Route one forwarded text post, joining an open photo-only buffer."""
    msg = update.message
    same_lot = _bridge_same_lot(ctx, msg.message_id, "text")
    clean = strip_forward_noise(text)
    if not clean:
        await msg.reply_text(
            f"Tin chuyển tiếp này trống, {get_pronoun(uid)} kiểm tra lại giúp em nhé 😅",
            reply_to_message_id=msg.message_id)
        return
    if fwd_source in ("Zalo", "WhatsApp") and fb_link.is_link_only(clean):
        # FBLINK2 12/12: a Facebook link alone over the bridge gets the FBLINK sentence (never opened, no AI),
        # back on the broker's own Zalo/WA chat as every other reply of this update (CHANNELQ relay).
        await ctx.bot.send_message(msg.chat.id, fb_link.reply_text(uid), reply_to_message_id=msg.message_id)
        return
    if await _forward_relevance_refusal(update, ctx, uid, clean):
        return
    if fwd_source in ("Zalo", "WhatsApp"):
        # WAFIX3 (02/12): a rented / deposited notice over the bridge goes the same way as the same text
        # typed on Telegram (the rented question), not into a new post waiting for photos.
        from listings import feat_rented_msg
        if await feat_rented_msg.handle_notice(update, uid, clean):
            return
        # WAFIX4 (5): as typed on Telegram (bot.on_text, Khanh 01/12), photos that just went into a post of
        # this channel move to the post of ANOTHER home whose text comes right after ("Trả ảnh về bài cũ").
        if (not (_buffers.get(uid) or {}).get("texts")
                and moved_text_takes_photos(ctx, uid, clean, channel=fwd_source)
                and await move_recent_photos(update, ctx, uid, clean, forward_source=fwd_source)):
            return
        from intake import bridge_relay
        now = time.time()
        holds = [row for row in paste_drafts.list_photo_holds(uid, now=now)
                 if row.get("forward_source") == fwd_source
                 and 0 <= now - float(row.get("created_at") or 0)
                 <= bridge_relay.BRIDGE_JOIN_SUGGEST_S]
        holds.sort(key=lambda row: float(row.get("created_at") or 0), reverse=True)
        if len(holds) == 1:
            claimed = paste_drafts.claim_photo_hold(uid, holds[0]["id"], now=now)
            if claimed:
                row, _ = db.create_paste_draft(
                    uid, msg.chat.id, raw_text="",
                    photo_file_ids=list(claimed.get("photo_file_ids") or []),
                    source="photo", forward_source=fwd_source, now=claimed.get("created_at"))
                listing_id = await complete_photo_first_text(
                    uid, row, clean, ctx, reply_to_message_id=msg.message_id,
                    forward_text=True)
                if listing_id:
                    with relay_as("photo_merged"):
                        await ctx.bot.send_message(
                            msg.chat.id,
                            f"Đã ghép {len(claimed.get('photo_file_ids') or [])} ảnh vào bài {clean[:40]}.",
                            reply_to_message_id=msg.message_id)
                    log.info("bridge join gap_s=%s level=sure photo_ch=%s target_ch=%s",
                             int(now - float(claimed.get("created_at") or now)),
                             review_queue.channel_of_source(fwd_source),
                             review_queue.channel_of_source(fwd_source))
                    return
        elif len(holds) >= 2:
            row, _dropped = db.create_paste_draft(
                uid, msg.chat.id, raw_text=clean, photo_file_ids=[],
                source="text", forward_source=fwd_source,
                reply_to_message_id=msg.message_id, now=now)
            nearest = holds[0]
            count = len(nearest.get("photo_file_ids") or [])
            received = datetime.datetime.fromtimestamp(
                float(nearest.get("created_at") or now),
                datetime.timezone(datetime.timedelta(hours=7))).strftime("%H:%M")
            paste_drafts.save_hold_choice(nearest["id"], {
                "mode": "text_to_photos", "text_draft_id": row["id"],
                "photo_count": count, "label": clean[:40]})
            markup = InlineKeyboardMarkup([
                [InlineKeyboardButton("Có", callback_data=f"editval:bridgejoin:yes:{nearest['id']}")],
                [InlineKeyboardButton("Không", callback_data=f"editval:bridgejoin:no:{nearest['id']}")],
            ])
            with relay_as("join_ask"):
                await ctx.bot.send_message(
                    msg.chat.id,
                    f"Ghép tin này vào {count} ảnh nhận lúc {received}?",
                    reply_markup=markup, reply_to_message_id=msg.message_id)
            log.info("bridge join gap_s=%s level=suggest photo_ch=%s target_ch=%s",
                     int(now - float(nearest.get("created_at") or now)),
                     review_queue.channel_of_source(fwd_source),
                     review_queue.channel_of_source(fwd_source))
            return
    await _wait_forward_album_in_progress(uid)
    pending_album = _pending_forward_album(uid, msg, fwd_source)
    if pending_album:
        pending_album["caption"] = clean
        await tell_text_joined(ctx, update.effective_chat.id, pending_album, fwd_source)
        return
    buf = _buffers.get(uid)
    if (buf and buf.get("album") and not buf.get("guided")
            and buf.get("photos")
            and not buf.get("texts")):
        buf["texts"].append(clean)
        buf["check_rental_relevance"] = True
        buf["deadline"] = time.time() + COLLECT_WINDOW  # ui-timer
        if not buf.get("forward_source"):
            buf["forward_source"] = fwd_source
        _wake_flush(uid, ctx, buf)
        await tell_text_joined(ctx, update.effective_chat.id, buf, fwd_source)
        return
    # FWDSPLIT (6/11): forwarded photos already wait for exactly this text.
    # Join them first; the duplicate question is asked on the joined post at
    # save time (_finalize_after_confirm).  Asking it here on the bare text
    # left the photos as one draft and the text as another.
    early_state = ctx.user_data.get("forward_join")
    if db.forward_text_action(
            early_state, source=fwd_source,
            origin_ts=forward_origin_ts(msg), sent_at=_sent_ts(msg)) == "complete_photos":
        row = db.get_paste_draft(early_state.get("draft_id"), broker_id=uid)
        if row:
            refusal = listing_rules.listing_rate_limit_attempt(
                uid, source="bot", subject="Tin này")
            if refusal:
                await msg.reply_text(refusal["text_vi"],
                                     reply_markup=menu_button_keyboard())
                return
            listing_id = await complete_photo_first_text(
                uid, row, clean, ctx,
                reply_to_message_id=msg.message_id, forward_text=True)
            _forward_state(
                ctx, msg, "closed",
                **({"listing_id": listing_id} if listing_id else {}))
            return
    # WAFIX4 (1): a post sent over the Zalo/WA bridge is the broker's own post, as typed on Telegram,
    # not a forward of someone else's: the near-duplicate check that only forwards get
    # (paste_drafts.route_intake `if forwarded`) asked "giống tin … chọn giúp" where Telegram makes
    # the new post.  The exact same post again is still asked (find_same_post, typed or not).
    action, reason = paste_drafts.route_intake(
        clean, uid,
        {"allow_search": False, "accept_context": False,
         "photo_file_ids": [],
         "skip_field_dup": fwd_source in ("Zalo", "WhatsApp")},
        forwarded=fwd_source not in ("Zalo", "WhatsApp"), has_photos=False)
    if action == "repeat":
        await send_repeat_received(update, ctx, uid)
        return
    if action in ("duplicate_ask", "same_post"):
        held_id = await hold_duplicate_intake(
            update, ctx, uid, clean, [], reason,
            forward_source=fwd_source)
        if held_id:
            # Its album usually follows within a second: let it join this
            # held post (button run 6/11 TEXTFIRST).
            _forward_state(ctx, msg, "dup_held", draft_id=held_id)
        return
    if action == "same_post_waiting":
        await send_same_post_waiting(update, ctx, uid, reason)
        return
    refusal = listing_rules.listing_rate_limit_attempt(
        uid, source="bot", subject="Tin này")
    if refusal:
        await msg.reply_text(refusal["text_vi"], reply_markup=menu_button_keyboard())
        return
    state = ctx.user_data.get("forward_join")
    action = db.forward_text_action(
        state, source=fwd_source, origin_ts=forward_origin_ts(msg),
        sent_at=_sent_ts(msg))
    if action == "complete_photos":
        row = db.get_paste_draft(state.get("draft_id"), broker_id=uid)
        if row:
            listing_id = await complete_photo_first_text(
                uid, row, clean, ctx,
                reply_to_message_id=msg.message_id, forward_text=True)
            _forward_state(
                ctx, msg, "closed",
                **({"listing_id": listing_id} if listing_id else {}))
            return
        action = "keep_text"
    photo_first = db.route_text(uid)
    buf = {
        "texts": [clean],
        "photos": [],
        "deadline": time.time(),
        "chat_id": msg.chat.id,
        "forward_source": fwd_source,
        "forward_origin_key": _forward_person_origin_key(msg),
    }
    before = {item["id"] for item in db.list_paste_drafts(uid)}
    await _process_buffer(
        uid, buf, ctx, reply_to_message_id=msg.message_id,
        merge_photo_id=photo_first["id"] if photo_first else None)
    row = next((item for item in db.list_paste_drafts(uid)
                if item["id"] not in before), None)
    if row:
        burst = (state.get("burst", 1) + 1
                 if action == "keep_text_again" else 1)
        _forward_state(ctx, msg, "text", draft_id=row["id"], burst=burst)
        if fwd_source in ("Zalo", "WhatsApp") and not same_lot:
            # Điều phối 27/11 (A, sau C1): Zalo/WA nhận đúng một câu là câu giữ bài (chép theo C1,
            # đủ 10 phút + 5 ngày + Hủy); bỏ câu "Đã nhận tin, … 10 phút" riêng của khung 25/11.
            bridge_db.mark_text_wait_sent(row["id"], uid)


async def _process_buffer(uid, buf, ctx, *args, **kwargs):
    """CHANNELQ (Khanh 27/11): a post becomes a card in its OWN channel's slot (or waits
    in that channel's queue), whatever update or job flushed it."""
    with _cc.work_scope(_buffer_channel(uid, buf) if buf is not None else _cc.origin()):
        return await _process_buffer_in_channel(uid, buf, ctx, *args, **kwargs)


async def _process_buffer_in_channel(uid, buf, ctx, field_overrides=None,
                          reply_to_message_id=None, allow_no_photo_draft=False,
                          merge_photo_id=None, check_rental_relevance=False,
                          duplicate_old=None, suppress_confirmation=False,
                          before_summary=None):
    chat_id = buf["chat_id"]
    raw = "\n".join(buf["texts"])
    photos = list(buf["photos"])
    if check_rental_relevance and raw.strip():
        t_verdict0 = time.time()
        intake_kind, relevance_reason = listing_parser.intake_verdict(
            raw, photo_context=(
                bool(photos) and not buf.get("strict_photo_relevance", False)))
        if intake_kind == "renter_request":
            # V6.6 (i): timing marks only, no behaviour change - so the next staging try can show where 30-50 s goes.
            t_verdict1 = time.time()
            await _send_renter_suggestion_to_chat(
                ctx, uid, chat_id, raw,
                reply_to_message_id=reply_to_message_id)
            t_sent = time.time()
            log.info("client-request timing uid=%s after_deadline_ms=%s verdict_ms=%s send_ms=%s",
                     uid, int((t_verdict0 - float(buf.get("deadline") or t_verdict0)) * 1000),
                     int((t_verdict1 - t_verdict0) * 1000), int((t_sent - t_verdict1) * 1000))
            return
        if intake_kind == "not_rental":
            action = (None if (buf.get("forward_source")
                               or relevance_reason == listing_parser.JOB_REASON) else
                      db.maybe_strike_for_repeated_event(
                          uid, "spam_content"))
            if action:
                message = db.spam_violation_message(
                    action, "spam_content", raw, uid)
            else:
                message = refusal_text(uid, relevance_reason)
            await ctx.bot.send_message(
                chat_id, message,
                reply_markup=menu_button_keyboard(),
                **({"reply_to_message_id": reply_to_message_id}
                   if reply_to_message_id else {}))
            return
    accepted, refused = photo_rules.can_add(0, len(photos))
    photos = photos[:accepted]
    ok, reason = photo_rules.can_save(photos)
    if not ok and reason == "no_photo":
        row = (db.get_paste_draft(buf.get("paste_draft_id"), broker_id=uid)
               if buf.get("paste_draft_id") else None)
        if row:
            await _deliver_kept_notice(
                uid, buf, ctx, row,
                _kept_notice(row, dropped=buf.get("paste_draft_dropped", False), broker_id=uid,
                             bridge=_buf_from_bridge(buf)),
                reply_to_message_id=reply_to_message_id)
        else:
            await _keep_and_tell(uid, buf, ctx,
                                 reply_to_message_id=reply_to_message_id,
                                 merge_photo_id=merge_photo_id)
        return
    if not ok and (reason != "no_photo" or not allow_no_photo_draft):
        await ctx.bot.send_message(chat_id, photo_rules.REASON_MESSAGES[reason])
        return
    if refused:
        await ctx.bot.send_message(chat_id, photo_rules.REASON_MESSAGES[refused])
    # SILENCE A2 (01/12): the broker must see "reading" BEFORE the 2.5-3 s model call, not after it.
    await _best_effort(
        "typing indicator", send_soft_signal, "typing",
        ChatRef(ctx.bot, chat_id))
    if (not buf.get("photo_ack_sent") and not buf.get("photo_wait_sent")
            and not buf.get("receipt_message_id") and not _buf_from_bridge(buf)):
        await _best_effort(
            "reading notice", ctx.bot.send_message, chat_id,
            reading_receipt_text(uid, buf.get("forward_source")))
    # Keep the no-model path synchronous.  Besides avoiding needless thread
    # scheduling, this preserves the legacy bot event ordering when the model
    # is unavailable (the timeout/callback tasks must not run mid-parse).
    if not db.settings.get("LISTING_AI"):
        result = listing_parser.parse_listing(raw, photo_count=len(photos))
    elif not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        result = listing_ai.read_listing(raw, photo_count=len(photos))
    else:
        result = await asyncio.to_thread(
            listing_ai.read_listing, raw, photo_count=len(photos))
    if field_overrides:
        # guided answers the parser can't derive (e.g. availability date)
        result["fields"].update({k: v for k, v in field_overrides.items()
                                 if v is not None})

    # LANEFAIR 28/11: bridge posts already have album + "Đã nhận ảnh" + card, so no extra message for them.
    # SILENCE A2: the typing signal and the "reading" notice now go out before the model call (above).

    # CANXEM 08/11: phone autofill, strict list fields, area notice, the draft row and the end
    # of the kept post are one shared core (review_queue), also used by the mini app.
    # The broker confirms the full summary below before anything is saved.
    made = review_queue.create_draft_listing(
        uid, buf["texts"], photos, result,
        paste_draft_id=buf.get("paste_draft_id"),
        duplicate_of=buf.get("duplicate_of"),
        forward_source=buf.get("forward_source"))
    if not made.get("ok"):
        await ctx.bot.send_message(
            chat_id, bot_field_error_message(made["error"], made["value"],
                                             broker_id=uid))
        return
    listing_id, dropped = made["listing_id"], made["dropped"]
    source_fields, area_notice = made["source_fields"], made["area_notice"]
    phone_autofilled, entries = made["phone_autofilled"], made["entries"]
    buf["listing_id"] = listing_id
    _start_photo_store(listing_id, [entry["id"] for entry in entries])
    pn = get_pronoun(uid)
    phone_note = f" (SĐT của {pn})" if phone_autofilled else ""
    fwd_source = buf.get("forward_source") or ""
    confirming_data = {"listing_id": listing_id,
                       "phone_note": phone_note,
                       "forward_source": fwd_source,
                       "field_errors": _dropped_field_messages(
                           dropped, source_fields, broker_id=uid),
                       "area_notice": area_notice,
                       "several_prices_notice": listing_rules.price_read_warning(raw),
                       "awaiting_highlights": False,
                       "reply_to_message_id": reply_to_message_id}
    if suppress_confirmation:
        return listing_id
    if duplicate_old:
        async def _say_duplicate(text, kb=None):
            await ctx.bot.send_message(
                chat_id, text, parse_mode="HTML", reply_markup=kb,
                **({"reply_to_message_id": reply_to_message_id}
                   if reply_to_message_id else {}))

        await _ask_duplicate_confirm(
            _say_duplicate, ctx, listing_id, duplicate_old, pn,
            chat_id, uid, forward_source=fwd_source)
        return listing_id
    if (ctx.user_data.get(_cc.CK())
            and not _confirming_still_open(uid, ctx.user_data[_cc.CK()])):
        # The card on screen is for a home deleted or already saved
        # (07/11): queueing behind it would hold every later post.
        ctx.user_data.pop(_cc.CK(), None)
    if ctx.user_data.get(_cc.CK()):
        # Another draft is awaiting confirmation (e.g. back-to-back
        # forwards) — queue this one instead of overwriting.
        ctx.user_data.setdefault(_cc.QK(), []).append(
            confirming_data)
        send_kw = {}
        if reply_to_message_id:
            send_kw["reply_to_message_id"] = reply_to_message_id
        retry = "\n".join(confirming_data["field_errors"])
        prefix = (retry + "\n\n" if retry else "")
        bridge_channel = bridge_db.active_channel(uid)
        queued_note = (prefix + f"Em đã lưu nháp tin này rồi 📝"
                       f" {get_pronoun(uid).capitalize()} xác nhận tin trước xong, em hiện tin này tiếp nhé!")
        resent = folded = False
        if bridge_channel:
            # BRIDGEMERGE 28/11 (Khanh: tối đa 3 tin một bài cầu): Q1 BRIDGEACK gửi lại thẻ đang
            # chờ qua cầu; câu báo hàng chờ đi chung tin đó thay vì thành tin thứ 4.
            resent = await _resend_restored_confirming(ctx, chat_id, uid)
            open_card = ctx.user_data.get(_cc.CK())
            if not resent and open_card:
                folded = await _send_current_confirming_card(
                    ctx, chat_id, uid, open_card["listing_id"], note=queued_note)
        if not folded:
            with relay_as("card") if bridge_channel else nullcontext():
                await ctx.bot.send_message(chat_id, queued_note, **send_kw)
        if not bridge_channel:
            resent = await _resend_restored_confirming(ctx, chat_id, uid)
        current_card = ctx.user_data.get(_cc.CK())
        queue = ctx.user_data.get(_cc.QK()) or []
        if current_card is None and any(item is confirming_data for item in queue):
            # BRIDGELOAD tron 100 (27/11): while the awaits above ran, another task of this
            # user closed the open card without showing the queue (KeyError 'confirming',
            # album dropped). This post is still queued: take it out and show its card now.
            rest = [item for item in queue if item is not confirming_data]
            if rest:
                ctx.user_data[_cc.QK()] = rest
            else:
                ctx.user_data.pop(_cc.QK(), None)
        else:
            if bridge_channel and not resent and not folded and current_card:
                await _send_current_confirming_card(
                    ctx, chat_id, uid, current_card["listing_id"])
            return listing_id
    l = db.get_listing(listing_id)
    if fwd_source and l and not buf.get("duplicate_of"):
        # Button run 6/11 btn6: album forwarded first, its text after. The
        # text completed the photo draft, a path route_intake never sees, so
        # a repost of a saved home came back as a plain card and Save went to
        # the missing-fields form. Ask the duplicate question here instead.
        old = _queued_duplicate(uid, l, {"forward_source": fwd_source})
        if old:
            async def _say_repost(text, kb=None):
                await ctx.bot.send_message(
                    chat_id, text, parse_mode="HTML", reply_markup=kb,
                    **({"reply_to_message_id": reply_to_message_id}
                       if reply_to_message_id else {}))

            await _ask_duplicate_confirm(
                _say_repost, ctx, listing_id, old, pn,
                chat_id, uid, forward_source=fwd_source)
            return listing_id
    if (l and fwd_source not in ("Zalo", "WhatsApp") and await _ask_bundle(
            ctx, chat_id, uid, l, confirming_data, new_post=listing_id,
            **({"reply_to_message_id": reply_to_message_id} if reply_to_message_id else {}))):
        await send_offtopic_note(ctx, chat_id, uid)
        return listing_id
    ctx.user_data[_cc.CK()] = confirming_data
    text, kb = _confirm_summary(l, pn, phone_note, fwd_source, hl_stage=False)
    if confirming_data["several_prices_notice"]:
        text = confirming_data["several_prices_notice"] + "\n\n" + text
    if result.get("ai_degraded"):
        notice = AI_BUDGET_NOTICE if result.get("ai_degraded") == "budget" else AI_DEGRADED_NOTICE
        text = notice.format(pn=pn) + "\n\n" + text   # SILENCE B4
    if area_notice:
        text = area_notice + "\n\n" + text
    if dropped:
        retry = "\n".join(_dropped_field_messages(dropped, source_fields, broker_id=uid))
        text = retry + "\n\nEm vẫn lưu các thông tin hợp lệ vào nháp rồi.\n\n" + text
    send_kw = {"reply_markup": kb}
    if reply_to_message_id:
        send_kw["reply_to_message_id"] = reply_to_message_id
    if before_summary:
        await before_summary(listing_id)
    sent = await _send_summary_card(
        ctx, chat_id, text,
        relay_kind=("card" if fwd_source in ("Zalo", "WhatsApp") or reply_to_message_id else "card_tg"),
        new_post=listing_id, **send_kw)
    _remember_summary_card(uid, chat_id, listing_id, sent)
    await send_offtopic_note(ctx, chat_id, uid)
    return listing_id


def _queued_duplicate(uid, listing, queued):
    """Old home matching a queued forwarded full post, or None."""
    raw = listing.get("raw_text") or ""
    if not queued.get("forward_source") or not listing_rules.post_is_full_post(raw):
        return None
    if listing.get("duplicate_of"):
        return None
    if bundle70.is_answered(listing):
        return None   # SPLIT70: the copies of one post are not duplicates of each other
    try:
        same = db.find_same_post(
            uid, raw_text=raw,
            photo_hashes=db.listing_hash_groups(listing),
            exclude_id=listing["id"])
        if same:
            return same
        if queued.get("forward_source") in ("Zalo", "WhatsApp"):
            return None   # WAFIX4 (1): a bridge post is the broker's own post: only the same post is asked, as typed
        return db.find_duplicate_listing(
            uid, parsed=listing.get("parsed") or {}, raw_text=raw,
            photo_hashes=db.listing_hash_groups(listing),
            exclude_id=listing["id"])
    except Exception:
        log.warning("queued duplicate check failed", exc_info=True)
        return None


async def drop_stale_confirming(ctx, chat_id, uid):
    """Forget a summary card whose draft no longer exists.

    Button run 6/11: the draft behind a pending card was deleted (mini app
    delete, trial cleanup) while ``confirming`` still pointed at it. The
    next typed text went to _handle_confirm_correction, which saw the row
    missing and returned without a reply, so the broker's post was lost.
    Drop the card (and a forward pairing tied to it), show the next queued
    card if any, and let the message be handled as usual.
    """
    confirming = ctx.user_data.get(_cc.CK())
    if not confirming or not confirming.get("listing_id"):
        return False
    if db.get_listing(confirming["listing_id"]):
        return False
    gone = confirming["listing_id"]
    ctx.user_data.pop(_cc.CK(), None)
    join = ctx.user_data.get("forward_join")
    if isinstance(join, dict) and join.get("listing_id") == gone:
        ctx.user_data.pop("forward_join", None)
    log.info("stale summary card dropped uid=%s listing=%s", uid, gone)
    await _promote_next_confirming(ctx, chat_id, uid)
    return True


async def _promote_next_confirming(ctx, chat_id, uid):
    """Show the next queued draft confirmation, if any.

    Called after the current draft is fully submitted/linked.
    Returns True if another draft was promoted.
    """
    q = ctx.user_data.get(_cc.QK()) or []
    while q:
        nxt = q.pop(0)
        l = db.get_listing(nxt["listing_id"])
        if not l:
            continue  # draft was deleted — try the next one
        if not q:
            ctx.user_data.pop(_cc.QK(), None)
        pn = get_pronoun(uid)
        old = _queued_duplicate(uid, l, nxt)
        if old:
            # Button run 6/11: a forwarded post queued behind another card
            # skipped the duplicate check (route_intake skips it while a
            # card is pending), so a home already saved came back as a
            # plain card. Ask now, the same question as a direct forward.
            async def _say_duplicate(text, kb=None):
                await ctx.bot.send_message(
                    chat_id, text, parse_mode="HTML", reply_markup=kb)

            await _ask_duplicate_confirm(
                _say_duplicate, ctx, nxt["listing_id"], old, pn, chat_id, uid,
                forward_source=nxt.get("forward_source", ""))
            return True
        if await _ask_bundle(ctx, chat_id, uid, l, nxt, new_post=l["id"]):
            return True
        ctx.user_data[_cc.CK()] = nxt
        text, kb = _confirm_summary(
            l, pn, nxt.get("phone_note", ""),
            nxt.get("forward_source", ""),
            hl_stage=nxt.get("awaiting_highlights", False))
        if nxt.get("resumed"):
            _RESUMED_DRAFTS.add(nxt["listing_id"])
            text, kb = _confirm_summary(
                l, pn, nxt.get("phone_note", ""), nxt.get("forward_source", ""),
                hl_stage=nxt.get("awaiting_highlights", False))
        if nxt.get("several_prices_notice"):
            text = nxt["several_prices_notice"] + "\n\n" + text
        if nxt.get("field_errors"):
            text = ("\n".join(nxt["field_errors"]) +
                    "\n\nEm vẫn lưu các thông tin hợp lệ vào nháp rồi.\n\n" + text)
        sent = await _send_summary_card(
            ctx, chat_id, text, reply_markup=kb, new_post=nxt["listing_id"],
            **_quote_kwargs(nxt.get("reply_to_message_id"), ctx.bot.send_message))
        _remember_summary_card(uid, chat_id, nxt["listing_id"], sent)
        return True
    ctx.user_data.pop(_cc.QK(), None)
    return False


def web_saved_message(broker_id, listing_id):
    """BWFIX H (28/11): tin báo đã lưu từ mini app nói tên căn, mục còn thiếu, và có nút xem căn /
    khách hợp với căn (trước chỉ một dòng "Đã lưu căn từ mini app")."""
    from core.utils import fmt_price
    try:
        listing = db.get_listing(listing_id) or {}
    except Exception:
        log.exception("web saved: listing not readable")
        listing = {}
    parsed = listing.get("parsed") or {}
    label = listing_rules.listing_display_name(parsed) or "căn"
    price = parsed.get("price_vnd")
    name = " · ".join(x for x in (label, fmt_price(price) if price else "") if x)
    text = f"Đã lưu căn <b>{html.escape(name)}</b> từ mini app ✅"
    missing = listing_rules.critical_missing_fields(listing) if listing else []
    if missing:
        text += "\nCăn còn thiếu: " + ", ".join(
            listing_rules.listing_field_label(f).lower() for f in missing) + "."
    rows = _listing_open_keyboard(listing_id).inline_keyboard
    rows = [list(r) for r in rows]
    if listing.get("status") in ("submitted", "uncertain"):
        rows.append([InlineKeyboardButton("👥 Khách phù hợp với căn này",
                                          callback_data=f"lclients:{listing_id}")])
    return text, InlineKeyboardMarkup(rows)


async def handle_web_draft_saved(ctx, payload):
    """Deliver the web-handoff completion and release that broker's intake."""
    broker_id = payload.get("broker_id")
    listing_id = payload.get("listing_id")
    if not broker_id or not listing_id:
        return
    if config.INTAKE_EVENTS:
        event_id = db.record_intake_event(
            broker_id=broker_id,
            chat_id=payload.get("chat_id") or broker_id,
            update_id=payload.get("update_id"),
            message_id=payload.get("message_id"),
            kind="web",
            text=payload.get("text"),
            door="web_target",
            status="immediate",
            meta={"listing_id": listing_id},
        )
        if event_id is None:
            return
    state = None
    app = getattr(ctx, "application", None)
    if app is not None:
        state = getattr(app, "user_data", {}).get(broker_id)
    if state is None and getattr(ctx, "user_data", None) is not None:
        state = ctx.user_data
    if state is None:
        return
    awaiting = state.get("awaiting") or {}
    if awaiting.get("listing_id") != listing_id:
        return
    state.pop("awaiting", None)
    state.pop("optional_followup", None)
    handoff_ctx = type("HandoffContext", (), {
        "user_data": state, "bot": ctx.bot})()
    text, markup = web_saved_message(broker_id, listing_id)
    await ctx.bot.send_message(chat_id=broker_id, text=text, parse_mode="HTML",
                               reply_markup=markup)
    with _listing_scope(handoff_ctx, listing_id):
        await _promote_next_confirming(handoff_ctx, broker_id, broker_id)


# Unsaved drafts offered back after a cleared step: the broker's most recent
# ones only, so a pile of long-abandoned drafts is not resurfaced forever.
RESUME_DRAFT_DAYS = 7
# Rows read per DB page; NOT a cap -- 23/11 a LIMIT 10 here made the
# notice say "Còn 10 tin nháp" for a broker with 21.
_RESUME_DRAFT_PAGE = 50


def _unsaved_drafts(uid):
    """Every unsaved draft of the broker from the last RESUME_DRAFT_DAYS
    (newest first). Read page by page, newest first, until a row is older
    than the window, so the count and the reopened queue are never cut."""
    cutoff = time.time() - RESUME_DRAFT_DAYS * 86400
    out, offset = [], 0
    while True:
        rows = db.list_broker_listings(uid, limit=_RESUME_DRAFT_PAGE,
                                       offset=offset,
                                       statuses=list(SAVEABLE_STATUSES))
        for l in rows:
            if (l.get("created_at") or 0) < cutoff:
                return out
            out.append(l)
        if len(rows) < _RESUME_DRAFT_PAGE:
            return out
        offset += _RESUME_DRAFT_PAGE


async def release_pending_steps(ctx, uid, chat_id, keep_guided=False):
    """Clear every pending step (utils.clear_pending_steps) and, if that
    dropped a draft confirmation or its queue, tell the broker how many
    drafts are still unsaved with a button to reopen them -- the drafts are
    still in the DB, only the in-memory step pointing at them is gone."""
    from core.utils import clear_pending_steps, DRAFT_STEP_KEYS
    cleared = clear_pending_steps(ctx, uid, keep_guided=keep_guided)
    kept_notice = ctx.user_data.pop("_paste_keep_notice", None)
    if kept_notice and chat_id is not None:
        row, dropped = kept_notice
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        await ctx.bot.send_message(
            chat_id,
            _kept_notice(row, dropped=dropped, broker_id=uid),
            reply_markup=_kept_markup(row))
    if not any(k in cleared for k in DRAFT_STEP_KEYS):
        return cleared
    n = len(_unsaved_drafts(uid))
    if n and chat_id is not None:
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        try:
            await ctx.bot.send_message(
                chat_id,
                f"📝 Còn {n} tin nháp chưa lưu. Khi nào rảnh {get_pronoun(uid)} bấm nút "
                "dưới để xác nhận tiếp nhé.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
                    "📝 Mở lại tin nháp", callback_data="drafts:resume")]]))
        except Exception:
            log.warning("unsaved-drafts notice failed", exc_info=True)
    return cleared


async def draft_drop_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """PHOTOFIX6 E: cfm:drop:<id> asks again, cfm:dropyes:<id> deletes the unsaved draft and shows the next one,
    cfm:dropno:<id> puts the card back.  A deletion cannot be undone, so it never happens on the first tap."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, action, lid = q.data.split(":", 2)
    row = db.get_listing(lid)
    if not row or row.get("broker_id") != uid or row.get("status") not in SAVEABLE_STATUSES:
        await q.edit_message_text(_draft_drop_text(uid, "gone"), reply_markup=menu_button_keyboard())
        return
    if action == "drop":
        await q.edit_message_text(_draft_drop_text(uid, "ask"), reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(DRAFT_DROP_TEXT["vi"]["yes"], callback_data=f"cfm:dropyes:{lid}"),
            InlineKeyboardButton(DRAFT_DROP_TEXT["vi"]["no"], callback_data=f"cfm:dropno:{lid}")]]))
        return
    if action == "dropno":
        confirming = ctx.user_data.get(_cc.CK()) or {}
        if confirming.get("listing_id") != lid:
            confirming = {}
        text, kb = _confirm_summary(row, get_pronoun(uid), confirming.get("phone_note", ""),
                                    confirming.get("forward_source", ""))
        await q.edit_message_text(text, reply_markup=kb)
        return
    result = listing_rules.change_listing_status(uid, lid, "deleted", source="bot")
    if not result.get("ok"):
        await q.edit_message_text(_draft_drop_text(uid, "gone"), reply_markup=menu_button_keyboard())
        return
    if (ctx.user_data.get(_cc.CK()) or {}).get("listing_id") == lid:
        ctx.user_data.pop(_cc.CK(), None)
    ctx.user_data[_cc.QK()] = [e for e in (ctx.user_data.get(_cc.QK()) or []) if e.get("listing_id") != lid]
    _RESUMED_DRAFTS.discard(lid)
    log.info("draft dropped by broker uid=%s listing=%s", uid, lid)
    await q.edit_message_text(_draft_drop_text(uid, "done", n=len(_unsaved_drafts(uid))))
    if not ctx.user_data.get(_cc.CK()):
        await _promote_next_confirming(ctx, q.message.chat_id, uid)


async def drafts_resume_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """[Mở lại tin nháp]: queue the unsaved drafts again and show the first
    confirmation summary (with its [Đúng rồi, lưu tin] button)."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    drafts = _unsaved_drafts(uid)
    if not drafts:
        await q.edit_message_text("Không còn tin nháp nào chờ xác nhận lưu. ✓",
                                  reply_markup=menu_button_keyboard())
        return
    cur = (ctx.user_data.get(_cc.CK()) or {}).get("listing_id")
    queue = ctx.user_data.setdefault(_cc.QK(), [])
    queued = {e.get("listing_id") for e in queue}
    for l in reversed(drafts):              # oldest first
        # CHANNELQ: a draft another channel still holds stays in that channel's line
        if (l["id"] != cur and l["id"] not in queued
                and _cc.channel_holding(ctx.user_data, l["id"]) in (None, _cc.current())):
            queue.append({"listing_id": l["id"], "resumed": True})
    await q.edit_message_text(f"📝 Em đã mở lại {len(drafts)} tin nháp để tiếp tục xử lý.")
    if not cur:
        await _promote_next_confirming(ctx, q.message.chat_id, uid)


async def hl_done_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Broker tapped [Bỏ qua, tiếp tục] on the highlights prompt —
    move to the normal [Đúng rồi]/[Sửa] confirmation."""
    q = update.callback_query
    await q.answer()
    lid = q.data.split(":", 2)[2]  # "cfm:hl_done:<listing_id>"
    confirming = ctx.user_data.get(_cc.CK())
    l = db.get_listing(lid)
    # ER-02b: another broker's listing is "gone" for this broker (no card, no phone).
    if not l or l.get("broker_id") != q.from_user.id:
        ctx.user_data.pop(_cc.CK(), None)
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    if confirming and confirming.get("listing_id") == lid:
        confirming["awaiting_highlights"] = False
        phone_note = confirming.get("phone_note", "")
        fwd_source = confirming.get("forward_source", "")
    else:
        phone_note, fwd_source = "", ""
    pn = get_pronoun(q.from_user.id)
    t, kb = _confirm_summary(l, pn, phone_note, fwd_source, hl_stage=False)
    await q.edit_message_text(t, reply_markup=kb)
    _remember_summary_card(q.from_user.id, q.message.chat_id, lid, q.message)


async def hl_add_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Broker chose to add selling points from the normal summary."""
    q = update.callback_query
    await q.answer()
    lid = q.data.split(":", 2)[2]  # "cfm:add_hl:<listing_id>"
    l = db.get_listing(lid)
    if not l or l.get("broker_id") != q.from_user.id:   # ER-02b: not the owner = gone
        await q.edit_message_text(
            f"Hết hạn rồi, {get_pronoun(q.from_user.id)} gửi lại giúp em nhé 😅",
            reply_markup=menu_button_keyboard())
        return
    confirming = ctx.user_data.get(_cc.CK())
    if not confirming or confirming.get("listing_id") != lid:
        confirming = {
            "listing_id": lid,
            "phone_note": "",
            "forward_source": "",
            "awaiting_highlights": True,
        }
        ctx.user_data[_cc.CK()] = confirming
    else:
        confirming["awaiting_highlights"] = True
    pn = get_pronoun(q.from_user.id)
    t, kb = _confirm_summary(
        l, pn, confirming.get("phone_note", ""),
        confirming.get("forward_source", ""), hl_stage=True)
    await q.edit_message_text(t, reply_markup=kb)
    _remember_summary_card(q.from_user.id, q.message.chat_id, lid, q.message)


def _listing_scope(ctx, listing_id):
    """CHANNELQ: act in the channel of this listing (its slot, else its source_channel),
    so saving a Zalo card from a Telegram tap shows the next ZALO card."""
    return _cc.scope(_cc.channel_of_listing(
        getattr(ctx, "user_data", None), listing_id, default=_cc.current()))


async def _try_final_submit(update_or_q, ctx, uid, listing_id, chat_id, pn,
                            via_callback, reply_to_message_id=None):
    """Shared final-submit path: listing cap -> dedup check -> submit.

    Returns True if submitted, False if blocked (gate shown) or deferred
    (dup prompt shown).
    """
    with _listing_scope(ctx, listing_id):
        return await _try_final_submit_in_channel(
            update_or_q, ctx, uid, listing_id, chat_id, pn, via_callback,
            reply_to_message_id=reply_to_message_id)


async def _try_final_submit_in_channel(update_or_q, ctx, uid, listing_id, chat_id, pn,
                                       via_callback, reply_to_message_id=None):
    async def _say(text, kb=None, parse_mode=None, fresh=False):
        extra = {"parse_mode": parse_mode} if parse_mode else {}   # LDEFSKIP: only when the text carries tags
        if via_callback:
            query = getattr(update_or_q, "callback_query", update_or_q)
            if fresh:
                await _keep_card_send_new(ctx, query, chat_id, text, kb, extra)
                return
            await query.edit_message_text(text, reply_markup=kb, **extra)
        else:
            await update_or_q.message.reply_text(text, reply_markup=kb, **extra)

    l = db.get_listing(listing_id)
    if not l:
        await _say("Tin này không còn nữa.", menu_button_keyboard())
        return False
    ok, reason = photo_rules.can_save(l)
    if not ok:
        await _say(photo_rules.REASON_MESSAGES[reason], menu_button_keyboard())
        return False
    p = l["parsed"]
    # duplicate suggestion before final submit — suggest only, never
    # auto-merge or block. Broker chooses; timeout defaults to new listing.
    if not ctx.user_data.pop("dup_confirmed", None):
        dup_old = db.find_same_post(
            uid, raw_text=l.get("raw_text") or "",
            photo_hashes=db.listing_hash_groups(l), exclude_id=listing_id)
        chash = l.get("content_hash")
        if not dup_old and chash:
            dup_old = db.find_exact_duplicate_by_hash(
                uid, chash, exclude_id=listing_id)
        if not dup_old:
            # DUPFIX: the one rule (photos, text, strict fields), same as web/Cần xem.
            dup_old = db.find_duplicate_listing(
                uid, parsed=p, raw_text=l.get("raw_text") or "",
                photo_hashes=db.listing_hash_groups(l), exclude_id=listing_id)
        if (dup_old or {}).get("match_by") != "same_post":
            dup_old = review_queue.drop_answered(uid, listing_id, dup_old)
        if dup_old:
            await _ask_duplicate_confirm(_say, ctx, listing_id, dup_old, pn,
                                         chat_id, uid,
                                         reply_to_message_id)
            return False
    # The intake limits its prompts, but submit_listing remains the single
    # publication rule: incomplete drafts must stay pending_info.
    result = write_core.submit_listing(uid, listing_id, source="bot",
                                       duplicate_action="new",
                                       check_missing=True)
    if result.get("duplicate_notice"):
        # CXDRAFT: the draft was saved at once; the duplicate question comes after.
        try:
            await send_duplicate_notice(ctx.bot, uid, result["duplicate_notice"])
        except Exception:
            log.warning("duplicate notice send failed for %s", listing_id, exc_info=True)
    fastpath_lead = ctx.user_data.pop("fastpath_lead", None)
    if result.get("kind") == "debt_overdue":
        # DEBTGATE (Khanh 01/12/2026): the draft stays a draft; the card is replaced by C1 + "Đã thanh toán".
        from account import debt_text
        await _say(debt_text.c1_text(uid, result["debt"]), debt_text.pay_markup(uid))
        return False
    if not result.get("submitted"):
        if fastpath_lead:
            await _say(fastpath_lead + " ✓")
        if (result.get("kind") == "pending_info"
                and "photos" in result.get("missing_fields", [])):
            await _say(listing_rules.WAITING_FOR_PHOTOS_TEXT.format(pn=pn), menu_button_keyboard())
        return False
    fast_single_required = ctx.user_data.pop("single_required_fastpath", False)
    # Vietnamese post generation/storage is now part of write_core.
    # Upload photos to R2 in the background so the web app can display
    # them. Non-blocking — the bot responds immediately; failures are
    # logged and the listing still works via Telegram file_id.
    # After upload, dhash image-duplicate check runs; matches from the
    # broker's other listings trigger a suggestion (never auto-merge).
    try:
        from media import photos as _photos  # lazy: avoid cycle
        _entries = listing_photos.list_entries(l)
        _fids = [entry["telegram_file_id"] for entry in _entries
                 if entry.get("telegram_file_id")]
        _entry_ids = [entry["id"] for entry in _entries
                      if entry.get("telegram_file_id")]
        _token = getattr(config, "BOT_TOKEN", "")
        if _fids and _token:
            asyncio.create_task(_upload_photos_and_check_dups(
                _photos, listing_id, _fids, _token, chat_id, uid, ctx, pn,
                entry_ids=_entry_ids))
    except Exception:
        log.warning("R2 photo upload task failed to start for %s",
                    listing_id, exc_info=True)
    from listings.feat_write import _maybe_write_post_finish  # lazy: avoid cycle
    if await _maybe_write_post_finish(chat_id, uid, listing_id, ctx):
        await _promote_next_confirming(ctx, chat_id, uid)
        return True
    if fast_single_required:
        # L2: one missing required answer ends intake immediately.  Do not
        # open the optional-cost follow-up or the batch-import prompt.
        # B1 (Khanh 11/11): the answer's own "đã nhận ..." line and the save line are ONE message.
        with relay_as("saved") if bridge_db.active_channel(uid) else nullcontext():
            await _say(f"{fastpath_lead}, tin đăng đã được lưu. ✅" if fastpath_lead else "Đã lưu ✅")
        await _promote_next_confirming(ctx, chat_id, uid)
        return True
    optional = db.get_listing(listing_id).get("parsed") or {}
    optional_missing = []
    if not optional.get("electricity_price"):
        optional_missing.append("giá điện")
    if not optional.get("electricity_unit"):
        optional_missing.append("đơn vị điện")
    if not optional.get("water_price"):
        optional_missing.append("giá nước")
    if not optional.get("water_unit"):
        optional_missing.append("đơn vị nước")
    if not optional.get("management_fee"):
        optional_missing.append("phí quản lý")
    # Batch import flow: track saved IDs, offer to continue or finish.
    # "Xong" shows summary + web app deep link filtered to this batch.
    from core.utils import webapp_url  # lazy: avoid cycle
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    batch = ctx.user_data.setdefault("batch_import", [])
    if listing_id not in batch:
        batch.append(listing_id)
    title = listing_line(l).split("\n")[0] if listing_line else listing_id
    batch_rows = [
        [InlineKeyboardButton("➕ Nhập tiếp", callback_data="batch:more")],
        [InlineKeyboardButton("✅ Xong", callback_data="batch:done")],
    ]
    if optional_missing:
        optional_fields = {
            "giá điện": "electricity_price", "đơn vị điện": "electricity_unit",
            "giá nước": "water_price", "đơn vị nước": "water_unit",
            "phí quản lý": "management_fee"}
        fields = [optional_fields[x] for x in optional_missing]
        ctx.user_data["optional_followup"] = {"listing_id": listing_id, "fields": fields}
        ctx.user_data["awaiting"] = {"listing_id": listing_id, "field": fields[0],
                                      "remaining": fields[1:], "optional_followup": True}
        batch_rows.append([
            InlineKeyboardButton("Bỏ qua", callback_data=f"savedskip:{listing_id}")
        ])
    # The acceptance contract allows one post-save bot message. Keep the
    # optional-fields hint and milestone tip in that same message; the
    # optional follow-up state above remains available for a typed answer.
    batch_kb = InlineKeyboardMarkup(batch_rows)
    # LDEFSKIP: the milestone tip carries <b> tags, so this message goes out as HTML (title escaped);
    # without parse_mode Telegram printed the tags literally. The bridge strips tags itself.
    save_text = f"Đã lưu ✅ ({html.escape(str(title))})\n\nNhập tiếp căn nữa không?"
    if optional_missing:
        save_text += ("\n\nGợi ý bổ sung sau (không ảnh hưởng việc đã lưu): "
                      + ", ".join(optional_missing) + ".")
    # proactive tip: 1st and 5th listing milestones (exact count only).
    try:
        from core import hints as _hints  # lazy: avoid cycle
        n = db.count_broker_listings(uid)
        tip = _hints.tip_after_listing(n, pronoun=pn)
        if tip:
            # The first-listing tip repeats the save lead; embed only its
            # actionable part so the single save message says it once.
            save_text += "\n\n" + tip.removeprefix("✅ Đã lưu! ")
    except Exception:
        log.warning("proactive listing tip failed", exc_info=True)
    with relay_as("saved") if bridge_db.active_channel(uid) else nullcontext():
        # SAVEMSG (Khanh 12/12 «Sửa đi»): a tapped save keeps the summary card (buttons only removed);
        # «Đã lưu ✅ …» goes out as a new message, as on the typed path.
        await _say(save_text, batch_kb, parse_mode="HTML", fresh=True)
    await _promote_next_confirming(ctx, chat_id, uid)
    return True


async def _keep_card_send_new(ctx, query, chat_id, text, kb, extra):
    """SAVEMSG: drop the tapped message's buttons (its text stays), then send `text` as a NEW message.
    A failed button removal (old/edited message) is logged and skipped; a failed send is logged and
    falls back to the old in-place edit so the broker is never left without an answer."""
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except Exception:
        log.info("SAVEMSG: could not drop the card buttons", exc_info=True)
    try:
        await ctx.bot.send_message(chat_id, text, reply_markup=kb, **extra)
    except Exception:
        log.warning("SAVEMSG: new save message failed; editing the card instead", exc_info=True)
        await query.edit_message_text(text, reply_markup=kb, **extra)


def onboarding_phone_question(pn):
    """The onboarding phone question (bot /start and the K5 save gate)."""
    return (f"Cho em xin SĐT của {pn} để có khách em liên hệ cho dễ nhé? 📱",
            InlineKeyboardMarkup([[
                InlineKeyboardButton("Bỏ qua", callback_data="onboard:skip_phone")]]))


async def _onboard_before_save(update_or_q, ctx, uid, listing_id, chat_id):
    """K5 (Khanh 19/11): a sender who never /start-ed (no broker row) keeps the
    draft, but the save first runs the usual onboarding steps (phone, pronoun,
    name in bot._handle_onboarding); bot._onboard_finish_name then calls
    resume_after_onboarding to bring this same draft card back."""
    if db.get_broker(uid) is not None and not ctx.user_data.get("onboarding_resume"):
        return False
    user = (getattr(update_or_q, "from_user", None)
            or getattr(update_or_q, "effective_user", None))
    db.get_or_create_broker(uid, getattr(user, "username", None),
                            getattr(user, "full_name", None))
    ctx.user_data["onboarding_resume"] = {"listing_id": listing_id,
                                          "chat_id": chat_id}
    ctx.user_data["onboarding"] = {"step": "phone"}
    pn = get_pronoun(uid)
    question, kb = onboarding_phone_question(pn)
    ctx.user_data["pending_question"] = question
    await ctx.bot.send_message(
        chat_id,
        f"Em giữ tin này ở nháp rồi ạ. Trước khi lưu tin, {pn} cho em "
        f"làm quen chút nhé, xong em đưa {pn} quay lại đúng tin này.\n\n"
        + question,
        reply_markup=kb)
    return True


async def resume_after_onboarding(ctx, uid):
    """K5: onboarding done → show the kept draft's card again, ready to save."""
    resume = ctx.user_data.pop("onboarding_resume", None)
    if not resume:
        return False
    listing_id = resume.get("listing_id")
    chat_id = resume.get("chat_id") or uid
    listing = db.get_listing(listing_id)
    if (not listing or listing.get("broker_id") != uid
            or listing.get("status") not in SAVEABLE_STATUSES):
        return False
    with _listing_scope(ctx, listing_id):   # CHANNELQ: back into the listing's own slot
        confirming = ctx.user_data.get(_cc.CK())
        if not isinstance(confirming, dict) or confirming.get("listing_id") != listing_id:
            confirming = {"listing_id": listing_id}
            ctx.user_data[_cc.CK()] = confirming
    pn = get_pronoun(uid)
    text, keyboard = _confirm_summary(
        listing, pn, confirming.get("phone_note", ""),
        confirming.get("forward_source", ""), hl_stage=False)
    sent = await _send_summary_card(
        ctx, chat_id,
        f"Đây là tin {pn} gửi lúc nãy, em vẫn giữ nguyên ạ.\n\n" + text,
        reply_markup=keyboard)
    _remember_summary_card(uid, chat_id, listing_id, sent)
    return True


async def _finalize_after_confirm(update_or_q, ctx, uid, listing_id, chat_id,
                                via_callback):
    """Broker confirmed the summary ([Đúng rồi] button or typed 'đúng rồi'):
    ask every missing critical field or finish the save."""
    if await _onboard_before_save(update_or_q, ctx, uid, listing_id, chat_id):
        return
    if await _ask_defaults_first_time(ctx, uid, listing_id, chat_id):   # DEFAULTS1 L1
        return
    confirming = ctx.user_data.get(_cc.CK())
    if confirming is not None and confirming.get("listing_id") not in (None, listing_id):
        confirming = None   # DEFAULTS1: a newer post owns the state now (the answer of the question resumes this one)
    else:
        ctx.user_data.pop(_cc.CK(), None)
    reply_to = (confirming or {}).get("reply_to_message_id")
    l = db.get_listing(listing_id)
    pn = get_pronoun(uid)

    async def _say(text, kb=None):
        if via_callback:
            await update_or_q.edit_message_text(text, reply_markup=kb)
        else:
            await update_or_q.message.reply_text(text, reply_markup=kb)

    if not l:
        await _say("Tin này không còn nữa.", menu_button_keyboard())
        return
    result = write_core.submit_listing(uid, listing_id, source="bot",
                                       duplicate_action="ask", check_missing=True,
                                       check_missing_only=True)
    if result.get("kind") == "same_post":
        await _ask_duplicate_confirm(
            _say, ctx, listing_id, result["duplicate"], pn, chat_id, uid,
            reply_to_message_id=reply_to)
    elif result.get("kind") == "pending_info":
        missing = result["missing_fields"]
        await _say(f"Ok {pn}, em lưu nháp rồi nhé. Còn thiếu chút thông tin:")
        if listing_rules.has_exactly_one_required_missing(missing):
            ctx.user_data["single_required_fastpath"] = True
        await _ask_missing(chat_id, uid, listing_id, missing[0], ctx,
                           remaining=missing[1:])
    else:
        await _try_final_submit(update_or_q, ctx, uid, listing_id, chat_id,
                                pn, via_callback, reply_to_message_id=reply_to)


async def _ask_defaults_after_price(update, ctx, uid, listing_id, chat_id, reply, ack):
    """PRICEFIRST (Khanh popup 12/12 «Hỏi giá trước 4 điều khoản»): the one-time defaults question
    waits while the listing lacks the price (defaults_onboard.due); once the price is stored, the
    acknowledgement goes out on its own and the question comes next. True = asked, caller stops."""
    from intake import defaults_onboard
    listing = db.get_listing(listing_id)
    if not defaults_onboard.due(uid, listing):
        return False
    for key in ("awaiting", "single_required_fastpath", "fastpath_lead", "ask_lead"):
        ctx.user_data.pop(key, None)
    await natural_delay(update)
    await reply(ack)
    return await defaults_onboard.maybe_ask(ctx, uid, listing, chat_id)


async def _ask_defaults_first_time(ctx, uid, listing_id, chat_id):
    """DEFAULTS1 L1: the one-time "set your 4 usual terms" question (intake/defaults_onboard.py)."""
    from intake import defaults_onboard
    return await defaults_onboard.maybe_ask(ctx, uid, db.get_listing(listing_id), chat_id)


async def batch_more_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Broker wants to import another listing — clear state, ready for next."""
    q = update.callback_query
    await q.answer()
    # Clear any in-progress intake state but keep the batch_import list.
    for key in (_cc.CK(), "awaiting", "optional_followup", "guided", "dup_check"):
        ctx.user_data.pop(key, None)
    await q.edit_message_text(
        f"Ok! {get_pronoun(q.from_user.id).capitalize()} gửi tin tiếp theo nhé 📋",
        reply_markup=None,
    )


async def batch_done_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Broker finished batch import — show summary + web app deep link."""
    q = update.callback_query
    await q.answer()
    ctx.user_data.pop("awaiting", None)
    ctx.user_data.pop("optional_followup", None)
    from core.utils import webapp_url  # lazy: avoid cycle
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    batch = ctx.user_data.pop("batch_import", [])
    n = len(batch)
    if n == 0:
        await q.edit_message_text(f"Hoàn tất! Hẹn gặp lại {get_pronoun(q.from_user.id)} nhé 👋",
                                  reply_markup=menu_button_keyboard())
        return
    if n == 1:
        text = "Xong! Đã nhập 1 căn ✅"
    else:
        text = f"Xong! Đã nhập {n} căn ✅"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "📱 Xem trong web app",
            web_app=WebAppInfo(url=webapp_url(
                "/listings", ids=",".join(batch))))],
        [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")],
    ])
    await q.edit_message_text(text, reply_markup=kb)


async def change_area_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    _, action, lid = q.data.split(":", 2)
    confirming = ctx.user_data.get(_cc.CK())
    if not confirming or confirming.get("listing_id") != lid:
        await q.edit_message_text(f"Tin này đã hết phiên, {pn} mở lại tin giúp em nhé.")
        return
    listing = db.get_listing(lid)
    if not listing:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    if action == "area_keep":
        confirming.pop("awaiting_area", None)
        await _edit_area_back_to_summary(q, uid, confirming, listing)
        return
    if action.startswith("area") and action[4:].isdigit():
        districts = _area_button_districts(listing)
        index = int(action[4:])
        if index >= len(districts):
            await q.answer("Lựa chọn này không còn nữa ạ.", show_alert=True)
            return
        _save_confirmed_district(lid, districts[index])
        confirming.pop("awaiting_area", None)
        await _edit_area_back_to_summary(q, uid, confirming, db.get_listing(lid))
        return
    confirming["awaiting_area"] = True
    await q.edit_message_text(
        _area_question(pn), reply_markup=_area_keyboard(lid, listing))


def _area_button_districts(listing):
    city = (listing.get("parsed") or {}).get("city") or cities.DEFAULT_CITY
    return cities.button_districts(city)[:5]


def _area_question(pn):
    return (f"{pn.capitalize()} muốn đổi sang quận/khu vực nào ạ? "
            f"(VD: {cities.example_district(index=1)})")


def _area_keyboard(listing_id, listing):
    buttons = [InlineKeyboardButton(
        district, callback_data=f"cfm:area{index}:{listing_id}")
        for index, district in enumerate(_area_button_districts(listing))]
    rows = [buttons[index:index + 3] for index in range(0, len(buttons), 3)]
    rows.append([InlineKeyboardButton(
        "↩ Giữ nguyên", callback_data=f"cfm:area_keep:{listing_id}")])
    return InlineKeyboardMarkup(rows)


def _save_confirmed_district(listing_id, district):
    db.update_listing_field(listing_id, "location",
                            {"district": district, "ward": None},
                            changed_by="broker")
    fresh = db.get_listing(listing_id)
    parsed = dict(fresh.get("parsed") or {})
    guessed = [name for name in (parsed.get("guessed_fields") or [])
               if name not in ("district", "ward")]
    if guessed:
        parsed["guessed_fields"] = guessed
    else:
        parsed.pop("guessed_fields", None)
    listing_history.update_as_broker(listing_id, parsed=parsed)


async def _edit_area_back_to_summary(q, uid, confirming, listing):
    text, keyboard = _confirm_summary(
        listing, get_pronoun(uid), confirming.get("phone_note", ""),
        confirming.get("forward_source", ""))
    await q.edit_message_text(text, reply_markup=keyboard)
    _remember_summary_card(uid, q.message.chat_id, listing["id"], q.message)


async def saved_skip_optional_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    listing_id = q.data[len("savedskip:"):]
    optional = ctx.user_data.get("optional_followup") or {}
    awaiting = ctx.user_data.get("awaiting") or {}
    if (optional.get("listing_id") != listing_id
            and not (awaiting.get("listing_id") == listing_id
                     and awaiting.get("optional_followup"))):
        await q.answer("Em đã bỏ qua phần này rồi ạ.")
        return
    await q.answer()
    ctx.user_data.pop("optional_followup", None)
    ctx.user_data.pop("awaiting", None)
    listing = db.get_listing(listing_id)
    if not listing or listing.get("broker_id") != uid:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    title = listing_line(listing).split("\n")[0]
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Nhập tiếp", callback_data="batch:more")],
        [InlineKeyboardButton("✅ Xong", callback_data="batch:done")],
    ])
    await q.edit_message_text(
        f"Đã lưu ✅ ({title})\n\nEm bỏ qua phần điện nước nhé.",
        reply_markup=keyboard)


async def confirm_save_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    lid = q.data.split(":", 2)[2]  # "cfm:save:<listing_id>" (ids contain ':')
    uid = q.from_user.id
    # The button stays on old summary messages forever. Only a draft of
    # this broker that is the one being confirmed right now may be saved;
    # otherwise an old button would re-submit a saved/rented listing and
    # pop the confirmation state of whatever draft is current.
    l = db.get_listing(lid)
    if not l or l.get("broker_id") != uid:
        await q.answer()
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    if l.get("status") not in SAVEABLE_STATUSES:
        await q.answer()
        await q.edit_message_text("Tin này đã lưu rồi ạ ✓",
                                  reply_markup=menu_button_keyboard())
        return
    confirming = ctx.user_data.get(_cc.CK())
    if confirming and confirming.get("listing_id") != lid:
        # another draft is on screen (this one is queued or abandoned):
        # leave both untouched
        await q.answer(f"{get_pronoun(uid).capitalize()} xác nhận tin đang hiện trước nhé 🙏",
                       show_alert=True)
        return
    await q.answer()
    db.reply_log.attach_button(uid, lid, "Đúng rồi, lưu tin")
    # confirming is None: no other draft is being confirmed (e.g. the state
    # was lost on a bot restart, or cleared by /huy) -- the broker is
    # confirming this draft explicitly, so let it through.
    parsed = dict(l.get("parsed") or {})
    parsed.pop("guessed_fields", None)
    listing_history.update_as_broker(lid, parsed=parsed)
    await _finalize_after_confirm(q, ctx, uid, lid,
                                  q.message.chat_id, via_callback=True)
    after = db.get_listing(lid)
    if not after or after.get("status") not in SAVEABLE_STATUSES:
        await clear_summary_card_keyboards(ctx.bot, uid, lid)
    from intake import feat_bridge
    await feat_bridge.settle_question(q, ctx)


# Listing statuses from which the [Đúng rồi, lưu tin] button may save.
SAVEABLE_STATUSES = ("draft", "pending_info")
PROCESSED_CARD_TEXT = "Tin này đã xử lý rồi ạ"
SUMMARY_CARD_PREFIXES = ("cfm:save:", "cfm:edit:", "cfm:drop:", "cfm:dropyes:", "cfm:dropno:",
                         "cfm:area:", "cfm:area_keep:",
                         "cfm:area0:", "cfm:area1:", "cfm:area2:", "cfm:area3:",
                         "cfm:area4:", "cfm:hl_done:", "cfm:add_hl:")


async def stale_summary_card_guard(update, ctx):
    """Thử Telegram Web 20/11 (d): a button of a summary card whose home is already processed
    (saved, rented, dropped as a duplicate) only answers PROCESSED_CARD_TEXT and loses its keyboard.

    Returns True when the tap was handled here. Missing or foreign homes are left to the handlers
    (their "Tin này không còn nữa." answer is the same for both, ER-02b)."""
    q = update.callback_query
    data = q.data or ""
    if not data.startswith(SUMMARY_CARD_PREFIXES):
        return False
    lid = data.split(":", 2)[2]
    row = db.get_listing(lid)
    if not row or row.get("broker_id") != q.from_user.id or row.get("status") in SAVEABLE_STATUSES:
        return False
    await _best_effort("stale_card_answer", q.answer, PROCESSED_CARD_TEXT, show_alert=True)
    if hasattr(q, "edit_message_reply_markup"):
        await _best_effort("stale_card_markup", q.edit_message_reply_markup, reply_markup=None)
    return True


async def clear_summary_card_keyboards(bot, uid, listing_id):
    """When a post is processed, the older summary cards of that home lose their buttons
    (best effort: only cards whose message id was recorded)."""
    if not hasattr(bot, "edit_message_reply_markup"):
        return
    for link in db.summary_card_links_for(uid, listing_id):
        await _best_effort("clear_card_markup", bot.edit_message_reply_markup,
                           chat_id=link["chat_id"], message_id=link["message_id"], reply_markup=None)


def _confirming_still_open(uid, confirming):
    """The card being confirmed is still this broker's unsaved draft."""
    l = db.get_listing((confirming or {}).get("listing_id"))
    return bool(l and l.get("broker_id") == uid
                and l.get("status") in SAVEABLE_STATUSES)
DUP_REMIND_SECONDS = 600


def _duplicate_candidate_lines(old_rows):
    """Numbered list of the old homes when more than one looks the same."""
    if len(old_rows) < 2:
        return ""
    labels = listing_rules.picker_labels(old_rows)
    return "\n\n" + "\n".join(
        f"{n}. {html.escape(labels.get(old['id'], old['id']))}"
        for n, old in enumerate(old_rows, start=1))


def _duplicate_preview_block(uid, token, old_id):
    """DUPUPDATE2 L3: what "Cập nhật tất cả" would change on the old home, one line each
    (en source: "If you update: ..."). Empty when there is nothing to list or no question."""
    if not token or not old_id or str(old_id).startswith("pd:"):
        return ""
    try:
        lines = review_queue.preview_lines(review_queue.dup_preview(uid, token, old_id))
    except Exception:
        log.warning("duplicate preview failed for %s", old_id, exc_info=True)
        return ""
    if not lines:
        return ""
    return "\n\nNếu cập nhật:\n" + "\n".join("• " + html.escape(line) for line in lines)


DUP_PICK_LABEL = "🧩 Chọn trường…"


def _dup_pick_button(token, old):
    """DUPUPDATE2 L4b (Khanh 19/11): "Chọn trường…" opens the mini app screen of this question
    (/v2/dupupdate/<token>, the startapp du_<token> screen) where the broker ticks fields, empty
    fields and photos. Only for an old home that is a saved listing (not a draft / waiting post)."""
    if not token or not old or str(old.get("id") or "").startswith("pd:"):
        return None
    if old.get("record_kind", "listing") != "listing" or old.get("status") in review_queue.DRAFT_STATUSES:
        return None
    from core.utils import webapp_url  # lazy: avoid cycle
    return InlineKeyboardButton(DUP_PICK_LABEL, web_app=WebAppInfo(url=webapp_url(f"/dupupdate/{token}")))


STILL_FREE_YES = "✅ Còn trống"
STILL_FREE_RENTED = "🔑 Đã thuê"


def _still_free_keyboard(uid, token, old):
    """Khanh 20/11: a duplicate that brings nothing new (db.listing_dupupdate.nothing_new, the rule
    the mini app reads too) gets "Căn này vẫn còn trống?" with two answers instead of the update
    buttons. None when the post brings something or the old home is not a saved listing."""
    if not token or not old or str(old.get("id") or "").startswith("pd:"):
        return None
    if old.get("record_kind", "listing") != "listing" or old.get("status") in review_queue.DRAFT_STATUSES:
        return None
    try:
        pv = review_queue.dup_preview(uid, token, old["id"])
    except Exception:
        log.warning("duplicate preview failed for %s", old.get("id"), exc_info=True)
        return None
    if not pv or not pv.get("nothing_new"):
        return None
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(STILL_FREE_YES, callback_data=f"dup:keepold:{token}:{old['id']}:a"),
        InlineKeyboardButton(STILL_FREE_RENTED, callback_data=f"dup:keepold:{token}:{old['id']}:r")]])


async def _dup_keep_old_cb(update, ctx, q, uid, parts):
    """dup:keepold:<token>:<old id>:<a|r>: drop the new post, keep the old home (review_queue.dup_keep_old)."""
    token, flag, old_id = parts[2], parts[-1], ":".join(parts[3:-1])
    same_post = (db.get_duplicate_hold(uid, token) or {}).get("question_kind") == "same_post"
    done = await asyncio.to_thread(
        review_queue.dup_keep_old, uid, token, old_id or None,
        still_available=(flag == "a"), source="bot")
    if not done.get("ok") and done.get("reason") == "debt_overdue":
        # DEBTGATE: the question stays open (hold not claimed); the broker is told why and gets the pay button.
        from account import debt_text
        await q.answer()
        await q.message.reply_text(done.get("text_vi") or "", reply_markup=debt_text.pay_markup())
        return
    if not done.get("ok"):
        await q.answer("Câu hỏi này đã được trả lời rồi ạ ✓" if done.get("reason") == "gone"
                       else (done.get("text_vi") or "Tin cũ không còn nữa."), show_alert=True)
        await _best_effort("keepold_close", q.edit_message_reply_markup, reply_markup=None)
        return
    await q.answer()
    for dc in [ctx.user_data.get("dup_check") or {}] + list((ctx.user_data.get("dup_questions") or {}).values()):
        if dc.get("token") == token:
            _finish_duplicate_decision(ctx, dc)
    dropped = done.get("dropped_id")
    _cc.drop_listing(ctx.user_data, dropped)   # CHANNELQ: whichever channel held it
    pn = get_pronoun(uid)
    if done["kind"] == "rented":
        text = f"Vâng, em bỏ tin mới và đánh dấu căn cũ đã cho thuê 🔑 Chúc mừng {pn}!"
    else:
        text = "Vâng, em bỏ tin mới, giữ căn cũ và ghi nhận căn vẫn còn trống hôm nay ✓"
    if same_post:
        await q.edit_message_text(text)
    else:
        from core.utils import webapp_url  # lazy: avoid cycle
        await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
            "Xem căn", web_app=WebAppInfo(url=webapp_url(f"/listings/{done['listing_id']}")))]]))
    if dropped and done.get("held_kind") != "paste_draft":
        await clear_summary_card_keyboards(getattr(ctx, "bot", None), uid, dropped)
    if done["kind"] == "rented":
        from listings import feat_rented_by      # the usual follow-up of "rented" (DEAL30 D7)
        await feat_rented_by.ask_after_rented(
            getattr(ctx, "bot", None), uid, done["listing_id"],
            (done.get("status_result") or {}).get("kind"))


async def handle_same_post_sibling_answer(update, ctx, state, text):
    """Consume the unit/floor answer requested by ``dup:sibling``."""
    uid = update.effective_user.id
    done = await asyncio.to_thread(
        review_queue.dup_sibling, uid, state.get("token"), text, source="bot")
    if done.get("reason") == "empty_text":
        attempts = int(state.get("attempts") or 0) + 1
        state["attempts"] = attempts
        if attempts < 2:
            await update.message.reply_text(
                f"Em chưa đọc được số căn hoặc tầng. {get_pronoun(uid).capitalize()} nhập lại giúp em nhé "
                "(VD: A1502, tầng 12).")
        else:
            ctx.user_data.pop("same_post_sibling", None)
            await update.message.reply_text(
                "Em chưa xác định được số căn hoặc tầng nên sẽ tiếp tục giữ tin đăng này ở trạng thái chờ xử lý.")
        return True
    ctx.user_data.pop("same_post_sibling", None)
    if not done.get("ok"):
        await update.message.reply_text(
            "Câu hỏi này đã được trả lời rồi ạ ✓" if done.get("reason") == "gone"
            else (done.get("text_vi") or "Tin này không còn nữa."))
        return True
    await update.message.reply_text(
        "Em đã tạo căn khác cùng toà rồi ✓",
        reply_markup=_listing_open_keyboard(done["listing_id"]))
    return True


def _duplicate_keyboard(dc, old_rows):
    """DUPUPDATE2 L3 (Khanh 19/11): three answers, "Cập nhật tất cả" / "Vẫn tạo mới" /
    "Xem tin cũ"; L4b adds "Chọn trường…" (the mini app screen) last."""
    token = dc.get("token", "")
    visible = old_rows[:2]
    live_question = bool(dc.get("draft_id"))
    # Row order kept from before L3 (view, new, update): only the words changed.
    from core.utils import webapp_url
    rows = []
    for index, old in enumerate(visible, 1):
        suffix = f" {index}" if len(visible) > 1 else ""
        rows.append([InlineKeyboardButton(
            "👀 Xem tin cũ" + suffix,
            web_app=WebAppInfo(url=webapp_url(f"/listings/{old['id']}")))])
    if len(visible) == 1 or live_question:
        # Keep the legacy in-chat detail route reachable for old clients;
        # the required mini-app opener above is the primary view action.
        rows.append([InlineKeyboardButton("↩ Xem trong chat", callback_data="dup:view")])
    rows.append([InlineKeyboardButton("✅ Vẫn tạo mới",
                                      callback_data=f"dup:save:{token}" if token else "dup:save")])
    for old in visible:
        data = f"dup:update:{token}:{old['id']}" if token else "dup:update"
        label = "🔄 Cập nhật tất cả"
        if len(visible) > 1:
            # BTNFIT: the message lists the old homes by number; the button
            # keeps its whole prefix and adds only the number.
            label += f" {old_rows.index(old) + 1}"
        rows.append([InlineKeyboardButton(label, callback_data=data)])
    # Six-button policy: a live multi-home question keeps the legacy in-chat
    # view plus both update targets; detailed field picking remains available
    # on the single-home question and in the app's duplicate queue.
    pick = (None if live_question and len(visible) > 1 else
            _dup_pick_button(token, old_rows[0] if old_rows else None))
    if pick:
        rows.append([pick])
    return InlineKeyboardMarkup(rows)


def _same_post_prompt(old, pn):
    op = old.get("parsed") or listing_parser.parse_listing(
        old.get("raw_text") or "").get("fields") or {}
    label = listing_rules.listing_display_name(op)
    price = op.get("price_vnd")
    price_s = f"{price / 1_000_000:g}tr/tháng" if price else "?/tháng"
    days = paste_drafts.duplicate_age_days(old.get("created_at"))
    age = f"{days} ngày trước" if days > 0 else "hôm nay"
    status = old.get("status")
    status_text = ("nháp, còn thiếu thông tin" if status in review_queue.DRAFT_STATUSES
                   else "đang ghi là đã thuê" if status == "rented"
                   else "đang thương lượng" if status == "negotiating"   # BRIDGETEXT A (Khanh 03/12)
                   else "tin đã hết hạn" if status == "expired"
                   else "đang đăng")
    return (f"💡 Bài này {pn} đã đăng thành căn <b>{html.escape(label)}, {price_s}</b> "
            f"({status_text}, gửi {age}) rồi.\n"
            f"Căn còn trống không {pn}? 👇")


def _same_post_keyboard(token, old):
    from core.utils import webapp_url
    old_id = old["id"]
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Còn trống", callback_data=f"dup:keepold:{token}:{old_id}:a")],
        [InlineKeyboardButton("🏠 Đã thuê", callback_data=f"dup:keepold:{token}:{old_id}:r")],
        [InlineKeyboardButton("🗑 Bỏ", callback_data=f"dup:drop:{token}")],
        [InlineKeyboardButton("➕ Căn khác cùng toà", callback_data=f"dup:sibling:{token}")],
        [InlineKeyboardButton("👀 Xem căn", web_app=WebAppInfo(
            url=webapp_url(f"/listings/{old_id}")))],
    ])


async def _ask_duplicate_confirm(say, ctx, draft_id, old, pn, chat_id, uid,
                                 reply_to_message_id=None,
                                 forward_source="", held_kind="listing",
                                 decision=None, schedule_timeout=True):
    """Suggest a potential duplicate. Never auto-merge, auto-skip, or block.

    Broker chooses: view old / create new / link as duplicate.
    No response within 60s → default to creating a new listing.
    Replies to the original forwarded message when available.
    """
    from core.utils import listing_line
    op = old.get("parsed") or listing_parser.parse_listing(
        old.get("raw_text") or "").get("fields") or {}
    label = listing_rules.listing_display_name(op)
    price = op.get("price_vnd")
    price_s = f"{price / 1_000_000:g}tr/tháng" if price else "?/tháng"
    created_at = old.get("created_at")
    days = paste_drafts.duplicate_age_days(created_at)
    age = f"{days} ngày trước" if days > 0 else "hôm nay"
    old_rows = list(old.get("candidates") or [old])[:3]
    same_post = old.get("match_by") == "same_post" or (decision or {}).get("question_kind") == "same_post"
    dc = decision or {
        "draft_id": draft_id,
        "old_id": old.get("id"),
        "old_kind": old.get("record_kind", "listing"),
        "old_snapshot": {**dict(old), "broker_id": old.get("broker_id", uid)},
        "forward_source": forward_source,
        "held_kind": held_kind,
        "answered": False,
        "question_kind": "same_post" if same_post else "duplicate",
    }
    if not dc.get("token"):
        ids = [item["id"] for item in old_rows]
        hold = next((h for h in db.listing_dupupdate.list_holds_for_draft(uid, draft_id)
                     if held_kind == "listing" and h.get("status") == "open"
                     and h.get("old_ids") == ids), None)
        reused_asked = hold is not None and bool(hold.get("messages"))
        if hold is None:
            hold = db.create_duplicate_hold(
                uid, draft_id, held_kind, ids, chat_id=chat_id,
                question_kind="same_post" if same_post else "duplicate")
        dc["token"] = hold["token"]
        dc["question_kind"] = hold.get("question_kind", dc.get("question_kind"))
    dc["old_rows"] = old_rows
    ctx.user_data["dup_check"] = dc
    if locals().get("reused_asked"):
        return  # DUPEXP: the open question was already sent; do not send a second copy
    if same_post:
        text = _same_post_prompt(old, pn)
        kb = _same_post_keyboard(dc.get("token", ""), old)
    else:
        free_kb = (_still_free_keyboard(uid, dc.get("token"), old_rows[0])
               if len(old_rows) == 1 else None)
        if free_kb:
            text = (f"💡 Tin này giống hệt tin <b>{html.escape(label)}, {price_s}</b>"
                    f" {pn} đã gửi {age}, không có gì mới để cập nhật.\n\n"
                    f"{review_queue.STILL_FREE_QUESTION}")
            kb = free_kb
        else:
            text = (
                f"💡 Tin này có vẻ giống tin <b>{html.escape(label)}, {price_s}</b>"
                f" {pn} đã gửi {age}."
                f"{_duplicate_candidate_lines(old_rows)}"
                f"{_duplicate_preview_block(uid, dc.get('token'), (old_rows[0] or {}).get('id'))}\n\n"
                f"{pn.capitalize()} chọn giúp em nhé 👇")
            kb = _duplicate_keyboard(dc, old_rows)
    if reply_to_message_id:
        sent = await ctx.bot.send_message(
            chat_id, text, parse_mode="HTML", reply_markup=kb,
            reply_to_message_id=reply_to_message_id)
    else:
        sent = await say(text, kb)
    message_id = (getattr(sent, "message_id", None)
                  or dc.get("question_message_id"))
    if message_id is not None:
        dc["question_message_id"] = message_id
        ctx.user_data.setdefault("dup_questions", {})[str(message_id)] = dc
        _record_dup_message(uid, dc.get("token"), message_id, text, chat_id)
    draft = (db.get_listing(draft_id)
             or db.get_paste_draft(draft_id, broker_id=uid)
             or {})
    # DUPQNUM (Khanh 03/12): the question itself reaches Zalo / WhatsApp with typed-number choices
    # (bridge_relay.BRIDGE_OPTION_PREFIXES "dup:*"), so the K3 line "da dua vao muc Can xem" is no longer sent
    # beside it (it said the post was parked before the broker could answer).
    if not schedule_timeout:
        return
    loop = asyncio.get_running_loop()
    loop.call_later(
        DUP_REMIND_SECONDS,
        lambda: asyncio.create_task(
            _dup_check_timeout(uid, draft_id, chat_id, ctx, delay=0,
                               decision=dc)))


async def _dup_check_timeout(uid, draft_id, chat_id, ctx, delay=60,
                             decision=None):
    """Remind once about an unanswered duplicate; never create a home."""
    dc = decision or ctx.user_data.get("dup_check")
    token = (dc or {}).get("token")
    hold = db.get_duplicate_hold(uid, token) if token else None
    if (not dc or dc.get("draft_id") != draft_id or dc.get("answered")
            or not hold or hold.get("status") != "open" or hold.get("reminded")):
        return
    db.mark_duplicate_hold(uid, token, reminded=True)
    old_rows = dc.get("old_rows") or [db.get_listing(old_id)
                                      for old_id in hold.get("old_ids") or []]
    old_rows = [row for row in old_rows if row]
    # Name the waiting post: with several posts in flight the broker must see
    # which one the reminder is about (owner popup 06/11, TRIALFIX2 F1).
    held = (db.get_paste_draft(draft_id, broker_id=uid)
            if dc.get("held_kind") == "paste_draft" else db.get_listing(draft_id))
    label = paste_drafts.photo_target_label(held) if held else ""
    named = f" <b>{html.escape(label)}</b>" if label else " này"
    reminder = f"⏰ {get_pronoun(uid).capitalize()} chọn giúp em cách xử lý tin trùng{named} nhé."
    sent = await ctx.bot.send_message(
        chat_id, reminder, parse_mode="HTML",
        reply_markup=_duplicate_keyboard(dc, old_rows))
    _record_dup_message(uid, token, getattr(sent, "message_id", None), reminder, chat_id)


async def _materialize_duplicate_held(ctx, uid, dc, duplicate_of=None):
    """Turn a held paste draft into the listing draft used by dup actions."""
    draft_id = dc.get("draft_id")
    if dc.get("held_kind") != "paste_draft":
        return draft_id
    row = db.get_paste_draft(draft_id, broker_id=uid)
    if not row:
        return None
    row = db.set_paste_draft_duplicate_of(uid, draft_id, duplicate_of)
    if not row:
        return None
    if not row.get("photo_file_ids"):
        return draft_id
    if duplicate_of:
        ctx.user_data.setdefault("paste_duplicate_links", {})[draft_id] = duplicate_of
    else:
        (ctx.user_data.get("paste_duplicate_links") or {}).pop(draft_id, None)
    listing_id = await _process_buffer(
        uid,
        {"texts": [row.get("raw_text") or ""],
         "photos": list(row.get("photo_file_ids") or []),
         "deadline": time.time(),  # ui-timer
         "chat_id": row["chat_id"],
         "forward_source": row.get("forward_source") or "",
         "paste_draft_id": row["id"],
         "duplicate_of": duplicate_of},
        ctx,
        reply_to_message_id=row.get("reply_to_message_id"),
        allow_no_photo_draft=True,
        suppress_confirmation=True)
    if listing_id:
        (ctx.user_data.get("paste_duplicate_links") or {}).pop(row["id"], None)
        _retarget_materialized_album(uid, row["id"], listing_id)
        dc["draft_id"] = listing_id
        dc["held_kind"] = "listing"
    return listing_id


def _duplicate_decision_for_callback(ctx, q):
    """Return the decision owned by this Telegram question message."""
    message_id = getattr(getattr(q, "message", None), "message_id", None)
    decisions = ctx.user_data.get("dup_questions") or {}
    if message_id is not None and str(message_id) in decisions:
        return decisions[str(message_id)]
    # Compatibility for legacy/persisted questions and the integration frame,
    # whose callback helper does not retain the originating message object.
    return ctx.user_data.get("dup_check") or {}


async def _duplicate_photo_hashes(file_ids):
    values = {}
    if not file_ids:
        return values
    # Concurrent, at most 6 at a time: one by one took ~2 s per photo, so a
    # 10-photo forwarded album waited ~20 s before the AI read the post
    # (real channel run 6/11: cards at 14-19 s, three posts >25 s).
    from media import photos as photos_mod
    gate = asyncio.Semaphore(6)

    async def one(file_id):
        async with gate:
            try:
                # Hashes only: no local file or R2 copy for a photo that may
                # belong to a post never saved (owner popup 07/11).
                dhash, phash = await photos_mod.photo_hashes(
                    file_id, config.BOT_TOKEN)
            except Exception:
                log.warning("duplicate update hash failed", exc_info=True)
                return
            values[file_id] = tuple(v for v in (dhash, phash) if v)

    await asyncio.gather(*(one(file_id) for file_id in file_ids))
    return {file_id: values[file_id] for file_id in file_ids if file_id in values}


async def _send_duplicate_update_result(ctx, uid, chat_id, result, *, edit=None):
    """One result message for "Cập nhật căn cũ" (B2, Khanh 11/11): what changed + a view button,
    never the old listing's save card. `edit` is the callback query whose question message
    becomes that single result message."""
    from core.utils import webapp_url  # lazy: avoid cycle
    added = int(result.get("photos_added") or 0)
    done_text = ("Đã cập nhật căn cũ"
                 + (f" (thêm {added} ảnh)" if added else "") + " ✓")
    view = InlineKeyboardMarkup([[InlineKeyboardButton(
        "Xem căn", web_app=WebAppInfo(
            url=webapp_url(f"/listings/{result['listing_id']}")))]])
    # DUPUPDATE2 L3 (Khanh 19/11, Q-b): no per-field Đổi/Giữ questions any more; the change
    # list was shown before the tap and "Cập nhật tất cả" took every new value.
    if edit is not None:
        await edit.edit_message_text(done_text, reply_markup=view)
    else:
        await ctx.bot.send_message(chat_id, done_text, reply_markup=view)


def _finish_duplicate_decision(ctx, dc):
    dc["answered"] = True
    # CHANNELQ: the question may be answered from another channel than the one whose
    # dup_check slot points at it (tap on Telegram for a Zalo post): find its slot.
    slot = next((key for key in _cc.scoped_keys("dup_check")
                 if dict.get(ctx.user_data, key) is dc), None)
    if slot is None:
        return
    channel = slot.split(":", 1)[1] if ":" in slot else "telegram"
    remaining = [item for item in (ctx.user_data.get("dup_questions") or {}).values()
                 if not item.get("answered")
                 and _cc.of_source(item.get("forward_source")) == channel]
    if remaining:
        dict.__setitem__(ctx.user_data, slot, remaining[-1])
    else:
        dict.pop(ctx.user_data, slot, None)


def dupupdate_is_notice(uid, token):
    import db.listing_dupupdate as _dupupdate
    return _dupupdate.is_notice_hold(db.get_duplicate_hold(uid, token)) if token else False


def _record_dup_message(uid, token, message_id, text, chat_id=None):
    """FIXPACK (c2): remember a question message so it can be closed later. Never raises."""
    try:
        import db.listing_dupupdate as _dupupdate
        _dupupdate.record_duplicate_message(uid, token, message_id, text, chat_id)
    except Exception:
        log.debug("could not record duplicate question message", exc_info=True)


DUP_EXPIRED_NOTE = "Câu hỏi đã hết hạn"
DUP_PARKED_NOTE = DUP_EXPIRED_NOTE + ". Em đã để tin này vào Nháp"  # DUPEXP spec 2.1


async def close_duplicate_messages(bot, messages, note, skip=None):
    """FIXPACK (c2): take the buttons off every recorded message of a closed question and add
    one line. A message that cannot be edited (deleted, older than 48 h...) is skipped quietly."""
    for m in messages or []:
        key = (m.get("chat_id"), m.get("message_id"))
        if skip is not None and key == skip:
            continue
        try:
            await bot.edit_message_text(
                text=(m.get("text") or "") + "\n\n" + html.escape(note),
                chat_id=key[0], message_id=key[1], parse_mode="HTML", reply_markup=None)
        except Exception:
            log.debug("could not close duplicate question message %s", key, exc_info=True)


DUP_STALE_TEXT = "Câu hỏi không còn đúng vì tin đã được sửa ạ."
DUP_STALE_NOTE = "Câu hỏi không còn đúng vì tin đã được sửa."
DUP_GONE_TEXT = "Tin này không còn nữa."
DUP_GONE_NOTE = "Tin đã xóa, em đóng câu hỏi này."
# FLOODFIX 3 (Khanh 16/11, staging 2/8 forwarded albums): the question is asked on the first part of an album;
# the rest of the photos make the new post unlike the old home, recheck_open_duplicate_holds closes it, and the
# broker who never edited anything read "tin đã được sửa". Khanh approved this text 16/11.
DUP_UNLIKE_TEXT = "Tin mới không còn giống tin cũ nữa, em giữ là tin riêng ạ."
DUP_UNLIKE_NOTE = "Tin mới không còn giống tin cũ, em giữ là tin riêng."
# FLOODFIX 3b (Khanh 16/11): every old home of the question was deleted (close_holds_for_gone_listing closed it);
# the new post stays on its own. Text approved by Khanh 16/11.
DUP_OLD_GONE_TEXT = "Tin cũ đã bị xóa, em giữ tin mới là tin riêng ạ."
DUP_OLD_GONE_NOTE = "Tin cũ đã bị xóa, em giữ tin mới là tin riêng."
_STALE_NOTES = {DUP_GONE_TEXT: DUP_GONE_NOTE, DUP_UNLIKE_TEXT: DUP_UNLIKE_NOTE,
                DUP_OLD_GONE_TEXT: DUP_OLD_GONE_NOTE, DUP_STALE_TEXT: DUP_STALE_NOTE}


def _stale_text(uid, token):
    """PHOTOFIX2: a question closed by the machine says why: the listing is gone, or it was edited.

    FLOODFIX 3: the new post still exists and an old home it was compared with still exists, so the machine
    closed it because the two no longer look alike (recheck_open_duplicate_holds), whoever changed what.
    FLOODFIX 3b: every old home it named is deleted, so it was closed because the old post is gone."""
    hold = db.get_duplicate_hold(uid, token) or {}
    draft = db.get_listing(hold.get("draft_id")) if hold.get("draft_id") else None
    if not draft or draft.get("status") == "deleted":
        return DUP_GONE_TEXT
    old_ids = hold.get("old_ids") or []
    for old_id in old_ids:
        old = db.get_listing(old_id)
        if old and old.get("status") != "deleted":
            return DUP_UNLIKE_TEXT
    return DUP_OLD_GONE_TEXT if old_ids else DUP_STALE_TEXT


def _duplicate_expired_text(uid):
    return (f"Câu hỏi này đã hết hạn sau 3 ngày ạ. {get_pronoun(uid).capitalize()}"
            " gửi lại tin nếu vẫn cần nhé.")


def _duplicate_hold_is_expired(uid, token):
    return bool(token and (db.get_duplicate_hold(uid, token) or {}).get("status") in ("expired", "parked", "parked_pub"))


async def _close_tapped_expired(ctx, q, uid, token, note=None):
    """Owner 09/11 (2): a tap on an overdue question also closes the tapped message (and any
    sibling message of the same question). ``note`` defaults to the expiry line."""
    note = note or DUP_EXPIRED_NOTE
    try:
        hold = db.get_duplicate_hold(uid, token) or {}
        msgs = hold.get("messages") or []
        tapped = (q.message.chat_id, q.message.message_id)
        mine = next((m for m in msgs if (m.get("chat_id"), m.get("message_id")) == tapped), None)
        base = (mine or {}).get("text") or getattr(q.message, "text_html", None) or getattr(q.message, "text", None) or ""
        await q.edit_message_text(base + "\n\n" + html.escape(note),
                                  parse_mode="HTML", reply_markup=None)
        await close_duplicate_messages(ctx.bot, msgs, note, skip=tapped)
    except Exception:
        log.debug("could not close the tapped overdue question", exc_info=True)


async def dup_action_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle dup:* callbacks from the duplicate-confirm prompt."""
    q = update.callback_query
    uid = q.from_user.id
    pn = get_pronoun(uid)
    parts = q.data.split(":")
    act = parts[1] if len(parts) > 1 else ""
    if act == "keepold" and len(parts) >= 5:
        await _dup_keep_old_cb(update, ctx, q, uid, parts)
        return
    if act == "skip":
        act = "update"
    dc = _duplicate_decision_for_callback(ctx, q)
    # CXDRAFT: update and save both carry the question token (they survive a restart).
    carried = parts[2] if act in ("update", "save", "drop", "sibling") and len(parts) > 2 and parts[2] else None
    if carried and dc.get("token") != carried:
        dc = {}
    token = carried or dc.get("token")
    selected_old_id = ":".join(parts[3:]) if act == "update" and len(parts) > 3 else None
    if not dc:
        hold = db.get_duplicate_hold(uid, token)
        if hold:
            dc = {**hold, "token": hold["token"],
                  "old_id": selected_old_id or (hold.get("old_ids") or [None])[0],
                  "answered": hold.get("status") != "open"}
    if token:
        import db.listing_dupupdate as _dupupdate
        _dupupdate.expire_duplicate_holds_listed(broker_id=uid, token=token)
        if _duplicate_hold_is_expired(uid, token):
            if dc:
                _finish_duplicate_decision(ctx, dc)
            await q.answer(_duplicate_expired_text(uid), show_alert=True)
            await _close_tapped_expired(ctx, q, uid, token)
            return
    if token:
        # DUPFIX2 (spec2 s3): the database decides, not the in-memory decision. A question
        # the machine closed because the listing changed is not "already answered".
        db_status = (db.get_duplicate_hold(uid, token) or {}).get("status")
        if db_status == "stale":
            if dc:
                _finish_duplicate_decision(ctx, dc)
            text = _stale_text(uid, token)
            await q.answer(text, show_alert=True)
            await _close_tapped_expired(ctx, q, uid, token, note=_STALE_NOTES.get(text, DUP_STALE_NOTE))
            return
        if db_status in ("answered", "kept"):
            dc = {**dc, "answered": True, "status": db_status}
    if dc.get("answered"):
        await q.answer(
            _duplicate_expired_text(uid) if dc.get("status") in ("expired", "parked", "parked_pub")
            else "Câu hỏi này đã được trả lời rồi ạ ✓", show_alert=True)
        return
    await q.answer()
    draft_id = dc.get("draft_id")
    old_id = selected_old_id or dc.get("old_id")
    old_kind = dc.get("old_kind", "listing")

    if act == "drop" and token:
        done = await asyncio.to_thread(
            review_queue.dup_drop, uid, token, source="bot")
        if not done.get("ok"):
            await q.answer("Câu hỏi này đã được trả lời rồi ạ ✓", show_alert=True)
            await _best_effort("same_post_drop_close", q.edit_message_reply_markup,
                               reply_markup=None)
            return
        _finish_duplicate_decision(ctx, dc)
        await q.edit_message_text("Em đã bỏ tin đăng mới và giữ nguyên tin đăng cũ. ✓")
        return

    if act == "sibling" and token and old_id:
        old = db.get_listing(old_id)
        if not old or old.get("broker_id") != uid:
            await q.edit_message_text("Tin cũ không còn nữa 😅",
                                      reply_markup=menu_button_keyboard())
            return
        ctx.user_data["same_post_sibling"] = {
            "token": token, "old_id": old_id, "attempts": 0}
        label = listing_rules.listing_display_name(old.get("parsed") or {})
        await q.edit_message_text(
            f"Căn mới này số mấy hoặc tầng mấy {pn}? (VD: A1502, tầng 12) — "
            f"để em phân biệt với căn <b>{html.escape(label)}</b>.",
            parse_mode="HTML", reply_markup=_listing_open_keyboard(old_id))
        # PENDSKIP Q5b: a post pasted meanwhile is no longer eaten; this question is asked again after its card
        pending_ask.record_sibling(
            uid, token, old_id, dc.get("draft_id"),
            f"Căn mới này số mấy hoặc tầng mấy {pn}? (VD: A1502, tầng 12) — để em phân biệt với căn {label}.",
            asked_msg_id=getattr(q.message, "message_id", None))
        return

    def _old_record():
        if not old_id:
            return dc.get("old_snapshot")
        if old_kind == "paste_draft":
            return db.get_paste_draft(old_id, broker_id=uid)
        return db.get_listing(old_id)

    if act == "view" and (old_id or dc.get("old_snapshot")):
        old = _old_record()
        if not old or old["broker_id"] != uid:
            await q.edit_message_text("Tin cũ không còn nữa 😅",
                                      reply_markup=menu_button_keyboard())
            return
        if old_kind == "paste_draft":
            photos = list(old.get("photo_file_ids") or [])
            text = ("📝 <b>Tin nháp cũ</b>\n\n"
                    f"{html.escape(old.get('raw_text') or '')}\n\n"
                    f"📷 {len(photos)} ảnh")
            rows = []
        else:
            from listings.feat_listings import _detail_content
            text, kb = _detail_content(old, page=0, filt="a")
            rows = [list(row) for row in kb.inline_keyboard] if kb else []
        # keep a way back to the dup decision
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton("⬅️ Quay lại quyết định",
                                   callback_data="dup:back")]] + rows)
        await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
        return

    if act == "back" and draft_id:
        old = _old_record()
        if old:
            old = dict(old)
            old["record_kind"] = old_kind
            async def _say(t, kb=None):
                return await q.edit_message_text(t, parse_mode="HTML",
                                                 reply_markup=kb)
            await _ask_duplicate_confirm(_say, ctx, draft_id, old, pn,
                                         q.message.chat_id, uid,
                                         forward_source=dc.get(
                                          "forward_source", ""),
                                         held_kind=dc.get(
                                             "held_kind", "listing"),
                                         decision=dc,
                                         schedule_timeout=False)
        return

    if not draft_id:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(uid)} gửi lại giúp em nhé 😅",
                                  reply_markup=menu_button_keyboard())
        return
    if not token:
        held = db.get_duplicate_hold(uid, None)
        token = (held or {}).get("token")
    if act == "update" and old_id:
        source_row = (db.get_paste_draft(draft_id, broker_id=uid)
                      if dc.get("held_kind") == "paste_draft" else db.get_listing(draft_id))
        file_ids = list((source_row or {}).get("photo_file_ids") or [])
        photo_hashes = await _duplicate_photo_hashes(file_ids)
        done = await asyncio.to_thread(
            review_queue.dup_update, uid, token, old_id,
            source="bot", photo_hashes=photo_hashes)
        if not done.get("ok"):
            gone = done.get("reason") == "gone"
            await q.edit_message_text(
                (_duplicate_expired_text(uid)
                 if gone and _duplicate_hold_is_expired(uid, token)
                 else "Câu hỏi này đã được trả lời rồi ạ ✓")
                if gone else "Tin cũ không còn nữa 😅",
                reply_markup=menu_button_keyboard())
            return
        if done.get("paste_draft_id"):
            _retarget_materialized_album(uid, done["paste_draft_id"], old_id)
        _finish_duplicate_decision(ctx, dc)
        await _send_duplicate_update_result(
            ctx, uid, q.message.chat_id, {**done["result"], "listing_id": old_id},
            edit=q)
        return

    if act != "save":
        await q.answer(f"{get_pronoun(uid).capitalize()} chọn giúp em nhé 👆")
        return
    # "Vẫn tạo tin mới": one shared function for bot and mini app; the question is always
    # closed (it used to stay open after a restart).
    notice = dupupdate_is_notice(uid, token)
    done = await asyncio.to_thread(review_queue.dup_new, uid, token, source="bot")
    if notice and done.get("ok"):
        # CXDRAFT: the listing was already saved; keeping it only closes the question.
        await q.edit_message_text("✅ Em đã giữ nguyên tin đăng mới.",
                                  reply_markup=menu_button_keyboard())
        return
    _finish_duplicate_decision(ctx, dc)
    if not done.get("ok"):
        await q.edit_message_text(
            (_duplicate_expired_text(uid)
             if _duplicate_hold_is_expired(uid, token)
             else "Câu hỏi này đã được trả lời rồi ạ ✓")
            if done.get("reason") == "gone"
            else (done.get("text_vi") or "Tin này không còn nữa."),
            reply_markup=menu_button_keyboard())
        return
    (ctx.user_data.get("paste_duplicate_links") or {}).pop(draft_id, None)
    if done.get("kept"):
        await q.edit_message_text(
            f"Em đã giữ bài của {pn} để chờ ít nhất 1 ảnh; khi ảnh tới em sẽ lưu tin ngay.",
            reply_markup=menu_button_keyboard())
        return
    listing_id = done["listing_id"]
    if done.get("paste_draft_id"):
        _retarget_materialized_album(uid, done["paste_draft_id"], listing_id)
        _start_photo_store(listing_id, [e["id"] for e in listing_photos.list_entries(
            db.get_listing(listing_id))])
    ctx.user_data["dup_confirmed"] = True
    await _finalize_after_confirm(q, ctx, uid, listing_id,
                                  q.message.chat_id, via_callback=True)


async def _upload_photos_and_check_dups(photos_mod, listing_id, file_ids,
                                        token, chat_id, uid, ctx, pn,
                                        entry_ids=None):
    """Background task: upload photos to R2, store hashes, suggest dups.

    1. Waits for receipt-time storage and retries one failed attempt at save.
    2. For each hashed photo, finds near-duplicate images in the broker's
       OTHER listings (dHash OR pHash hamming distance <= 5).
    3. If matches found, suggests the first one: broker chooses view /
       keep / link-as-duplicate. Never auto-merges.
    """
    from media.photos import is_public_photo_url  # lazy: avoid cycle

    if entry_ids is None:
        entries = listing_photos.list_entries(db.get_listing(listing_id))
        entry_ids = []
        used_ids = set()
        for file_id in file_ids or []:
            existing = next((entry for entry in entries
                             if entry.get("telegram_file_id") == file_id
                             and entry["id"] not in used_ids), None)
            if existing is None:
                entries = listing_photos.add_entry(entries,
                                                   telegram_file_id=file_id)
                existing = entries[-1]
            entry_ids.append(existing["id"])
            used_ids.add(existing["id"])
        if entries:
            listing_history.update_as_broker(listing_id, photos=entries)
    entry_ids = list(entry_ids)
    receipt_started = photo_store.has_receipt_attempt(listing_id, entry_ids)

    def _legacy_store(lid, key, dhash, phash):
        index = _legacy_store.index
        _legacy_store.index += 1
        entry_id = entry_ids[index] if index < len(entry_ids) else None
        if entry_id and not is_public_photo_url(key):
            photo_store.record_retry(lid, entry_id, "fetch")   # PHOTOFIX2
        if is_public_photo_url(key) and entry_id:
            listing = db.get_listing(lid)
            if listing:
                entries = listing_photos.set_web_url(
                    listing_photos.list_entries(listing), entry_id, key)
                listing_history.update_as_broker(lid, photos=entries)
            if getattr(photos_mod, "R2_ENABLED", False) and key.startswith("/media/"):
                photo_store.record_retry(lid, entry_id, "r2")   # PHOTOFIX2
        db.add_photo_hash(lid, key, dhash, phash)
    _legacy_store.index = 0

    # Notify: photos are uploading (instead of silence)
    n = (photo_store.save_upload_count(listing_id, entry_ids)
         if receipt_started else len(file_ids or []))
    upload_on = bool(getattr(photos_mod, "R2_ENABLED", True))
    status_msg = None
    if n:
        try:
            if upload_on:
                start_txt = f"\u0110ang l\u01b0u {n} \u1ea3nh..."
            else:
                start_txt = f"\U0001f50d \u0110ang x\u1eed l\u00fd {n} \u1ea3nh..."
            status_msg = await ctx.bot.send_message(chat_id, start_txt)
        except Exception:
            log.warning("upload status msg failed", exc_info=True)

    try:
        legacy_done = None
        if receipt_started:
            await photo_store.store_new_photos(
                listing_id, token, entry_ids=entry_ids, retry_failed=True)
        else:
            legacy_done = await photos_mod.upload_listing_photos(
                listing_id, file_ids, token, _legacy_store)
    except Exception:
        log.warning("bg photo upload failed for %s", listing_id,
                    exc_info=True)
        if status_msg:
            try:
                await ctx.bot.edit_message_text(
                    "\u274c Up \u1ea3nh th\u1ea5t b\u1ea1i, th\u1eed l\u1ea1i sau nh\u00e9.",
                    chat_id, status_msg.message_id)
            except Exception:
                pass
        return

    # Notify completion
    if status_msg:
        try:
            fresh = db.get_listing(listing_id) or {}
            by_id = {entry["id"]: entry
                     for entry in listing_photos.list_entries(fresh)}
            ok = sum(1 for entry_id in entry_ids
                     if by_id.get(entry_id, {}).get("web_url"))
            hashed = (sum(1 for _key, dhash, phash in (legacy_done or [])
                          if dhash or phash) - ok)
            if ok >= n:
                txt = f"\u2705 \u0110\u00e3 up xong {ok} \u1ea3nh."
            elif ok == 0:
                # Nothing reached the cloud: never claim an upload.
                txt = "\U0001f4ce \u1ea2nh v\u1eabn l\u01b0u trong chat Telegram, ch\u01b0a l\u01b0u \u0111\u01b0\u1ee3c l\u00ean m\u00e1y ch\u1ee7."
                if hashed:
                    txt += " Em \u0111\u00e3 gi\u1eef d\u1ea5u v\u00e2n \u1ea3nh \u0111\u1ec3 d\u00f2 tr\u00f9ng."
            else:
                txt = (f"\u2705 \u0110\u00e3 up {ok}/{n} \u1ea3nh. "
                       f"{n - ok} \u1ea3nh c\u00f2n l\u1ea1i v\u1eabn l\u01b0u trong chat Telegram.")
            await ctx.bot.edit_message_text(txt, chat_id,
                                            status_msg.message_id)
        except Exception:
            log.warning("upload done msg failed", exc_info=True)

    # Dedup uses receipt-time hashes; saving never downloads a stored photo.
    fresh = db.get_listing(listing_id) or {}
    hashes = fresh.get("photo_hashes") or {}
    phashes = fresh.get("photo_phashes") or {}
    by_id = {entry["id"]: entry
             for entry in listing_photos.list_entries(fresh)}
    done = (legacy_done if legacy_done is not None else
            [(url, hashes.get(url), phashes.get(url))
             for entry_id in entry_ids
             for url in [by_id.get(entry_id, {}).get("web_url")]
             if url and (hashes.get(url) or phashes.get(url))])
    # CXDRAFT: the ONE duplicate rule (db.find_duplicate_listing through review_queue). The
    # question is a durable row; a second run (or the photo_store event) asks nothing more.
    try:
        hold = await asyncio.to_thread(review_queue.notice_duplicate, uid, listing_id)
        if hold:
            await send_duplicate_notice(ctx.bot, uid, hold)
            # Compat for imgdup:* buttons on older messages and tests/test_listing_create_parity.py;
            # the durable question is the hold row, this state is no longer the source of truth.
            if hold.get("old_ids"):
                ctx.user_data["imgdup_check"] = {"new_id": listing_id, "old_id": hold["old_ids"][0]}
    except Exception:
        log.warning("duplicate notice failed for %s", listing_id, exc_info=True)


async def _hide_save_on_cards(bot, broker_id, draft_id):
    """MGFIX 14/12: while a duplicate question about this draft is open, its summary card must not also offer
    "Đúng rồi, lưu tin" (staging 15/12: both on screen, the question said "tin vừa lưu"). The other buttons of the
    card (edit, highlights) stay. Best effort: a card that cannot be edited is skipped."""
    if not hasattr(bot, "edit_message_reply_markup"):
        return
    try:
        links = db.summary_card_links_for(broker_id, draft_id)
        row = db.get_listing(draft_id)
        if not links or not row or row.get("status") not in SAVEABLE_STATUSES:
            return
        _text, kb = _confirm_summary(row, get_pronoun(broker_id))
    except Exception:
        log.debug("could not rebuild the card for %s", draft_id, exc_info=True)
        return
    rows = [[b for b in line if not str(getattr(b, "callback_data", "") or "").startswith("cfm:save:")]
            for line in kb.inline_keyboard]
    markup = InlineKeyboardMarkup([line for line in rows if line])
    for link in links:
        await _best_effort("hide_save_on_card", bot.edit_message_reply_markup,
                           chat_id=link["chat_id"], message_id=link["message_id"], reply_markup=markup)


async def send_duplicate_notice(bot, broker_id, hold):
    """MGFIX 14/12 wrapper: the notice itself, then the draft's card loses its save button."""
    await _send_duplicate_notice(bot, broker_id, hold)
    fresh = db.get_duplicate_hold(broker_id, hold.get("token")) or {}
    if fresh.get("status") == "open" and fresh.get("messages"):
        await _hide_save_on_cards(bot, broker_id, hold.get("draft_id"))


async def _send_duplicate_notice(bot, broker_id, hold):
    """Tell the broker a saved listing looks like another one. Two durable buttons that carry
    the question token, so they still work after a bot restart."""
    token = hold["token"]
    fresh = db.get_duplicate_hold(broker_id, token) or {}
    if fresh.get("messages") or hold.get("messages"):
        return  # DUPEXP: a message for this question was already sent
    new = db.get_listing(hold["draft_id"])
    olds = [row for row in (db.get_listing(old_id) for old_id in (hold.get("old_ids") or [])[:3])
            if row and row.get("broker_id") == broker_id and row.get("status") != "deleted"]
    if not new or not olds:
        return
    pn = get_pronoun(broker_id)
    first = olds[0]
    first_is_draft = first.get("status") in review_queue.DRAFT_STATUSES
    op = first.get("parsed") or {}
    label = listing_rules.listing_display_name(op)
    price = op.get("price_vnd")
    price_s = f"{price / 1_000_000:g}tr/tháng" if price else "?/tháng"
    days = paste_drafts.duplicate_age_days(first.get("created_at"))
    age = f"{days} ngày trước" if days > 0 else "hôm nay"
    kind = "một tin nháp" if first_is_draft else "tin"
    same = db.find_same_post(
        broker_id, raw_text=new.get("raw_text") or "",
        photo_hashes=db.listing_hash_groups(new), exclude_id=new["id"])
    is_same_post = (hold.get("question_kind") == "same_post"
                    or bool(not first_is_draft and same
                            and same.get("id") == first.get("id")))
    if is_same_post:
        if hold.get("question_kind") != "same_post":
            db.mark_duplicate_hold(
                broker_id, token, question_kind="same_post")
        text = _same_post_prompt(first, pn)
        sent = await bot.send_message(
            broker_id, text, parse_mode="HTML",
            reply_markup=_same_post_keyboard(token, first))
        _record_dup_message(
            broker_id, token, getattr(sent, "message_id", None), text)
        return
    free_kb = None if len(olds) > 1 else _still_free_keyboard(broker_id, token, first)
    if free_kb:
        text = (f"💡 Tin vừa lưu giống hệt tin <b>{html.escape(label)}, {price_s}</b>"
                f" {pn} đã gửi {age}, không có gì mới để cập nhật.\n\n"
                f"{review_queue.STILL_FREE_QUESTION}")
        sent = await bot.send_message(broker_id, text, parse_mode="HTML", reply_markup=free_kb)
        _record_dup_message(broker_id, token, getattr(sent, "message_id", None), text)
        return
    preview = "" if first_is_draft else _duplicate_preview_block(broker_id, token, first["id"])
    text = (f"💡 Tin vừa lưu có vẻ giống {kind} <b>{html.escape(label)}, {price_s}</b>"
            f" {pn} đã gửi {age}.{preview}\n\n{pn.capitalize()} chọn giúp em nhé 👇")
    labels = listing_rules.picker_labels(olds)
    rows = []
    for old in olds:
        verb = "🔀 Gộp vào nháp kia" if old.get("status") in review_queue.DRAFT_STATUSES \
            else "🔄 Cập nhật tất cả"
        if len(olds) > 1:
            verb += " · " + labels.get(old["id"], old["id"])
        rows.append([InlineKeyboardButton(verb, callback_data=f"dup:update:{token}:{old['id']}")])
    rows.append([InlineKeyboardButton("📌 Giữ riêng" if first_is_draft else "✅ Vẫn tạo mới",
                                      callback_data=f"dup:save:{token}")])
    if not first_is_draft:
        # DUPUPDATE2 L3: the third answer opens the old home (the notice has no chat state
        # for dup:view, so it is a mini app link).
        from core.utils import webapp_url  # lazy: avoid cycle
        rows.append([InlineKeyboardButton("👀 Xem tin cũ", web_app=WebAppInfo(
            url=webapp_url(f"/listings/{first['id']}")))])
        pick = _dup_pick_button(token, first)      # DUPUPDATE2 L4b
        if pick:
            rows.append([pick])
    sent = await bot.send_message(broker_id, text, parse_mode="HTML",
                                  reply_markup=InlineKeyboardMarkup(rows))
    _record_dup_message(broker_id, token, getattr(sent, "message_id", None), text)


async def _ask_image_dup_confirm(ctx, chat_id, uid, pn, new_id, old):
    """Suggest an image-hash duplicate. Never auto-merge or block.

    Reuses the duplicate-suggestion UX pattern: broker chooses view old /
    keep new / link as duplicate. No timeout auto-action — the listing is
    already submitted, so silence means "keep".
    """
    op = old.get("parsed") or {}
    label = listing_rules.listing_display_name(op)
    price = op.get("price_vnd")
    price_s = f"{price / 1_000_000:g}tr/tháng" if price else "?/tháng"
    ctx.user_data["imgdup_check"] = {"new_id": new_id, "old_id": old["id"]}
    text = (
        f"⚠️ Ảnh trong tin mới giống với ảnh trong tin"
        f" <b>{html.escape(label)}, {price_s}</b> của {pn}.\n\n"
        f"Có phải cùng một căn không {pn} 👇")
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("👀 Xem tin cũ",
                              callback_data="imgdup:view")],
        [InlineKeyboardButton("✅ Vẫn giữ tin mới",
                              callback_data="imgdup:keep")],
        [InlineKeyboardButton("🔄 Cập nhật căn cũ",
                              callback_data="imgdup:update")],
    ])
    sent = await ctx.bot.send_message(chat_id, text, parse_mode="HTML",
                                      reply_markup=kb)
    # PARSER4 (B): remember the message on the question's hold so it can be closed later.
    hold = _imgdup_hold(uid, new_id)
    if hold:
        _record_dup_message(uid, hold["token"], getattr(sent, "message_id", None), text,
                            chat_id=chat_id)


def _imgdup_hold(uid, new_id):
    """The durable duplicate question behind an imgdup:* message (newest one for this listing)."""
    try:
        import db.listing_dupupdate as _dupupdate
        holds = _dupupdate.list_holds_for_draft(uid, new_id) if new_id else []
        return holds[-1] if holds else None
    except Exception:
        log.debug("could not find the duplicate hold for %s", new_id, exc_info=True)
        return None


IMGDUP_ANSWERED_NOTE = "Câu hỏi này đã được xử lý rồi"
IMGDUP_CHOSEN = {"keep": "✅ Vẫn giữ tin mới", "update": "🔄 Cập nhật căn cũ",
                 "merge": "🔄 Cập nhật căn cũ"}


async def _imgdup_closed(ctx, q, uid, new_id):
    """PARSER4 (B2/B3): a tap on a question that was closed or expired elsewhere does nothing but
    take the buttons off the tapped message (and its siblings) and add one line. True if closed."""
    hold = _imgdup_hold(uid, new_id)
    if not hold:
        return False
    import db.listing_dupupdate as _dupupdate
    if hold.get("status") == "open":
        _dupupdate.expire_duplicate_holds_listed(broker_id=uid, token=hold["token"])
        hold = db.get_duplicate_hold(uid, hold["token"]) or hold
    if hold.get("status") == "open":
        return False
    expired = hold.get("status") in ("expired", "parked", "parked_pub")
    await q.answer(_duplicate_expired_text(uid) if expired else IMGDUP_ANSWERED_NOTE + " ạ ✓",
                   show_alert=True)
    await _close_tapped_expired(ctx, q, uid, hold["token"],
                                note=DUP_EXPIRED_NOTE if expired else IMGDUP_ANSWERED_NOTE)
    return True


async def _imgdup_answered(q, uid, new_id, act):
    """PARSER4 (B1): the answered question keeps its text, loses its buttons, and gains one line
    that says what was chosen (the button's own words). Its hold is closed too."""
    hold = _imgdup_hold(uid, new_id)
    if hold and hold.get("status") == "open":
        import db.listing_dupupdate as _dupupdate
        _dupupdate.claim_duplicate_hold(uid, hold["token"])
    base = getattr(q.message, "text_html", None) or getattr(q.message, "text", None) or ""
    note = "Đã chọn: " + IMGDUP_CHOSEN.get(act, IMGDUP_CHOSEN["keep"])
    await q.edit_message_text(base + "\n\n" + html.escape(note), parse_mode="HTML",
                              reply_markup=None)


async def imgdup_action_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Handle imgdup:* callbacks from the image-duplicate suggestion."""
    from telegram import InlineKeyboardMarkup, InlineKeyboardButton
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    act = q.data.split(":", 1)[1] if ":" in q.data else ""
    dc = ctx.user_data.get("imgdup_check") or {}
    new_id = dc.get("new_id")
    old_id = dc.get("old_id")

    if act in ("view", "back", "keep", "merge", "update") and await _imgdup_closed(ctx, q, uid, new_id):
        return

    if act == "view" and old_id:
        from listings.feat_listings import _detail_content
        old = db.get_listing(old_id)
        if not old or old["broker_id"] != uid:
            await q.edit_message_text("Tin cũ không còn nữa 😅",
                                      reply_markup=menu_button_keyboard())
            return
        text, kb = _detail_content(old, page=0, filt="a")
        rows = [list(row) for row in kb.inline_keyboard] if kb else []
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton("⬅️ Quay lại quyết định",
                                   callback_data="imgdup:back")]] + rows)
        await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
        return
    if act == "back" and old_id and new_id:
        old = db.get_listing(old_id)
        if old:
            await _ask_image_dup_confirm(ctx, q.message.chat_id, uid,
                                         get_pronoun(uid), new_id, old)
            return
    ctx.user_data.pop("imgdup_check", None)
    if act in ("merge", "update"):
        fresh = db.get_listing(new_id) if new_id else None
        if not fresh or fresh.get("broker_id") != uid or not old_id:
            await q.edit_message_text("Tin này không còn nữa.",
                                      reply_markup=menu_button_keyboard())
            return
        file_ids = list(fresh.get("photo_file_ids") or [])
        result = db.update_listing_from_duplicate(
            uid, old_id, parsed=fresh.get("parsed") or {},
            raw_text=fresh.get("raw_text") or "", photos=fresh.get("photos") or [],
            photo_hashes=await _duplicate_photo_hashes(file_ids), source="bot",
            source_listing_id=new_id, accept_fields=db.listing_dupupdate.ALL_CHANGES)
        await _imgdup_answered(q, uid, new_id, "update")
        await _send_duplicate_update_result(ctx, uid, q.message.chat_id, result)
    else:
        # keep (or anything else) — listing stays as submitted.
        await _imgdup_answered(q, uid, new_id, "keep")


_CONFIRM_WORDS = {"đúng rồi", "dung roi", "đúng", "dung", "ok", "oke",
                  "okê", "chuẩn", "chuan", "ừ", "u", "ừm", "um"}


async def _handle_hl_stage_text(update, ctx, confirming, l, pn, text):
    """Text typed during the highlights (selling-points) stage.

    - Confirm words ("ok", "đúng rồi"...) → done, show normal confirmation.
    - Text with structured fields (giá, PN...) → correction, merge + re-show.
    - Anything else → split into selling points, append to highlights.
    """
    uid = update.effective_user.id
    listing_id = confirming["listing_id"]
    txt = text.strip()

    async def reply(message, **kwargs):
        if getattr(update, "message", None):
            return await update.message.reply_text(message, **kwargs)
        else:
            return await update.callback_query.message.reply_text(
                message, **kwargs)

    async def reply_summary(message, **kwargs):
        sent = await reply(message, **kwargs)
        _remember_summary_card(
            uid, update.effective_chat.id, listing_id, sent)
        return sent

    async def _reshow(stage_done=False):
        fresh = db.get_listing(listing_id)
        t, kb = _confirm_summary(
            fresh, pn, confirming.get("phone_note", ""),
            confirming.get("forward_source", ""),
            hl_stage=not stage_done)
        await natural_delay(update)
        return t, kb

    # 1. confirm word → finish highlights stage
    if txt.lower() in _CONFIRM_WORDS:
        confirming["awaiting_highlights"] = False
        t, kb = await _reshow(stage_done=True)
        await reply_summary("Ok, tiếp tục nhé ✓\n\n" + t, reply_markup=kb)
        return

    # 2. structured fields → correction (merge, stay in hl stage)
    old_phone = (l.get("parsed") or {}).get("primary_phone")
    from db.money import has_negative_amount
    if has_negative_amount(txt):
        await reply_summary(negative_price_text(update.effective_user.id))
        return
    result = listing_parser.parse_listing(txt)
    fields = {k: v for k, v in listing_parser.stated_fields(result).items()
              if k not in ("photo_count", "description", "highlights")
              and v is not None}
    if fields:
        errors = []
        for k, v in fields.items():
            error = _try_bot_field_update(listing_id, k, v)
            if error:
                errors.append(error)
        old_raw = l.get("raw_text") or ""
        listing_history.update_as_broker(listing_id, raw_text=(old_raw + "\n" + txt).strip())
        fresh = db.get_listing(listing_id)
        phone_note = listing_rules.phone_change_notice(
            old_phone, (fresh.get("parsed") or {}).get("primary_phone"))
        t, kb = await _reshow()
        prefix = (("\n".join(errors) + "\n\n") if errors else
                  "Em cập nhật rồi nhé ✓\n\n")
        if phone_note:
            prefix += phone_note + "\n\n"
        await reply_summary(prefix + t, reply_markup=kb)
        return

    # 3. otherwise → selling points: split on commas/newlines, append
    parts = [p.strip(" •–—-") for p in re.split(r"[,;\n]+", txt)]
    parts = [p for p in parts if p]
    if not parts:
        t, kb = await _reshow()
        await reply_summary(t, reply_markup=kb)
        return
    cur = (l["parsed"] or {}).get("highlights") or []
    seen_lower = {h.lower() for h in cur}
    added = 0
    for p in parts:
        if p.lower() not in seen_lower:
            cur.append(p)
            seen_lower.add(p.lower())
            added += 1
    if added:
        error = _try_bot_field_update(listing_id, "highlights", cur)
        if error:
            await reply(error)
            return
    t, kb = await _reshow()
    notice = listing_rules.highlight_repeat_notice(cur)
    await reply_summary(
        f"Đã thêm {added} điểm nổi bật ✨" + (f"\n{notice}" if notice else "") +
        "\n\n" + t, reply_markup=kb)


async def _handle_confirm_correction(update, ctx, confirming, text):
    """Text typed while a draft summary is pending confirmation.

    'đúng rồi'-style replies confirm; anything else is re-parsed and
    merged into the draft, then the summary is re-shown.
    """
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    listing_id = confirming["listing_id"]
    if not db.get_listing(listing_id):
        ctx.user_data.pop(_cc.CK(), None)
        return
    action, reason = paste_drafts.route_intake(
        text, uid, {"pending_listing": True, "accept_context": True})
    if action == "renter_request":
        await send_renter_suggestion(
            update, ctx, uid, text, confirming=confirming)
        return
    if action in ("not_rental", "refuse"):
        await send_intake_refusal(
            update, ctx, uid, text, reason, strike=True)
        return
    if action == "new_post":
        if not await _allow_new_listing(
                ctx, uid, update.effective_chat.id, subject="Tin này"):
            return
        previous = _buffers.get(uid)
        if previous and not previous.get("guided"):
            await _detach_and_flush_buffer(uid, previous, ctx)
        buf = {"texts": [text], "photos": [],
               "deadline": time.time() + COLLECT_WINDOW,  # ui-timer
               "chat_id": update.effective_chat.id,
               "check_rental_relevance": True}
        _buffers[uid] = buf
        await update.message.reply_text(
            f"Em nhận bài mới rồi! {pn.capitalize()} gửi ảnh ngay sau tin này (trong 5 giây) giúp em nhé 📥")
        asyncio.create_task(_flush_after(uid, ctx, buf))
        return

    await _continue_confirm_correction(
        update, ctx, confirming, text, update.effective_chat.id)


async def _continue_confirm_correction(
        update, ctx, confirming, text, chat_id, *, force_correction=False):
    """Apply a confirmed correction after the intake verdict has stepped aside."""
    uid = update.effective_user.id
    listing_id = confirming["listing_id"]
    l = db.get_listing(listing_id)
    if not l:
        ctx.user_data.pop(_cc.CK(), None)
        return
    pn = get_pronoun(uid)

    async def reply(message, **kwargs):
        if getattr(update, "message", None):
            return await update.message.reply_text(message, **kwargs)
        else:
            return await ctx.bot.send_message(chat_id, message, **kwargs)

    async def reply_summary(message, **kwargs):
        sent = await reply(message, **kwargs)
        _remember_summary_card(uid, chat_id, listing_id, sent)
        return sent

    if confirming.get("awaiting_area"):
        if text.strip().lower() in _CONFIRM_WORDS:
            confirming.pop("awaiting_area", None)
        else:
            district, _ = listing_parser.parse_district(text)
            if not district:
                await reply(
                    f"Em chưa nhận ra quận/khu vực này, {pn} ghi lại giúp em VD: {cities.example_district(index=1)} ạ?",
                    reply_markup=_area_keyboard(listing_id, l))
                return
            _save_confirmed_district(listing_id, district)
            confirming.pop("awaiting_area", None)
            adopted = await _adopt_quiet_photos(ctx, uid, listing_id)   # FIX5c
            t, kb = _confirm_summary(db.get_listing(listing_id), pn,
                                     confirming.get("phone_note", ""),
                                     confirming.get("forward_source", ""))
            await reply_summary(t, reply_markup=kb)
            await _notify_adopted_photos(ctx, chat_id, listing_id, adopted)
            return

    # ---- highlights stage: typed text = selling point (or "done")
    if confirming.get("awaiting_highlights"):
        # FIX5c: anything but a confirm word is an edit of this card: the quiet-held photos join it
        edit = text.strip().lower() not in _CONFIRM_WORDS
        adopted = await _adopt_quiet_photos(ctx, uid, listing_id) if edit else []
        await _handle_hl_stage_text(update, ctx, confirming, l, pn, text)
        await _notify_adopted_photos(ctx, chat_id, listing_id, adopted)
        return

    if text.strip().lower() in _CONFIRM_WORDS:
        # treat as tapping [Đúng rồi, lưu tin]
        await _finalize_after_confirm(
            update, ctx, uid, listing_id, chat_id,
            via_callback=False)
        return

    result = await asyncio.to_thread(
        db.understand_reply, uid, listing_id, text, source="bot", reply_to="card",
        confirmed_correction=force_correction)
    if result.get("kind") == "negative_price":
        await reply(negative_price_text(uid))
        return
    fields = result.get("fields") or {}
    if not fields:
        await reply(
            f"Em chưa hiểu chỗ này lắm, {pn} ghi rõ hơn giúp em nhé? "
            "(VD: giá 13tr, 2PN)")
        return
    db.reply_log.record_reply(
        uid, listing_id, text, intent=result.get("intent"),
        fields=fields)
    await natural_delay(update)
    await _send_supplement_result(ctx, uid, chat_id, listing_id, result)


async def _handle_confirm_photo(update, ctx, confirming, file_id, caption, offer_bill=True):
    """Photo sent while a draft summary is pending: attach to the draft
    and re-show the summary."""
    uid = update.effective_user.id
    listing_id = confirming["listing_id"]
    l = db.get_listing(listing_id)
    if not l:
        ctx.user_data.pop(_cc.CK(), None)
        return
    if caption:
        action, reason = paste_drafts.intake_route(
            caption, photo_context=True)
        if action == "renter_request":
            await send_renter_suggestion(update, ctx, uid, caption)
            return
        if action == "not_rental":
            await send_intake_refusal(
                update, ctx, uid, caption, reason, strike=True)
            return
        if action == "new_post":
            if not await _allow_new_listing(
                    ctx, uid, update.message.chat.id,
                    subject="Ảnh"):
                return
            await _process_buffer(
                uid, {"texts": [caption], "photos": [file_id],
                      "deadline": time.time(),  # ui-timer
                      "chat_id": update.message.chat.id},
                ctx, check_rental_relevance=True)
            return
    accepted, refused = photo_rules.can_add(photo_rules.photo_count(l), 1)
    if not accepted:
        await update.message.reply_text(photo_rules.REASON_MESSAGES[refused])
        return
    photos = listing_photos.add_entry(listing_photos.list_entries(l),
                                      telegram_file_id=file_id)
    raw = l["raw_text"] or ""
    old_phone = (l.get("parsed") or {}).get("primary_phone") if caption else None
    if caption:
        raw = (raw + "\n" + caption).strip()
        res = listing_parser.parse_listing(caption)
        errors = []
        for k, v in listing_parser.stated_fields(res).items():
            if k not in ("photo_count", "description") and v is not None:
                if k == "highlights":
                    cur = (l["parsed"] or {}).get("highlights") or []
                    seen = {h.lower() for h in cur}
                    for h in v:
                        if h.lower() not in seen:
                            cur.append(h)
                            seen.add(h.lower())
                    error = _try_bot_field_update(listing_id, k, cur)
                else:
                    error = _try_bot_field_update(listing_id, k, v)
                if error:
                    errors.append(error)
    else:
        errors = []
    listing_history.update_as_broker(listing_id, photos=photos, raw_text=raw)
    _start_photo_store(listing_id, [photos[-1]["id"]])
    l = db.get_listing(listing_id)
    phone_note = listing_rules.phone_change_notice(
        old_phone, (l.get("parsed") or {}).get("primary_phone"))
    pn = get_pronoun(uid)
    t, kb = _confirm_summary(l, pn, confirming.get("phone_note", ""),
                             confirming.get("forward_source", ""),
                             hl_stage=confirming.get("awaiting_highlights",
                                                    False))
    await natural_delay(update)
    prefix = "\n".join(errors) + "\n\n" if errors else ""
    if phone_note:
        prefix += phone_note + "\n\n"
    sent = await update.message.reply_text(
        prefix + f"Đã thêm ảnh ✓ (tổng {len(photos)} ảnh)\n\n" + t,
        reply_markup=kb)
    _remember_summary_card(uid, update.effective_chat.id, listing_id, sent)
    # PHOTOFIX7 B: a photo that went onto the waiting card without Sửa can be taken back off it (paste:unphoto).
    await _notify_adopted_photos(ctx, update.effective_chat.id, listing_id, [photos[-1]["id"]])


def _question_text(pn):
    return {
    "price_vnd": "Giá thuê bao nhiêu một tháng ạ?",
    "primary_phone": f"Còn thiếu SĐT để khách liên hệ, {pn} cho em nhé?",
    "photos": f"{pn.capitalize()} gửi thêm ảnh của căn này giúp em nhé? (càng nhiều càng tốt)",
    "district": "Căn này ở quận/khu vực nào ạ?",
    "bedrooms": "Căn này mấy phòng ngủ ạ?",
    "bathrooms": "Căn này mấy phòng tắm ạ?",
    "property_type": "Loại hình căn này là gì ạ?",
    "furnishing": "Nội thất căn này thế nào ạ?",
    "available_from": "Ngày nào căn trống ạ? (VD: 15/11)",
    "min_lease_months": "Thuê tối thiểu bao nhiêu tháng ạ?",
    "deposit_months": "Cọc bao nhiêu tháng ạ?",
    "pet_policy": "Căn này có chính sách thú cưng thế nào ạ?",
}


def _missing_choices():
    """Return the single canonical option map for required intake questions."""
    from listings.listing_codes import options
    return {
        "bedrooms": [("0", "Studio"), ("1", "1PN"), ("2", "2PN"),
                     ("3", "3PN"), ("4", "4PN+")],
        "bathrooms": [(str(n), str(n)) for n in (1, 2, 3, 4)],
        "property_type": [(x["code"], x["label"]) for x in options("property_type")],
        "furnishing": [("full", "Đầy đủ"), ("basic", "Cơ bản"), ("empty", "Không")],
        # BRIDGEQA2 M1: these four come from the broker-defaults module, read at call time.
        **{field: listing_defaults.choices(field) for field in listing_defaults.FIELDS},
    }


def _choice_code_for_label(field, text):
    """A typed answer that is exactly a button label of this field -> that button's code."""
    key = " ".join(str(text or "").split()).casefold()
    for code, label in _missing_choices().get(field, []):
        if " ".join(str(label).split()).casefold() == key:
            return code
    return text


def _choice_labels_text(field):
    """'Đầy đủ, Cơ bản hoặc Không': the button labels, same source as the keyboard."""
    labels = [label for _code, label in _missing_choices().get(field, [])]
    return ", ".join(labels[:-1]) + " hoặc " + labels[-1] if len(labels) > 1 else "".join(labels)


def _missing_keyboard(listing_id, field):
    values = _missing_choices().get(field, [])
    buttons = [InlineKeyboardButton(label, callback_data=(
            f"editval:{listing_id}:{field}:{value}:0:s:a:i")) for value, label in values]
    return InlineKeyboardMarkup([buttons[i:i + 3] for i in range(0, len(buttons), 3)]) if buttons else None


def _district_choices(listing_id):
    """GEOLITE: [(code, name)] from the one shared listing_rules.district_options (same list as the mini app)."""
    try:
        parsed = (db.get_listing(listing_id) or {}).get("parsed") or {}
    except Exception:
        return []
    return [(listing_rules.district_code(name), name) for name in listing_rules.district_options(parsed)]


def _missing_keyboard_for_fields(listing_id, fields, with_districts=True):
    """Pack consecutive quick-choice questions without exceeding Telegram limits.
    District buttons (GEOLITE) are added to the keyboard but are not counted in the packing budget."""
    choices = _missing_choices()
    rows = []
    for field in fields:
        field_buttons = []
        values = list(choices.get(field, []))
        if field == "district" and with_districts:
            values = _district_choices(listing_id)
        for value, label in values:
            field_buttons.append(InlineKeyboardButton(label, callback_data=(
                f"editval:{listing_id}:{field}:{value}:0:s:a:i")))
        rows.extend(field_buttons[i:i + 3] for i in range(0, len(field_buttons), 3))
    return InlineKeyboardMarkup(rows) if rows else None


async def _ask_missing(chat_id, uid, listing_id, field, ctx, remaining, update=None):
    all_fields = list(dict.fromkeys([field] + list(remaining or [])))
    previous = ctx.user_data.get("awaiting") or {}
    planned = previous.get("plan_groups")
    price_first = None if planned else listing_rules.price_asked_first(all_fields)
    if price_first:
        groups = [price_first]
    elif planned and any(name in all_fields for group in planned for name in group):
        # Keep the original partition.  A button answer removes only that
        # field; it must not cause a new bin-packing plan or duplicate a
        # question that was already shown.
        groups = [[name for name in group if name in all_fields]
                  for group in planned]
        groups = [group for group in groups if group]
    else:  # no plan yet, or every planned question is answered: plan what is left
        sizes = {name: sum(len(row) for row in
                           (_missing_keyboard_for_fields(listing_id, [name], with_districts=False).inline_keyboard
                            if _missing_keyboard_for_fields(listing_id, [name], with_districts=False) else []))
                 for name in all_fields}
        groups = [all_fields] if sum(sizes.values()) <= 6 else []
        if bridge_db.active_channel(uid) is not None:
            # M8: the bridge session is open - the broker answers in Zalo/WhatsApp, so ask one
            # field at a time (same questions, keyboards and order) instead of a form link.
            groups = [[name] for name in all_fields]
        # Find a two-bin packing, rather than stopping at the first adjacent pair.
        candidates = []
        for mask in range(1 << len(all_fields)):
            left = [name for i, name in enumerate(all_fields) if mask & (1 << i)]
            right = [name for name in all_fields if name not in left]
            if left and right and sum(sizes[x] for x in left) <= 6 and sum(sizes[x] for x in right) <= 6:
                candidates.append((left, right))
        if candidates and not groups and bridge_db.active_channel(uid) is None:
            # Keep the earliest question active and pack as many questions as
            # possible into it; this makes the split stable across tap order.
            candidates.sort(key=lambda pair: (
                all_fields[0] not in pair[0], -len(pair[0])))
            groups = list(candidates[0])
        if len(groups) > config.MAX_MISSING_QUESTIONS and bridge_db.active_channel(uid) is None:
            groups = []
    ask_lead = ctx.user_data.pop("ask_lead", None)
    if not groups:
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
        from core.utils import webapp_url
        try:
            handoff_listing = db.get_listing(listing_id) or {}
        except Exception:
            handoff_listing = {}
        note = handoff_listing.get("private_note") or ""
        if "[bot_handoff_pending]" not in note:
            if handoff_listing:
                listing_history.update_as_broker(listing_id,
                                  private_note=(note + "\n[bot_handoff_pending]").strip())
        ctx.user_data["awaiting"] = {"listing_id": listing_id, "field": "web_required_fields",
                                      "remaining": [], "prompt_fields": []}
        quote = _summary_reply_kwargs(
            uid, chat_id, listing_id, ctx.bot.send_message)
        await ctx.bot.send_message(
            chat_id,
            (f"{ask_lead}\n" if ask_lead else "") + "Căn còn thiếu: " + ", ".join(
                listing_rules.listing_field_label(name).lower()
                for name in all_fields) + ".",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
                "Mở form bổ sung", web_app=WebAppInfo(
                    url=webapp_url(f"/listings/{listing_id}/edit")))]]),
            **quote)
        await _promote_next_confirming(ctx, chat_id, uid)
        return
    if ask_lead:
        await ctx.bot.send_message(chat_id, ask_lead)
    groups.sort(key=lambda group: min(all_fields.index(name) for name in group))
    fields = groups[0]
    ctx.user_data["awaiting"] = {"listing_id": listing_id, "field": fields[0],
                                 "remaining": ([name for name in all_fields if name not in fields]
                                               if price_first else
                                               [name for group in groups[1:] for name in group]),
                                 "prompt_fields": fields,
                                 "plan_groups": groups}
    await asyncio.sleep(1)
    pn = get_pronoun(uid)
    listing = db.get_listing(listing_id) or {}
    table_question = (listing_rules.price_table_question(listing.get("raw_text") or "")
                      if "price_vnd" in fields else "")
    text = "\n".join((table_question if f == "price_vnd" and table_question
                      else _question_text(pn)[f]) for f in fields)
    parsed = listing.get("parsed") or {}
    building = listing_rules.listing_display_name(parsed)
    price = fmt_price(parsed.get("price_vnd")) if parsed.get("price_vnd") else None
    context = " ".join(str(x) for x in (building, price) if x)
    if context:
        subject = context if str(building).casefold().startswith("c\u0103n") else f"Căn {context}"
        text = f"{subject}: {text}"
    markup = _missing_keyboard_for_fields(listing_id, fields)
    old_prompt = set(previous.get("prompt_fields") or [])
    active_group = set((previous.get("plan_groups") or [[]])[0])
    if (update is not None and getattr(update, "callback_query", None)
            and old_prompt and set(fields) < old_prompt
            and set(fields).issubset(active_group)):
        # Keep the original Telegram question message active while one of its
        # grouped questions is still unanswered.  Sending a new message here
        # would duplicate the remaining question and make an old tap fall
        # through to the listing-management handler.
        with relay_as("ask_field") if bridge_db.active_channel(uid) else nullcontext():
            await update.callback_query.edit_message_text(text, reply_markup=markup)
        asked = getattr(update.callback_query, "message", None)
    else:
        with relay_as("ask_field") if bridge_db.active_channel(uid) else nullcontext():
            asked = await ctx.bot.send_message(
                chat_id, text, reply_markup=markup,
                **_summary_reply_kwargs(
                    uid, chat_id, listing_id, ctx.bot.send_message))
    # PENDSKIP: the book keeps this question across a new post and a restart (asked again once after a card)
    pending_ask.record_field(uid, listing_id, fields, asked_msg_id=getattr(asked, "message_id", None))


async def _flush_media_group(key, ctx):
    """Flush an album and always release a failed processing entry."""
    entry = _media_groups.get(key)
    with _cc.work_scope(_cc.of_source((entry or {}).get("forward_source"))):   # CHANNELQ
        return await _run_intake_task(
            "intake album flush",
            lambda: _flush_media_group_inner(key, ctx),
            lambda: _recover_failed_album(key, entry, ctx))


async def _recover_failed_album(key, original_entry, ctx):
    """Keep a failed album durably, notify once, and release its live key."""
    entry = _media_groups.get(key) or original_entry
    if not entry:
        return
    try:
        buf = {
            "texts": [entry["caption"]] if entry.get("caption") else [],
            "photos": list(entry.get("photos") or []),
            "chat_id": entry.get("chat_id") or entry.get("uid"),
            "forward_source": entry.get("forward_source"),
            "reply_to_message_id": entry.get("reply_to_message_id"),
            "listing_id": entry.get("listing_id"),
        }
        await _recover_failed_buffer(entry["uid"], buf, ctx)
    finally:
        entry["processing"] = False
        handle = entry.get("link_handle")
        if handle:
            handle.cancel()
        if _media_groups.get(key) is entry:
            _media_groups.pop(key, None)


async def _flush_media_group_inner(key, ctx):
    """Debounced flush of one album.

    Forwarded album: complete content → parse and create draft IMMEDIATELY
    (no 5s wait), replying to the album's first message.
    Manual album: merge into the user's collection buffer as before
    (5s window still applies for manual input).
    """
    try:
        await asyncio.sleep(MEDIA_GROUP_WINDOW)
    except asyncio.CancelledError:
        return  # superseded by a newer message in the same album
    entry = _media_groups.get(key)
    if not entry or not entry["photos"]:
        return
    entry["task"] = None
    uid = entry["uid"]
    try:
        await _flush_media_group_claimed(key, ctx, entry, uid)
    except asyncio.CancelledError:
        raise  # shutdown mid-flush: keep the pending record for the next start
    except Exception:
        # _recover_failed_album keeps the photos durably; the record is done.
        pending_albums.forget_pending_album(uid, entry.get("media_group_id"))
        raise
    pending_albums.forget_pending_album(uid, entry.get("media_group_id"))


async def _flush_media_group_claimed(key, ctx, entry, uid):
    """The part of the album flush that starts after the quiet window."""
    if entry.get("is_forward"):
        entry["processing"] = True
        # A forwarded text landing while this album is being saved waits for
        # it (_wait_forward_album_in_progress), see FWDRACE below.
        entry["flush_task"] = asyncio.current_task()
        initial_count = len(entry["photos"])
        if not entry.get("caption"):
            addp = ctx.user_data.get("adding_photos")
            if addp:
                from listings.feat_listings import _handle_add_photo
                for photo_id in entry["photos"][:initial_count]:
                    await _handle_add_photo(
                        entry["update"], ctx, addp, photo_id, "")
                entry["listing_id"] = addp.get("listing_id")
                entry["target_kind"] = "listing"
                entry["processing"] = False
                entry["processed_at"] = db._now()
                entry["link_handle"] = (
                    asyncio.get_running_loop().call_later(
                        MEDIA_GROUP_LINK_TTL, _expire_media_group_link,
                        key, entry))
                return
            awaiting = ctx.user_data.get("awaiting")
            if awaiting and awaiting.get("field") == "photos":
                target_listing_id = awaiting["listing_id"]
                await _handle_photo_answer(
                    entry["update"], ctx, awaiting,
                    list(entry["photos"][:initial_count]), "")
                entry["listing_id"] = target_listing_id
                entry["target_kind"] = "listing"
            else:
                await _route_forward_loose(
                    entry.get("forward_update") or entry["update"], ctx, uid,
                    list(entry["photos"][:initial_count]),
                    is_album=initial_count > 1)
            state = ctx.user_data.get("forward_join") or {}
            entry["draft_id"] = state.get("draft_id")
            entry["listing_id"] = (entry.get("listing_id")
                                   or state.get("listing_id"))
            entry["hold_id"] = state.get("hold_id")
            entry["target_kind"] = entry.get("target_kind") or {
                "photos": "draft", "dup_held": "draft", "held": "hold",
                "stray": "stray",
                "open": "listing", "closed": "listing",
            }.get(state.get("kind"))
            await _append_to_album_target(
                entry, entry["photos"][initial_count:], ctx,
                update=entry.get("update"))
            entry["processing"] = False
            entry["processed_at"] = db._now()
            entry["link_handle"] = asyncio.get_running_loop().call_later(
                MEDIA_GROUP_LINK_TTL, _expire_media_group_link, key, entry)
            return
        before_confirming_id = (
            (ctx.user_data.get(_cc.CK()) or {}).get("listing_id"))
        if await route_photo_intake(
                entry["update"], ctx, uid, entry["caption"],
                list(entry["photos"][:initial_count]), forwarded=True,
                album_key=key):
            after_confirming_id = (
                (ctx.user_data.get(_cc.CK()) or {}).get("listing_id"))
            if (after_confirming_id
                    and after_confirming_id != before_confirming_id):
                entry["listing_id"] = after_confirming_id
                entry["target_kind"] = "listing"
                _remember_materialized_album(entry)
                await _append_to_album_target(
                    entry, entry["photos"][initial_count:], ctx,
                    update=entry.get("update"))
            entry["processing"] = False
            entry["processed_at"] = db._now()
            entry["link_handle"] = asyncio.get_running_loop().call_later(
                MEDIA_GROUP_LINK_TTL, _expire_media_group_link, key, entry)
            return
        buf = {
            "texts": [entry["caption"]] if entry["caption"] else [],
            "photos": list(entry["photos"][:initial_count]),
            "deadline": time.time(),
            "chat_id": entry["chat_id"],
            "forward_source": entry.get("forward_source"),
            "photo_ack_sent": entry.get("photo_ack_sent", False),
        }
        listing_id = await _process_buffer(
            uid, buf, ctx,
            reply_to_message_id=entry.get("reply_to_message_id"),
            check_rental_relevance=True)
        if listing_id:
            _forward_state(ctx, entry["update"].message, "closed",
                           listing_id=listing_id)
            entry["listing_id"] = listing_id
            entry["target_kind"] = "listing"
            _remember_materialized_album(entry)
            await _append_to_album_target(
                entry, entry["photos"][initial_count:], ctx,
                update=entry.get("update"))
        entry["processing"] = False
        entry["processed_at"] = db._now()
        entry["link_handle"] = asyncio.get_running_loop().call_later(
            MEDIA_GROUP_LINK_TTL, _expire_media_group_link, key, entry)
        return
    entry = _media_groups.get(key)
    if not entry:
        return
    initial_count = len(entry["photos"])
    if entry.get("refusal_window") and not entry.get("caption"):
        _log_album_route(entry, key, "rejected_window")
        _mark_album_rejected(key, uid)
        return
    if entry.get("caption"):
        recent = db.list_broker_listings(
            uid, limit=1, statuses=["submitted", "draft", "pending_info",
                                    "rented", "expired"])
        if (recent and db._now()
                - (recent[0].get("created_at") or 0) >= 7200):
            recent = []
        before_confirming_id = (
            (ctx.user_data.get(_cc.CK()) or {}).get("listing_id"))
        entry["processing"] = True
        handled = await route_photo_intake(
            entry["update"], ctx, uid, entry["caption"],
            list(entry["photos"][:initial_count]), album_key=key,
            recent_listing=bool(recent))
        if handled:
            current_entry = _media_groups.get(key)
            if current_entry is not entry and (
                    current_entry or {}).get("rejected"):
                _log_album_route(entry, key, "refused")
                return
            duplicate_draft_id = entry.get("duplicate_draft_id")
            if duplicate_draft_id:
                extra_photos = entry["photos"][initial_count:]
                dc = ctx.user_data.get("dup_check") or {}
                if (dc.get("draft_id") == duplicate_draft_id
                        and dc.get("held_kind") == "paste_draft"):
                    db.add_photos_to_draft(
                        uid, duplicate_draft_id, extra_photos)
                elif extra_photos:
                    entry["listing_id"] = duplicate_draft_id
                    entry["target_kind"] = "listing"
                    _remember_materialized_album(entry)
                    await _append_to_album_target(
                        entry, extra_photos, ctx,
                        update=entry.get("update"))
                entry["draft_id"] = duplicate_draft_id
                entry["target_kind"] = "draft"
                entry["processing"] = False
                entry["processed_at"] = db._now()
                entry["link_handle"] = asyncio.get_running_loop().call_later(
                    MEDIA_GROUP_LINK_TTL, _expire_media_group_link, key, entry)
                _log_album_route(entry, key, "new_post")
                return
            after_confirming_id = (
                (ctx.user_data.get(_cc.CK()) or {}).get("listing_id"))
            if (after_confirming_id
                    and after_confirming_id != before_confirming_id):
                entry["listing_id"] = after_confirming_id
                entry["target_kind"] = "listing"
                _remember_materialized_album(entry)
                await _append_to_album_target(
                    entry, entry["photos"][initial_count:], ctx,
                    update=entry.get("update"))
                entry["processing"] = False
                entry["processed_at"] = db._now()
                entry["link_handle"] = (
                    asyncio.get_running_loop().call_later(
                        MEDIA_GROUP_LINK_TTL, _expire_media_group_link,
                        key, entry))
            else:
                _media_groups.pop(key, None)
            _log_album_route(entry, key, "new_post")
            return
        entry["processing"] = False
    entry = _media_groups.pop(key, None)
    if not entry:
        return
    if entry.get("web_target"):
        buf = _buffers.get(uid)
        if not buf or not buf.get("web_photo_target"):
            buf = {"texts": [], "photos": [], "deadline": time.time(),
                   "chat_id": entry["chat_id"],
                   "listing_id": entry.get("listing_id"),
                   "web_photo_target": True}
            _buffers[uid] = buf
            asyncio.create_task(_flush_after(uid, ctx, buf))
        buf["photos"].extend(entry["photos"])
        if entry.get("photo_ack_sent"):
            buf["photo_ack_sent"] = True
        if entry["caption"]:
            buf["texts"].append(entry["caption"])
        buf["deadline"] = time.time() + COLLECT_WINDOW
        _log_album_route(entry, key, "web_target")
        return
    recent = db.list_broker_listings(
        uid, limit=1, statuses=["submitted", "draft", "pending_info",
                                "rented", "expired"])
    if recent and db._now() - (recent[0].get("created_at") or 0) >= 7200:
        recent = []
    addp = ctx.user_data.get("adding_photos")
    if addp:
        from listings.feat_listings import _handle_add_photo
        for index, photo_id in enumerate(entry["photos"]):
            await _handle_add_photo(
                entry["update"], ctx, addp, photo_id,
                entry.get("caption", "") if index == 0 else "")
        _log_album_route(entry, key, "add_photos")
        return
    awaiting = ctx.user_data.get("awaiting")
    if awaiting and awaiting.get("field") == "photos":
        await _handle_photo_answer(
            entry["update"], ctx, awaiting, entry["photos"],
            entry.get("caption") or "")
        _log_album_route(entry, key, "awaiting")
        return
    confirming = ctx.user_data.get(_cc.CK())
    hand_buf = _buffers.get(uid)
    hand_owns_album = bool(
        hand_buf and (hand_buf.get("texts") or [])
        and not hand_buf.get("guided"))
    if confirming and not hand_owns_album:
        caption = entry.get("caption") or ""
        if caption:
            action, reason = paste_drafts.intake_route(
                caption, photo_context=True)
            if action == "renter_request":
                _mark_album_rejected(key, uid)
                await _send_renter_suggestion_to_chat(
                    ctx, uid, entry["chat_id"], caption,
                    reply_to_message_id=entry.get("reply_to_message_id"))
                _log_album_route(entry, key, "refused")
                return
            if action == "not_rental":
                _mark_album_rejected(key, uid)
                await send_intake_refusal(
                    entry["update"], ctx, uid, caption, reason, strike=True)
                _log_album_route(entry, key, "refused")
                return
            if action == "new_post":
                if not await _allow_new_listing(
                        ctx, uid, entry["chat_id"], album_key=key,
                        subject="Ảnh"):
                    _mark_album_rejected(key, uid)
                    _log_album_route(entry, key, "refused")
                    return
                await _process_buffer(
                    uid, {"texts": [caption],
                          "photos": list(entry["photos"]),
                          "deadline": time.time(),  # ui-timer
                          "chat_id": entry["chat_id"]},
                    ctx, check_rental_relevance=True)
                _log_album_route(entry, key, "new_post")
                return
        targets = _summary_photo_targets(ctx, uid, confirming) if not caption else []
        if (not caption and (len(targets) >= 2 or quiet_photos_waiting(uid))
                and await _photo_into_card_being_edited(
                    ctx, uid, entry["chat_id"], entry.get("reply_to_message_id"), confirming,
                    list(entry["photos"]))):
            # Review 29/11 #1: Sửa, then an album: it goes into the card at once, like a single photo.
            _log_album_route(entry, key, "edit_card")
            return
        if not caption:
            # Khanh 01/12: an album within 10 minutes of the latest post goes there whole, at once.
            latest = await _photo_into_latest_post(
                ctx, uid, entry["chat_id"], list(entry["photos"]), confirming,
                photo_ack_sent=entry.get("photo_ack_sent", False),
                reply_to=entry.get("reply_to_message_id"))
            if latest == "handled":
                _log_album_route(entry, key, "latest")
                return
            if latest == "card":
                for file_id in entry["photos"]:
                    await _handle_confirm_photo(entry["update"], ctx, confirming, file_id, "", offer_bill=False)
                _note_moveable_photos(ctx, confirming.get("listing_id"), list(entry["photos"]))
                _log_album_route(entry, key, "confirm")
                return
        if not caption and _quiet_photo_first(uid, ctx, {"kind": "ask" if len(targets) >= 2 else "card"}):
            # FIX5b: an album without text while the summary card waits is held quietly too (as a single photo).
            await _hold_quiet_photos(uid, ctx, entry["chat_id"], entry["photos"],
                                     reply_to_message_id=entry.get("reply_to_message_id"),
                                     photo_ack_sent=entry.get("photo_ack_sent", False), offer_bill=False)
            _log_album_route(entry, key, "quiet_hold")
            return
        if len(targets) >= 2:
            await _ask_summary_photo_choice(
                ctx, uid, entry["chat_id"], targets, entry["photos"],
                reply_to_message_id=entry.get("reply_to_message_id"))
            _log_album_route(entry, key, "ask")
            return
        for index, file_id in enumerate(entry["photos"]):
            await _handle_confirm_photo(
                entry["update"], ctx, confirming, file_id,
                caption if index == 0 else "", offer_bill=False)   # ALBUMBILL: no bill offer on an album
        _log_album_route(entry, key, "confirm")
        return
    if not _buffers.get(uid):
        if entry.get("forward_source") in ("Zalo", "WhatsApp"):
            await _route_bridge_photos(
                ctx, uid, entry["chat_id"], entry["photos"],
                entry["forward_source"], entry.get("reply_to_message_id"))
            _log_album_route(entry, key, "bridge")
            return
        if not entry.get("caption") and await _join_dup_text_held(
                ctx, uid, entry["chat_id"], entry["photos"]):
            _log_album_route(entry, key, "dup_text_held")
            return
        route = db.route_photo(uid, entry["photos"], entry.get("caption"))
        if not entry.get("caption") and _quiet_photo_first(uid, ctx, route):
            # FIX5 (Khanh 29/11) + FIX5b: an album without text is held quietly too; the question waits 5 minutes.
            await _hold_quiet_photos(uid, ctx, entry["chat_id"], entry["photos"],
                                     reply_to_message_id=entry.get("reply_to_message_id"),
                                     photo_ack_sent=entry.get("photo_ack_sent", False), offer_bill=False)
            _log_album_route(entry, key, "quiet_hold")
            return
        if route["kind"] in ("attach", "attach_recent"):
            await _hold_late_photos(uid, ctx, entry["chat_id"], entry["photos"], route,
                              photo_ack_sent=entry.get("photo_ack_sent", False), offer_bill=False)
            _log_album_route(entry, key, route["kind"])
            return
        if route["kind"] == "join_photo_first":
            db.add_photos_to_draft(uid, route["row"]["id"], entry["photos"])
            await ctx.bot.send_message(entry["chat_id"],
                                       "📸 Em đã nhận thêm ảnh cho tin đăng này.")
            _log_album_route(entry, key, "join_photo_first")
            return
    buf = _buffers.get(uid)
    if buf:
        buf["album"] = True
        caption = entry.get("caption") or ""
        action, reason = paste_drafts.next_post_action(
            buf.get("texts"), buf.get("photos"), caption,
            guided=buf.get("guided", False), photo_context=True)
        if caption and action != "join":
            if action == "new_post" and not await _allow_new_listing(
                    ctx, uid, entry["chat_id"], album_key=key,
                    subject="Ảnh"):
                _mark_album_rejected(key, uid)
                return
            await _detach_and_flush_buffer(uid, buf, ctx)
            if action == "renter_request":
                _mark_album_rejected(key, uid)
                await _send_renter_suggestion_to_chat(
                    ctx, uid, entry["chat_id"], caption,
                    reply_to_message_id=entry.get("reply_to_message_id"))
                return
            if action == "not_rental":
                _mark_album_rejected(key, uid)
                await send_intake_refusal(
                    entry["update"], ctx, uid, caption, reason, strike=True)
                return
            await _process_buffer(
                uid, {"texts": [caption],
                      "photos": list(entry["photos"]),
                      "deadline": time.time(),  # ui-timer
                      "chat_id": entry["chat_id"]},
                ctx, check_rental_relevance=True)
            return
        buf["photos"].extend(entry["photos"])
        if entry["caption"]:
            buf["texts"].append(entry["caption"])
            buf["check_rental_relevance"] = True
        if buf.get("album_hold"):
            buf["deadline"] = time.time()
        elif buf.get("text_during_album") and buf.get("texts"):
            # Album first, text while it collected: the post is complete once
            # the album closes; wait only 2 s after the text (owner 6/11).
            buf["deadline"] = max(
                time.time(),
                buf.get("text_at", time.time()) + MEDIA_GROUP_WINDOW)
        elif buf.get("texts"):
            # Text first, then the album: text + photos are both here once
            # the album closes; wait 2 s, not 5 (owner popup 06/11, RID50
            # run 3: cards at 11-13 s). Later photos join as late photos.
            buf["deadline"] = time.time() + MEDIA_GROUP_WINDOW
        else:
            buf["deadline"] = time.time() + COLLECT_WINDOW
        if not buf.get("forward_source") and entry.get("forward_source"):
            buf["forward_source"] = entry["forward_source"]
        _wake_flush(uid, ctx, buf)
    else:
        buf = {
            "texts": [entry["caption"]] if entry["caption"] else [],
            "photos": list(entry["photos"]),
            "deadline": time.time() + COLLECT_WINDOW,
            "chat_id": entry["chat_id"],
            "forward_source": entry.get("forward_source"),
            "check_rental_relevance": bool(entry.get("caption")),
            "album": True,
            "photo_ack_sent": entry.get("photo_ack_sent", False),
        }
        _buffers[uid] = buf
        fwd = entry.get("forward_source")
        fwd_note = f" (chuyển tiếp từ {fwd})" if fwd else ""
        has_caption = entry.get("caption") and entry["caption"].strip()
        if has_caption:
            try:
                await ctx.bot.send_message(
                    entry["chat_id"],
                    f"Nhận {len(entry['photos'])} ảnh{fwd_note}! "
                    f"{get_pronoun(uid).capitalize()} gửi thêm ảnh nếu có nhé 📥")
            except Exception:
                pass
        asyncio.create_task(_flush_after(uid, ctx, buf))
    _log_album_route(entry, key, "buffer")


async def _handle_photo_answer(update, ctx, awaiting, file_ids, caption):
    """User sent a photo while the bot was asking for missing photos:
    attach it to the pending listing instead of starting a new one."""
    uid = (update.effective_user.id if update else awaiting.get("uid"))
    chat_id = (update.effective_chat.id if update else awaiting.get("chat_id"))
    if uid is None:
        uid = db.get_listing(awaiting["listing_id"]).get("broker_id")
    if chat_id is None:
        chat_id = uid
    if isinstance(file_ids, str):
        file_ids = [file_ids]
    listing_id = awaiting["listing_id"]
    listing = db.get_listing(listing_id)
    if not listing:
        ctx.user_data.pop("awaiting", None)
        return

    accepted, refused = photo_rules.can_add(photo_rules.photo_count(listing),
                                            len(file_ids))
    file_ids = file_ids[:accepted]
    if not file_ids:
        reply = (update.message.reply_text if update else
                 lambda text, **kw: ctx.bot.send_message(chat_id, text, **kw))
        await reply(photo_rules.REASON_MESSAGES[refused])
        return
    result = write_core.attach_photos(uid, listing_id, file_ids, source="bot")
    if result["kind"] == "not_found":
        ctx.user_data.pop("awaiting", None)
        return
    added_entries = listing_photos.list_entries(
        db.get_listing(listing_id))[-len(file_ids):]
    _start_photo_store(
        listing_id, [entry["id"] for entry in added_entries])
    photos = listing_photos.list_entries(db.get_listing(listing_id))
    raw = listing["raw_text"]
    if caption:
        raw = (raw + "\n" + caption).strip()
    listing_history.update_as_broker(listing_id, raw_text=raw)

    still = result.get("missing_fields", [])
    await natural_delay(update)
    reply = (update.message.reply_text if update else
             lambda text, **kw: ctx.bot.send_message(chat_id, text, **kw))
    if result.get("kind") == "possible_duplicate":
        ctx.user_data.pop("awaiting", None)

        async def _say(text, kb=None):
            await reply(text, reply_markup=kb)

        await _ask_duplicate_confirm(
            _say, ctx, listing_id, result["duplicate"], get_pronoun(uid),
            chat_id, uid)
        return
    if still:
        await _ask_missing(chat_id, uid, listing_id, still[0], ctx,
                           remaining=still[1:], update=update)
    else:
        ctx.user_data.pop("awaiting", None)
        if result.get("kind") == "appended":
            await reply(f"Đã nhận {len(file_ids)} ảnh ✓ (tổng {len(photos)} ảnh)")
            if refused:
                await reply(photo_rules.REASON_MESSAGES[refused])
            return
        # Same finalisation primitive as every other bot/web submission.
        if result.get("kind") != "submitted":
            return
        try:
            from media import photos as _photos
            token = getattr(config, "BOT_TOKEN", "")
            if token:
                upload_entries = listing_photos.list_entries(
                    db.get_listing(listing_id))[-len(file_ids):]
                asyncio.create_task(_upload_photos_and_check_dups(
                    _photos, listing_id, list(file_ids), token, chat_id, uid, ctx,
                    get_pronoun(uid),
                    entry_ids=[entry["id"] for entry in upload_entries]))
        except Exception:
            log.warning("R2 photo upload task failed to start for %s", listing_id,
                        exc_info=True)
        await reply(f"Đã nhận {len(file_ids)} ảnh ✓ (tổng {len(photos)} ảnh)")
        if refused:
            await reply(photo_rules.REASON_MESSAGES[refused])
        from listings.feat_write import _maybe_write_post_finish  # lazy: avoid cycle
        if await _maybe_write_post_finish(chat_id, uid, listing_id, ctx):
            return
        await asyncio.sleep(0.5)
        await reply(
            "Xong! Em đã lưu tin rồi nhé ✓",
            reply_markup=menu_button_keyboard(),
        )


# Owner popup 06/11 (real channel run: a forwarded album whose caption sat on
# its video lost the caption and got "Em hiểu chữ và ảnh ạ"): an album video
# gives its caption to the album and is dropped. key -> (caption, at).
_album_video_captions = {}
ALBUM_VIDEO_TTL = 60
ALBUM_VIDEO_NOTE = "🎬 Em lấy chữ kèm video rồi; video em chưa lưu được, chỉ lưu ảnh nhé."


def _take_album_video_caption(uid, mg_id):
    item = _album_video_captions.pop(f"{uid}:{mg_id}", None)
    if item and time.time() - item[1] <= ALBUM_VIDEO_TTL:
        return item[0]
    return ""


def _event_timestamp(value):
    if value is None:
        return None
    try:
        return float(value.timestamp())
    except AttributeError:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


REFUSED_PHOTO_DROPPED_TEXT = "Em bỏ ảnh này vì tin trước chưa đăng được."
_refused_photo_notice_at = {}     # chat_id -> ts, at most one line per 15 s window (a burst of photos is one refusal)


async def _tell_photo_dropped_after_refusal(ctx, chat_id):
    """SILENCE B2 (Khanh 01/12): a captionless photo within 15 s of a refused text was dropped without a word."""
    now = time.time()
    if now - _refused_photo_notice_at.get(chat_id, 0) < 15:
        return
    _refused_photo_notice_at[chat_id] = now
    await _best_effort("refused photo notice", ctx.bot.send_message, chat_id, REFUSED_PHOTO_DROPPED_TEXT)


def _photo_intake_door(ctx, uid, caption, mg_id, forward_source, refusal):
    if db.photo_belongs_to_refusal(
            _intake_refused_at.get(uid), db._now(), caption):
        return "rejected_window"
    if refusal and refusal.get("kind") == "rate_limited":
        return "rate_limited"
    if forward_source:
        return "forward_album" if mg_id else "basket"
    if ctx.user_data.get("web_photo_target"):
        return "web_target"
    if ctx.user_data.get("adding_photos"):
        return "adding_photos"
    if (ctx.user_data.get("awaiting") or {}).get("field") == "photos":
        return "awaiting"
    if ctx.user_data.get("guided"):
        return "guided"
    if ctx.user_data.get(_cc.CK()):
        return "card_photo"
    return "album" if mg_id else "basket"


async def on_album_video(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Video inside an album: keep its caption for the album, drop the video.
    Returns False for anything else so the caller keeps its old reply."""
    msg = update.message
    if not msg or not msg.media_group_id or not msg.video:
        return False
    uid = update.effective_user.id
    key = f"{uid}:{msg.media_group_id}"
    caption = (msg.caption or "").strip()
    if caption and get_forward_source(msg):
        caption = strip_forward_noise(caption)
    entry = _media_groups.get(key)
    if caption:
        if entry is not None and not entry.get("processed_at"):
            if not entry.get("caption"):
                entry["caption"] = caption
        else:
            _album_video_captions[key] = (caption, time.time())
    told = ctx.user_data.setdefault("album_video_told", [])
    if key not in told:
        told.append(key)
        del told[:-20]
        await _best_effort("album video note", msg.reply_text, ALBUM_VIDEO_NOTE)
    return True


@_cc.in_update_channel   # CHANNELQ: basket of the channel the photo came in on
async def on_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await react_heart(update.message)
    uid = update.effective_user.id
    msg = update.message
    log.info("intake photo uid=%s %s", uid, describe(msg))

    # HOTRO: waiting for a support ticket -> the photo goes into the ticket (banned accounts too), never a listing.
    from account import feat_hotro
    if await feat_hotro.photo_while_waiting(update, ctx):
        return
    # PILOTBUG B6 (Q3): waiting for a /baoloi description -> this photo is not a listing photo.
    from account import feat_pilotbug
    if await feat_pilotbug.photo_while_waiting(update, ctx):
        return

    # A ban blocks all photo traffic; the hourly part of this gate only
    # applies when this photo will start a new listing below.
    refusal = listing_rules.listing_create_gate(uid, source="bot")
    if refusal and refusal["kind"] == "banned" and not is_support_exempt(update, ctx):
        if _album_early_reply_due(ctx, uid, msg.media_group_id):
            await update.message.reply_text(refusal["text_vi"], reply_markup=menu_button_keyboard())
        return

    # SEC3b: one photo cap per broker per Vietnam day; a photo over it is dropped before anything else.
    if not photo_budget.take(uid, "bot"):
        if photo_budget.notice_due(uid) and _album_early_reply_due(ctx, uid, msg.media_group_id):
            # Khanh 11/12: caption (if any) -> app language (ui_lang) -> vi; no Telegram language_code.
            lang = _line_language(update, getattr(msg, "caption", None) or "", uid)
            await update.message.reply_text(photo_budget.notice_text(lang))
        return
    if (ctx.user_data.get("onboarding") or ctx.user_data.get("editing_contact")
            or (ctx.user_data.get("onboarding2") or {}).get("step") == "phone"):
        mark_pending_reask(ctx, uid)
    file_id = msg.photo[-1].file_id  # largest size
    file_unique_id = getattr(msg.photo[-1], "file_unique_id", None)
    caption = (msg.caption or "").strip()
    mg_id = msg.media_group_id
    if mg_id and not caption:
        caption = _take_album_video_caption(uid, mg_id)
    fwd_src = get_forward_source(msg)
    if caption and not fwd_src:
        # SEC-R20 Q2 (tgweb 20/11): a caption that holds a post AND an off-topic question: the post gets its card,
        # the Q1 sentence follows it (same as the typed text path, bot._offtopic_beside_post).
        from moderation import broker_offtopic
        if broker_offtopic.is_post_with_question(caption):
            ctx.user_data["offtopic_note"] = _line_language(update, caption, uid)
    if config.INTAKE_EVENTS:
        replied = getattr(msg, "reply_to_message", None)
        replied_user = getattr(replied, "from_user", None)
        event_id = db.record_intake_event(
            broker_id=uid,
            chat_id=getattr(msg.chat, "id", None),
            update_id=getattr(update, "update_id", None),
            message_id=getattr(msg, "message_id", None),
            kind="photo",
            tg_date=_event_timestamp(getattr(msg, "date", None)),
            media_group_id=mg_id,
            file_id=file_id,
            file_unique_id=file_unique_id,
            caption=caption or None,
            forward_source=fwd_src,
            forward_origin_ts=forward_origin_ts(msg),
            reply_to_message_id=getattr(replied, "message_id", None),
            reply_to_is_bot=bool(replied_user and (
                getattr(replied_user, "is_bot", False)
                or getattr(replied_user, "id", None) == 0)),
            door=_photo_intake_door(
                ctx, uid, caption, mg_id, fwd_src, refusal),
        )
        if event_id is None:
            return
    await drop_stale_confirming(ctx, msg.chat.id, uid)
    if (not fwd_src and not mg_id and db.photo_belongs_to_refusal(
            _intake_refused_at.get(uid), db._now(), caption)):
        await _tell_photo_dropped_after_refusal(ctx, msg.chat.id)  # SILENCE B2
        return
    if mg_id:
        album_key = f"{uid}:{mg_id}"
        rejected_group = _media_groups.get(album_key)
        if rejected_group and rejected_group.get("rejected"):
            return
        if rejected_group is None:
            rejected_group = _restore_materialized_album(
                uid, mg_id, msg.chat.id)
        if rejected_group and rejected_group.get("restored_from_db"):
            added = await _append_to_album_target(
                rejected_group, [file_id], ctx, update=update)
            if added:
                rejected_group["photos"].extend(added)
            return

    # F0. A captioned forward is a complete new post.  A loose forward may
    # instead satisfy one of the explicit photo modes below.
    if fwd_src:
        key = f"{uid}:{mg_id}" if mg_id else None
        group_entry = _media_groups.get(key) if key else None
        if group_entry and group_entry.get("rejected"):
            return
        caption = strip_forward_noise(caption)
        if group_entry and group_entry.get("processed_at") is not None:
            if not caption:
                await _handle_album_photo(update, ctx, uid, msg, file_id,
                                          caption, mg_id, fwd_src)
                return
            _media_groups.pop(key, None)
        complete = bool(caption)
        if complete and await _forward_relevance_refusal(update, ctx, uid, caption):
            if key:
                rejected = {
                    "rejected": True, "photos": [], "uid": uid,
                    "task": None}
                _media_groups[key] = rejected
                rejected["link_handle"] = asyncio.get_running_loop().call_later(
                    MEDIA_GROUP_LINK_TTL, _expire_media_group_link,
                    key, rejected)
            return

        if not complete:
            target = ctx.user_data.get("web_photo_target")
            if target and target.get("expires_at", 0) <= db._now():
                await _disarm_web_photo_target(ctx, uid)
                target = None
            if target:
                listing = db.get_listing(target.get("listing_id"))
                if (not listing or listing.get("broker_id") != uid
                        or listing.get("status") == "deleted"):
                    ctx.user_data.pop("web_photo_target", None)
                    await update.message.reply_text("Tin này không còn nữa.")
                    return
                target["expires_at"] = db._now() + 600
                if mg_id:
                    await _handle_album_photo(update, ctx, uid, msg, file_id,
                                              "", mg_id, None,
                                              web_target=target)
                else:
                    buf = _buffers.get(uid)
                    if not buf or not buf.get("web_photo_target"):
                        buf = {"texts": [], "photos": [], "deadline": db._now(),
                               "chat_id": msg.chat.id, "listing_id": listing["id"],
                               "web_photo_target": True}
                        _buffers[uid] = buf
                        asyncio.create_task(_flush_after(uid, ctx, buf))
                    buf["photos"].append(file_id)
                    buf["deadline"] = db._now() + COLLECT_WINDOW
                return
            addp = ctx.user_data.get("adding_photos")
            if addp:
                if mg_id:
                    await _handle_album_photo(
                        update, ctx, uid, msg, file_id, "", mg_id, fwd_src)
                    return
                from listings.feat_listings import _handle_add_photo
                await _handle_add_photo(update, ctx, addp, file_id, "")
                return
            awaiting = ctx.user_data.get("awaiting")
            if awaiting and awaiting.get("field") == "photos":
                if mg_id:
                    await _handle_album_photo(
                        update, ctx, uid, msg, file_id, "", mg_id, fwd_src)
                    return
                await _handle_photo_answer(update, ctx, awaiting, file_id, "")
                return

        should_gate = bool(mg_id)
        if not mg_id and not complete:
            action = db.forward_photo_action(
                ctx.user_data.get("forward_join"), is_album=False,
                source=fwd_src, origin_ts=forward_origin_ts(msg),
                sent_at=_sent_ts(msg))
            should_gate = action in ("route", "start")
        if complete or should_gate:
            refusal = listing_rules.listing_rate_limit_attempt(
                uid, source="bot", album_key=mg_id or f"photo:{file_id}",
                subject="Ảnh")
            if refusal and refusal.get("already_recorded"):
                return
            if refusal:
                if mg_id:
                    _mark_album_rejected(f"{uid}:{mg_id}", uid)
                await update.message.reply_text(
                    refusal["text_vi"], reply_markup=menu_button_keyboard())
                return
        if mg_id:
            await _handle_album_photo(update, ctx, uid, msg, file_id,
                                      caption, mg_id, fwd_src)
        else:
            await _handle_single_photo(update, ctx, uid, msg, file_id, caption)
        return

    # An explicit web deep link takes precedence over normal stray-photo
    # heuristics, which only examine a recent listing.
    target = ctx.user_data.get("web_photo_target")
    if target:
        if target.get("expires_at", 0) <= time.time():
            await _disarm_web_photo_target(ctx, uid)
            target = None
    if target:
        listing = db.get_listing(target.get("listing_id"))
        if (not listing or listing.get("broker_id") != uid
                or listing.get("status") == "deleted"):
            ctx.user_data.pop("web_photo_target", None)
            await update.message.reply_text("Tin này không còn nữa.")
            return
        target["expires_at"] = time.time() + 600
        if caption and not mg_id and await route_photo_intake(
                update, ctx, uid, caption, [file_id]):
            return
        if mg_id:
            await _handle_album_photo(update, ctx, uid, msg, file_id,
                                      caption, mg_id, None, web_target=target)
        else:
            buf = _buffers.get(uid)
            if not buf or not buf.get("web_photo_target"):
                buf = {"texts": [], "photos": [], "deadline": time.time(),
                       "chat_id": msg.chat.id, "listing_id": listing["id"],
                       "web_photo_target": True}
                _buffers[uid] = buf
                asyncio.create_task(_flush_after(uid, ctx, buf))
            buf["photos"].append(file_id)
            if caption:
                buf["texts"].append(caption)
            buf["deadline"] = time.time() + COLLECT_WINDOW
        return

    # 0. adding photos to an existing listing? (explicit mode)
    addp = ctx.user_data.get("adding_photos")
    if addp:
        if mg_id:
            await _handle_album_photo(update, ctx, uid, msg, file_id,
                                      caption, mg_id, None)
            return
        if caption and not mg_id and await route_photo_intake(
                update, ctx, uid, caption, [file_id]):
            return
        from listings.feat_listings import _handle_add_photo  # lazy: avoid cycle
        await _handle_add_photo(update, ctx, addp, file_id, caption)
        return

    # A photo which could start a new listing is capped before its caption is
    # interpreted. Explicit existing-listing paths above, plus captionless
    # photo answers below, do not consume the allowance.
    awaiting_now = ctx.user_data.get("awaiting")
    confirming_now = ctx.user_data.get(_cc.CK())
    guided_now = ctx.user_data.get("guided")
    guided_photo_step = bool(
        guided_now and GUIDED_STEPS[guided_now["step"]] == "photos")
    owns_captionless = bool(
        (confirming_now or (awaiting_now and awaiting_now.get("field") == "photos")
         or guided_photo_step) and not caption)
    summary_owns_route = bool(confirming_now and not awaiting_now)
    if (refusal and refusal["kind"] == "rate_limited"
            and not owns_captionless and not summary_owns_route):
        refusal = listing_rules.listing_rate_limit_attempt(
            uid, source="bot", album_key=mg_id or f"photo:{file_id}",
            subject="Ảnh")
        if refusal.get("already_recorded"):
            return
        if mg_id:
            _mark_album_rejected(f"{uid}:{mg_id}", uid)
        await update.message.reply_text(
            refusal["text_vi"], reply_markup=menu_button_keyboard())
        return

    if caption and not mg_id:
        recent_for_route = db.list_broker_listings(
            uid, limit=1, statuses=["submitted", "draft", "pending_info",
                                    "rented", "expired"])
        if (recent_for_route and db._now()
                - (recent_for_route[0].get("created_at") or 0) >= 7200):
            recent_for_route = []
        if await route_photo_intake(
                update, ctx, uid, caption, [file_id],
                recent_listing=bool(recent_for_route)):
            return

    # A hand basket opened by a full post while another summary waits owns
    # its next photo.  It must be routed before the confirming draft.
    open_hand = _buffers.get(uid)
    if (ctx.user_data.get(_cc.CK())
            and open_hand and (open_hand.get("texts") or [])
            and not open_hand.get("guided")):
        if mg_id:
            await _handle_album_photo(update, ctx, uid, msg, file_id,
                                      caption, mg_id, None)
        else:
            await _handle_single_photo(
                update, ctx, uid, msg, file_id, caption)
        return

    awaiting_other = ctx.user_data.get("awaiting")
    if (awaiting_other and awaiting_other.get("field") != "price_vnd"
            and caption):
        action, reason = paste_drafts.intake_route(
            caption, photo_context=True)
        if action != "correction":
            key = f"{uid}:{mg_id}" if mg_id else None
            if action == "new_post" and not await _allow_new_listing(
                    ctx, uid, msg.chat.id,
                    album_key=key, subject="Ảnh"):
                if key:
                    _mark_album_rejected(key, uid)
                return
            ctx.user_data.pop("awaiting", None)
            ctx.user_data.pop("optional_followup", None)
            if action == "renter_request":
                if key:
                    _mark_album_rejected(key, uid)
                await send_renter_suggestion(update, ctx, uid, caption)
                return
            if action == "not_rental":
                if key:
                    _mark_album_rejected(key, uid)
                await send_intake_refusal(
                    update, ctx, uid, caption, reason, strike=True)
                return
            if mg_id:
                await _handle_album_photo(update, ctx, uid, msg, file_id,
                                          caption, mg_id, None)
                return
            await _process_buffer(
                uid, {"texts": [caption], "photos": [file_id],
                      "deadline": time.time(),  # ui-timer
                      "chat_id": msg.chat.id},
                ctx, check_rental_relevance=True)
            return

    # 0b. confirming a draft summary? A captionless photo may need the
    # one-tap choice between a kept post and this current summary.
    confirming = ctx.user_data.get(_cc.CK())
    if confirming:
        if mg_id:
            await _handle_album_photo(update, ctx, uid, msg, file_id,
                                      caption, mg_id, None)
            return
        targets = _summary_photo_targets(ctx, uid, confirming) if not caption else []
        if (not caption and (len(targets) >= 2 or quiet_photos_waiting(uid))
                and await _photo_into_card_being_edited(
                    ctx, uid, msg.chat.id, msg.message_id, confirming, [file_id])):
            return
        if not caption:
            # Khanh 01/12: within 10 minutes of the latest post the photo goes there at once (card: as before).
            latest = await _photo_into_latest_post(
                ctx, uid, msg.chat.id, [file_id], confirming, update=update, single=True,
                reply_to=msg.message_id)
            if latest == "handled":
                return
            if latest == "card":
                await _handle_confirm_photo(update, ctx, confirming, file_id, caption)
                _note_moveable_photos(ctx, confirming.get("listing_id"), [file_id])
                return
        if not caption and _quiet_photo_first(uid, ctx, {"kind": "ask" if len(targets) >= 2 else "card"}):
            # FIX5b (TEST7 ca 1/2/3): with the summary card on screen the photo asked at once (or joined an old
            # question) and FIX5 never ran.  Now it waits quietly for the post text; after 5 minutes this same
            # question comes (_quiet_photos_expired).  A photo with only the card around still goes to the card.
            await _hold_quiet_photos(uid, ctx, msg.chat.id, [file_id], reply_to_message_id=msg.message_id)
            return
        if len(targets) >= 2:
            current_id = confirming.get("listing_id")
            # Khanh 20/11 (sau SEC-R20): while a summary card waits, a loose photo with another post around (kept,
            # queued, with or without photos) ASKS A or B, as 31/10 + 5/11 and as the album path.  "A post that
            # has a photo does not count" applies only to the >=2 kept text posts count (Q10), not here.  The
            # receipt-at-once and one-question-per-group of Q11 stay.
            await _ask_photo_choice_grouped(
                ctx, uid, msg.chat.id, targets, file_id, reply_to_message_id=msg.message_id,
                action_for=lambda target: ("cur" if (target["kind"] == "listing" and target["id"] == current_id)
                                           else "list" if target["kind"] == "listing" else "pick"),
                new_button=True)
            return
        await _handle_confirm_photo(update, ctx, confirming, file_id, caption)
        return

    # 1. answering a missing-field question that wants photos?
    awaiting = ctx.user_data.get("awaiting")
    if awaiting and awaiting.get("field") == "photos":
        if mg_id:
            await _handle_album_photo(update, ctx, uid, msg, file_id,
                                      caption, mg_id, None)
            return
        await _handle_photo_answer(update, ctx, awaiting, file_id, caption)
        return

    # 1b. guided intake but not on the photo step yet — hold the photo
    gd = ctx.user_data.get("guided")
    if gd and GUIDED_STEPS[gd["step"]] != "photos":
        if (mg_id and (caption
                       or f"{uid}:{mg_id}" in _media_groups)):
            await _handle_album_photo(
                update, ctx, uid, msg, file_id, caption, mg_id, None)
            return
        await update.message.reply_text(
            "Mình đang trả lời câu hỏi của em, ảnh để gửi ở bước sau nhé 📸\n"
            "(gõ /huy để hủy)")
        return

    # 2. part of a manual album? buffer by media_group_id, debounce,
    # then merge into the collection buffer.
    if mg_id:
        refusal_entry = _media_groups.get(f"{uid}:{mg_id}")
        if ((refusal_entry and refusal_entry.get("refusal_window"))
                or db.photo_belongs_to_refusal(
                    _intake_refused_at.get(uid), time.time(), caption)):
            await _handle_album_photo(update, ctx, uid, msg, file_id,
                                      caption, mg_id, None)
            return
    refusal = listing_rules.listing_rate_limit_attempt(uid, source="bot", album_key=mg_id or f"photo:{file_id}", subject="Ảnh")
    if refusal and refusal.get("already_recorded"):
        return
    if refusal:
        if mg_id:
            _mark_album_rejected(f"{uid}:{mg_id}", uid)
        await update.message.reply_text(refusal["text_vi"], reply_markup=menu_button_keyboard())
        return
    if mg_id:
        await _handle_album_photo(update, ctx, uid, msg, file_id,
                                  caption, mg_id, None)
        return

    # 3. single photo — caption goes through the same pipeline as text
    await _handle_single_photo(update, ctx, uid, msg, file_id, caption)


async def _handle_album_photo(update, ctx, uid, msg, file_id, caption,
                               mg_id, fwd_src, web_target=None, restoring=False):
    """Collect one photo of an album (media group), debounced.

    Forwarded albums are flagged is_forward → _flush_media_group processes
    them immediately as their own listing. Manual albums merge into the
    collection buffer as before.
    """
    key = f"{uid}:{mg_id}"
    entry = _media_groups.get(key)
    if entry and entry.get("rejected"):
        return
    if entry and entry.get("processing"):
        entry["photos"].append(file_id)
        return
    if entry and entry.get("processed_at") is not None:
        # Telegram can reuse a media-group id when the broker resends the
        # album.  A caption marks the first member of that new intake unit;
        # only captionless arrivals can be late members of the old album.
        if (not caption
                and db._now() - entry["processed_at"]
                <= MEDIA_GROUP_LINK_TTL):
            added = await _append_to_album_target(
                entry, [file_id], ctx, update=update)
            if added:
                entry["photos"].extend(added)
                return
            if (entry.get("target_gone_told")
                    or entry.get("photo_cap_told")):
                return
        _media_groups.pop(key, None)
        entry = None
    if entry and entry.get("task"):
        entry["task"].cancel()
    if entry is None:
        entry = {"photos": [], "caption": "", "uid": uid,
                 "chat_id": msg.chat.id, "task": None,
                 "media_group_id": mg_id,
                 "forward_source": fwd_src,
                 "is_forward": bool(fwd_src), "web_target": bool(web_target),
                 "listing_id": (web_target or {}).get("listing_id"),
                  "reply_to_message_id": msg.message_id,
                  "first_at": time.time(),
                  "refusal_window": db.photo_belongs_to_refusal(
                      _intake_refused_at.get(uid), time.time(), caption),
                  "forward_update": update if fwd_src else None,
                  "update": update}
        _media_groups[key] = entry
    elif fwd_src:
        entry["is_forward"] = True
        entry["forward_update"] = update
    if fwd_src:
        entry["forward_join"] = {
            "kind": "photos", "source": fwd_src,
            "origin_ts": forward_origin_ts(msg), "at": db._now(),
            "sent_at": _sent_ts(msg)}
    entry["photos"].append(file_id)
    if caption and not entry["caption"]:
        entry["caption"] = strip_forward_noise(caption) if fwd_src else caption
    if not entry.get("forward_source") and fwd_src:
        entry["forward_source"] = fwd_src
    if not entry.get("web_target") and not entry.get("refusal_window"):
        # ALBUMRESTART: keep the member until the flush ran, so a restart in
        # the quiet window does not lose it.
        try:
            pending_albums.remember_pending_album_photo(
                uid, mg_id, file_id, chat_id=msg.chat.id,
                message_id=getattr(msg, "message_id", None),
                caption=caption or None, forward_source=fwd_src,
                origin_ts=forward_origin_ts(msg), sent_at=_sent_ts(msg))
        except Exception:
            log.exception("could not store a pending album photo")
    entry["task"] = asyncio.create_task(_flush_media_group(key, ctx))
    if restoring:
        entry["photo_ack_sent"] = True  # the broker was already acknowledged before the restart
        return
    if entry.get("refusal_window") and not entry.get("caption"):
        return
    if not entry.get("photo_ack_sent"):
        active_buf = _buffers.get(uid)
        if active_buf and active_buf.get("photo_ack_sent"):
            entry["photo_ack_sent"] = True
        recent = db.list_broker_listings(
            uid, limit=1, statuses=["submitted", "draft", "pending_info",
                                    "rented", "expired"])
        recent = bool(
            recent and db._now() - (recent[0].get("created_at") or 0) < 7200)
        explicit_target = bool(
            web_target or ctx.user_data.get("adding_photos")
            or ((ctx.user_data.get("awaiting") or {}).get("field") == "photos")
            or (ctx.user_data.get(_cc.CK()) and not active_buf
                and not (caption or "").strip()))
        durable_route = db.route_photo(uid, [file_id], caption).get("kind")
        has_text = bool(
            (caption or "").strip()
            or (active_buf and active_buf.get("texts"))
            or durable_route in ("attach", "attach_recent"))
        if not explicit_target and has_text:
            await _ack_photo_batch(uid, entry, ctx, msg.chat.id, offer_bill=False)   # ALBUMBILL
        elif (not explicit_target and not active_buf
              and durable_route == "none" and not recent):
            await _tell_photo_first_wait(uid, entry, ctx, msg.chat.id)


async def _handle_single_photo(update, ctx, uid, msg, file_id, caption=""):
    """Step 3 of on_photo, extracted so the receipt flow can re-enter it.

    `msg` needs `.chat.id`; `update` needs `.message.reply_text`.
    """
    fwd_source = get_forward_source(msg)
    if fwd_source and caption:
        caption = strip_forward_noise(caption)
    recent = []
    if not fwd_source:
        recent = db.list_broker_listings(
            uid, limit=1, statuses=["submitted", "draft", "pending_info",
                                    "rented", "expired"])
        if recent and db._now() - (recent[0].get("created_at") or 0) >= 7200:
            recent = []
    if caption and await route_photo_intake(
            update, ctx, uid, caption, [file_id],
            forwarded=bool(fwd_source), recent_listing=bool(recent)):
        return
    if fwd_source:
        if not caption:
            await _route_forward_loose(update, ctx, uid, [file_id],
                                       is_album=False)
            return
        buf = {
            "texts": [caption] if caption else [],
            "photos": [file_id],
            "deadline": time.time(),
            "chat_id": msg.chat.id,
            "forward_source": fwd_source,
        }
        await _ack_photo_batch(uid, buf, ctx, msg.chat.id)
        listing_id = await _process_buffer(
            uid, buf, ctx, reply_to_message_id=msg.message_id)
        if listing_id:
            _forward_state(ctx, msg, "open", listing_id=listing_id)
        return
    if not _buffers.get(uid):
        if not caption and await _join_dup_text_held(ctx, uid, msg.chat.id, [file_id]):
            return
        route = db.route_photo(uid, [file_id], caption)
        if not caption and _quiet_photo_first(uid, ctx, route):
            # FIX5 (Khanh 29/11) + FIX5b: no question yet; the post text may follow within 5 minutes.
            await _hold_quiet_photos(uid, ctx, msg.chat.id, [file_id], reply_to_message_id=msg.message_id)
            return
        if route["kind"] in ("attach", "attach_recent"):
            await _ack_photo_batch(uid, {}, ctx, msg.chat.id, file_id=file_id)
            await _hold_late_photos(uid, ctx, msg.chat.id, [file_id], route, photo_ack_sent=True)
            return
        if route["kind"] == "join_photo_first":
            db.add_photos_to_draft(uid, route["row"]["id"], [file_id])
            await update.message.reply_text("📸 Em đã nhận thêm ảnh cho tin đăng này.")
            return
        if route["kind"] == "ask":
            # Q11 (Khanh 20/11): loose photos in a row are ONE question; a photo that arrives while the question is
            # still open joins its hold (the old question is edited to say "N ảnh"), no second question.
            await _ask_photo_choice_grouped(
                ctx, uid, msg.chat.id, paste_drafts.photo_choice_targets(route["rows"]), file_id,
                reply_to_message_id=msg.message_id)
            return
    buf = _buffers.get(uid)
    if buf:
        action, reason = paste_drafts.next_post_action(
            buf.get("texts"), buf.get("photos"), caption,
            guided=buf.get("guided", False), photo_context=True)
        if caption and action != "join":
            if action == "new_post" and not await _allow_new_listing(
                    ctx, uid, msg.chat.id, subject="Ảnh"):
                return
            await _detach_and_flush_buffer(uid, buf, ctx)
            if action == "renter_request":
                await send_renter_suggestion(update, ctx, uid, caption)
                return
            if action == "not_rental":
                await send_intake_refusal(
                    update, ctx, uid, caption, reason, strike=True)
                return
            next_buf = {"texts": [caption], "photos": [file_id],
                        "deadline": time.time(),  # ui-timer
                        "chat_id": msg.chat.id}
            await _ack_photo_batch(uid, next_buf, ctx, msg.chat.id)
            await _process_buffer(
                uid, next_buf,
                ctx, check_rental_relevance=True)
            return
        buf["photos"].append(file_id)
        if caption:
            buf["texts"].append(caption)
            buf["check_rental_relevance"] = True
        buf["deadline"] = time.time() + COLLECT_WINDOW
        _wake_flush(uid, ctx, buf)
        if buf.get("texts"):
            await _ack_photo_batch(uid, buf, ctx, msg.chat.id)
    else:
        # No active buffer — stray photo. Usually it's for the most recent
        # listing, so ask to confirm instead of starting a new one blindly.
        if recent:
            lst = recent[0]
            created_ago = time.time() - (lst.get("created_at") or 0)
            if created_ago < 7200:  # within 2 hours
                p = lst.get("parsed") or {}
                label = listing_rules.listing_display_name(p)
                entry, created = _store_stray(
                    ctx, lst["id"], [file_id], caption=caption,
                    chat_id=msg.chat.id, uid=uid)
                # PHOTOFIX7 A(1): a photo that joins the open question is no longer silent; the question shows
                # the new count (edited in place, a new question only when the old message cannot be edited).
                await _show_stray_question(
                    ctx, uid, msg.chat.id, entry, label,
                    update.message.reply_text, edit=not created and not caption)
                return
        _buffers[uid] = {"texts": [caption] if caption else [],
                         "photos": [file_id],
                         "deadline": time.time() + COLLECT_WINDOW,
                         "chat_id": msg.chat.id,
                         "check_rental_relevance": bool(caption)}
        asyncio.create_task(_flush_after(uid, ctx, _buffers[uid]))
        if caption and caption.strip():
            await _ack_photo_batch(uid, _buffers[uid], ctx, msg.chat.id)
        else:
            await _tell_photo_first_wait(
                uid, _buffers[uid], ctx, msg.chat.id)


async def _handle_answer(update, ctx, awaiting, text):
    uid = update.effective_user.id
    chat_id = update.effective_chat.id
    listing_id = awaiting["listing_id"]
    field = awaiting["field"]
    reply = update.message.reply_text if getattr(update, "message", None) else update.callback_query.message.reply_text
    listing = db.get_listing(listing_id)
    if not listing:
        ctx.user_data.pop("awaiting", None)
        return

    async def retry_missing(message):
        """Repeat an invalid missing-field answer. Plain Telegram keeps the old reply
        unchanged; with a bridge open it is an ask_field (with the field's choices) so
        Zalo/WhatsApp is not left silent (BRIDGEFIX Q)."""
        if not bridge_db.active_channel(uid):
            await reply(message)
            return
        with relay_as("ask_field"):
            target = _incoming_reply_target(update, uid)
            await ctx.bot.send_message(
                chat_id, message,
                reply_markup=_missing_keyboard_for_fields(listing_id, [field]),
                **({"reply_to_message_id": target} if target else {}))

    availability_phrase = (
        field == "available_from"
        and listing_rules.occupied_until_date(text))
    if field != "price_vnd" and not availability_phrase:
        action, reason = paste_drafts.intake_route(text)
        if action == "renter_request":
            ctx.user_data.pop("awaiting", None)
            ctx.user_data.pop("optional_followup", None)
            await send_renter_suggestion(update, ctx, uid, text)
            return True
        if action == "not_rental":
            ctx.user_data.pop("awaiting", None)
            ctx.user_data.pop("optional_followup", None)
            await send_intake_refusal(
                update, ctx, uid, text, reason, strike=True)
            return True
        if action == "new_post":
            ctx.user_data.pop("awaiting", None)
            ctx.user_data.pop("optional_followup", None)
            await reply(
                f"Em tạm gác bước này nhé, {get_pronoun(uid)} vừa dán bài mới nên em nhận như tin mới ạ.")
            return False

    if field == "web_required_fields":
        # The mini app owns the save.  Once it submits the draft, release the
        # web-wait state and route the next pasted text through the normal
        # collector instead of re-asking the old missing list.
        # BWFIX3: a draft marked rented/deleted meanwhile releases the wait too, not only a submit.
        if listing.get("status") not in listing_rules.WAITING_LISTING_STATUSES:
            ctx.user_data.pop("awaiting", None)
            ctx.user_data.pop("optional_followup", None)
            with _listing_scope(ctx, listing.get("id")):
                await _promote_next_confirming(ctx, chat_id, uid)
            _buffers[uid] = {"texts": [str(text)], "photos": [],
                             "deadline": time.time() + COLLECT_WINDOW,
                             "chat_id": chat_id,
                             }
            await ctx.bot.send_message(
                chat_id, "Em đã nhận tin mới, đang chờ ảnh hoặc thêm nội dung nhé 📥")
            asyncio.create_task(_flush_after(uid, ctx, _buffers[uid]))
        else:
            await _web_wait_text_supplement(ctx, uid, chat_id, listing, text, reply, update=update)
        return

    parsed = dict(listing["parsed"])
    previous_parsed = dict(parsed)
    success_message = None
    # Thử WA staging 27/11: gõ đúng chữ trên nút ("Đầy đủ", "1PN", "Cho nuôi", "Mặt bằng/văn
    # phòng"...) bị hỏi lại hoặc đọc sai; nhãn nút -> mã của nút, cùng nguồn _missing_choices.
    text = _choice_code_for_label(field, text)
    if field == "price_vnd":
        if listing_rules.price_step_new_post(text):
            # PENDSKIP (Khanh 04/12): no "tạm gác bước nhập giá" line; the price question is asked again (C1)
            ctx.user_data.pop("awaiting", None)
            ctx.user_data.pop("optional_followup", None)
            return False
        price = money.parse_price_answer(text)
        if price:
            parsed["price_vnd"] = price
            success_message = f"Ok, đã nhận giá {fmt_price(price)}/tháng ✓"
        else:
            await retry_missing(
                f"Em chưa hiểu giá này lắm, {get_pronoun(uid)} ghi lại giúp em VD: 12tr ạ?")
            return  # stay on same question
    elif field == "primary_phone":
        phone, _ = listing_parser.parse_phone(text)
        if phone:
            parsed["primary_phone"] = phone
            # save to broker profile too (for future auto-fill)
            db.update_broker(uid, phone=phone)
            if not (db.get_broker(uid) or {}).get("zalo"):
                db.update_broker(uid, zalo=phone)
            success_message = "Đã lưu SĐT ✓"
        else:
            await retry_missing(
                f"Số này em chưa nhận ra, {get_pronoun(uid)} ghi lại 10 số giúp em nhé?")
            return
    elif field == "district":
        district = listing_rules.district_from_code(text)
        if not district:
            district, _ = listing_parser.parse_district(text)
        if not district:
            await retry_missing(
                f"Em chưa nhận ra quận/khu vực này, {get_pronoun(uid)} ghi lại giúp em VD: {cities.example_district()} ạ?")
            return
        error = _try_bot_field_update(listing_id, "district", district)
        if error:
            await reply(error)
            return
        parsed = db.get_listing(listing_id)["parsed"]
        success_message = f"Đã lưu khu vực {district} ✓"

    elif field in ("bedrooms", "bathrooms"):
        try:
            value = float(str(text).strip().rstrip("+"))
        except ValueError:
            value = None
        maximum = 10 if field == "bedrooms" else 20
        if value is None or value < 0 or value > maximum:
            await retry_missing(f"{get_pronoun(uid).capitalize()} nhập một con số hợp lệ giúp em nhé.")
            return
        parsed[field] = value
        if field == "bedrooms" and value == 0:
            parsed["property_type"] = "studio"
        success_message = "Đã nhận thông tin ✓"
    elif field == "property_type":
        from listings.listing_codes import codes
        value = str(text).strip().lower()
        if value not in codes("property_type"):
            value, _ = listing_parser.parse_property_type(str(text))
        if not value:
            await retry_missing(f"{get_pronoun(uid).capitalize()} chọn loại nhà hợp lệ giúp em nhé?")
            return
        parsed["property_type"] = value
        if value == "studio":
            parsed["bedrooms"] = 0.0
        success_message = "Đã nhận loại nhà ✓"
    elif field == "furnishing":
        value, _ = listing_parser.parse_furnishing(str(text))
        value = value or str(text).strip().lower()
        if value not in ("full", "basic", "empty"):
            await retry_missing(f"{get_pronoun(uid).capitalize()} chọn {_choice_labels_text('furnishing')} giúp em nhé?")
            return
        parsed[field] = value
        success_message = "Đã nhận nội thất ✓"
    elif field == "available_from":
        value = listing_rules.normalize_available_from(text)
        try:
            from db.listings import _check_parsed_value
            value = _check_parsed_value(field, value)
        except db.FieldError:
            await retry_missing(f"Ngày chưa đúng, {get_pronoun(uid)} nhập dạng 01/11 hoặc 2026-11-01 nhé?")
            return
        parsed[field] = value
        success_message = "Đã nhận ngày trống ✓"
    elif field in ("min_lease_months", "deposit_months"):
        parsed_terms = listing_parser.parse_deposit_lease(str(text))
        value = (parsed_terms.get(field) or (None,))[0]
        if value is None:
            # Câu trả lời ngắn ("6 tháng", "1 năm"): đọc lại với chữ khoá của trường để bộ đọc chung nhận.
            prefix = "thuê tối thiểu " if field == "min_lease_months" else "cọc "
            parsed_terms = listing_parser.parse_deposit_lease(prefix + str(text).strip())
            value = (parsed_terms.get(field) or (None,))[0]
        if value is None:
            try:
                value = float(str(text).strip().rstrip("+").replace(",", "."))
            except ValueError:
                value = None
        if value is None or (field == "min_lease_months" and not 1 <= value <= 60) or (field == "deposit_months" and not 0 <= value <= 12):
            await retry_missing(f"{get_pronoun(uid).capitalize()} chọn số tháng hợp lệ giúp em nhé.")
            return
        parsed[field] = value
        success_message = "Đã nhận thời hạn/cọc ✓"
    elif field == "pet_policy":
        from listings.listing_codes import pet_friendly_from_policy
        value = listing_parser.parse_pet_answer(text)
        if value is None:
            await retry_missing(f"{get_pronoun(uid).capitalize()} chọn chính sách thú cưng giúp em nhé?")
            return
        parsed[field] = value
        parsed["pet_friendly"] = pet_friendly_from_policy(value)
        success_message = "Đã nhận chính sách thú cưng ✓"

    elif field in ("electricity_price", "water_price", "management_fee",
                   "electricity_unit", "water_unit"):
        from listings.feat_listings import _validate_edit
        value, error = _validate_edit(field, str(text), uid)
        if error:
            if awaiting.get("optional_followup"):
                ctx.user_data.pop("awaiting", None)
                ctx.user_data.pop("optional_followup", None)
                await _process_buffer(uid, {"texts": [str(text)], "photos": [],
                                            "chat_id": chat_id}, ctx,
                                      )
                return
            await reply(error)
            return
        error = _try_bot_field_update(listing_id, field, value)
        if error:
            await reply(error)
            return
        parsed = db.get_listing(listing_id)["parsed"]
        success_message = "Đã nhận thông tin bổ sung ✓"
        if awaiting.get("optional_followup"):
            remaining = list(awaiting.get("remaining") or [])
            if remaining:
                ctx.user_data["awaiting"] = {
                    **awaiting, "field": remaining.pop(0),
                    "remaining": remaining}
            else:
                ctx.user_data.pop("awaiting", None)
                ctx.user_data.pop("optional_followup", None)
            await reply(success_message)
            return

    # Publication requirements are never truncated.  Any future optional
    # follow-up prompts can keep their own presentation limit.
    still = write_core._critical_missing({**listing, "parsed": parsed})
    retained = [m for m in listing.get("missing_fields", [])
                if m not in listing_rules.REQUIRED_LISTING_FIELDS]
    dropped = listing_history.update_as_broker(
        listing_id, parsed=parsed,
        missing_fields=list(dict.fromkeys(retained + still)), lenient=True)
    if dropped:
        for dropped_field in dropped:
            if dropped_field in previous_parsed:
                parsed[dropped_field] = previous_parsed[dropped_field]
            else:
                parsed.pop(dropped_field, None)
        listing_history.update_as_broker(listing_id, parsed=parsed, lenient=True)
        await reply(
            "\n".join(_dropped_field_messages(dropped, parsed, broker_id=uid)))
        return  # keep awaiting this answer
    answered = ctx.user_data.setdefault("intake_answered_fields", {})
    answered.setdefault(listing_id, set()).add(field)
    if field == "price_vnd" and success_message and await _ask_defaults_after_price(
            update, ctx, uid, listing_id, chat_id, reply, success_message):
        return   # PRICEFIRST: the defaults answer resumes the save (defaults_onboard._resume)
    merge_into_save = bool(success_message
                           and (success_message.startswith("Đã lưu") or field == "price_vnd")
                           and not still
                           and ctx.user_data.get("single_required_fastpath"))
    if merge_into_save:
        ctx.user_data["fastpath_lead"] = success_message.removesuffix(" ✓")
    elif success_message and field == "price_vnd" and still:
        # PRICEMSG: the price acknowledgement rides in the next "Căn còn thiếu" message.
        ctx.user_data["ask_lead"] = success_message
    elif success_message:
        await natural_delay(update)
        await reply(success_message)
    if field in listing_defaults.FIELDS:   # M5: held until the missing-field chain is finished
        ctx.user_data.setdefault("pending_default_offers", []).append((field, str(text)))
    if still:
        await _ask_missing(chat_id, uid, listing_id, still[0], ctx,
                           remaining=still[1:], update=update)
    else:
        ctx.user_data.pop("awaiting", None)
        pn = get_pronoun(uid)
        await _try_final_submit(update, ctx, uid, listing_id, chat_id, pn,
                                via_callback=not getattr(update, "message", None))
        if _no_question_open(ctx):     # chain finished, nothing else open
            await _send_next_default_offer(ctx, uid, reply)


# ---------------------------------------------------------------- broker defaults (BRIDGEQA2 M5/M6)

def _no_question_open(ctx):
    """True when no missing-field question is waiting (an optional follow-up is not a blocker)."""
    awaiting = ctx.user_data.get("awaiting") or {}
    return not awaiting or bool(awaiting.get("optional_followup"))


async def _send_next_default_offer(ctx, uid, reply):
    """Send the next held offer (one open at a time); a later one follows only after ldef:set/no."""
    pending = ctx.user_data.get("pending_default_offers") or []
    while pending:
        field, value = pending.pop(0)
        offer = listing_defaults.offer_after_answer(uid, field, value)   # once per field
        if offer:
            await _send_default_offer(reply, offer)
            return


async def _send_default_offer(reply, offer):
    buttons = [InlineKeyboardButton(label, callback_data=data) for label, data in offer["options"]]
    markup = InlineKeyboardMarkup([buttons[:1], buttons[1:]] if len(buttons) > 2 else [buttons])
    await reply(offer["text"], reply_markup=markup)


def _defaults_menu(broker_id, lead=""):
    """/macdinh list: the four fields with the current value; tap a field to pick its default."""
    current = listing_defaults.get_defaults(broker_id)
    lines, rows = [], []
    for field in listing_defaults.FIELDS:
        label = next((lab for val, lab in listing_defaults.choices(field)
                      if val == current.get(field)), None)
        lines.append(f"{listing_defaults.FIELD_LABELS[field]}: {label or 'chưa đặt'}")
        rows.append([InlineKeyboardButton(
            f"{listing_defaults.FIELD_LABELS[field]} · {label or 'chưa đặt'}",
            callback_data=f"ldef:pick:{field}")])
    head = (lead + "\n\n" if lead else "") + "Mặc định khi đăng căn (em tự điền khi tin thiếu):\n"
    return head + "\n".join(lines), InlineKeyboardMarkup(rows)


async def cmd_macdinh(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text, markup = _defaults_menu(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=markup)


async def ldef_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """ldef:set:<field>:<value> | ldef:no:<field> | ldef:stop:<field> | ldef:clear:<field> | ldef:pick:<field> | ldef:menu"""
    q = update.callback_query
    uid = q.from_user.id
    parts = (q.data or "").split(":")
    action = parts[1] if len(parts) > 1 else ""
    field = parts[2] if len(parts) > 2 else ""
    value = parts[3] if len(parts) > 3 else ""
    try:
        if action == "set":
            listing_defaults.set_default(uid, field, value)
            label = next((lab for val, lab in listing_defaults.choices(field) if val == value), value)
            await q.answer()
            text, markup = _defaults_menu(uid, f"Đã lưu mặc định «{label}» ✓")
            await q.edit_message_text(text, reply_markup=markup)
            if _no_question_open(ctx):
                await _send_next_default_offer(ctx, uid, q.message.reply_text)
        elif action == "clear":
            listing_defaults.clear_default(uid, field)
            await q.answer()
            text, markup = _defaults_menu(uid, "Đã bỏ mặc định ✓")
            await q.edit_message_text(text, reply_markup=markup)
        elif action == "no":
            await q.answer()
            # LDEFSKIP: name the field, so three "Không" in a row are not the same sentence.
            field_label = listing_defaults.FIELD_LABELS.get(field, field)
            await q.edit_message_text(listing_defaults.copy("said_no", field=field_label))
            if _no_question_open(ctx):
                await _send_next_default_offer(ctx, uid, q.message.reply_text)
        elif action == "stop":
            # LDEFSKIP: "Không hỏi nữa" - no more offers, held ones included; saved per broker.
            listing_defaults.disable_offers(uid)
            ctx.user_data.pop("pending_default_offers", None)
            await q.answer()
            await q.edit_message_text(listing_defaults.copy("said_stop"))
        elif action == "pick" and field in listing_defaults.FIELDS:
            await q.answer()
            rows = [[InlineKeyboardButton(lab, callback_data=f"ldef:set:{field}:{val}")]
                    for val, lab in listing_defaults.choices(field)]
            rows.append([InlineKeyboardButton("Bỏ mặc định", callback_data=f"ldef:clear:{field}")])
            await q.edit_message_text(
                f"Chọn giá trị mặc định cho «{listing_defaults.FIELD_LABELS[field]}»:",
                reply_markup=InlineKeyboardMarkup(rows))
        else:
            await q.answer()
            text, markup = _defaults_menu(uid)
            await q.edit_message_text(text, reply_markup=markup)
    except db.FieldError:
        await q.answer("Lựa chọn này không hợp lệ ạ.")


# ---------------------------------------------------------------- advanced query



# ---------------------------------------------------------------- guided intake
# Step-by-step listing creation for brokers who don't have a listing written.

GUIDED_STEPS = ["bedrooms", "bathrooms", "ptype", "price", "area",
                "ward", "street", "landmark", "building_detail",
                "floor", "furnishing", "pet",
                "availability", "lease_min", "deposit", "pay_schedule",
                "amenities", "photos", "description"]

_GUIDED_CANCEL_WORDS = {"huy", "/huy", "huỷ", "hủy", "cancel"}
_GUIDED_SKIP_WORDS = {"bỏ qua", "bo qua", "skip", "ko", "không", "k"}

from listings.listing_codes import options as _options, label as _code_label

# UI options deliberately derive from data/listing_codes.json; no bot-only list.
GUIDED_AMENITIES = [(item["code"], item["label"]) for item in _options("amenities")]
GUIDED_PTYPES = [(item["code"], item["label"])
                 for item in _options("property_subtype")]
_PTYPE_TEXT = dict(GUIDED_PTYPES)
_AMENITY_TEXT = AMENITY_LABELS

# ---------------------------------------------------------------- location data
# Post-merger catalog: data/danang_locations.json via locations.py
# (94 admin units, 3682 streets, 925 buildings)

_LOC = None


def _loc():
    global _LOC
    if _LOC is None:
        from geo import locations as _l
        _LOC = _l
    return _LOC


def _unaccent(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "d").lower()


def _landmark_suggestions(ward_name, limit=6):
    """Suggest catalog landmarks, preferring entries near the ward name."""
    try:
        from geo import buildings as _bld
        entries = _bld.buildings_in_district(ward_name or "")
        if not entries:
            entries = _bld.load_catalog()[:limit]
        return [e["name"] for e in entries[:limit]]
    except Exception:
        return []


def _guided_back_kb(extra_rows=None):
    rows = list(extra_rows or [])
    rows.append([InlineKeyboardButton("⬅️ Quay lại",
                                     callback_data="guided:back")])
    return InlineKeyboardMarkup(rows)


def _guided_step_content(gd, broker_id=None):
    """(text, keyboard) for the current guided step."""
    step = GUIDED_STEPS[gd["step"]]
    n = gd["step"] + 1
    total = len(GUIDED_STEPS)
    tag = f"({n}/{total})"

    if step == "bedrooms":
        kb = [
            [InlineKeyboardButton("Studio", callback_data="guided:set:bedrooms:0"),
             InlineKeyboardButton("1PN", callback_data="guided:set:bedrooms:1"),
             InlineKeyboardButton("2PN", callback_data="guided:set:bedrooms:2")],
            [InlineKeyboardButton("3PN", callback_data="guided:set:bedrooms:3"),
             InlineKeyboardButton("4PN", callback_data="guided:set:bedrooms:4"),
             InlineKeyboardButton("5PN+", callback_data="guided:set:bedrooms:5plus")],
        ]
        return f"Căn này mấy phòng ngủ ạ? {tag}", _guided_back_kb(kb)

    if step == "bathrooms":
        kb = [
            [InlineKeyboardButton("1", callback_data="guided:set:bathrooms:1"),
             InlineKeyboardButton("2", callback_data="guided:set:bathrooms:2"),
             InlineKeyboardButton("3", callback_data="guided:set:bathrooms:3")],
            [InlineKeyboardButton("4", callback_data="guided:set:bathrooms:4"),
             InlineKeyboardButton("5+", callback_data="guided:set:bathrooms:5plus")],
        ]
        return f"Mấy phòng tắm ạ? {tag}", _guided_back_kb(kb)

    if step == "ptype":
        kb = []
        for i in range(0, len(GUIDED_PTYPES), 2):
            row = [InlineKeyboardButton(label,
                                        callback_data=f"guided:set:ptype:{code}")
                   for code, label in GUIDED_PTYPES[i:i + 2]]
            kb.append(row)
        return f"Loại hình căn này là gì ạ? {tag}", _guided_back_kb(kb)

    if step == "price":
        return (f"Giá thuê bao nhiêu 1 tháng ạ? (vd: 12tr) {tag}",
                _guided_back_kb())

    if step == "area":
        kb = [[InlineKeyboardButton("Bỏ qua", callback_data="guided:skip")]]
        return (f"Diện tích bao nhiêu m² ạ? (vd: 65) {tag}",
                _guided_back_kb(kb))

    if step == "ward":
        wards = _loc().get_wards()
        kb = []
        for i in range(0, len(wards), 2):
            row = [InlineKeyboardButton(
                w["name"], callback_data=f"guided:set:ward:{i + j}")
                for j, w in enumerate(wards[i:i + 2])]
            kb.append(row)
        kb.append([InlineKeyboardButton("🔍 Tìm xã/phường khác",
                                        callback_data="guided:set:ward:more")])
        kb.append([InlineKeyboardButton("Bỏ qua",
                                        callback_data="guided:skip")])
        return (f"Phường/xã nào ạ? (hoặc gõ tên để tìm) {tag}",
                _guided_back_kb(kb))

    if step == "street":
        kb = [[InlineKeyboardButton("Bỏ qua",
                                    callback_data="guided:skip")]]
        return (f"Đường nào ạ? (gõ vài chữ, vd: trần hưng đạo) {tag}",
                _guided_back_kb(kb))

    if step == "landmark":
        ward_name = gd["answers"].get("ward")
        opts = _landmark_suggestions(ward_name or "")
        gd["landmark_options"] = opts
        kb = []
        for i, name in enumerate(opts):
            kb.append([InlineKeyboardButton(
                name[:40], callback_data=f"guided:set:landmark:{i}")])
        kb.append([InlineKeyboardButton("✏️ Nhập thủ công",
                                        callback_data="guided:set:landmark:custom")])
        kb.append([InlineKeyboardButton("Bỏ qua",
                                        callback_data="guided:skip")])
        if opts:
            q = f"Gần landmark nào? (tòa nhà, chợ, trường...) {tag}"
        else:
                q = f"Gần landmark nào không {get_pronoun(broker_id)}? {tag}"
        return q, _guided_back_kb(kb)

    if step == "building_detail":
        kb = [[InlineKeyboardButton("Bỏ qua", callback_data="guided:skip")]]
        return (f"Số nhà / tên tòa nhà cụ thể? (vd: số 12, tòa Mường Thanh) {tag}",
                _guided_back_kb(kb))

    if step == "floor":
        kb = [[InlineKeyboardButton("Bỏ qua", callback_data="guided:skip")]]
        return (f"Tầng mấy ạ? (vd: 5) {tag}",
                _guided_back_kb(kb))

    if step == "furnishing":
        kb = [[
            InlineKeyboardButton("Full", callback_data="guided:set:furnishing:full"),
            InlineKeyboardButton("Cơ bản", callback_data="guided:set:furnishing:basic"),
            InlineKeyboardButton("Trống", callback_data="guided:set:furnishing:empty"),
        ]]
        return f"Nội thất thế nào ạ? {tag}", _guided_back_kb(kb)

    if step == "pet":
        kb = [[
            InlineKeyboardButton("Có", callback_data="guided:set:pet:yes"),
            InlineKeyboardButton("Không", callback_data="guided:set:pet:no"),
            InlineKeyboardButton("Thương lượng", callback_data="guided:set:pet:neg"),
        ]]
        return f"Cho nuôi pet không ạ? {tag}", _guided_back_kb(kb)

    if step == "availability":
        kb = [
            [InlineKeyboardButton("✅ Trống sẵn",
                                  callback_data="guided:set:availability:now"),
             InlineKeyboardButton("📅 Ngày cụ thể",
                                  callback_data="guided:set:availability:date")],
            [InlineKeyboardButton("Bỏ qua", callback_data="guided:skip")],
        ]
        return (f"Tình trạng trống ạ? {tag}",
                _guided_back_kb(kb))

    if step == "lease_min":
        kb = [[
            InlineKeyboardButton("3 tháng",
                                 callback_data="guided:set:lease_min:3"),
            InlineKeyboardButton("6 tháng",
                                 callback_data="guided:set:lease_min:6"),
            InlineKeyboardButton("12 tháng",
                                 callback_data="guided:set:lease_min:12"),
        ]]
        return ("Hợp đồng tối thiểu mấy tháng ạ? "
                f"(hoặc gõ số khác) {tag}",
                _guided_back_kb(kb))

    if step == "deposit":
        kb = [[
            InlineKeyboardButton("1 tháng",
                                 callback_data="guided:set:deposit:1"),
            InlineKeyboardButton("2 tháng",
                                 callback_data="guided:set:deposit:2"),
            InlineKeyboardButton("3 tháng",
                                 callback_data="guided:set:deposit:3"),
        ]]
        return ("Đặt cọc mấy tháng ạ? "
                f"(hoặc gõ số khác) {tag}",
                _guided_back_kb(kb))

    if step == "pay_schedule":
        kb = [
            [InlineKeyboardButton(
                "Hàng tháng",
                callback_data="guided:set:pay_schedule:monthly"),
             InlineKeyboardButton(
                 "3 tháng/lần",
                 callback_data="guided:set:pay_schedule:quarterly")],
            [InlineKeyboardButton(
                "6 tháng/lần",
                callback_data="guided:set:pay_schedule:semiannual"),
             InlineKeyboardButton(
                 "1 năm/lần",
                 callback_data="guided:set:pay_schedule:yearly")],
        ]
        return f"Trả tiền theo lịch nào ạ? {tag}", _guided_back_kb(kb)

    if step == "amenities":
        chosen = set(gd["answers"].get("amenities") or [])
        kb = []
        for i in range(0, len(GUIDED_AMENITIES), 2):
            row = []
            for code, label in GUIDED_AMENITIES[i:i + 2]:
                mark = "✓ " if code in chosen else ""
                row.append(InlineKeyboardButton(
                    f"{mark}{label}",
                    callback_data=f"guided:amen:{code}"))
            kb.append(row)
        kb.append([InlineKeyboardButton("✅ Xong",
                                        callback_data="guided:amen:done")])
        return ("Tiện ích nổi bật? (bấm để chọn nhiều, xong bấm ✅ Xong) "
                f"{tag}", _guided_back_kb(kb))

    if step == "photos":
            return (f"{get_pronoun(broker_id).capitalize()} gửi ít nhất 1 ảnh nhé 📸 (gửi tối đa 20 ảnh — "
                f"5s không gửi thêm thì em hỏi) {tag}",
                _guided_back_kb())

    if step == "description":
        kb = [[InlineKeyboardButton("Hoàn tất ⏭️", callback_data="guided:skip")]]
        return ("Còn thông tin gì thêm không? "
                f"(mô tả, tiện ích, nội quy...) {tag}",
                _guided_back_kb(kb))

    return "Xong!", menu_button_keyboard()


async def _guided_show(update, ctx, edit=True):
    """Render the current guided step. edit=True for callback queries."""
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    broker_id = getattr(getattr(update, "effective_user", None), "id", None)
    if broker_id is None and getattr(update, "callback_query", None):
        broker_id = update.callback_query.from_user.id
    text, kb = _guided_step_content(gd, broker_id)
    if edit and update.callback_query:
        q = update.callback_query
        await q.edit_message_text(text, reply_markup=kb)
    else:
        chat_id = gd.get("chat_id") or update.effective_chat.id
        await ctx.bot.send_message(chat_id, text, reply_markup=kb)


def _guided_advance(gd):
    gd["step"] += 1


async def guided_mode_free(update, ctx):
    """Broker has a listing ready — arm the free-form collection buffer."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    ctx.user_data.pop("guided", None)
    _buffers[uid] = {"texts": [], "photos": [],
                     "deadline": time.time() + COLLECT_WINDOW,
                     "chat_id": q.message.chat_id}
    await q.edit_message_text(
        f"{get_pronoun(uid).capitalize()} chuyển tiếp tin đăng (kèm ảnh) từ Telegram, Zalo, WhatsApp, hoặc chép chữ bài đăng Facebook dán vào đây nhé 📋\n\n"
        "Em sẽ tự bóc tách: giá, diện tích, địa chỉ, tiện ích, mô tả...\n"
        "Thiếu gì em hỏi thêm, đủ rồi em lưu vào danh mục luôn 📥\n\n"
        "💡 <b>Càng nhiều thông tin chính xác, điểm tin càng cao</b> — "
        "tin điểm cao được ưu tiên cho khách thấy trước!",
        parse_mode="HTML")
    asyncio.create_task(_flush_after(uid, ctx, _buffers[uid]))


async def guided_mode_guided(update, ctx):
    """Broker wants step-by-step help — start the guided flow."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    ctx.user_data["guided"] = {"step": 0, "answers": {},
                               "chat_id": q.message.chat_id}
    # Competitive framing (Khanh 2026-10-16): make the incentive explicit.
    # Brokers who enter more accurate detail outscore aggregators.
    # Anti-gaming warning: false amenities are penalized.
    await q.message.reply_text(
        f"💡 <b>Mẹo tăng điểm tin:</b>\n\n"
        f"{get_pronoun(uid).capitalize()} càng nhập nhiều thông tin <b>chính xác</b> "
        "(địa chỉ chi tiết, tiện ích, điểm nổi bật...), "
        "điểm tin càng cao.\n\n"
        "🏆 Tin điểm cao được <b>ưu tiên hiển thị</b> cho khách "
        "và dễ được chọn hơn khi có lead. "
        "Đây là lợi thế mà những người chỉ copy tin không có được!\n\n"
        "⚠️ <b>Lưu ý:</b> chỉ ghi những gì <b>có thật</b>. "
        "Khai khống tiện ích để lấy điểm sẽ bị <b>trừ điểm uy tín</b> "
        "nếu khách báo sai.",
        parse_mode="HTML",
    )
    await _guided_show(update, ctx, edit=True)


async def guided_set(update, ctx):
    """Button answer for the current step: guided:set:<step>:<value>."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    _, _, step, value = q.data.split(":", 3)
    if step != GUIDED_STEPS[gd["step"]]:
        return  # stale button
    answers = gd["answers"]
    # sub-prompts needing a free-text follow-up
    if value == "5plus" and step in ("bedrooms", "bathrooms"):
        gd["awaiting_free"] = step
        label = "phòng ngủ" if step == "bedrooms" else "phòng tắm"
        await q.edit_message_text(
            f"Cụ thể là bao nhiêu {label} ạ?",
            reply_markup=_guided_back_kb())
        return
    if step == "availability" and value == "date":
        gd["awaiting_free"] = step
        await q.edit_message_text(
            "Ngày nào ạ? (vd: 01/11)",
            reply_markup=_guided_back_kb())
        return
    if step == "ward":
        if value == "more":
            gd["awaiting_free"] = "ward"
            await q.edit_message_text(
                f"🔍 {get_pronoun(q.from_user.id).capitalize()} nhập tên xã/phường để em tìm kiếm nhé (ví dụ: Hòa Tiến).",
                reply_markup=_guided_back_kb())
            return
        try:
            w = _loc().get_wards()[int(value)]
        except (IndexError, ValueError):
            return  # stale button
        answers["ward"] = w["name"]
        answers["district"] = w["name"]  # backward compat: parsed field
    elif step == "street":
        # street is now free-text search only; buttons come from ssearch
        return
    elif step == "landmark":
        if value == "custom":
            gd["awaiting_free"] = step
            await q.edit_message_text(
                f"Gõ tên tòa nhà (3 chữ trở lên), em tìm trong danh sách giúp {get_pronoun(q.from_user.id)} 🔍",
                reply_markup=_guided_back_kb())
            return
        opts = gd.get("landmark_options") or []
        try:
            answers["landmark"] = opts[int(value)]
        except (IndexError, ValueError):
            return  # stale button
    else:
        # Callback data is user-controlled. Validate every guided value that
        # maps directly to a listing field before accepting it into state.
        validation = {
            "bedrooms": ("bedrooms", value),
            "bathrooms": ("bathrooms", value),
            "ptype": ("property_type", {
                "lux_apt": "apartment", "mini_apt": "apartment",
                "serviced": "apartment", "penthouse": "apartment",
                "house": "house", "street_house": "house",
                "shophouse": "house", "villa": "villa",
            }.get(value, value)),
            "furnishing": ("furnishing", value),
            "lease_min": ("min_lease_months", value),
            "deposit": ("deposit_months", value),
        }.get(step)
        if validation:
            from db.listings import _check_parsed_value
            field, candidate = validation
            try:
                _check_parsed_value(field, candidate)
            except db.FieldError as exc:
                await q.edit_message_text(
                    bot_field_error_message(exc, candidate),
                    reply_markup=_guided_back_kb())
                return
        answers[step] = value
    _guided_advance(gd)
    if GUIDED_STEPS[gd["step"]] == "photos":
        await _guided_arm_photos(update, q.from_user.id, ctx,
                                 chat_id=q.message.chat_id, edit=True)
        return
    await _guided_show(update, ctx, edit=True)


async def guided_bset(update, ctx):
    """Broker picked a building from catalog search results."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    try:
        idx = int(q.data.rsplit(":", 1)[-1])
        name = gd["bsearch"]["names"][idx]
    except (KeyError, IndexError, ValueError):
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(q.from_user.id)} gõ lại giúp em nhé 😅")
        return
    answers = gd["answers"]
    answers["landmark"] = name
    # bonus: auto-fill street/ward from the catalog entry
    try:
        from geo import buildings as _bld
        entry = _bld.find_building(name)
        if entry:
            if not answers.get("street") and entry.get("street"):
                answers["street"] = entry["street"]
            if not answers.get("ward") and entry.get("district"):
                answers["ward"] = entry["district"]
                answers["district"] = entry["district"]
    except Exception:
        pass
    gd.pop("bsearch", None)
    _guided_advance(gd)
    await _guided_show(update, ctx, edit=True)


async def guided_sset(update, ctx):
    """Broker picked a street from catalog search results."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    try:
        idx = int(q.data.rsplit(":", 1)[-1])
        name = gd["ssearch"]["names"][idx]
    except (KeyError, IndexError, ValueError):
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(q.from_user.id)} gõ lại giúp em nhé 😅")
        return
    gd["answers"]["street"] = name
    gd.pop("ssearch", None)
    _guided_advance(gd)
    await _guided_show(update, ctx, edit=True)


async def guided_sset_custom(update, ctx):
    """Broker wants to use their typed street text as-is."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    query = ((gd.get("ssearch") or {}).get("query") or "").strip()
    if not query:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(q.from_user.id)} gõ lại giúp em nhé 😅")
        return
    gd["answers"]["street"] = query
    gd.pop("ssearch", None)
    _guided_advance(gd)
    await _guided_show(update, ctx, edit=True)


async def guided_sback(update, ctx):
    """Back from street search results -> re-show the street step."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    gd.pop("ssearch", None)
    await _guided_show(update, ctx, edit=True)


async def guided_wset(update, ctx):
    """Broker picked a ward/commune from search results."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    try:
        idx = int(q.data.rsplit(":", 1)[-1])
        name = gd["wsearch"]["names"][idx]
    except (KeyError, IndexError, ValueError):
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(q.from_user.id)} gõ lại giúp em nhé 😅")
        return
    gd["answers"]["ward"] = name
    gd["answers"]["district"] = name  # backward compat: parsed field
    gd.pop("wsearch", None)
    _guided_advance(gd)
    await _guided_show(update, ctx, edit=True)


async def guided_wback(update, ctx):
    """Back from ward search results -> re-show the ward step."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    gd.pop("wsearch", None)
    await _guided_show(update, ctx, edit=True)


async def guided_badd(update, ctx):
    """Broker's building isn't in the catalog — add it, then continue."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    bs = gd.get("bsearch") or {}
    query = (bs.get("query") or "").strip()
    if not query:
        await q.edit_message_text(f"Hết hạn rồi, {get_pronoun(q.from_user.id)} gõ lại giúp em nhé 😅")
        return
    try:
        from geo import buildings as _bld
        entry = _bld.add_building(query)
        name = entry["name"]
    except Exception:
        await q.edit_message_text(
            f"Em chưa lưu được, {get_pronoun(q.from_user.id)} thử lại giúp em nhé 😅")
        return
    gd["answers"]["landmark"] = name
    gd.pop("bsearch", None)
    await q.edit_message_text(f"Đã thêm \"{name}\" vào danh sách tòa nhà ✓")
    _guided_advance(gd)
    await _guided_show(update, ctx, edit=False)


async def guided_bback(update, ctx):
    """Back from building search results -> re-show the landmark step."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    gd.pop("bsearch", None)
    # gd["step"] is still the landmark step (never advanced)
    await _guided_show(update, ctx, edit=True)


async def guided_back(update, ctx):
    """Go back one step (or to the mode choice from step 0)."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    uid = q.from_user.id
    # leaving a free-text sub-prompt (5+, date) -> back to the step itself
    if gd.pop("awaiting_free", None):
        await _guided_show(update, ctx, edit=True)
        return
    if GUIDED_STEPS[gd["step"]] == "photos":
        # stash any collected photos before leaving the photo step
        buf = _buffers.pop(uid, None)
        if buf and buf.get("photos"):
            gd["answers"]["photos"] = buf["photos"]
    if gd["step"] == 0:
        ctx.user_data.pop("guided", None)
        await q.edit_message_text(
            f"{get_pronoun(uid).capitalize()} muốn tạo tin đăng theo cách nào ạ?",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✍️ Nhập từ đầu (em hỏi từng bước)",
                                      callback_data="guided:mode:guided")],
                [InlineKeyboardButton("📋 Nhập từ tin có sẵn",
                                      callback_data="guided:mode:free")],
            ]))
        return
    gd["step"] -= 1
    if GUIDED_STEPS[gd["step"]] == "photos":
        await _guided_arm_photos(update, uid, ctx,
                                 chat_id=q.message.chat_id, edit=True)
        return
    await _guided_show(update, ctx, edit=True)


async def guided_skip(update, ctx):
    """Skip an optional step: area, floor, availability, description."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd:
        return
    step = GUIDED_STEPS[gd["step"]]
    if step == "description":
        await _guided_finish(q.from_user.id, ctx, q.message.chat_id, gd, q)
        return
    # area / floor / availability skipped = leave empty
    _guided_advance(gd)
    if GUIDED_STEPS[gd["step"]] == "photos":
        await _guided_arm_photos(update, q.from_user.id, ctx,
                                 chat_id=q.message.chat_id, edit=True)
        return
    await _guided_show(update, ctx, edit=True)


async def guided_no_photos(update, ctx):
    """Legacy callback: photo intake is mandatory and cannot be skipped."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd or GUIDED_STEPS[gd["step"]] != "photos":
        return
    await q.edit_message_text(photo_rules.REASON_MESSAGES["no_photo"],
                              reply_markup=_guided_back_kb())


async def guided_amen(update, ctx):
    """Toggle an amenity (guided:amen:<code>) or finish (guided:amen:done)."""
    q = update.callback_query
    await q.answer()
    gd = ctx.user_data.get("guided")
    if not gd or GUIDED_STEPS[gd["step"]] != "amenities":
        return
    code = q.data.rsplit(":", 1)[-1]
    answers = gd["answers"]
    if code == "done":
        _guided_advance(gd)  # -> photos
        await _guided_arm_photos(update, q.from_user.id, ctx,
                                 chat_id=q.message.chat_id, edit=True)
        return
    chosen = answers.setdefault("amenities", [])
    if code in chosen:
        chosen.remove(code)
    else:
        chosen.append(code)
    await _guided_show(update, ctx, edit=True)


async def _guided_arm_photos(update, uid, ctx, chat_id, edit=False):
    """Enter the photo step: arm a guided collection buffer."""
    gd = ctx.user_data.get("guided")
    existing = (gd.get("answers", {}).get("photos") or []) if gd else []
    _buffers[uid] = {"texts": [], "photos": list(existing),
                     "deadline": time.time() + COLLECT_WINDOW,
                     "chat_id": chat_id, "guided": True}
    text, kb = _guided_step_content(gd, uid)
    if edit and update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=kb)
    else:
        await ctx.bot.send_message(chat_id, text, reply_markup=kb)
    asyncio.create_task(_flush_after(uid, ctx, _buffers[uid]))


async def _guided_cancel(uid, ctx, chat_id):
    ctx.user_data.pop("guided", None)
    _buffers.pop(uid, None)
    await ctx.bot.send_message(chat_id, "Đã hủy thao tác. Em chưa lưu bất kỳ tin đăng nào.",
                               reply_markup=menu_button_keyboard())


async def stop_guided_for_new_intake(uid, ctx, chat_id, photos_follow_text=False):
    """Persist partial guided answers before another intake unit takes over.

    photos_follow_text: a typed post ends the flow at its photo step. The
    photos sent there belong to that post (owner popup 07/11), so they go
    into a photo-only draft which the photo-first route attaches to the
    post; the typed answers stay a draft of their own."""
    gd = ctx.user_data.get("guided")
    if not gd:
        return False
    answers = gd.get("answers") or {}
    raw = _guided_to_raw(answers)
    photos = list(answers.get("photos") or [])
    live = _buffers.get(uid)
    if live and live.get("guided"):
        photos = list(live.get("photos") or photos)
    if photos_follow_text and photos:
        if raw.strip():
            row, _ = db.create_paste_draft(uid, chat_id, raw, [], source="text")
            await _tell_guided_kept(ctx, chat_id, row, uid)
        row, _ = db.create_paste_draft(uid, chat_id, "", photos, source="photo")
        if row and paste_drafts.is_cap_pending(row):
            await _ask_cap(ctx, chat_id, row, uid)
    elif raw.strip() or photos:
        row, _ = db.create_paste_draft(
            uid, chat_id, raw, photos, source="text" if raw else "photo")
        await _tell_guided_kept(ctx, chat_id, row, uid)
    ctx.user_data.pop("guided", None)
    if live and live.get("guided"):
        _buffers.pop(uid, None)
    return True


async def handle_guided_text(update, ctx, gd, text):
    """Route free-text answers during guided intake.

    Returns True if the text was consumed, False to fall through
    (photos step — text goes to the collection buffer).
    """
    uid = update.effective_user.id
    chat_id = update.effective_chat.id
    t = (text or "").strip()
    tl = t.lower()
    if tl in _GUIDED_CANCEL_WORDS:
        await _guided_cancel(uid, ctx, chat_id)
        return True

    step = GUIDED_STEPS[gd["step"]]
    answers = gd["answers"]

    if step == "photos":
        return False  # let normal buffer routing handle it

    # free-text follow-up for 5+ / specific date sub-prompts
    awaiting = gd.pop("awaiting_free", None)
    if awaiting == "bedrooms" or awaiting == "bathrooms":
        m = re.search(r"(\d+)", t)
        if not m or int(m.group(1)) < 5:
            label = "phòng ngủ" if awaiting == "bedrooms" else "phòng tắm"
            await update.message.reply_text(
                f"{get_pronoun(uid).capitalize()} gõ số {label} giúp em nhé (từ 5 trở lên) 🤔")
            gd["awaiting_free"] = awaiting  # keep waiting
            return True
        answers[awaiting] = m.group(1)
        _guided_advance(gd)
        await _guided_show(update, ctx, edit=False)
        return True
    if awaiting == "availability":
        if not t or tl in _GUIDED_SKIP_WORDS:
            await update.message.reply_text("Ngày nào ạ? (vd: 01/11)")
            gd["awaiting_free"] = awaiting
            return True
        answers["availability"] = t
        _guided_advance(gd)
        if GUIDED_STEPS[gd["step"]] == "photos":
            await _guided_arm_photos(update, uid, ctx, chat_id, edit=False)
            return True
        await _guided_show(update, ctx, edit=False)
        return True
    if awaiting == "landmark":
        # typed building name -> fuzzy search the catalog
        if not t:
            await update.message.reply_text(f"{get_pronoun(uid).capitalize()} nhập lại giúp em nhé 🤔")
            gd["awaiting_free"] = awaiting
            return True
        if len(t) < 3:
            await update.message.reply_text(
                f"{get_pronoun(uid).capitalize()} gõ thêm vài chữ nữa giúp em nhé (tối thiểu 3 chữ) 🔍")
            gd["awaiting_free"] = awaiting
            return True
        from geo import buildings as _bld
        results = _bld.search_buildings(t, limit=5)
        gd["bsearch"] = {"query": t,
                         "names": [r["name"] for r in results]}
        rows = []
        for i, r in enumerate(results):
            rows.append([InlineKeyboardButton(
                r["name"][:40], callback_data=f"guided:bset:{i}")])
        rows.append([InlineKeyboardButton(
            f"➕ Thêm tòa mới: \"{t[:30]}\"", callback_data="guided:badd")])
        rows.append([InlineKeyboardButton("⬅️ Quay lại",
                                         callback_data="guided:bback")])
        if results:
            msg = f"Em tìm được {len(results)} tòa, phải cái này không {get_pronoun(uid)}?"
        else:
            msg = (f"Em không tìm thấy \"{t}\" trong danh sách 😅\n"
                   f"{get_pronoun(uid).capitalize()} thêm mới nhé?")
        await update.message.reply_text(msg,
                                        reply_markup=InlineKeyboardMarkup(rows))
        return True
    if awaiting == "street":
        # typed street -> search the 3682-street catalog
        if not t:
            await update.message.reply_text(
                f"{get_pronoun(uid).capitalize()} nhập lại giúp em nhé 🤔")
            gd["awaiting_free"] = awaiting
            return True
        if len(t) < 2:
            await update.message.reply_text(
                f"{get_pronoun(uid).capitalize()} gõ thêm vài chữ nữa giúp em nhé (tối thiểu 2 chữ) 🔍")
            gd["awaiting_free"] = awaiting
            return True
        results = _loc().search_streets(t, limit=5)
        gd["ssearch"] = {"query": t, "names": results}
        rows = []
        for i, name in enumerate(results):
            rows.append([InlineKeyboardButton(
                name[:40], callback_data=f"guided:sset:{i}")])
        rows.append([InlineKeyboardButton(
            f"➕ Dùng đúng chữ em gõ: \"{t[:30]}\"",
            callback_data="guided:sset:custom")])
        rows.append([InlineKeyboardButton("⬅️ Quay lại",
                                         callback_data="guided:sback")])
        if results:
            msg = f"Em tìm được {len(results)} đường, phải cái này không {get_pronoun(uid)}?"
        else:
            msg = (f"Em không tìm thấy \"{t}\" trong danh sách 😅\n"
                   f"{get_pronoun(uid).capitalize()} dùng đúng chữ đã gõ nhé?")
        await update.message.reply_text(msg,
                                        reply_markup=InlineKeyboardMarkup(rows))
        return True

    if awaiting == "ward":
        # typed ward/commune -> search all 94 units + legacy names
        if not t:
            await update.message.reply_text(
                f"{get_pronoun(uid).capitalize()} nhập lại giúp em nhé 🤔")
            gd["awaiting_free"] = awaiting
            return True
        results = _loc().search_wards(t, limit=5)
        gd["wsearch"] = {"query": t,
                         "names": [r["name"] for r in results]}
        rows = []
        for i, r in enumerate(results):
            label = r["name"]
            if r.get("type") == "legacy_district":
                label += " (khu vực cũ)"
            rows.append([InlineKeyboardButton(
                label[:40], callback_data=f"guided:wset:{i}")])
        rows.append([InlineKeyboardButton("⬅️ Quay lại",
                                         callback_data="guided:wback")])
        if results:
            msg = f"Em tìm được {len(results)}, phải cái này không {get_pronoun(uid)}?"
        else:
            msg = (f"Em không tìm thấy \"{t}\" 😅\n"
                   f"{get_pronoun(uid).capitalize()} gõ lại hoặc bấm Quay lại chọn từ danh sách nhé.")
        await update.message.reply_text(msg,
                                        reply_markup=InlineKeyboardMarkup(rows))
        return True

    if step in ("bedrooms", "bathrooms", "ptype", "ward",
                "furnishing", "pet", "amenities",
                "pay_schedule"):
        await update.message.reply_text(f"{get_pronoun(uid).capitalize()} bấm nút giúp em nhé 👆")
        return True

    if step == "street":
        # broker typed a street name directly at the street step
        gd["awaiting_free"] = "street"
        return await handle_guided_text(update, ctx, gd, text)

    if step == "ward":
        # broker typed a ward name directly at the ward step
        gd["awaiting_free"] = "ward"
        return await handle_guided_text(update, ctx, gd, text)

    if step == "landmark":
        # broker typed again instead of tapping a search result -> new search
        if gd.get("bsearch"):
            gd["awaiting_free"] = "landmark"
            return await handle_guided_text(update, ctx, gd, text)
        await update.message.reply_text(f"{get_pronoun(uid).capitalize()} bấm nút giúp em nhé 👆")
        return True

    if step == "price":
        price = money.parse_price_answer(t)
        if price is None:
            await update.message.reply_text(
                f"Em chưa hiểu giá, {get_pronoun(uid)} gõ lại giúp em nhé (vd: 12tr) 🤔")
            return True
        answers["price_vnd"] = price
    elif step == "area":
        if tl in _GUIDED_SKIP_WORDS:
            pass
        else:
            m = re.search(r"(\d+(?:[.,]\d+)?)", t)
            if not m:
                await update.message.reply_text(
                    "Diện tích bao nhiêu m² ạ? (vd: 65 — hoặc bấm Bỏ qua)")
                return True
            answers["area"] = float(m.group(1).replace(",", "."))
    elif step == "building_detail":
        if tl in _GUIDED_SKIP_WORDS:
            pass
        else:
            answers["building_detail"] = t
    elif step == "floor":
        if tl in _GUIDED_SKIP_WORDS:
            pass
        else:
            m = re.search(r"(\d+)", t)
            if not m:
                await update.message.reply_text(
                    "Căn nằm ở tầng mấy ạ? (Ví dụ: 5 — hoặc bấm Bỏ qua)")
                return True
            answers["floor"] = int(m.group(1))
    elif step == "availability":
        if tl in _GUIDED_SKIP_WORDS:
            pass
        else:
            answers["availability"] = t
    elif step in ("lease_min", "deposit"):
        m = re.search(r"(\d+)", t)
        if not m:
            label = ("hợp đồng tối thiểu" if step == "lease_min"
                     else "đặt cọc")
            await update.message.reply_text(
                f"{label.capitalize()} mấy tháng ạ? (gõ số giúp em)")
            return True
        answers[step] = m.group(1)
    elif step == "description":
        if tl in _GUIDED_SKIP_WORDS or tl in {"xong", "ok"}:
            await _guided_finish(uid, ctx, chat_id, gd, None)
            return True
        answers["description"] = t
    else:
        return True

    _guided_advance(gd)
    if GUIDED_STEPS[gd["step"]] == "photos":
        await _guided_arm_photos(update, uid, ctx, chat_id, edit=False)
        return True
    await _guided_show(update, ctx, edit=False)
    return True


def _guided_to_raw(a):
    """Synthesize listing text from guided answers for the parser."""
    parts = []
    br = a.get("bedrooms")
    ptype = a.get("ptype")
    if br == "0" or ptype == "studio":
        parts.append("Studio")
    elif br:
        parts.append(f"{br}PN")
    if a.get("bathrooms"):
        parts.append(f"{a['bathrooms']}WC")
    if a.get("price_vnd"):
        parts.append(f"giá {a['price_vnd'] / 1_000_000:g}tr/tháng")
    if a.get("area"):
        parts.append(f"{a['area']:g}m2")
    # hierarchical location: building -> landmark -> street -> ward
    loc = []
    if a.get("building_detail"):
        loc.append(a["building_detail"])
    if a.get("landmark"):
        loc.append(f"gần {a['landmark']}")
    if a.get("street"):
        loc.append(f"đường {a['street']}")
    if a.get("ward"):
        loc.append(a["ward"])
    if loc:
        parts.append(", ".join(loc))
    if a.get("floor"):
        parts.append(f"tầng {a['floor']}")
    ptxt = _PTYPE_TEXT.get(ptype)
    if ptxt and ptype != "studio":
        parts.append(ptxt)
    furn = {"full": "full nội thất", "basic": "nội thất cơ bản",
            "empty": "nhà trống"}.get(a.get("furnishing"))
    if furn:
        parts.append(furn)
    pet = a.get("pet")
    if pet == "yes":
        parts.append("cho nuôi pet")
    elif pet == "no":
        parts.append("không cho nuôi pet")
    elif pet == "neg":
        parts.append("pet thương lượng được")
    if a.get("availability") == "now":
        parts.append("còn trống")
    lease = a.get("lease_min")
    if lease:
        parts.append(f"hđ {lease} tháng")
    dep = a.get("deposit")
    if dep:
        parts.append(f"cọc {dep} tháng")
    pay = {"monthly": "trả hàng tháng", "quarterly": "trả 3 tháng/lần",
           "semiannual": "trả 6 tháng/lần",
           "yearly": "trả 1 năm/lần"}.get(a.get("pay_schedule"))
    if pay:
        parts.append(pay)
    amens = [_AMENITY_TEXT[c] for c in (a.get("amenities") or [])
             if c in _AMENITY_TEXT]
    if amens:
        parts.append("Tiện ích: " + ", ".join(amens))
    if a.get("description"):
        parts.append(a["description"])
    return ", ".join(parts)


async def _guided_finish(uid, ctx, chat_id, gd, q):
    """All steps done — synthesize text and run the normal intake path."""
    answers = gd["answers"]
    ok, reason = photo_rules.can_save(answers.get("photos") or [])
    if not ok:
        message = photo_rules.REASON_MESSAGES[reason]
        if q is not None:
            await q.edit_message_text(message, reply_markup=_guided_back_kb())
        else:
            await ctx.bot.send_message(chat_id, message)
        return
    raw = _guided_to_raw(answers)
    overrides = {}
    avail = answers.get("availability")
    if avail and avail != "now":
        overrides["availability_note"] = f"trống từ {avail}"
    if answers.get("ptype") in ("penthouse", "shophouse"):
        overrides["property_type"] = answers["ptype"]
    buf = {"texts": [raw],
           "photos": answers.get("photos") or [],
           "chat_id": chat_id}
    ctx.user_data.pop("guided", None)
    if q is not None:
        await q.edit_message_text("Hoàn tất! Em sẽ tổng hợp lại thông tin nhé ⏳")
    else:
        await ctx.bot.send_message(chat_id, "Hoàn tất! Em sẽ tổng hợp lại thông tin nhé ⏳")
    await _process_buffer(uid, buf, ctx,
                          field_overrides=overrides or None)


class _RestoredMessage:
    """Stands in for the Telegram message of an album member read back from the DB."""

    def __init__(self, bot, uid, row):
        self._bot = bot
        self.message_id = row.get("message_id")
        self.chat = SimpleNamespace(id=row.get("chat_id") or uid, type="private", title=None, username=None)
        self.chat_id = self.chat.id
        self.from_user = SimpleNamespace(id=uid, username=None, full_name="", first_name="")
        self.text = None
        self.caption = row.get("caption")
        self.photo = [SimpleNamespace(file_id=row["file_id"])]
        self.media_group_id = row["media_group_id"]
        source = row.get("forward_source")
        self.forward_from_chat = SimpleNamespace(title=source, username=None) if source else None
        self.forward_from = None
        self.forward_sender_name = None
        self.forward_origin = None
        self.forward_date = row.get("origin_ts")
        sent = row.get("sent_at")
        self.date = (datetime.datetime.fromtimestamp(sent, tz=datetime.timezone.utc)
                     if sent else None)

    async def reply_text(self, text, reply_markup=None, parse_mode=None, **kwargs):
        return await self._bot.send_message(
            self.chat.id, text, reply_markup=reply_markup, parse_mode=parse_mode,
            reply_to_message_id=self.message_id, allow_sending_without_reply=True)


async def restore_pending_albums(bot, ctx_factory):
    """At start-up, feed albums that were still collecting when the bot stopped
    back through the normal album path (ALBUMRESTART).

    Each stored member goes through _handle_album_photo again, so the usual
    quiet window, caption, forward-album and manual-album rules apply and
    members that arrive after the restart join the same album entry.  Albums
    whose newest member is over a day old are dropped, not restored.
    """
    for group in pending_albums.take_pending_albums():
        uid = group["broker_id"]
        try:
            ctx = ctx_factory(uid)
            # SEC3b: the AI read of a restored album counts against its own broker's cap.
            with ai_budget.acting_as(uid, "broker"):
                for row in group["photos"]:
                    msg = _RestoredMessage(bot, uid, row)
                    update = SimpleNamespace(
                        message=msg, callback_query=None, effective_message=msg,
                        effective_chat=msg.chat, effective_user=msg.from_user)
                    await _handle_album_photo(
                        update, ctx, uid, msg, row["file_id"], row.get("caption") or "",
                        row["media_group_id"], row.get("forward_source"), restoring=True)
        except Exception:
            log.exception("could not restore a pending album")
