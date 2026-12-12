"""WEBNOTIFY 12/12 (Khanh duyệt A+B): /start b_<code> in the renter bot = «Nhận báo qua Telegram» of a /s/ booking made
on the web. db/share_notify.consume ties the Telegram id to every booking of that request (once, before the code
expires); from then on the existing sender (renter/feat_share_guest.py) tells this renter when the broker confirms,
moves, declines or cancels.

Replies: a bad, expired or someone else's code gets the existing «link gone» line (renter_text mhand_gone) and the bot
goes on with its normal /start. A good code gets CONFIRM below (CONFIRM_APPROVED, Khanh 12/12); with the flag off, the
nearest approved sentence: the booking's own status line from the /s/ page (share_text r_bk_*).
"""
from db import share_notify
from db import vntime
from renter import renter_text

CONFIRM_APPROVED = True         # Khanh duyệt mọi câu mới 12/12 (điều phối chuyển lời, chat)

CONFIRM = {
    "vi": "Đã bật tin báo cho lịch xem của [[you]]. Khi môi giới xác nhận, đổi giờ hay hủy lịch, TrueNest sẽ nhắn "
          "[[you]] ngay tại đây.",
    "en": "Updates are on for your viewing. When the agent confirms, moves or cancels it, TrueNest will message you here.",
    "ko": "방문 일정 알림이 켜졌습니다. 중개인이 확정하거나 시간을 바꾸거나 취소하면 TrueNest가 여기로 바로 알려 드립니다.",
    "zh": "已为您的看房开启通知。经纪人确认、改期或取消时，TrueNest 会在这里通知您。",
    "ru": "Уведомления о вашем просмотре включены. Когда агент подтвердит, перенесёт или отменит его, TrueNest напишет вам здесь.",
}
CONFIRM["vi"] = renter_text._renter_vi(CONFIRM["vi"])


def confirm_text(result):
    """The line sent after a good code."""
    lang = result.get("lang") if result.get("lang") in CONFIRM else "vi"
    if CONFIRM_APPROVED:
        return CONFIRM[lang]
    import datetime as dt
    from db import share as share_db
    from webapp import share_text
    state, at = share_notify.booking_state((result.get("booking_ids") or [None])[0])
    key = share_db.STATUS_TEXT_KEYS.get(state or "pending", "r_bk_pending")
    label = ""
    if state == "confirmed" and at:
        stamp = dt.datetime.fromtimestamp(float(at), vntime.VN_TZ)
        label = f"{share_text.weekday_short(lang, stamp.weekday())} {stamp:%d/%m %H:%M}"
    return share_text.text(lang, key, at=label)


async def start_from_booking(update, code, reply, lang):
    """True when the code was good (reply sent, the caller stops); False after the «link gone» line (the caller goes on
    with its normal /start)."""
    result = share_notify.consume(code, update.effective_user.id, vntime.now().timestamp())  # ui-timer
    if not result.get("ok"):
        await reply(update, renter_text.get("mhand_gone", lang))
        return False
    await reply(update, confirm_text(result))
    return True
