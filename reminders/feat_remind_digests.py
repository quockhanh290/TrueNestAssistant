"""Daily R3 morning, R4 midday and R5 evening digest reminders."""
import datetime as dt
import html
import json
from html import escape

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

import db
from db import demand_counts, remind_digests, remindlog, remind_budget, vntime
from db.market import bulletin as market_bulletin
import db.today as today
from reminders import feat_remind_backlog
from core.utils import get_pronoun
from core.utils import webapp_url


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
        escape(viewing.get("client_name") or "khách"),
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
    from reminders.feat_reminders import off_button
    rows.append([off_button("notify_digest")])
    return InlineKeyboardMarkup(rows)


def _checklist_button(index, item):
    callback_data = "eve:go:%s:%s" % (item["kind"], item["ref_id"])
    if len(callback_data.encode("utf-8")) > 64:
        return None
    label = item.get("label") or item["kind"]
    return InlineKeyboardButton("%s. %s" % (index, label[:40]),
                                callback_data=callback_data)


def _today_lines(broker_id, now):
    return ["• " + escape(item["label"]) + (" — " + escape(item["sub"].rstrip(" -·—").rstrip()) if item["sub"] else "")
            for item in today.today_items(broker_id, now=now)]


def _render_sections(pronoun, sections):
    lines = ["☀️ Chào buổi sáng %s!" % pronoun]
    for heading, values in sections:
        lines.extend(["", heading + ":", *values])
    return "\n".join(lines)


def _fit_morning_text(pronoun, sections):
    """Giữ Hôm nay và báo rõ số việc bị rút gọn dưới giới hạn Telegram."""
    sections = [(heading, list(values)) for heading, values in sections]
    task_index = next((i for i, (heading, _) in enumerate(sections)
                       if heading == "📌 Việc khách hàng"), None)
    overflow = 0
    original_tasks = list(sections[task_index][1]) if task_index is not None else []
    while len(_render_sections(pronoun, sections)) >= 4096 and task_index is not None:
        if overflow >= len(original_tasks):
            break
        overflow += 1
        shown = original_tasks[:-overflow] + [f"… và {overflow} việc khác"]
        sections[task_index] = (sections[task_index][0], shown)
    text = _render_sections(pronoun, sections)
    if len(text) >= 4096:
        text = text[:4092] + "…"
    return text


def _morning(broker_id, now, start_ts, noon_ts, end_ts):
    prefs = db.get_notify_prefs(broker_id)
    expired = []
    today_lines = _today_lines(broker_id, now) if prefs["notify_digest"] else []
    if prefs["notify_digest"]:
        expired = db.expired_for_digest(
            broker_id, now=vntime.to_ts(now))
        if expired:
            count = len(expired)
            today_lines = list(today_lines) + [
                "• Bài dán hết hạn vì chưa có ảnh%s." %
                (f" ({count} bài)" if count > 1 else "")]
    if prefs["notify_followup"]:
        sections, task_buttons, ledger_keys = feat_remind_backlog.morning_parts(broker_id, now)
    else:
        sections, task_buttons, ledger_keys = [], [], []

    checklist_buttons = []
    checklist_lines = []
    checklist = db.list_checklist(broker_id) if prefs["notify_digest"] else []
    for index, item in enumerate(checklist, 1):
        label = escape(item.get("label") or item["kind"])
        checklist_lines.append(f"{index}. {label}")
        button = _checklist_button(index, item)
        if button:
            checklist_buttons.append(button)

    pronoun = get_pronoun(broker_id)
    stale_count = today.stale_listing_count(
        broker_id, now=vntime.to_ts(now))
    stale_rows = today.listings_to_refresh(
        broker_id, limit=3, now=vntime.to_ts(now))
    stale_names = [today._listing_title(db.get_listing(row["id"]) or row)
                   for row in stale_rows]
    stale_listing_ids = [row["id"] for row in stale_rows[:2]]
    # DEMANDHOOK A-3: counts block (24 h), only with the digest flag on and a fresh counts file.
    demand_lines, demand_buttons = [], []
    if prefs["notify_digest"]:
        block = demand_counts.morning_block(demand_counts.load_counts(now=now), broker_id, pronoun)
        if block:
            demand_lines = [escape(line) for line in block["lines"]]
            demand_buttons = [{"text": "📝 Chuyển tiếp thêm căn", "callback_data": "menu:new"}]
            if block["missing"]:
                listing_id, field = block["missing"]
                demand_buttons.append({
                    "text": "✏️ Bổ sung căn thiếu thông tin",
                    "web_app": "/listings/%s/edit?field=%s" % (listing_id, field)})
    # H7 07/12: «Khách xem căn hôm qua» for Free and Premium (Khanh 8.1), yesterday = the Vietnam day before today.
    funnel_lines, funnel_buttons = [], []
    if prefs["notify_digest"]:
        try:
            from db import funnel
            totals = funnel.broker_funnel(broker_id, start_ts - 86400, start_ts, now=vntime.to_ts(now), lists=False)
            if totals["opens"]:
                hot = funnel.hot_listings(broker_id, now=vntime.to_ts(now), limit=1)
                funnel_lines, funnel_buttons = remind_digests.funnel_brief_block(totals, hot)
        except Exception:
            import logging
            logging.getLogger(__name__).exception("funnel brief block failed")
    market_lines, market_buttons = [], []
    if prefs["notify_digest"]:
        try:
            market_block = (market_bulletin.monday_block(broker_id, now)
                            if now.astimezone(vntime.VN_TZ).weekday() == 0
                            else market_bulletin.morning_block(broker_id, now))
            if market_block:
                raw_lines = ([market_block["title"]] if market_block.get("title") else [])
                raw_lines += list(market_block["lines"])
                if market_block.get("stamp"):
                    raw_lines.append(market_block["stamp"])
                market_lines = [escape(line) for line in raw_lines]
                market_buttons = [market_block["button"]]
        except Exception:
            import logging
            logging.getLogger(__name__).exception("market bulletin block failed")
    brief = remind_digests.build_morning_brief(
        pronoun, today_lines, sections, task_buttons,
        checklist_lines=checklist_lines,
        checklist_buttons=checklist_buttons,
        stale_count=stale_count,
        notify_followup=prefs["notify_followup"],
        notify_digest=prefs["notify_digest"],
        show_stale=(prefs["notify_digest"] or prefs["notify_followup"]),
        stale_names=stale_names,
        stale_listing_ids=stale_listing_ids,
        demand_lines=demand_lines, demand_buttons=demand_buttons,
        funnel_lines=funnel_lines, funnel_buttons=funnel_buttons,
        market_lines=market_lines, market_buttons=market_buttons)
    if not brief:
        return None
    text, button_specs = brief
    buttons = [InlineKeyboardButton(
        item["text"],
        web_app=(item["web_app"]
                 if hasattr(item.get("web_app"), "url")
                 else WebAppInfo(url=webapp_url(item["web_app"])))
        if item.get("web_app") else None,
        url=item.get("url"),
        callback_data=item.get("callback_data"))
        for item in button_specs]
    dashboard = InlineKeyboardButton("Dashboard", web_app=WebAppInfo(url=webapp_url("/dashboard")))
    buttons = buttons[:5 + len(demand_buttons) + len(funnel_buttons) + len(market_buttons)] + [dashboard]
    markup = InlineKeyboardMarkup([buttons[i:i + 3] for i in range(0, len(buttons), 3)])
    digest_keys = ["client:" + str(ref_id).split(":", 1)[1]
                   for _kind, ref_id, _window in ledger_keys if ":" in str(ref_id)]
    for row in remind_digests.digest_viewings_for_day(broker_id, start_ts, end_ts):
        digest_keys.extend(("viewing:%s" % row["id"],
                            "client:%s" % row.get("client_id")))
    digest_keys.extend("listing:%s" % listing_id for listing_id in
                       remind_digests.listing_ids_created(broker_id, start_ts, noon_ts))
    return text, markup, {"ledger": ledger_keys, "digest_keys": digest_keys,
                          "expired_ids": [row["id"] for row in expired]}


def _midday(broker_id, now, start_ts, noon_ts, end_ts):
    now_ts = vntime.to_ts(now)
    viewings = remind_digests.digest_viewings_for_day(
        broker_id, start_ts, end_ts)
    morning, afternoon = remind_digests.digest_viewing_parts(viewings, noon_ts)
    item_key = lambda item: "viewing:%s" % item.get(
        "id", "%s:%s" % (item.get("client_name", ""), item.get("scheduled_at", "")))
    morning = [item for item in morning
               if remind_budget.mention_count(broker_id, item_key(item), now=now) == 0]
    afternoon = [item for item in afternoon
                 if remind_budget.mention_count(broker_id, item_key(item), now=now) == 0]
    listing_ids = [listing_id for listing_id in remind_digests.listing_ids_created(
        broker_id, start_ts, noon_ts)
        if remind_budget.mention_count(broker_id, "listing:%s" % listing_id, now=now) == 0]
    new_listings = len(listing_ids)
    clients = [item for item in today.followup_clients_for(broker_id, limit=None, now=now_ts)
               if remind_budget.mention_count(
                   broker_id, "client:%s" % item["id"], now=now) == 0]
    if not (morning or afternoon or new_listings):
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
                item = dict(item)
                item["client_name"] = escape(item.get("client_name") or "khách")
                feedback = escape(str(feedback))
                lines.append("  💬 Feedback (%s): %s" % (item.get("client_name") or "khách", feedback))
    lines.extend(["", "⏳ Chiều còn:"])
    lines.extend(_viewing_line(item) for item in afternoon)
    if clients:
        lines.append("• %s khách cần gọi" % len(clients))
    return "\n".join(lines), _with_off([]), (
        [("viewing", item.get("id", item_key(item)), item_key(item))
         for item in morning + afternoon]
        + [("client", item["id"], "client:%s" % item["id"]) for item in clients]
        + [("listing", listing_id, "listing:%s" % listing_id) for listing_id in listing_ids])


def _evening(broker_id, now, start_ts, noon_ts, end_ts):
    new_listings = sum(
        remind_budget.mention_count(broker_id, "listing:%s" % listing_id, now=now) == 0
        for listing_id in remind_digests.listing_ids_created(broker_id, start_ts, end_ts))
    now_ts = vntime.to_ts(now)
    viewings = remind_digests.digest_viewings_for_day(
        broker_id, start_ts, end_ts)
    deals = remind_digests.deals_between(broker_id, start_ts, end_ts)
    feedback = remind_digests.feedback_viewings(broker_id, vntime.to_ts(now))
    listings = today.listings_to_refresh(broker_id, limit=None, now=now_ts)
    clients = today.followup_clients_for(broker_id, limit=None, now=now_ts)
    feedback = [dict(item, client_name=escape(item.get("client_name") or "khách"))
                for item in feedback]
    clients = [dict(item, name=escape(item.get("name") or "khách"))
               for item in clients]
    if not (new_listings or viewings or deals or feedback or listings or clients):
        return None
    items = []
    for item in feedback[:5]:
        items.append(("feedback", item["id"], "Feedback %s" % (item.get("client_name") or "khách")))
    for item in listings[:3]:
        items.append(("refresh", item["id"], "Cập nhật giá: %s" % remind_digests.listing_brief(item)))
    for item in clients[:3]:
        items.append(("call", item["id"], "Gọi lại %s" % (item.get("name") or "khách")))
    # Keep task tuples raw; escape only when rendering this HTML message.
    visible_items, folded = [], 0
    for kind, ref, label in items:
        key = "client:%s" % ref if kind == "call" else "%s:%s" % (kind, ref)
        if remind_budget.mention_count(broker_id, key, now=now):
            continue
        if remind_budget.mention_count(broker_id, key) >= 2:
            folded += 1
        else:
            visible_items.append((kind, ref, html.unescape(label)))
    items = visible_items
    if not items and not (new_listings or deals):
        return None
    pronoun = get_pronoun(broker_id)
    done_viewings = remind_digests.digest_done_viewings(viewings)
    units = sum(len(item.get("listing_ids") or []) for item in done_viewings)
    done = ["%s tin mới" % new_listings,
            "%s buổi xem (%s căn)" % (len(done_viewings), units)]
    if deals:
        done.append("%s giao dịch chốt (%s)" % (len(deals), _money(sum(item.get("commission_vnd") or 0 for item in deals))))
    lines = ["🌙 Tổng kết hôm nay %s:" % pronoun, "", "✅ Đã làm:", "• " + " | ".join(done)]
    if items:
        lines.extend(["", "⏳ Chưa xong:"])
        lines.extend("%s. %s" % (index, escape(item[2])) for index, item in enumerate(items, 1))
        if folded:
            lines.append("• Còn %s việc cũ" % folded)
        lines.extend(["", "%s muốn xử lý ngay hay để mai?" % pronoun.capitalize()])
    elif folded:
        lines.extend(["", "⏳ Chưa xong:", "• Còn %s việc cũ" % folded,
                      "", "%s muốn xử lý ngay hay để mai?" % pronoun.capitalize()])
    else:
        lines.extend(["", "Không có gì tồn đọng. Ngủ ngon!"])
    if not items and not folded:
        # Nothing outstanding: no "do it now / tomorrow" question, only the opt-out row.
        return "\n".join(lines), _with_off([]), items
    action_row = [InlineKeyboardButton("🔨 Làm luôn", callback_data="eve:now"),
                  InlineKeyboardButton("😴 Để mai", callback_data="eve:later")]
    if folded:
        action_row.append(InlineKeyboardButton(
            "Hôm nay", web_app=WebAppInfo(url=webapp_url("/dashboard"))))
    markup = _with_off([action_row])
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
        if kind == "morning_brief" and rest:
            entries = rest[0]
            def callback(entries=entries, broker_id=broker_id):
                for kind_, ref_id, window_key in entries.get("ledger", []):
                    if remindlog.claim(kind_, ref_id, window_key, broker_id, now_ts):
                        remindlog.mark_sent(kind_, ref_id, window_key, now_ts)
                db.mark_expiry_told(broker_id, entries.get("expired_ids", []))
                remind_budget.record_mentions(broker_id, entries.get("digest_keys", []), now)
        elif rest:
            items = rest[0]
            if kind == "digest_midday":
                keys = [item[2] for item in items]
            else:
                keys = ["client:%s" % item[1] if item[0] == "call" else
                        "%s:%s" % (item[0], item[1]) for item in items
                        if item[0] != "folded"]
            def callback(broker_id=broker_id, items=items, keys=keys):
                for item in items:
                    if item[0] != "folded":
                        db.add_checklist_item(broker_id, item[0], item[1], item[2])
                remind_budget.record_mentions(broker_id, keys, now)
        pref = None if kind == "morning_brief" else "notify_digest"
        await rs.send(kind, broker_id, [(broker_id, window_key)], text,
                      markup=markup, pref=pref, on_sent=callback,
                      now=now)


async def run(rs, now=None):
    now = now or vntime.now()
    now = now.astimezone(vntime.VN_TZ)
    clock = now.time()
    if dt.time(8) <= clock < dt.time(11):
        await _send_window(rs, now, "morning_brief", _morning, cleanup=True)
    if dt.time(12) <= clock < dt.time(13, 30):
        await _send_window(rs, now, "digest_midday", _midday)
    if dt.time(20) <= clock < dt.time(21):
        await _send_window(rs, now, "digest_evening", _evening)
