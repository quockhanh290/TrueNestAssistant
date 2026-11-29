"""LINKQR (Khanh 28/11): môi giới không phải tự tìm bot Zalo / WhatsApp.

Một chỗ dựng tin "Liên kết Zalo / WhatsApp" cho mọi đường của bot:
  - lệnh /linkzalo, /linkwhatsapp (intake.feat_zalo / intake.feat_whatsapp),
  - "Gửi lại link vào Telegram" từ mini app (outbox ntype bridge_link_send),
  - nhắc một lần sau 15 phút nếu mã chưa dùng (job bridge_link_remind).
Câu chữ, link và QR đều lấy từ db.bridge_links (link_texts / link_payload) và core.link_qr,
nên bot và màn /settings/bridges nói cùng một câu, mở cùng một link.
"""
from __future__ import annotations

import html
import logging
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import db
from db import bridge_links as bl

log = logging.getLogger(__name__)

NAME = {"zalo": "Zalo", "whatsapp": "WhatsApp"}


def _pn(telegram_id) -> str:
    from db.brokers import broker_pronoun
    try:
        return broker_pronoun(telegram_id)
    except Exception:
        return broker_pronoun()


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def _old_send_line(channel: str, contact: str) -> str:
    """Câu cũ (BWFIX C) khi chưa có số hợp lệ để dựng link: nêu số/tài khoản nếu cấu hình có."""
    kind = "tài khoản" if channel == "zalo" else "số"
    app = NAME[channel]
    if contact:
        return (f"Gửi mã này qua {app} cho {kind} nhận tin của TrueNest: "
                f"<b>{html.escape(contact)}</b>, ")
    return f"Gửi mã này qua {app} cho {kind} nhận tin của TrueNest, "


def build(channel: str, code: str, ttl_min: int, pn: str, intro: str = ""):
    """(caption HTML, reply_markup | None, qr PNG bytes | b"") cho một mã."""
    p = bl.link_payload(channel, code, with_qr=False, pn=pn)
    app = NAME[channel]
    head = (intro + "\n\n" if intro else "") + (
        f"🔗 <b>Liên kết {app}</b>\n\n"
        f"Mã của {pn}: <code>{html.escape(code)}</code>\n"
        f"Hiệu lực {int(ttl_min)} phút, dùng 1 lần.\n\n")
    if not p["open_url"]:
        return (head + _old_send_line(channel, p["contact"]) +
                f"từ đó tin {pn} chuyển tiếp trên {app} sẽ tự về Telegram này."), None, b""
    steps = p["texts"]["steps"]
    text = (head + "\n".join(f"{i}. {html.escape(s)}" for i, s in enumerate(steps, 1)) +
            f"\n\nKhông mở được? {p['texts']['contact_label']}: <code>{html.escape(p['contact_copy'])}</code>"
            f" (chạm để sao chép), hoặc quét mã QR bằng điện thoại.")
    kb = InlineKeyboardMarkup([[InlineKeyboardButton(p["texts"]["button"], url=p["open_url"])]])
    try:
        from core.link_qr import qr_png
        png = qr_png(p["open_url"])
    except Exception as e:  # thiếu segno hay lỗi vẽ: vẫn gửi chữ + nút
        log.warning("link qr failed: %s", e)
        png = b""
    return text, kb, png


async def _deliver(send_photo, send_text, text, kb, png):
    if png and send_photo:
        try:
            await send_photo(photo=png, caption=text, parse_mode="HTML", reply_markup=kb)
            return
        except Exception as e:
            log.warning("link photo send failed, sending text: %s", e)
    await send_text(text, parse_mode="HTML", reply_markup=kb)


async def reply_link(message, telegram_id: int, channel: str, code: str, ttl_min: int):
    """Trả lời lệnh /linkzalo, /linkwhatsapp: ảnh QR + nút khi có link, chữ như cũ khi chưa có."""
    text, kb, png = build(channel, code, ttl_min, _pn(telegram_id))
    await _deliver(message.reply_photo if png else None, message.reply_text, text, kb, png)


async def send_link(bot, telegram_id: int, channel: str, code: str, ttl_min: int, intro: str = ""):
    text, kb, png = build(channel, code, ttl_min, _pn(telegram_id), intro)

    async def photo(**kw):
        await bot.send_photo(chat_id=telegram_id, **kw)

    async def plain(t, **kw):
        await bot.send_message(chat_id=telegram_id, text=t, **kw)
    await _deliver(photo, plain, text, kb, png)


async def send_from_outbox(ctx, payload: dict):
    """Outbox bridge_link_send (nút "Gửi lại link vào Telegram" trong mini app)."""
    tid, ch, code = payload.get("telegram_id"), payload.get("channel"), payload.get("code")
    if not tid or ch not in bl.CHANNELS or not code:
        return
    cur = bl.current_code(tid, ch)
    ttl = cur["ttl_min"] if cur and cur["code"] == code else 15
    await send_link(ctx.bot, int(tid), ch, code, ttl,
                    intro=f"Link liên kết {NAME[ch]} {_pn(tid)} vừa xin trong app:")


async def remind_job(ctx):
    """Mỗi phút: mã cấp đã 15 phút mà chưa dùng (chưa liên kết, chưa có mã mới hơn) -> nhắc MỘT lần.

    Mã cũ đã hết hạn lúc đó nên lời nhắc kèm mã mới (cấp với remind=False: không nhắc tiếp)."""
    for r in bl.due_reminders():
        tid, ch = int(r["telegram_id"]), r["channel"]
        if db.broker_quiet_until(tid, time.time()) > time.time():   # QUIETPRON: not claimed, so the next minute after quiet hours sends it
            continue
        if not bl.claim_reminder(tid, ch, r["code"]):
            continue
        try:
            fresh = bl.issue_code(tid, ch, remind=False)
            if not fresh["ok"]:
                continue
            await send_link(ctx.bot, tid, ch, fresh["code"], fresh["ttl_min"],
                            intro=f"⏰ {_cap(_pn(tid))} chưa liên kết {NAME[ch]} xong. Mã cũ đã hết hạn, đây là mã mới.")
        except Exception as e:
            log.warning("bridge link reminder to %s failed: %s", tid, e)
