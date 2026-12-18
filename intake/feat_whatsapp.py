"""Telegram commands for linking a broker's WhatsApp number to their Telegram.

Flow:
  1. Broker sends /linkwhatsapp on Telegram -> gets a one-time code (15 min expiry).
  2. Broker sends the code as a WhatsApp DM to our receiver number.
  3. The WhatsApp bridge validates the code and stores phone -> telegram_id.

Because a WhatsApp sender id IS the phone number, the bridge can also
auto-recognize senders whose phone is already registered — but v1 always
requires the pairing code for the first link (no accidental linking).
"""
from telegram import Update
from telegram.ext import ContextTypes

from core.utils import get_pronoun

from db import bridge_links as bl


def wa_bridge_configured() -> bool:
    """True when this bot shares its DB with a WhatsApp bridge: the bridge's
    non-secret WA_PHONE_NUMBER_ID is in the bot's environment (staging/prod
    read the same /etc/truenest/<env>.env as truenest-wa@<env>)."""
    return bl.wa_enabled()


async def cmd_linkwhatsapp(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
    pn = get_pronoun(user.id)
    if not wa_bridge_configured():
        # A bot with no WhatsApp bridge on its DB (e.g. the Windows bot) would
        # hand out codes no bridge can ever redeem (WATEST 27/11).
        await update.message.reply_text(
            f"Tính năng kết nối WhatsApp chưa được bật cho bot này nên em chưa thể liên kết tài khoản của {pn}.")
        return
    # Same function as the mini app (Cài đặt › Nối Zalo / WhatsApp).
    r = bl.issue_code(user.id, "whatsapp")
    # BWFIX C + LINKQR: có số thì ảnh QR + nút "Mở WhatsApp gửi mã" (wa.me, mã điền sẵn); chưa có thì câu cũ.
    from intake.feat_bridge_link import reply_link
    await reply_link(update.message, user.id, "whatsapp", r["code"], r["ttl_min"])


async def cmd_unlinkwhatsapp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Same function as the mini app's "Huỷ nối" (bot = web, Khanh 27/11).
    if bl.unlink(update.effective_user.id, "whatsapp"):
        text = "Đã hủy liên kết WhatsApp. Tin chuyển tiếp trên WhatsApp sẽ không về Telegram này nữa."
    else:
        text = "Tài khoản Telegram này chưa liên kết với tài khoản WhatsApp nào."
    await update.message.reply_text(text)
