"""Bot side of the Zalo / WhatsApp intake bridges.

Khanh 23/11: reuse everything the broker bot already does; the bridges only
add a new SOURCE of forwarded posts. The bridges (whatsapp_bridge/bridge.py,
zalo_bridge/bridge.js) batch a post and call bridge_save.forward_to_bot, which
spools the photos and queues an outbox row "bridge_forward". The bot's
2-second outbox job (broker_clients.feat_match.send_outbox_notifications)
hands that row here.

Here the bot posts the original (text + photos) into the broker's own chat,
which gives every photo a real Telegram file_id, then feeds one Update per
posted message into the application's update queue, shaped exactly
like a post the broker forwarded from a hidden user. From that point the
normal intake runs unchanged: relevance check, AI/parser read, photo rules,
duplicate question, multi-unit split, the summary card and its
[Đúng rồi, lưu tin] approval. Nothing is saved before that approval.
"""
from __future__ import annotations

import itertools
import re
import logging
import os
import shutil
import threading
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update, WebAppInfo
from telegram.ext import CallbackContext

import bridge_save
import db
from db import bridge as bridge_db
from db import bridge_links
from intake.bridge_relay import relay_as, suppress_relay

log = logging.getLogger(__name__)

_SKIP_MARK = "maximum number of running instances"
_SKIP_JOB = "bridge_outbox_send"
_SKIP_WINDOW = 600.0


def bridge_tier_keyboard(*, trial_available=False):
    """Buttons shared by bridge refusals and grace notices."""
    from core.utils import webapp_url
    from db.bridge_tier import TEXTS_VI
    rows = []
    if trial_available:
        rows.append([InlineKeyboardButton(TEXTS_VI["trial_button"], callback_data="premium:trial")])
    rows.append([InlineKeyboardButton(
        TEXTS_VI["plans_button"], web_app=WebAppInfo(url=webapp_url("/profile/upgrade", ui="v3"))
    )])
    return InlineKeyboardMarkup(rows)
_skip_filter = None


class _SkipLogFilter(logging.Filter):
    """BRIDGEREPLY R7: the 0.25 s bridge job is skipped (max_instances=1) while a
    slow row runs; collapse APScheduler's warning per skip into one summary."""

    def __init__(self, clock):
        super().__init__()
        self._clock = clock
        self._lock = threading.Lock()
        self._start = None
        self._count = 0
        self._longest_ms = 0

    def note_duration(self, ms) -> None:
        with self._lock:
            self._longest_ms = max(self._longest_ms, int(ms))

    def filter(self, record) -> bool:
        try:
            msg = record.getMessage()
        except Exception:  # noqa: BLE001 - never break logging
            return True
        if _SKIP_MARK not in msg or _SKIP_JOB not in msg:
            return True
        now = self._clock()
        summary = None
        with self._lock:
            if self._start is None:
                self._start = now
            elif now - self._start >= _SKIP_WINDOW:
                summary = (self._count, self._longest_ms)
                self._start, self._count, self._longest_ms = now, 0, 0
            self._count += 1
        if summary:
            log.info("bridge_outbox_send: bỏ %d lượt trong 10 phút (lượt dài nhất %d ms)",
                     summary[0], summary[1])
        return False


def install_skip_log_filter(clock=time.monotonic):
    """Attach (once) the skip-warning filter to the apscheduler logger."""
    global _skip_filter
    lg = logging.getLogger("apscheduler.scheduler")
    for existing in lg.filters:
        if isinstance(existing, _SkipLogFilter):
            _skip_filter = existing
            return existing
    _skip_filter = _SkipLogFilter(clock)
    lg.addFilter(_skip_filter)
    return _skip_filter

SOURCE_LABELS = {"zalo": "Zalo", "whatsapp": "WhatsApp"}
ALBUM_MAX = 10          # Telegram media group limit
CAPTION_MAX = 1024      # Telegram caption limit
# Synthetic update ids, far from Telegram's own counter.
_update_ids = itertools.count(int(time.time()) * 1000)


def _user(broker_id):
    return {"id": broker_id, "is_bot": False, "first_name": "Broker"}


def _message(broker_id, sent, label, *, text=None, caption=None, mg_id=None):
    """Update dict for one message the bot posted, as if the broker forwarded it."""
    now = int(time.time())
    msg = {
        "message_id": sent.message_id,
        "date": now,
        "chat": {"id": broker_id, "type": "private", "first_name": "Broker"},
        "from": _user(broker_id),
        "forward_origin": {"type": "hidden_user", "sender_user_name": label,
                           "date": now},
    }
    if text is not None:
        msg["text"] = text
    if sent.photo:
        msg["photo"] = [p.to_dict() for p in sent.photo]
        if caption:
            msg["caption"] = caption
        if mg_id:
            msg["media_group_id"] = mg_id
    return {"update_id": next(_update_ids), "message": msg}


async def _post_original(ctx, broker_id, text, photos, label):
    """Post the original into the broker's chat. Returns update dicts in order."""
    # BRIDGELANE (b) 27/11: the "📥 Tin chuyển từ" header rides in the same message
    # (album caption / text) when it fits, saving one API call per bridged post.
    # The intake update still carries only the original text, exactly as before.
    bot = ctx.bot
    updates = []
    header = f"📥 Tin chuyển từ {label} — em đọc như tin chuyển tiếp nhé:"
    text_in_caption = bool(photos) and len(text) <= CAPTION_MAX
    joined = header + "\n\n" + text if text else header
    if text and not text_in_caption:            # text is its own message (no photos / too long)
        head_in_caption, head_in_text = False, len(joined) <= 4096   # Telegram text limit
    else:                                       # photos carry the text (or there is no text)
        head_in_caption, head_in_text = len(joined) <= CAPTION_MAX, False
    if not (head_in_caption or head_in_text):
        await bot.send_message(chat_id=broker_id, text=header)
    if text and not text_in_caption:
        sent = await bot.send_message(chat_id=broker_id,
                                      text=joined if head_in_text else text)
        updates.append(_message(broker_id, sent, label, text=text))
    for start in range(0, len(photos), ALBUM_MAX):
        chunk = photos[start:start + ALBUM_MAX]
        caption = text if (text_in_caption and start == 0) else None
        shown = caption
        if head_in_caption and start == 0:
            shown = joined if text_in_caption else header
        if len(chunk) == 1:
            with open(chunk[0], "rb") as fh:
                sent = [await bot.send_photo(chat_id=broker_id, photo=fh,
                                             caption=shown)]
        else:
            handles = [open(p, "rb") for p in chunk]
            try:
                media = [InputMediaPhoto(h, caption=shown if i == 0 else None)
                         for i, h in enumerate(handles)]
                sent = list(await bot.send_media_group(chat_id=broker_id, media=media))
            finally:
                for h in handles:
                    h.close()
        mg_id = None
        if len(sent) > 1:
            mg_id = sent[0].media_group_id or f"bridge{start}_{sent[0].message_id}"
        for i, m in enumerate(sent):
            updates.append(_message(broker_id, m, label,
                                    caption=caption if i == 0 else None,
                                    mg_id=mg_id))
    # REMINDGATE2: message_id 0 = the send door did not post it (broker outside the test group); no intake update
    return [u for u in updates if u["message"]["message_id"]]


async def _bridge_off(ctx, broker_id, channel):
    """A message came through a bridge the owner switched off: it is dropped. The broker hears something only when the
    owner wrote a sentence in settings (BRIDGE_OFF_NOTICE_VI); empty = nothing is sent."""
    log.info("bridge %s is off: message of broker %s not processed", channel, broker_id)
    text = bridge_links.off_notice("vi")
    if text:
        try:
            await ctx.bot.send_message(chat_id=broker_id, text=text)
        except Exception:
            log.warning("bridge off notice to %s failed", broker_id, exc_info=True)


async def _group_gate_stop(ctx, broker_id, source):
    """GROUPGATE (Khanh 05/12): a Zalo/WA post or answer from a broker outside the test group is not taken.
    The refusal goes to his Telegram (system messages are Telegram-only), at most once per 10 minutes."""
    from core import group_gate
    try:
        broker_id = int(broker_id)
    except (TypeError, ValueError):
        return False
    if await group_gate.allowed_async(broker_id, ctx.bot):
        return False
    await group_gate.send_refusal(ctx.bot, broker_id)
    log.info("bridge %s from %s dropped: not in the test group (GROUPGATE)", source, broker_id)
    return True


async def handle_bridge_forward(ctx, payload):
    """One post from a bridge -> the bot's normal forwarded-post intake."""
    broker_id = payload.get("broker_id")
    source = payload.get("source")
    text = (payload.get("text") or "").strip()
    photos = list(payload.get("photos") or [])
    label = SOURCE_LABELS.get(source)
    if broker_id and await _group_gate_stop(ctx, broker_id, source):
        return
    if broker_id and label and not bridge_links.relay_enabled(source):
        return await _bridge_off(ctx, broker_id, source)     # ADMINSETTINGS: the owner switched this bridge off
    try:
        if not broker_id or not label or not (text or photos):
            log.info("bridge forward dropped: payload %r", payload)
            return
        from db import bridge_tier
        if bridge_tier.bridge_refusal(broker_id) is not None:
            notice = bridge_tier.block_notice(broker_id, source)
            await ctx.bot.send_message(
                chat_id=broker_id,
                text=notice["text"],
                reply_markup=bridge_tier_keyboard() if notice["full"] else None,
            )
            log.info("bridge forward (%s) broker=%s dropped: Premium required", source, broker_id)
            return
        from db import consent
        if consent.state(broker_id) == "required":
            from account.consent_gate import code_lang, terms_markup
            from account.consent_text import TEXTS
            # BOTLANG (Khanh 09/12 bỏ TERMSLANG): both go to this one broker (the Zalo/WA relay is a 1:1 chat,
            # zalo_bridge sends ThreadType.User only), so they follow his mini app language.
            if consent.nudge_due(broker_id, source):
                bridge_db.open_session(broker_id, source)
                bridge_db.add_relay(broker_id, source, TEXTS["T-BRIDGE"][code_lang(broker_id, "T-BRIDGE")], [], None,
                                    require_session=True)
            if consent.nudge_due(broker_id, "tg"):
                lang = code_lang(broker_id, "T-HOLD")
                await ctx.bot.send_message(chat_id=broker_id, text=TEXTS["T-HOLD"][lang],
                                           reply_markup=terms_markup(lang))
            return
        bridge_db.open_session(broker_id, source)
        with suppress_relay():
            updates = await _post_original(ctx, broker_id, text, photos, label)
        src_ref = payload.get("src_ref")
        if src_ref not in (None, ""):
            for data in updates:
                message = data.get("message") or {}
                bridge_db.add_source(broker_id, source, message.get("message_id"), src_ref)
        if text and photos and len(text) > CAPTION_MAX:
            # Telegram must split this bridge batch into a text message and an
            # album.  Preserve that they are still one intake lot so the text
            # wait/late-photo notices are not emitted between the two halves.
            anchors = []
            seen_groups = set()
            for data in updates:
                message = data.get("message") or {}
                if not message.get("photo"):
                    continue
                group = message.get("media_group_id") or message.get("message_id")
                if group in seen_groups:
                    continue
                seen_groups.add(group)
                anchors.append(message.get("message_id"))
            user_data = ctx.application.user_data[broker_id]
            user_data["bridge_same_lot"] = {
                "text_message_id": (updates[0].get("message") or {}).get("message_id"),
                "photo_message_ids": anchors,
                "src_ref": src_ref,
                "expires_at": time.time() + 60,
            }
        if photos and not text:
            from intake import feat_intake
            file_ids = []
            for data in updates:
                sizes = (data.get("message") or {}).get("photo") or []
                if sizes:
                    file_ids.append(sizes[-1].get("file_id"))
            file_ids = [value for value in file_ids if value]
            if file_ids:
                from db import brokers as brokers_db
                brokers_db.touch_last_seen(broker_id)    # ADMINBROKERS: this branch has no Update, so record_last_seen never sees it
                # This handler is called by a repeating job, whose context has
                # no user/chat binding.  The normal intake path needs the
                # broker's durable application.user_data just like an Update
                # handler does.
                intake_ctx = CallbackContext(
                    ctx.application, chat_id=broker_id, user_id=broker_id)
                # AICAP 03/12: this job has no Update, so bot.py's set_actor never ran; AI reads the photo
                # post triggers must count for the broker (acting_as keeps the chat lock + broker fund).
                from ai import ai_budget
                with ai_budget.acting_as(broker_id, "broker"):
                    await feat_intake._route_bridge_photos(
                        intake_ctx, broker_id, broker_id, file_ids, label,
                        (updates[0].get("message") or {}).get("message_id"))
                log.info("bridge forward (%s) broker=%s routed %d bridge photos",
                         source, broker_id, len(file_ids))
                return
        # Same door as polled updates: the update queue, so the per-broker
        # ordering lock (core.concurrency) applies exactly as for a forward.
        queue = ctx.application.update_queue
        from core import confirm_channel
        for data in updates:
            confirm_channel.note_update(data.get("update_id"), source)   # CHANNELQ
            await queue.put(Update.de_json(data, ctx.bot))
        log.info("bridge forward (%s) broker=%s fed %d updates",
                 source, broker_id, len(updates))
    finally:
        spool = os.path.abspath(payload.get("spool") or "")
        root = os.path.abspath(bridge_save.spool_root())
        if payload.get("spool") and os.path.dirname(spool) == root:
            shutil.rmtree(spool, ignore_errors=True)


HANDLED_PREFIX = "bdone:"
_CHANNEL_CODES = {"zalo": "z", "whatsapp": "w"}


def _question_options(uid, channel, mid):
    """Options of the first mirrored row of Telegram message `mid` (the question as it was asked)."""
    from contextlib import closing
    from db.core import connect
    if not channel or mid is None:
        return []
    with closing(connect()) as conn:
        bridge_db.migrate(conn)
        rows = conn.execute(
            "SELECT options_json FROM bridge_relay_out WHERE broker_id=? AND channel=?"
            " AND tg_message_id=? ORDER BY id", (int(uid), channel, int(mid))).fetchall()
    for row in rows:
        options = bridge_db._decode_options(row[0])
        if options:
            return options
    return []


async def settle_question(q, ctx, field=None):
    """One place that closes a question message after it was answered (BRIDGEFIX2 mục 5).

    Answered through the bridge (callback id "bridge:<channel>:…"): drop the old buttons and leave exactly
    one "Đã xử lý bên <kênh>" button. Answered on Telegram: rewrite the question as "✓ <Trường>: <nút đã chọn>"
    (only when `field` is given). Best effort; never raises."""
    try:
        uid = q.from_user.id
        mid = q.message.message_id
        chat_id = q.message.chat.id
        data = q.data or ""
        qid = str(getattr(q, "id", "") or "")
        channel = qid.split(":")[1] if qid.startswith("bridge:") else None
        from listings.feat_listings import parse_edit_cb

        def _other_open(datas):
            # a grouped message still carrying another field's editval button has an unanswered part
            mine = parse_edit_cb(data, "editval")["field"] if data.startswith("editval:") else None
            return any(d.startswith("editval:") and parse_edit_cb(d, "editval")["field"] != mine
                       for d in datas)
        if channel in SOURCE_LABELS:
            options = _question_options(uid, channel, mid)
            if _other_open([o.get("data") or "" for o in options]):
                return
            n = next((o.get("n") for o in options if o.get("data") == data), None)
            if n is None:
                return
            button = InlineKeyboardButton(f"Đã xử lý bên {SOURCE_LABELS[channel]}",
                                          callback_data=f"{HANDLED_PREFIX}{_CHANNEL_CODES[channel]}:{n}")
            with relay_as("handled"):
                await ctx.bot.edit_message_reply_markup(
                    chat_id, mid, reply_markup=InlineKeyboardMarkup([[button]]))
            return
        if not field:
            return
        label = None
        markup = getattr(q.message, "reply_markup", None)
        if _other_open([b.callback_data or "" for row in getattr(markup, "inline_keyboard", None) or []
                        for b in row]):
            return
        for row in getattr(markup, "inline_keyboard", None) or []:
            for b in row:
                if b.callback_data == data:
                    label = b.text
        if label is None:
            active = bridge_db.channel_for_message(uid, mid) or bridge_db.active_channel(uid)
            label = next((o.get("label") for o in _question_options(uid, active, mid)
                          if o.get("data") == data), None)
        if label is None:
            return
        from db import listing_rules
        await ctx.bot.edit_message_text(
            f"✓ {listing_rules.listing_field_label(field)}: {str(label).strip()}",
            chat_id=chat_id, message_id=mid, reply_markup=None)
    except Exception:
        log.warning("settle_question failed", exc_info=True)


_BRIDGE_CANCEL = re.compile(r"\s*/huy\s*", re.IGNORECASE)   # CHANNELQ
_BRIDGE_SUPPORT = re.compile(r"\s*/(hotro|baoloi)\s*", re.IGNORECASE)   # HOTRO 3.4: cầu trả S13, không mở phiếu
_NOT_AN_ANSWER = ("bdone:", "noop:", "choice_lock:")


def close_answered_elsewhere(q) -> int:
    """CHANNELQ (bridge spec 23/11 + BRIDGEREPLY R2: whichever side answers first closes the
    other). A tap that answered a question/card the bridge also sent closes that message's
    open Zalo/WhatsApp rows, so a number typed there later cannot answer it a second time.
    A grouped question keeps its rows while another field of it is still unanswered."""
    try:
        data = str(getattr(q, "data", "") or "")
        message = getattr(q, "message", None)
        if not data or message is None or data.startswith(_NOT_AN_ANSWER) or ":pg:" in data:
            return 0
        uid = q.from_user.id
        mid = message.message_id
        datas = bridge_db.open_option_datas(uid, mid)
        if data not in datas:
            return 0
        if data.startswith("editval:"):
            from listings.feat_listings import parse_edit_cb
            mine = parse_edit_cb(data, "editval")["field"]
            if any(d.startswith("editval:") and parse_edit_cb(d, "editval")["field"] != mine
                   for d in datas):
                return 0
        return bridge_db.mark_relay_answered(uid, mid)
    except Exception:
        log.debug("close_answered_elsewhere failed", exc_info=True)
        return 0


async def handled_tap_cb(update, ctx):
    """Tap on "Đã xử lý bên <kênh>": say where it was handled and link the mini app. Changes nothing."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    try:
        _, code, n = q.data.split(":")
        channel = {v: k for k, v in _CHANNEL_CODES.items()}[code]
        option = next(o for o in _question_options(uid, channel, q.message.message_id)
                      if str(o.get("n")) == n)
    except (ValueError, KeyError, StopIteration):
        return
    data = option.get("data") or ""
    if data.startswith("cfm:save:"):
        lid = data.split(":", 2)[2]
    else:
        from listings.feat_listings import parse_edit_cb
        lid = parse_edit_cb(data, "editval").get("lid")
    listing = db.get_listing(lid) if lid else None
    text = f"Tin này đã được xử lý bên {SOURCE_LABELS[channel]}."
    if listing and listing.get("broker_id") == uid:
        raw = lid.split(":", 1)[1]
        start = (f"cx_d_{raw}" if listing.get("status") in ("draft", "pending_info") else f"l_{raw}")
        link = bridge_save.mini_app_link(start)
        text += (f" Muốn sửa gì thì vào mini app: {link}" if link
                 else " Muốn sửa gì thì vào mini app TrueNest.")
    text += f"\nĐã chọn: {str(option.get('label') or '').strip()}"
    await ctx.bot.send_message(q.message.chat.id, text)


def _bridge_question_text(broker_id, channel, tg_message_id):
    """FIX4 (29/11): the visible words of the question a bridge answer is for.

    The fake Telegram message of a bridge answer used to say "bridge callback" / "bridge question"; handlers
    that keep the old text when they mark a choice (q.message.text + "Đã chọn: ...") copied it into the
    message, and the bridge sent that edit to Zalo / WhatsApp.  Now it is the question as relayed (without
    the "Gõ số để chọn:" block), or "" when the question is not found."""
    try:
        row = bridge_db.latest_version(broker_id, channel, tg_message_id) if tg_message_id else None
    except Exception:
        log.debug("bridge question lookup failed", exc_info=True)
        row = None
    text = str((row or {}).get("text") or "")
    from intake.bridge_relay import NUMBER_HEADS
    cut = max(text.find(h) for h in NUMBER_HEADS.values())
    if cut >= 0:
        text = text[:cut]
    return text.strip()


async def handle_bridge_answer(ctx, payload):
    """Put a bridge answer through the same per-user application update queue."""
    broker_id = payload.get("broker_id")
    channel = payload.get("channel")
    kind = payload.get("kind")
    if (not broker_id or channel not in SOURCE_LABELS
            or kind not in {"callback", "text"}):
        log.info("bridge answer dropped: payload %r", payload)
        return
    if await _group_gate_stop(ctx, broker_id, channel):
        return
    if not bridge_links.relay_enabled(channel):
        return await _bridge_off(ctx, broker_id, channel)     # ADMINSETTINGS: the owner switched this bridge off
    now = int(time.time())
    question = _bridge_question_text(broker_id, channel, payload.get("tg_message_id"))
    if kind == "callback":
        raw = {"update_id": next(_update_ids), "callback_query": {
            "id": f"bridge:{channel}:{next(_update_ids)}",
            "from": _user(broker_id), "chat_instance": "bridge",
            "data": payload.get("data") or "",
            "message": {"message_id": int(payload.get("tg_message_id") or 0),
                        "date": now,
                        "chat": {"id": broker_id, "type": "private"},
                        "text": question}}}
    else:
        message_id = next(_update_ids)
        raw = {"update_id": next(_update_ids), "message": {
            "message_id": message_id, "date": now,
            "chat": {"id": broker_id, "type": "private"},
            "from": _user(broker_id), "text": payload.get("text") or ""}}
        support_cmd = _BRIDGE_SUPPORT.fullmatch(raw["message"]["text"])
        if support_cmd:
            name = "/" + support_cmd.group(1).lower()
            raw["message"]["text"] = name
            raw["message"]["entities"] = [{"type": "bot_command", "offset": 0, "length": len(name)}]
        elif _BRIDGE_CANCEL.fullmatch(raw["message"]["text"]):
            # CHANNELQ (Khanh 27/11 "lệnh vào từ kênh nào thì hủy kênh đó"): "/huy" typed on
            # Zalo / WhatsApp is the /huy command (same handler, same words), run in that
            # channel only. Without the entity it was read as a card correction.
            raw["message"]["text"] = "/huy"
            raw["message"]["entities"] = [{"type": "bot_command", "offset": 0, "length": 4}]
        reply_mid = payload.get("tg_message_id")
        if reply_mid is not None:
            raw["message"]["reply_to_message"] = {
                "message_id": int(reply_mid), "date": now,
                "chat": {"id": broker_id, "type": "private"},
                "from": {"id": 1, "is_bot": True, "first_name": "Bot"},
                "text": question}
    src_ref = payload.get("src_ref")
    if src_ref not in (None, ""):
        bridge_db.add_source(broker_id, channel,
                             raw.get("message", {}).get("message_id"), src_ref)
    from core import confirm_channel
    confirm_channel.note_update(raw.get("update_id"), channel)   # CHANNELQ: typed on this channel
    await ctx.application.update_queue.put(Update.de_json(raw, ctx.bot))


PASTE_EXPIRY_HOURS = (7, 21)   # F18: Vietnam-time window for the own messages (never at night)


async def paste_expiry_job(ctx, now=None):
    """FLOWFIX-D F18 (Khanh 29/11): text-only kept posts (5 days): one own reminder on day 4, and one sentence with
    a summary of each post when it expires, sent BEFORE the post is deleted.  Independent of notify_digest."""
    from db import paste_drafts
    from db.brokers import broker_pronoun
    from db import settings as _settings
    window = (int(_settings.get("DRAFT_REMIND_START")), int(_settings.get("DRAFT_REMIND_END")))
    if not paste_drafts.expiry_window_open(window, now):
        return
    found = paste_drafts.expiry_notice_candidates(now)
    for kind in ("soon", "expired"):
        by_broker = {}
        for row in found[kind]:
            by_broker.setdefault(row["broker_id"], []).append(row)
        for broker_id, rows in by_broker.items():
            try:
                await ctx.bot.send_message(broker_id, paste_drafts.expiry_text(kind, broker_pronoun(broker_id), rows))
            except Exception:
                log.exception("paste expiry %s notice failed broker=%s", kind, broker_id)
                continue
            ids = [r["id"] for r in rows]
            if kind == "soon":
                paste_drafts.mark_expiry_soon_told(ids, now)
            else:
                paste_drafts.mark_expiry_told(broker_id, ids)
    await send_tier_notices(ctx, now)


async def send_tier_notices(ctx, now=None):
    """Send due C1/C2 messages independently and mark only successful deliveries."""
    from db import bridge_tier
    for notice in bridge_tier.due_notices(now):
        try:
            await ctx.bot.send_message(
                notice["broker_id"], notice["text_vi"], reply_markup=bridge_tier_keyboard()
            )
        except Exception:
            log.exception("bridge tier %s notice failed broker=%s", notice["kind"], notice["broker_id"])
            continue
        bridge_tier.mark_notice(notice["broker_id"], notice["kind"], now)


async def text_wait_review_job(ctx):
    """Move bridge text-only posts older than ten minutes to review, once."""
    now = time.time()
    from db import paste_drafts
    from db.core import connect
    from contextlib import closing
    with closing(connect()) as conn:
        brokers = [r[0] for r in conn.execute(
            "SELECT DISTINCT broker_id FROM paste_drafts WHERE forward_source IN ('Zalo','WhatsApp')"
            " AND raw_text<>'' AND photo_file_ids IN ('','[]') AND created_at<=?",
            (now - 600,)).fetchall()]
    for broker_id in brokers:
        for row in paste_drafts.list_paste_drafts(broker_id, now=now):
            if (row.get("forward_source") not in ("Zalo", "WhatsApp")
                    or not (row.get("raw_text") or "").strip()
                    or row.get("photo_file_ids")
                    or now - float(row.get("created_at") or now) <= 600):
                continue
            if (not bridge_db.text_wait_sent(row["id"], broker_id)
                    or bridge_db.review_told(row["id"], broker_id)):
                continue
            try:
                from db.brokers import broker_pronoun
                from intake import feat_intake, review_queue
                with relay_as("review_sent"):
                    pn = broker_pronoun(broker_id)
                    # BRIDGETEXT C1 (03/12): one waiting post -> yes/no ask; 2+ -> numbered "which post" ask.
                    waiting = len(feat_intake.bridge_waiting_posts(
                        broker_id, review_queue.channel_of_source(row.get("forward_source")),
                        now=now))
                    if waiting <= 1:
                        # BRIDGETEXT C1 (Khanh 03/12): the late-photo ask is real here (feat_intake
                        # bridge join: exactly one waiting post -> "Ghép N ảnh này vào bài…?").
                        text = (f"Bài này đã 10 phút chưa có ảnh, em vẫn giữ 5 ngày. {pn.capitalize()} gửi "
                                f"ảnh sau, em sẽ hỏi có ghép vào bài này không.")
                    else:
                        text = (f"Đã 10 phút chưa có ảnh, em vẫn giữ bài 5 ngày. {pn.capitalize()} đang có "
                                f"{waiting} bài chờ ảnh nên ảnh gửi sau em chưa biết thuộc bài nào; em sẽ "
                                f"hỏi {pn} ghép vào bài nào.")
                    await ctx.bot.send_message(
                        broker_id,
                        text,
                        reply_to_message_id=row.get("reply_to_message_id"))
                bridge_db.mark_review_told(row["id"], broker_id, now=now)
            except Exception:
                log.exception("bridge text-wait review send failed broker=%s", broker_id)
