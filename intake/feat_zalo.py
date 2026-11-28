"""Telegram commands for linking a broker's Zalo account to their Telegram.

Flow:
  1. Broker sends /linkzalo on Telegram -> gets a one-time code (15 min expiry).
  2. Broker sends the code as a Zalo DM to our receiver account.
  3. The Zalo bridge validates the code and stores zalo_id -> telegram_id.
"""
import html

from telegram import Update
from telegram.ext import ContextTypes

from core.utils import get_pronoun

from db import bridge_links as bl


def _send_to_line(channel, contact, kind):
    """BWFIX C: nói rõ gửi mã tới số/tài khoản nào khi cấu hình có (BRIDGE_*_CONTACT)."""
    if contact:
        return (f"Gửi mã này qua {channel} cho {kind} nhận tin của TrueNest: "
                f"<b>{html.escape(contact)}</b>, ")
    return f"Gửi mã này qua {channel} cho {kind} nhận tin của TrueNest, "


async def cmd_linkzalo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    pn = get_pronoun(user.id)
    # Same function as the mini app (Cài đặt › Nối Zalo / WhatsApp): a code
    # issued on either surface replaces the other's unused one.
    r = bl.issue_code(user.id, "zalo")
    await update.message.reply_text(
        "🔗 <b>Liên kết Zalo</b>\n\n"
        f"Mã của {pn}: <code>{r['code']}</code>\n"
        f"Hiệu lực {r['ttl_min']} phút, dùng 1 lần.\n\n"
        + _send_to_line("Zalo", bl.receiver_contact("zalo"), "tài khoản") +
        f"từ đó tin {pn} forward trên Zalo sẽ tự về Telegram này.",
        parse_mode="HTML",
    )


async def cmd_unlinkzalo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Same function as the mini app's "Huỷ nối" (bot = web, Khanh 27/11).
    if bl.unlink(update.effective_user.id, "zalo"):
        text = "Đã hủy liên kết Zalo. Tin forward trên Zalo sẽ không về Telegram này nữa."
    else:
        text = "Telegram này chưa liên kết Zalo nào."
    await update.message.reply_text(text)
