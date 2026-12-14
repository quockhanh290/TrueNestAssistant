"""FLOWFIX-C: renter-bot job that sends the broker's answer to a /s/ renter (message layout + transport).

What to send, to whom, and whether it is still true live in db/share_guest.py (rules R24). This file lays out the
text from a client-text map keyed by event (R13: no broker text, no phone number, only the area), calls the
Telegram API and records the result with the renter queue's own retry policy (renter_notify.mark_sent/mark_failed)."""
import datetime as dt

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from db import share_guest
from db import vntime
from db.core import _now
from renter import renter_notify
from renter import renter_text

_T = {
    "en": {"moved": "The agent moved your viewing to {at}.",
           "area": "Area: {area}",
           "foot_confirmed": "See the latest status on your booking page.",
           "foot_moved": "If the new time does not suit you, you can cancel on your booking page.",
           "foot_declined": "You can choose another time on your booking page.",
           "foot_expired": "You can send a new request on your booking page.",
           "foot_cancelled": "You can send a new request on your booking page.",
           "button": "Open my booking"},
    "vi": {"moved": "Môi giới đã đổi lịch xem sang {at}.",
           "area": "Khu vực: {area}",
           "foot_confirmed": "Xem trạng thái mới nhất trên trang đặt lịch.",
           "foot_moved": "Nếu giờ mới không phù hợp, [[you]] có thể hủy lịch trên trang đặt lịch.",
           "foot_declined": "[[You]] có thể chọn giờ khác trên trang đặt lịch.",
           "foot_expired": "[[You]] có thể gửi yêu cầu mới trên trang đặt lịch.",
           "foot_cancelled": "[[You]] có thể gửi yêu cầu mới trên trang đặt lịch.",
           "button": "Mở lịch của tôi"},
    "ko": {"moved": "중개인이 방문 일정을 {at}(으)로 변경했습니다.",
           "area": "지역: {area}",
           "foot_confirmed": "예약 페이지에서 최신 상태를 확인하세요.",
           "foot_moved": "새 시간이 맞지 않으면 예약 페이지에서 일정을 취소할 수 있습니다.",
           "foot_declined": "예약 페이지에서 다른 시간을 선택할 수 있습니다.",
           "foot_expired": "예약 페이지에서 새 요청을 보낼 수 있습니다.",
           "foot_cancelled": "예약 페이지에서 새 요청을 보낼 수 있습니다.",
           "button": "내 예약 열기"},
    "zh": {"moved": "经纪人已将看房时间改为{at}。",
           "area": "区域：{area}",
           "foot_confirmed": "请在预约页面查看最新状态。",
           "foot_moved": "如果新的时间不合适，您可以在预约页面取消看房。",
           "foot_declined": "您可以在预约页面选择其他时间。",
           "foot_expired": "您可以在预约页面重新发送请求。",
           "foot_cancelled": "您可以在预约页面重新发送请求。",
           "button": "打开我的预约"},
    "ru": {"moved": "Агент перенёс просмотр на {at}.",
           "area": "Район: {area}",
           "foot_confirmed": "Актуальный статус смотрите на странице записи.",
           "foot_moved": "Если новое время не подходит, вы можете отменить запись на странице записи.",
           "foot_declined": "Вы можете выбрать другое время на странице записи.",
           "foot_expired": "Вы можете отправить новый запрос на странице записи.",
           "foot_cancelled": "Вы можете отправить новый запрос на странице записи.",
           "button": "Открыть мою запись"},
}
# FINAL345: the renter address word comes from the shared renter rule, never written into the copy.
_T["vi"] = {key: renter_text._renter_vi(value) for key, value in _T["vi"].items()}
_HEAD_KEY = {"confirmed": "r_bk_confirmed", "declined": "r_bk_declined", "expired": "r_bk_expired",
             "cancelled": "r_bk_cancelled"}   # webapp/share_text.py
# VIEWFIX 12/12: head of the notice for a request closed long after its deadline (Khanh approved the words 12/12);
# queued only while db.share.LATE_EXPIRE_NOTICE_APPROVED is True. The foot is foot_expired.
LATE_EXPIRED_HEAD = {
    "vi": "Yêu cầu xem nhà ngày {at} đã hết hạn vì môi giới chưa phản hồi.",
    "en": "Your viewing request for {at} has expired because the agent did not reply.",
    "ko": "{at} 방문 요청은 중개인이 응답하지 않아 만료되었습니다.",
    "zh": "您{at}的看房请求因经纪人未回复已过期。",
    "ru": "Ваш запрос на просмотр {at} истёк: агент не ответил.",
}


def _area(listing_id, lang):
    if not listing_id:
        return ""
    try:
        from db.listings import get_listing
        from webapp import share as web_share
        row = get_listing(listing_id)
        return str(web_share._facts(row, 1, lang).get("area_label") or "") if row else ""
    except Exception:            # an area line is a courtesy; its failure must not stop the message
        return ""


def content(booking, payload):
    """(text, url, button label): the page's own status sentence, the area for a time, one hint, a link."""
    from webapp import share_text
    from core import config
    lang = payload.get("lang") if payload.get("lang") in _T else "vi"
    event = payload["event"]
    at = ""
    if event in ("confirmed", "moved"):
        stamp = dt.datetime.fromtimestamp(float(payload["slot_at"]), vntime.VN_TZ)
        at = f"{share_text.weekday_short(lang, stamp.weekday())} {stamp:%d/%m %H:%M}"
    if event == "expired_late":
        stamp = dt.datetime.fromtimestamp(float(payload.get("slot_at") or 0), vntime.VN_TZ)
        at = f"{share_text.weekday_short(lang, stamp.weekday())} {stamp:%d/%m}"
        head = LATE_EXPIRED_HEAD[lang].format(at=at)
    else:
        head = (share_text.text(lang, _HEAD_KEY[event], at=at) if event in _HEAD_KEY
                else _T[lang]["moved"].format(at=at))
    lines = [head]
    if event in ("confirmed", "moved"):
        area = _area(booking.get("listing_id"), lang)
        if area:
            lines.append(_T[lang]["area"].format(area=area))
    lines.append(_T[lang]["foot_expired" if event == "expired_late" else "foot_" + event])
    url = f"{config.WEBAPP_URL.rstrip('/')}/s/{booking['token']}?lang={lang}"
    # SCARD 12/12: the button carries this renter's booking code, so the page opened in Telegram draws the booking card
    from webapp import share_track
    code = share_track.bot_link_code(booking)
    if code:
        url += f"&b={code}"
    return "\n".join(lines), url, _T[lang]["button"]


async def share_guest_tick(ctx):
    now = _now()
    for item in share_guest.due(now):
        row = item["row"]
        try:
            text, url, label = content(item["booking"], item["payload"])
            markup = InlineKeyboardMarkup([[InlineKeyboardButton(label, web_app=WebAppInfo(url=url))]])
            await ctx.bot.send_message(chat_id=row["renter_telegram_id"], text=text, reply_markup=markup)
        except Exception as exc:
            retry = getattr(exc, "retry_after", 0)
            retry = retry.total_seconds() if hasattr(retry, "total_seconds") else float(retry or 0)
            renter_notify.mark_failed(row["id"], now, type(exc).__name__, retry, error=exc)
        else:
            renter_notify.mark_sent(row["id"], now)
