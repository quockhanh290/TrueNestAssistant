"""Broker controls and retention job for public share links."""
import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from tgkit.keyboard_policy import cap_rows, with_app_hint
from core.utils import webapp_url, get_pronoun
from telegram.ext import ContextTypes

from db import share as share_db
import db.send_rules as send_rules
from db import vntime


async def cmd_shares(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    pages = send_rules.share_list(uid)
    if not pages:
        await update.message.reply_text("Chưa có trang giới thiệu căn nào.")
        return
    lines, buttons = [], []
    for number, item in enumerate(pages[:5], start=1):
        page = item["page"]
        label = page.get("title") or page["token"][:8]
        if item["cancelled"]:
            label += " (đã hủy)"
        elif item["expired"]:
            label += " (đã hết hạn)"
        label += f" — {item['views']} lượt xem, {item['bookings']} lượt đặt"
        # BTNFIT: the message lists every link in full; the button only says
        # which one ("Hủy 2"), so a long title is never cut.
        lines.append(f"{number}. {label}")
        buttons.append(InlineKeyboardButton(
            f"Hủy link {number}", callback_data=f"share:cancel:{page['token']}"))
    rows = [buttons[i:i + 3] for i in range(0, len(buttons), 3)]
    rows = with_app_hint(rows, webapp_url("/shares"), force=True)
    text = "Các link đã chia sẻ:" + "\n\n" + "\n".join(lines)
    if len(pages) > 5:
        text += f"\n… và {len(pages) - 5} link nữa, xem trong app."
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(rows))


async def share_cancel_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    token = (q.data or "").split(":", 2)[-1]
    await q.edit_message_text(
        "Hủy link này? Người mở link sẽ chỉ thấy thông báo trung tính.",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("Xác nhận hủy", callback_data=f"share:confirm:{token}"),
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
    await q.edit_message_text("Đã hủy link. Người mở link sẽ thấy thông báo trung tính.")


async def purge_expired_share_bookings_job(ctx):
    share_db.purge_expired_share_bookings()


def retention_job_time():
    """03:15 wall time in Vietnam, independent of the host timezone."""
    return datetime.time(hour=3, minute=15, tzinfo=vntime.VN_TZ)
