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
import logging
import os
import shutil
import time

from telegram import InputMediaPhoto, Update

import bridge_save
from db import bridge as bridge_db
from intake.bridge_relay import suppress_relay

log = logging.getLogger(__name__)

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
    bot = ctx.bot
    updates = []
    text_in_caption = bool(photos) and len(text) <= CAPTION_MAX
    await bot.send_message(chat_id=broker_id,
                           text=f"📥 Tin chuyển từ {label} — em đọc như tin forward nhé:")
    if text and not text_in_caption:
        sent = await bot.send_message(chat_id=broker_id, text=text)
        updates.append(_message(broker_id, sent, label, text=text))
    for start in range(0, len(photos), ALBUM_MAX):
        chunk = photos[start:start + ALBUM_MAX]
        caption = text if (text_in_caption and start == 0) else None
        if len(chunk) == 1:
            with open(chunk[0], "rb") as fh:
                sent = [await bot.send_photo(chat_id=broker_id, photo=fh,
                                             caption=caption)]
        else:
            handles = [open(p, "rb") for p in chunk]
            try:
                media = [InputMediaPhoto(h, caption=caption if i == 0 else None)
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
    return updates


async def handle_bridge_forward(ctx, payload):
    """One post from a bridge -> the bot's normal forwarded-post intake."""
    broker_id = payload.get("broker_id")
    source = payload.get("source")
    text = (payload.get("text") or "").strip()
    photos = list(payload.get("photos") or [])
    label = SOURCE_LABELS.get(source)
    try:
        if not broker_id or not label or not (text or photos):
            log.info("bridge forward dropped: payload %r", payload)
            return
        bridge_db.open_session(broker_id, source)
        with suppress_relay():
            updates = await _post_original(ctx, broker_id, text, photos, label)
        # Same door as polled updates: the update queue, so the per-broker
        # ordering lock (core.concurrency) applies exactly as for a forward.
        queue = ctx.application.update_queue
        for data in updates:
            await queue.put(Update.de_json(data, ctx.bot))
        log.info("bridge forward (%s) broker=%s fed %d updates",
                 source, broker_id, len(updates))
    finally:
        spool = os.path.abspath(payload.get("spool") or "")
        root = os.path.abspath(bridge_save.spool_root())
        if payload.get("spool") and os.path.dirname(spool) == root:
            shutil.rmtree(spool, ignore_errors=True)


async def handle_bridge_answer(ctx, payload):
    """Put a bridge answer through the same per-user application update queue."""
    broker_id = payload.get("broker_id")
    channel = payload.get("channel")
    kind = payload.get("kind")
    if (not broker_id or channel not in SOURCE_LABELS
            or kind not in {"callback", "text"}):
        log.info("bridge answer dropped: payload %r", payload)
        return
    now = int(time.time())
    if kind == "callback":
        raw = {"update_id": next(_update_ids), "callback_query": {
            "id": f"bridge:{channel}:{next(_update_ids)}",
            "from": _user(broker_id), "chat_instance": "bridge",
            "data": payload.get("data") or "",
            "message": {"message_id": int(payload.get("tg_message_id") or 0),
                        "date": now,
                        "chat": {"id": broker_id, "type": "private"},
                        "text": "bridge callback"}}}
    else:
        raw = {"update_id": next(_update_ids), "message": {
            "message_id": next(_update_ids), "date": now,
            "chat": {"id": broker_id, "type": "private"},
            "from": _user(broker_id), "text": payload.get("text") or ""}}
    await ctx.application.update_queue.put(Update.de_json(raw, ctx.bot))
