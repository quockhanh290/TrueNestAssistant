"""Telegram transport for renter leads and the public board."""
import asyncio
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

import config
import renter_post
from db import renter_scan, send_queue
from utils import webapp_url


log = logging.getLogger(__name__)
_board_skip_logged = set()


def _off_button():
    return InlineKeyboardButton("🔕 Tắt thông báo loại này",
                                callback_data="notify:off:notify_match")


def _board_markup(request_id):
    username = (getattr(config, "BOT_USERNAME", "") or "").lstrip("@")
    if not request_id or not username:
        return None
    tail = request_id[3:] if request_id.startswith("mr:") else request_id
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        "Xem yêu cầu", url=f"https://t.me/{username}?startapp=x_{tail}")]])


async def send_tick(ctx):
    async def sender(chat_id, payload):
        rows = []
        if not payload.get("limited"):
            rows.append([InlineKeyboardButton(
                "📱 Gửi đề xuất",
                web_app=WebAppInfo(url=webapp_url("/xbroker/" + payload["request_id"])))])
        rows.append([_off_button()])
        await ctx.bot.send_message(chat_id=chat_id, text=payload.get("text", ""),
                                   reply_markup=InlineKeyboardMarkup(rows))

    return await send_queue.send_due(sender)


async def _post_board(ctx, row, channel_id):
    request_id = row.get("match_request_id")
    markup = _board_markup(request_id)
    if markup is None:
        return
    sent = await ctx.bot.send_message(chat_id=channel_id,
                                      text=renter_post.mask_contacts(row["board_text"]),
                                      reply_markup=markup)
    renter_scan.mark_board_posted(row["id"], sent.message_id, row["board_text"])


async def dispatch_tick(ctx):
    result = await asyncio.to_thread(renter_scan.dispatch_once)
    channel_id = getattr(config, "BOARD_CHANNEL_ID", "")
    for row in result.get("board_posts", []):
        if not channel_id:
            if row["id"] not in _board_skip_logged:
                log.info("BOARD_CHANNEL_ID chưa cấu hình; bỏ qua yêu cầu %s", row["id"])
                _board_skip_logged.add(row["id"])
            continue
        try:
            await _post_board(ctx, row, channel_id)
        except Exception as exc:
            log.warning("board post failed for %s: %s", row["id"], exc)
    if channel_id:
        for row in result.get("board_edits", []):
            try:
                await ctx.bot.edit_message_text(
                    chat_id=channel_id, message_id=row["board_message_id"], text=row["board_text"],
                    reply_markup=_board_markup(row.get("match_request_id")))
                renter_scan.mark_board_synced(row["id"], row["board_text"])
            except Exception as exc:
                log.warning("board request edit failed for %s: %s", row["id"], exc)
        for row in result.get("board_closures", []):
            try:
                await ctx.bot.edit_message_text(
                    chat_id=channel_id, message_id=row["board_message_id"],
                    text=row["board_text"] + "\n\n🔒 Yêu cầu đã đóng")
                renter_scan.mark_board_closed(row["id"])
            except Exception as exc:
                log.warning("board closing edit failed for %s: %s", row["id"], exc)
    return result
