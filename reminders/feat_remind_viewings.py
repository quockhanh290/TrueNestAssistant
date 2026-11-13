"""R1 pre-viewing reminders and R2 feedback nudges."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import html
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import db
import db.remind_viewings as remind_viewings
from db import deal_outcome
from db import remind_budget
from db import vntime
import feat_reminders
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
    client_name = viewing.get("client_name") or "khách"
    viewing_id = viewing.get("id")
    if viewing_id and remind_budget.mention_count(
            viewing["broker_id"], "viewing:%s" % viewing_id, now=now):
        client_name = "khách"
    return (
        "⏰ " + pronoun.capitalize() + " ơi, " + left + " nữa là lịch xem nhà.\n\n"
        "Khách: " + client_name + "\n"
        "Thời gian: " + when.strftime("%H:%M, %d/%m/%Y") + "\n"
        "Căn xem:\n" + _listings(viewing)
    )


def _day_part(scheduled_at, now):
    return db.viewings.day_part(scheduled_at, now)


def _feedback_text(viewing, now):
    pronoun = get_pronoun(viewing["broker_id"])
    client_name = html.escape(str(viewing.get("client_name") or "khách"), quote=False)
    return (
        "💬 " + _day_part(viewing["scheduled_at"], now) + " " + pronoun
        + " dẫn " + client_name + " đi xem:\n"
        + _listings(viewing) + "\n\nKhách phản ứng thế nào ạ?"
    )


# ---------------------------------------------------------------- DEAL30 D6: TrueNest viewings
OUTCOME_LABELS = (("closed", "🔑 Khách đã chốt"), ("closing", "⏳ Đang tiến tới chốt"),
                  ("considering", "🤔 Khách còn cân nhắc"), ("dropped", "👋 Khách đã loại"))
OUTCOME_DONE = {"closed": "khách đã chốt", "closing": "đang tiến tới chốt",
                "considering": "khách còn cân nhắc", "dropped": "khách đã loại"}


def _tn_happened_text(viewing, now):
    pronoun = get_pronoun(viewing["broker_id"])
    client_name = html.escape(str(viewing.get("client_name") or "khách"), quote=False)
    return (
        "💬 " + _day_part(viewing["scheduled_at"], now) + " " + pronoun
        + " dẫn " + client_name + " (khách từ TrueNest) đi xem:\n"
        + _listings(viewing) + "\n\nBuổi xem có diễn ra không ạ?"
    )


def _tn_happened_markup(viewing_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Có, đã xem", callback_data="dov:y:" + viewing_id),
         InlineKeyboardButton("🚫 Khách không đến", callback_data="vw:noshow:" + viewing_id)],
        [InlineKeyboardButton("❌ Huỷ lịch", callback_data="vw:cancelrem:" + viewing_id)],
        [_off_button()],
    ])


def home_question(viewing, index):
    """(text, markup) of the per-home question for home number `index` of the viewing."""
    listing = db.get_listing(viewing["listing_ids"][index])
    from db import listing_rules
    name = listing_rules.listing_display_name((listing or {}).get("parsed") or {}) if listing else "?"
    rows = [[InlineKeyboardButton(label, callback_data=f"dol:{code}:{viewing['id']}:{index}")]
            for code, label in OUTCOME_LABELS]
    return "Căn " + html.escape(str(name), quote=False) + ": khách thế nào ạ?", InlineKeyboardMarkup(rows)


def _nudge_text(viewing, now):
    when = vntime.from_ts(viewing["scheduled_at"]).strftime("%d/%m")
    client_name = html.escape(str(viewing.get("client_name") or "khách"), quote=False)
    pronoun = get_pronoun(viewing["broker_id"])
    return ("Nhắc nhẹ: buổi xem với " + client_name + " hôm " + when + ", "
            + pronoun + " cho em biết kết quả nhé.")


async def _send_nudge(rs, nudge, now):
    from db import deal_outcome
    viewing = db.get_viewing(nudge["viewing_id"])
    if not viewing or not viewing.get("listing_ids") and nudge["happened"]:
        return
    keys = [(viewing["id"], nudge["n"])]
    if nudge["happened"] is None:
        text, markup = _nudge_text(viewing, now), _tn_happened_markup(viewing["id"])
        result = await rs.send("viewing_outcome_nudge", viewing["broker_id"], keys, text, markup,
                               pref="notify_viewing", max_attempts=1, now=now)
    else:
        homes = [i for i in nudge["homes"] if i < len(viewing["listing_ids"])][:5]
        result = None
        for position, index in enumerate(homes):
            question, markup = home_question(viewing, index)
            text = (_nudge_text(viewing, now) + "\n\n" + question)
            if position == 0:
                result = await rs.send("viewing_outcome_nudge", viewing["broker_id"], keys, text, markup,
                                       pref="notify_viewing", max_attempts=1, now=now)
                if result != "sent":
                    break
            else:
                await rs.bot.send_message(viewing["broker_id"], question, reply_markup=markup, parse_mode="HTML")
    if result not in ("planned", "skipped_cap", None):
        deal_outcome.mark_nudged(viewing["id"], nudge["n"])


def _pre_markup():
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        "📅 Xem lịch", callback_data="menu:viewings")], [_off_button()]])


def _feedback_markup(viewing_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Đã xem", callback_data="vw:seen:" + viewing_id),
         InlineKeyboardButton("👍 Đã xem, khách thích", callback_data="vw:liked:" + viewing_id),
         InlineKeyboardButton("🚫 Khách không đến", callback_data="vw:noshow:" + viewing_id)],
        [InlineKeyboardButton("❌ Huỷ lịch", callback_data="vw:cancelrem:" + viewing_id)],
        [_off_button()],
    ])


def _off_button():
    from feat_reminders import off_button
    return off_button("notify_viewing")


async def run(rs, now):
    """Send due viewing reminders using the supplied Vietnam wall clock."""
    now = now.astimezone(vntime.VN_TZ)
    now_ts = vntime.to_ts(now)
    for viewing in remind_viewings.pre_viewings(now_ts):
        await rs.send("viewing_pre", viewing["broker_id"],
                      [(viewing["id"], int(viewing["scheduled_at"]))],
                      _pre_text(viewing, now), _pre_markup(),
                      pref="notify_viewing", max_attempts=3, now=now)
    if feat_reminders.in_quiet_hours(now):
        return
    sent = {}
    for viewing in remind_viewings.feedback_viewings(now_ts):
        broker_id = viewing["broker_id"]
        if sent.get(broker_id, 0) >= 5:
            continue
        truenest = deal_outcome.is_truenest_viewing(viewing["id"], broker_id)
        if truenest and deal_outcome.is_answered(viewing["id"]):
            continue
        result = await rs.send("viewing_feedback", broker_id,
                               [(viewing["id"], int(viewing["scheduled_at"]))],
                               _tn_happened_text(viewing, now) if truenest else _feedback_text(viewing, now),
                               _tn_happened_markup(viewing["id"]) if truenest else _feedback_markup(viewing["id"]),
                               pref="notify_viewing", max_attempts=1, now=now)
        if truenest and result == "sent":
            deal_outcome.mark_first_ask(broker_id, viewing["id"], now_ts)
        if result in ("sent", "planned", "skipped_pref", "skipped_blocked"):
            sent[broker_id] = sent.get(broker_id, 0) + 1
    if not rs.dry_run:
        # DEAL30 D10: nudges at first ask + 24 h / + 72 h while something is unanswered; silence event at + 96 h.
        for nudge in deal_outcome.outcome_tick(now_ts)["nudges"]:
            await _send_nudge(rs, nudge, now)


def callback_samples(viewing_id):
    """Representative callback data used by reminder buttons."""
    return ["vw:seen:" + viewing_id, "vw:noshow:" + viewing_id,
            "vw:cancelrem:" + viewing_id]
