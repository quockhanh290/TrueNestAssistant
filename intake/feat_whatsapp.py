"""Telegram commands for linking a broker's WhatsApp number to their Telegram.

Flow:
  1. Broker sends /linkwhatsapp on Telegram -> gets a one-time code (15 min expiry).
  2. Broker sends the code as a WhatsApp DM to our receiver number.
  3. The WhatsApp bridge validates the code and stores phone -> telegram_id.

Because a WhatsApp sender id IS the phone number, the bridge can also
auto-recognize senders whose phone is already registered — but v1 always
requires the pairing code for the first link (no accidental linking).
"""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from core.utils import get_pronoun

from db import bridge_links as bl
from intake.feat_zalo import _send_to_line


def wa_bridge_configured() -> bool:
    """True when this bot shares its DB with a WhatsApp bridge: the bridge's
    non-secret WA_PHONE_NUMBER_ID is in the bot's environment (staging/prod
    read the same /etc/truenest/<env>.env as truenest-wa@<env>)."""
    return bl.wa_enabled()


async def cmd_linkwhatsapp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    pn = get_pronoun(user.id)
    if not wa_bridge_configured():
        # A bot with no WhatsApp bridge on its DB (e.g. the Windows bot) would
        # hand out codes no bridge can ever redeem (WATEST 27/11).
        await update.message.reply_text(
            f"Bot này chưa bật cầu WhatsApp nên chưa liên kết được, {pn} thông cảm nhé.")
        return
    # Same function as the mini app (Cài đặt › Nối Zalo / WhatsApp).
    r = bl.issue_code(user.id, "whatsapp")
    await update.message.reply_text(
        "🔗 <b>Liên kết WhatsApp</b>\n\n"
        f"Mã của {pn}: <code>{r['code']}</code>\n"
        f"Hiệu lực {r['ttl_min']} phút, dùng 1 lần.\n\n"
        + _send_to_line("WhatsApp", bl.receiver_contact("whatsapp"), "số") +
        f"từ đó tin {pn} forward trên WhatsApp sẽ tự về Telegram này.",
        parse_mode="HTML",
        # BWFIX C: số nhận tin có trong cấu hình thì một chạm mở WhatsApp, mã điền sẵn.
        reply_markup=(InlineKeyboardMarkup([[InlineKeyboardButton("Mở WhatsApp gửi mã", url=link)]])
                      if (link := bl.wa_me_link(r["code"])) else None),
    )


async def cmd_unlinkwhatsapp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Same function as the mini app's "Huỷ nối" (bot = web, Khanh 27/11).
    if bl.unlink(update.effective_user.id, "whatsapp"):
        text = "Đã hủy liên kết WhatsApp. Tin forward trên WhatsApp sẽ không về Telegram này nữa."
    else:
        text = "Telegram này chưa liên kết WhatsApp nào."
    await update.message.reply_text(text)
