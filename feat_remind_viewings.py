"""R1 pre-viewing reminders and R2 feedback nudges."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import db
import db.remind_viewings as remind_viewings
from db import vntime
from followup import _short_desc
from utils import get_pronoun


def _listings(viewing):
    values = []
    for listing_id in viewing.get("listing_ids") or []:
        listing = db.get_listing(listing_id)
        if listing and listing.get("broker_id") == viewing.get("broker_id"):
            values.append(_short_desc(listing.get("parsed") or {}))
    if not values:
        return "Chưa gắn căn"
    shown = values[:3]
    if len(values) > 3:
        shown.append("và " + str(len(values) - 3) + " căn nữa")
    return "\n".join("• " + value for value in shown)


def _pre_text(viewing, now):
    when = vntime.from_ts(viewing["scheduled_at"])
    minutes = max(1, int((when - now).total_seconds() // 60))
    if minutes >= 60:
        hours, remainder = divmod(minutes, 60)
        left = f"còn khoảng {hours} tiếng"
        if remainder and minutes >= 90:
            left += f" {remainder} phút"
    else:
        left = f"còn {minutes} phút"
    pronoun = get_pronoun(viewing["broker_id"])
    return (
        "⏰ " + pronoun.capitalize() + " ơi, " + left + " nữa là lịch xem nhà.\n\n"
        "Khách: " + (viewing.get("client_name") or "khách") + "\n"
        "Thời gian: " + when.strftime("%H:%M, %d/%m/%Y") + "\n"
        "Căn xem:\n" + _listings(viewing)
    )


def _day_part(scheduled_at, now):
    day = vntime.from_ts(scheduled_at).date()
    today = now.date()
    if day == today:
        hour = vntime.from_ts(scheduled_at).hour
        if hour < 12:
            return "Sáng nay"
        if hour < 18:
            return "Chiều nay"
        return "Tối nay"
    if (today - day).days == 1:
        return "Hôm qua"
    weekdays = ("Chủ nhật", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7")
    return f"{weekdays[day.weekday() + 1 if day.weekday() < 6 else 0]}, {day:%d/%m}"


def _feedback_text(viewing, now):
    pronoun = get_pronoun(viewing["broker_id"])
    return (
        "💬 " + _day_part(viewing["scheduled_at"], now) + " " + pronoun
        + " dẫn " + (viewing.get("client_name") or "khách") + " đi xem:\n"
        + _listings(viewing) + "\n\nKhách phản ứng thế nào ạ?"
    )


def _pre_markup():
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        "📅 Xem lịch", callback_data="menu:viewings")], [_off_button()]])


def _feedback_markup(viewing_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Đã xem", callback_data="vw:seen:" + viewing_id),
         InlineKeyboardButton("🚫 Khách không đến", callback_data="vw:noshow:" + viewing_id)],
        [InlineKeyboardButton("❌ Huỷ lịch", callback_data="vw:cancelrem:" + viewing_id)],
        [_off_button()],
    ])


def _off_button():
    from feat_reminders import off_button
    return off_button("notify_viewing")


def _in_quiet_hours(now):
    return now.hour < 8 or now.hour >= 21


async def run(rs, now):
    """Send due viewing reminders using the supplied Vietnam wall clock."""
    now = now.astimezone(vntime.VN_TZ)
    now_ts = vntime.to_ts(now)
    for viewing in remind_viewings.pre_viewings(now_ts):
        await rs.send("viewing_pre", viewing["broker_id"],
                      [(viewing["id"], int(viewing["scheduled_at"]))],
                      _pre_text(viewing, now), _pre_markup(),
                      pref="notify_viewing", max_attempts=3, now=now)
    if _in_quiet_hours(now):
        return
    sent = {}
    for viewing in remind_viewings.feedback_viewings(now_ts):
        broker_id = viewing["broker_id"]
        if sent.get(broker_id, 0) >= 5:
            continue
        result = await rs.send("viewing_feedback", broker_id,
                               [(viewing["id"], int(viewing["scheduled_at"]))],
                               _feedback_text(viewing, now),
                               _feedback_markup(viewing["id"]),
                               pref="notify_viewing", max_attempts=1, now=now)
        if result in ("sent", "planned", "skipped_pref", "skipped_blocked"):
            sent[broker_id] = sent.get(broker_id, 0) + 1


def callback_samples(viewing_id):
    """Representative callback data used by reminder buttons."""
    return ["vw:seen:" + viewing_id, "vw:noshow:" + viewing_id,
            "vw:cancelrem:" + viewing_id]
