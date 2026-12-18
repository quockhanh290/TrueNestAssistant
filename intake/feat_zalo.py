"""Telegram commands for linking a broker's Zalo account to their Telegram.

Flow:
  1. Broker sends /linkzalo on Telegram -> gets a one-time code (15 min expiry).
  2. Broker sends the code as a Zalo DM to our receiver account.
  3. The Zalo bridge validates the code and stores zalo_id -> telegram_id.
"""
from telegram import Update
from telegram.ext import ContextTypes

from db import bridge_links as bl


async def cmd_linkzalo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    from db import bridge_tier
    refusal = bridge_tier.bridge_refusal(user.id)
    if refusal is not None:
        from intake.feat_bridge import bridge_tier_keyboard
        await update.message.reply_text(
            refusal["text_vi"],
            reply_markup=bridge_tier_keyboard(trial_available=refusal["trial_available"]),
        )
        return
    # Same function as the mini app (Cài đặt › Nối Zalo / WhatsApp): a code
    # issued on either surface replaces the other's unused one.
    r = bl.issue_code(user.id, "zalo")
    # LINKQR: có số Zalo hợp lệ thì ảnh QR + nút Mở Zalo + số dễ chép; chưa có thì câu cũ.
    from intake.feat_bridge_link import reply_link
    await reply_link(update.message, user.id, "zalo", r["code"], r["ttl_min"])


async def cmd_unlinkzalo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Same function as the mini app's "Huỷ nối" (bot = web, Khanh 27/11).
    if bl.unlink(update.effective_user.id, "zalo"):
        text = "Đã hủy liên kết Zalo. Tin chuyển tiếp trên Zalo sẽ không về Telegram này nữa."
    else:
        text = "Tài khoản Telegram này chưa liên kết với tài khoản Zalo nào."
    await update.message.reply_text(text)
