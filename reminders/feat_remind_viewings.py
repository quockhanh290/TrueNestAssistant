"""R1 pre-viewing reminders and R2 feedback nudges."""
import html
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

import db
import db.remind_viewings as remind_viewings
from db import deal_outcome
from db import remind_budget
from db import vntime
from intake.followup import _short_desc
from core.utils import get_pronoun, viewing_detail_url, viewing_outcome_url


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


PRE30_APP_TEXT = "Xem lịch trong app"      # label approved by Khanh 30/11


def _client_phone_line(viewing):
    """"Điện thoại: ..." when the broker may see the client's number (profile not hidden behind an unconfirmed /s/ booking)."""
    client = db.get_client(viewing["client_id"], broker_id=viewing["broker_id"]) if viewing.get("client_id") else None
    phone = (client or {}).get("phone") or ""
    if not phone or (client or {}).get("phone_hidden"):
        return ""
    return "Điện thoại: " + html.escape(str(phone), quote=False) + "\n"


def _pre30_text(viewing, now):
    """The existing pre-viewing text plus the client's phone line (same layout, "còn N phút")."""
    from core.broker_lang import broker_lang
    if broker_lang(viewing.get("broker_id")) == "en":
        # BOTLANG dot 1: translate first (the wire hook only knows whole approved texts), then find «Client: »
        from core.bot_text_en import to_en
        lines = to_en(_pre_text(viewing, now)).split("\n")
        at = next((i for i, line in enumerate(lines) if line.startswith("Client: ")), 1)
        phone = _client_phone_line(viewing).replace("Điện thoại: ", "Phone: ", 1)   # no approved English yet: in the report
        if phone:
            lines.insert(at + 1, phone.rstrip("\n"))
        return "\n".join(lines)
    lines = _pre_text(viewing, now).split("\n")
    at = next((i for i, line in enumerate(lines) if line.startswith("Khách: ")), 1)
    # the name keeps _pre_text's rule: shown as "khách" only when a digest already named this viewing today (GROUPC T3)
    phone = _client_phone_line(viewing)
    if phone:
        lines.insert(at + 1, phone.rstrip("\n"))
    return "\n".join(lines)


def _pre30_markup(viewing_id):
    url = viewing_detail_url(viewing_id)
    button = (InlineKeyboardButton(PRE30_APP_TEXT, web_app=WebAppInfo(url=url)) if url
              else InlineKeyboardButton(PRE30_APP_TEXT, callback_data="menu:viewings"))
    return InlineKeyboardMarkup([[button], [_off_button()]])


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
OUTCOME_LABELS = (("closed", "🔑 Chốt"), ("closing", "⏳ Sắp chốt"),
                  ("considering", "🤔 Cân nhắc"), ("dropped", "👋 Loại"))
OUTCOME_DONE = deal_outcome.OUTCOME_DONE_VI   # one wording for the bot and the app (OUTCOMEUI)


def _tn_happened_text(viewing, now):
    pronoun = get_pronoun(viewing["broker_id"])
    client_name = html.escape(str(viewing.get("client_name") or "khách"), quote=False)
    return (
        "💬 " + _day_part(viewing["scheduled_at"], now) + " " + pronoun
        + " dẫn " + client_name + " (khách từ TrueNest) đi xem:\n"
        + _listings(viewing) + "\n\nBuổi xem có diễn ra không ạ?"
    )


VIEWING_APP_TEXT = "📱 Mở buổi xem trong app"


def _viewing_app_rows(viewing_id):
    """APPLINK2 (Khanh 29/11): one row opening this viewing in the Mini App (v3 only, else none)."""
    url = viewing_detail_url(viewing_id)
    return [[InlineKeyboardButton(VIEWING_APP_TEXT, web_app=WebAppInfo(url=url))]] if url else []


OUTCOME_APP_TEXT = "📱 Mở trong app"


def _outcome_app_rows(viewing_id):
    """OUTCOMEUI (Khanh 29/11): one row opening the whole-viewing result screen in the Mini App (v3 only, else none)."""
    url = viewing_outcome_url(viewing_id)
    return [[InlineKeyboardButton(OUTCOME_APP_TEXT, web_app=WebAppInfo(url=url))]] if url else []


def _tn_happened_markup(viewing_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Có, đã xem", callback_data="dov:y:" + viewing_id),
         InlineKeyboardButton("🚫 Khách không đến", callback_data="vw:noshow:" + viewing_id)],
        [InlineKeyboardButton("❌ Hủy lịch", callback_data="vw:cancelrem:" + viewing_id)],
        *_viewing_app_rows(viewing_id),
        [_off_button()],
    ])


def home_question(viewing, index, now):
    """(text, markup) of the per-home question for home number `index` of the viewing."""
    listing = db.get_listing(viewing["listing_ids"][index])
    from db import listing_rules
    name = listing_rules.listing_display_name((listing or {}).get("parsed") or {}) if listing else "?"
    outcome_buttons = [InlineKeyboardButton(
        label, callback_data=f"dol:{code}:{viewing['id']}:{index}")
        for code, label in OUTCOME_LABELS]
    rows = [outcome_buttons[:3], [outcome_buttons[3], InlineKeyboardButton(
        "🚫 Khách không đến", callback_data="vw:noshow:" + viewing["id"])],
        # BTN6 (tgkit/keyboard_policy.MAX_BUTTONS = 6): the app row takes the slot of "Tắt loại này" (still in Cài đặt > thông báo)
        *(_outcome_app_rows(viewing["id"]) or [[_off_button()]])]
    suffix = f" (căn {index + 1}/{len(viewing['listing_ids'])})" if len(viewing["listing_ids"]) > 1 else ""
    client_name = html.escape(str(viewing.get("client_name") or "khách"), quote=False)
    text = ("💬 " + _day_part(viewing["scheduled_at"], now) + " "
            + get_pronoun(viewing["broker_id"]) + " dẫn " + client_name
            + " (khách từ TrueNest) đi xem căn " + html.escape(str(name), quote=False)
            + suffix + ". Khách thế nào ạ?")
    return text, InlineKeyboardMarkup(rows)


class _CaptureBot:
    def __init__(self, bot):
        self._bot = bot
        self.message = None

    async def send_message(self, *args, **kwargs):
        self.message = await self._bot.send_message(*args, **kwargs)
        return self.message

    def __getattr__(self, name):
        return getattr(self._bot, name)


async def _send_home_questions(rs, viewing, indexes, keys, kind, now, reminder_text=None):
    """Send one capped/logged batch of per-home questions and retain each Telegram id."""
    indexes = [i for i in indexes if i < len(viewing.get("listing_ids") or [])][:5]
    if not indexes:
        return None
    original_bot = rs.bot
    capture = _CaptureBot(original_bot)
    first_text, first_markup = home_question(viewing, indexes[0], now)
    if reminder_text:
        first_text = reminder_text + "\n\n" + first_text
    rs.bot = capture
    try:
        result = await rs.send(kind, viewing["broker_id"], keys, first_text, first_markup,
                               pref="notify_viewing", max_attempts=1, now=now)
    finally:
        rs.bot = original_bot
    if result != "sent":
        return result
    if capture.message is not None:
        deal_outcome.record_home_message(viewing["id"], indexes[0], viewing["broker_id"],
                                         capture.message.message_id)
    for index in indexes[1:]:
        text, markup = home_question(viewing, index, now)
        message = await original_bot.send_message(viewing["broker_id"], text, reply_markup=markup,
                                                  parse_mode="HTML")
        deal_outcome.record_home_message(viewing["id"], index, viewing["broker_id"], message.message_id)
    return result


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
    result = await _send_home_questions(
        rs, viewing, nudge["homes"], keys, "viewing_outcome_nudge", now,
        reminder_text=_nudge_text(viewing, now))
    if result not in ("planned", "skipped_cap", None):
        deal_outcome.mark_nudged(viewing["id"], nudge["n"])


async def _send_unknown_result(rs, viewing, now):
    """F17: one sentence that the viewing was closed without a result, with a button to still record it."""
    from db import deal_outcome
    when = vntime.from_ts(viewing["scheduled_at"]).strftime("%d/%m")
    client_name = html.escape(str(viewing.get("client_name") or "khách"), quote=False)
    text = deal_outcome.UNKNOWN_RESULT_TEXT_VI.format(
        client=client_name, when=when, Pn=get_pronoun(viewing["broker_id"]).capitalize())
    rows = (_outcome_app_rows(viewing["id"]) or _viewing_app_rows(viewing["id"])
            or [[InlineKeyboardButton("📅 Xem lịch", callback_data="menu:viewings")]])
    return await rs.send("viewing_outcome_closed", viewing["broker_id"], [(viewing["id"], 0)], text,
                  InlineKeyboardMarkup(rows),
                  pref="notify_viewing", max_attempts=1, now=now)


def _pre_markup(viewing_id=None):
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        "📅 Xem lịch", callback_data="menu:viewings")], *_viewing_app_rows(viewing_id), [_off_button()]])


def _feedback_markup(viewing_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Đã xem", callback_data="vw:seen:" + viewing_id),
         InlineKeyboardButton("👍 Khách thích", callback_data="vw:liked:" + viewing_id)],
        [InlineKeyboardButton("🚫 Không đến", callback_data="vw:noshow:" + viewing_id),
         InlineKeyboardButton("❌ Hủy lịch", callback_data="vw:cancelrem:" + viewing_id)],
        *_viewing_app_rows(viewing_id),
        [_off_button()],
    ])


def _off_button():
    from reminders.feat_reminders import off_button
    return off_button("notify_viewing")


async def run(rs, now):
    """Send due viewing reminders using the supplied Vietnam wall clock."""
    now = now.astimezone(vntime.VN_TZ)
    now_ts = vntime.to_ts(now)
    for viewing in remind_viewings.pre_viewings(now_ts):
        await rs.send("viewing_pre", viewing["broker_id"],
                      [(viewing["id"], int(viewing["scheduled_at"]))],
                      _pre30_text(viewing, now), _pre30_markup(viewing["id"]),
                      pref="notify_viewing", max_attempts=3, now=now)
        # Khanh 30/11: the ONE broker reminder, ~30 minutes ahead, once per (viewing, time); a cancelled or
        # moved viewing is no longer scheduled at that time, so nothing goes out for the old one.
    # L3FIX2: imported here, not at module top: feat_reminders imports this module for HANDLERS,
    # and feat_viewings (APPLINK2) imports this module first in a fresh process -> circular import.
    from reminders import feat_reminders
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
        if truenest:
            result = await _send_home_questions(
                rs, viewing, deal_outcome.unanswered_homes(viewing["id"]),
                [(viewing["id"], int(viewing["scheduled_at"]))],
                "viewing_feedback", now)
        else:
            result = await rs.send("viewing_feedback", broker_id,
                                   [(viewing["id"], int(viewing["scheduled_at"]))],
                                   _feedback_text(viewing, now), _feedback_markup(viewing["id"]),
                                   pref="notify_viewing", max_attempts=1, now=now)
        if truenest and result == "sent":
            deal_outcome.mark_first_ask(broker_id, viewing["id"], now_ts)
        if result in ("sent", "planned", "skipped_pref", "skipped_blocked"):
            sent[broker_id] = sent.get(broker_id, 0) + 1
    if not rs.dry_run:
        # DEAL30 D10: nudges at first ask + 24 h / + 72 h while something is unanswered; silence event at + 96 h.
        for nudge in deal_outcome.outcome_tick(now_ts)["nudges"]:
            await _send_nudge(rs, nudge, now)
        # FLOWFIX-D F17: silence (+96 h) closes the viewing as "không rõ kết quả" and tells the broker once.
        for item in deal_outcome.silenced_open_viewings(now_ts):
            if item["notify"] and await _send_unknown_result(rs, item["viewing"], now) in ("deferred_quiet", "skipped_cap"):
                continue   # not told yet: leave it open and try again on the next tick
            deal_outcome.close_unknown_result(item["viewing"]["id"])


def callback_samples(viewing_id):
    """Representative callback data used by reminder buttons."""
    return ["vw:seen:" + viewing_id, "vw:noshow:" + viewing_id,
            "vw:cancelrem:" + viewing_id]
