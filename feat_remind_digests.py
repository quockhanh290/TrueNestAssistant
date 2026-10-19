"""Daily R3 morning, R4 midday and R5 evening digest reminders."""
import datetime as dt
import json

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import db
from db import remind_digests, remindlog, vntime
import db.today as today
from utils import get_pronoun


def _bounds(now):
    start = dt.datetime.combine(now.date(), dt.time.min, vntime.VN_TZ)
    noon = start + dt.timedelta(hours=12)
    end = start + dt.timedelta(days=1)
    return vntime.to_ts(start), vntime.to_ts(noon), vntime.to_ts(end)


def _money(value):
    try:
        return ("%g" % (float(value) / 1000000)) + "tr"
    except (TypeError, ValueError):
        return "?"


def _viewing_line(viewing):
    return "• %s: Dẫn %s xem %s căn" % (
        vntime.fmt(viewing["scheduled_at"], "%H:%M"),
        viewing.get("client_name") or "khách",
        len(viewing.get("listing_ids") or []),
    )


def _feedback(viewing):
    raw = (viewing.get("feedback") or "").strip()
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return raw
    if not isinstance(parsed, dict):
        return None
    values = [value for value in parsed.values() if value]
    return values[0] if values else None


def _with_off(rows):
    from feat_reminders import off_button
    rows.append([off_button("notify_digest")])
    return InlineKeyboardMarkup(rows)


def _checklist_button(index, item):
    callback_data = "eve:go:%s:%s" % (item["kind"], item["ref_id"])
    if len(callback_data.encode("utf-8")) > 64:
        return None
    label = item.get("label") or item["kind"]
    return InlineKeyboardButton("%s. %s" % (index, label[:40]),
                                callback_data=callback_data)


def _morning(broker_id, now, start_ts, noon_ts, end_ts):
    now_ts = vntime.to_ts(now)
    viewings = today.viewings_for_day(broker_id, start_ts, end_ts)
    clients = today.followup_clients_for(broker_id, limit=None, now=now_ts)
    listings = today.listings_to_refresh(broker_id, limit=None, now=now_ts)
    checklist = db.list_checklist(broker_id)
    if not (viewings or clients or listings or checklist):
        return None
    pronoun = get_pronoun(broker_id)
    lines = ["☀️ Chào buổi sáng %s!" % pronoun, "", "📌 Hôm nay:"]
    lines.extend(_viewing_line(item) for item in viewings)
    if clients:
        lines.append("• %s khách cần follow-up" % len(clients))
    if listings:
        lines.append("• %s tin hơn 14 ngày chưa xác nhận" % len(listings))
    buttons = []
    if checklist:
        lines.extend(["", "📌 Việc để lại từ hôm qua:"])
        for index, item in enumerate(checklist, 1):
            label = item.get("label") or item["kind"]
            lines.append("%s. %s" % (index, label))
            button = _checklist_button(index, item)
            if button:
                buttons.append([button])
    return "\n".join(lines), _with_off(buttons)


def _midday(broker_id, now, start_ts, noon_ts, end_ts):
    now_ts = vntime.to_ts(now)
    viewings = today.viewings_for_day(broker_id, start_ts, end_ts)
    morning = [item for item in viewings if item["scheduled_at"] < noon_ts]
    afternoon = [item for item in viewings if item["scheduled_at"] >= noon_ts]
    clients = today.followup_clients_for(broker_id, limit=None, now=now_ts)
    new_listings = remind_digests.listings_created(broker_id, start_ts, noon_ts)
    if not (morning or afternoon or clients or new_listings):
        return None
    pronoun = get_pronoun(broker_id)
    units = sum(len(item.get("listing_ids") or []) for item in morning)
    client_count = len({item.get("client_id") or item.get("client_name") for item in morning})
    lines = ["🍱 Nghỉ trưa thôi %s!" % pronoun, "", "✅ Sáng nay:",
             "• Đăng %s tin mới" % new_listings]
    if morning:
        lines.append("• Dẫn %s khách xem %s căn" % (client_count, units))
        for item in morning:
            feedback = _feedback(item)
            if feedback:
                lines.append("  💬 Feedback (%s): %s" % (item.get("client_name") or "khách", feedback))
    lines.extend(["", "⏳ Chiều còn:"])
    lines.extend(_viewing_line(item) for item in afternoon)
    if clients:
        lines.append("• %s khách cần gọi" % len(clients))
    return "\n".join(lines), _with_off([])


def _evening(broker_id, now, start_ts, noon_ts, end_ts):
    new_listings = remind_digests.listings_created(broker_id, start_ts, end_ts)
    now_ts = vntime.to_ts(now)
    viewings = today.viewings_for_day(broker_id, start_ts, end_ts)
    deals = remind_digests.deals_between(broker_id, start_ts, end_ts)
    feedback = remind_digests.feedback_viewings(broker_id, vntime.to_ts(now))
    listings = today.listings_to_refresh(broker_id, limit=None, now=now_ts)
    clients = today.followup_clients_for(broker_id, limit=None, now=now_ts)
    if not (new_listings or viewings or deals or feedback or listings or clients):
        return None
    items = []
    for item in feedback[:5]:
        items.append(("feedback", item["id"], "Feedback %s" % (item.get("client_name") or "khách")))
    for item in listings[:3]:
        items.append(("refresh", item["id"], "Cập nhật giá: %s" % remind_digests.listing_brief(item)))
    for item in clients[:3]:
        items.append(("call", item["id"], "Gọi lại %s" % (item.get("name") or "khách")))
    pronoun = get_pronoun(broker_id)
    units = sum(len(item.get("listing_ids") or []) for item in viewings)
    done = ["%s tin mới" % new_listings, "%s buổi xem (%s căn)" % (len(viewings), units)]
    if deals:
        done.append("%s deal chốt (%s)" % (len(deals), _money(sum(item.get("commission_vnd") or 0 for item in deals))))
    lines = ["🌙 Tổng kết hôm nay %s:" % pronoun, "", "✅ Đã làm:", "• " + " | ".join(done)]
    if items:
        lines.extend(["", "⏳ Chưa xong:"])
        lines.extend("%s. %s" % (index, item[2]) for index, item in enumerate(items, 1))
        lines.extend(["", "%s muốn xử lý ngay hay để mai?" % pronoun.capitalize()])
    else:
        lines.extend(["", "Không có gì tồn đọng. Ngủ ngon!"])
    markup = _with_off([[InlineKeyboardButton("🔨 Làm luôn", callback_data="eve:now"),
                         InlineKeyboardButton("😴 Để mai", callback_data="eve:later")]])
    return "\n".join(lines), markup, items


async def _send_window(rs, now, kind, builder, cleanup=False):
    now = now.astimezone(vntime.VN_TZ)
    now_ts = vntime.to_ts(now)
    start_ts, noon_ts, end_ts = _bounds(now)
    window_key = now.date().isoformat()
    if cleanup and rs.once("digest_morning_cleanup", "all", window_key, now=now):
        db.clear_old_checklist(days=2)
    for broker_id in remindlog.active_broker_ids(now_ts, 30):
        built = builder(broker_id, now, start_ts, noon_ts, end_ts)
        if not built:
            continue
        text, markup, *rest = built
        callback = None
        if rest:
            items = rest[0]
            callback = lambda broker_id=broker_id, items=items: [
                db.add_checklist_item(broker_id, item[0], item[1], item[2])
                for item in items
            ]
        await rs.send(kind, broker_id, [(broker_id, window_key)], text,
                      markup=markup, pref="notify_digest", on_sent=callback,
                      now=now)


async def run(rs, now=None):
    now = now or vntime.now()
    now = now.astimezone(vntime.VN_TZ)
    clock = now.time()
    if dt.time(8) <= clock < dt.time(10):
        await _send_window(rs, now, "digest_morning", _morning, cleanup=True)
    if dt.time(12) <= clock < dt.time(13, 30):
        await _send_window(rs, now, "digest_midday", _midday)
    if dt.time(21) <= clock < dt.time(22, 30):
        await _send_window(rs, now, "digest_evening", _evening)
