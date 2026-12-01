"""FEEBLOCK (Khanh 01/12/2026): the link to the /v3/terms screen for bot buttons. Never imports telegram or webapp."""
from __future__ import annotations

from core import config


def terms_url():
    return (config.WEBAPP_URL or "").rstrip("/") + "/v3/terms"


def terms_button_dict(label="Xem điều khoản"):
    return {"text": label, "web_app": {"url": terms_url()}}


def terms_markup(label="Xem điều khoản"):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, web_app=WebAppInfo(url=terms_url()))]])
