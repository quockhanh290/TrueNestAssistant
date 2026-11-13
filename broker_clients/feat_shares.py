"""Broker controls and retention job for public share links."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from keyboard_policy import cap_rows
from utils import webapp_url, get_pronoun
from telegram.ext import ContextTypes

from db import share as share_db
import db.send_rules as send_rules
from db import vntime


async def cmd_shares(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    pages = send_rules.share_list(uid)
    if not pages:
        await update.message.reply_text("Chưa có trang chia sẻ nào.")
        return
    rows = []
    for item in pages[:20]:
        page = item["page"]
        label = page.get("title") or page["token"][:8]
        if item["cancelled"]:
            label += " (đã huỷ)"
        elif item["expired"]:
            label += " (đã hết hạn)"
        label += f" — {item['views']} lượt xem, {item['bookings']} lượt đặt"
        rows.append([InlineKeyboardButton(
            f"Huỷ link: {label[:42]}", callback_data=f"share:cancel:{page['token']}")])
    if len(pages) + 1 > 6:
        rows = cap_rows(rows, more_url=webapp_url("/shares"), keep_tail=1)
    await update.message.reply_text("Các link đã chia sẻ:", reply_markup=InlineKeyboardMarkup(rows))


async def share_cancel_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    token = (q.data or "").split(":", 2)[-1]
    await q.edit_message_text(
        "Huỷ link này? Người mở link sẽ chỉ thấy thông báo trung tính.",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("Xác nhận huỷ", callback_data=f"share:confirm:{token}"),
            InlineKeyboardButton("Giữ link", callback_data="menu:back"),
        ]]),
    )


async def share_confirm_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    token = (q.data or "").split(":", 2)[-1]
    if not send_rules.cancel_share(q.from_user.id, token):
        await q.edit_message_text(f"Link không còn hiệu lực hoặc không thuộc về {get_pronoun(q.from_user.id)}.")
        return
    await q.edit_message_text("Đã huỷ link. Người mở link sẽ thấy thông báo trung tính.")


async def purge_expired_share_bookings_job(ctx):
    share_db.purge_expired_share_bookings()


def retention_job_time():
    """03:15 wall time in Vietnam, independent of the host timezone."""
    return datetime.time(hour=3, minute=15, tzinfo=vntime.VN_TZ)
