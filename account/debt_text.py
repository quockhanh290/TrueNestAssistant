"""DEBTGATE (Khanh 01/12/2026): the sentences and the pay link of the publish gate, one copy for bot and web.

Never imports telegram or webapp (admin_billing and the web api both use it). Text numbers C1, C15, C16, C18
are those of docs/design/debtgate-spec-2026-12-01.md."""
from __future__ import annotations

from core import config
from db.brokers import broker_pronoun


def _vnd(amount):
    return f"{int(amount):,}".replace(",", ".") + " ₫"


def _pn(broker_id):
    try:
        return broker_pronoun(broker_id)
    except Exception:
        return broker_pronoun(None)


def pay_url():
    """The /v3/pay Mini App screen (the debt screen exists only in v3)."""
    return (config.WEBAPP_URL or "").rstrip("/") + "/v3/pay"


def pay_button_dict(label="Đã thanh toán"):
    """A Telegram JSON inline button that opens the pay screen (usable in payloads queued to the outbox)."""
    return {"text": label, "web_app": {"url": pay_url()}}


def pay_markup_dict(label="Đã thanh toán"):
    return {"inline_keyboard": [[pay_button_dict(label)]]}


def pay_markup(_broker_id=None, label="Đã thanh toán"):
    """The same button as a python-telegram-bot InlineKeyboardMarkup (bot handlers)."""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, web_app=WebAppInfo(url=pay_url()))]])


def _grace():
    from db.deals import debt_grace_days
    return debt_grace_days()


def _cap(word):
    return word[:1].upper() + word[1:]


def c1_text(broker_id, debt):
    """C1: the message that replaces the draft card when a broker with overdue fees presses Luu."""
    pn = _cap(_pn(broker_id))
    return (f"Em chưa đăng tin này được.\n"
            f"{pn} còn {debt['count']} khoản phí quá {_grace()} ngày, tổng {_vnd(debt['total_vnd'])} "
            f"(khoản cũ nhất quá hạn {debt['oldest_overdue_days']} ngày).\n"
            f"Tin em đang giữ ở nháp. Thanh toán xong, em đăng tiếp tin này.")


def approved_text(broker_id):
    """C15."""
    pn = _pn(broker_id)
    return (f"Bill đã được duyệt. Cảm ơn {pn}.\n"
            f"Em hiện lại tin đang chờ. {_cap(pn)} kiểm tra rồi bấm Lưu để đăng.")


def rejected_text(broker_id):
    """C16 (the admin gives no reason in this version)."""
    pn = _pn(broker_id)
    return (f"Bill chưa được duyệt. Tin vẫn giữ ở nháp. "
            f"{_cap(pn)} bấm «Đã thanh toán» gửi lại ảnh bill khác để em đăng tiếp.")


def reminder_text(broker_id, debt):
    """C18 (the debt reminder an admin sends)."""
    pn = _cap(_pn(broker_id))
    return (f"Nhắc phí chưa thanh toán.\n"
            f"{pn} còn {debt['count']} khoản quá hạn, tổng {_vnd(debt['total_vnd'])} "
            f"(cũ nhất quá {debt['oldest_overdue_days']} ngày). "
            f"Từ lúc này tin mới sẽ được giữ ở nháp cho tới khi thanh toán.")
