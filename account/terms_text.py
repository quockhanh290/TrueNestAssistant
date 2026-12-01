"""FEEBLOCK (Khanh 01/12/2026): the link to the /v3/terms screen for bot buttons. Never imports telegram or webapp."""
from __future__ import annotations

from core import config


def terms_url():
    return (config.WEBAPP_URL or "").rstrip("/") + "/v3/terms"


def terms_link_url(bot_username=None):
    """https://t.me/<bot>?startapp=terms. A group reply cannot carry a web_app button (Telegram refuses it), so groups
    get this plain url button. The username is BOT_USERNAME, else the running bot's own (ctx.bot.username, cached by
    PTB after initialize), so the button exists even when the variable is not set. None only when neither is known."""
    username = (getattr(config, "BOT_USERNAME", "") or bot_username or "").strip().lstrip("@").strip()
    return f"https://t.me/{username}?startapp=terms" if username else None


def terms_link_markup(label="Xem điều khoản", bot_username=None):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    url = terms_link_url(bot_username)
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, url=url)]]) if url else None


def terms_button_dict(label="Xem điều khoản"):
    return {"text": label, "web_app": {"url": terms_url()}}


def terms_markup(label="Xem điều khoản"):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, web_app=WebAppInfo(url=terms_url()))]])
