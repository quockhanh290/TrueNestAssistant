"""Read-only, clock-injected queries for the daily digest reminders."""
from contextlib import closing
import json

from .core import connect


def digest_viewings_for_day(broker_id, day_start, day_end, *, path=None):
    """Viewings counted by midday/evening: done and scheduled only."""
    from .today import viewings_for_day
    return [row for row in viewings_for_day(broker_id, day_start, day_end, path=path)
            if row.get("status") in ("scheduled", "done")]


def digest_viewing_parts(viewings, noon_ts):
    """Split digest rows: completed morning work and scheduled afternoon work."""
    morning_done = [row for row in viewings
                    if row.get("status") == "done"
                    and row.get("scheduled_at") < noon_ts]
    afternoon_scheduled = [row for row in viewings
                           if row.get("status") == "scheduled"
                           and row.get("scheduled_at") >= noon_ts]
    return morning_done, afternoon_scheduled


def digest_done_viewings(viewings):
    """Return only viewings that were actually completed."""
    return [row for row in viewings if row.get("status") == "done"]


def _button_spec(button):
    if isinstance(button, dict):
        return dict(button)
    spec = {"text": getattr(button, "text", "")}
    for field in ("callback_data", "web_app", "url"):
        value = getattr(button, field, None)
        if value is not None:
            spec[field] = value
    return spec


def _render_morning(pronoun, sections):
    lines = [f"☀️ Chào buổi sáng {pronoun}!"]
    for heading, values in sections:
        lines.extend(["", heading + ":", *values])
    return "\n".join(lines)


def _fit_morning_sections(pronoun, sections):
    sections = [(heading, list(values)) for heading, values in sections]
    task_index = next((i for i, (heading, _) in enumerate(sections)
                       if heading == "📌 Việc khách hàng"), None)
    original = list(sections[task_index][1]) if task_index is not None else []
    overflow = 0
    text = _render_morning(pronoun, sections)
    while len(text) >= 4096 and task_index is not None:
        overflow += 1
        shown = original[:-overflow] + [f"… và {overflow} việc khác"]
        sections[task_index] = (sections[task_index][0], shown)
        text = _render_morning(pronoun, sections)
        if overflow >= len(original):
            break
    if len(text) >= 4096:
        text = text[:4092] + "…"
    return text


def _shown_task_numbers(text):
    """Numbers of the "n. ..." lines still present under the task heading."""
    marker = "📌 Việc khách hàng:\n"
    start = text.find(marker)
    if start < 0:
        return set()
    block = text[start + len(marker):].split("\n\n", 1)[0]
    numbers = set()
    for line in block.splitlines():
        head = line.split(". ", 1)[0]
        if head.isdigit():
            numbers.add(int(head))
    return numbers


def _task_button_number(button):
    """The "n." prefix of a numbered task button, else None."""
    text = button.get("text") if isinstance(button, dict) else getattr(button, "text", "")
    head = str(text or "").split(". ", 1)[0]
    return int(head) if head.isdigit() and ". " in str(text) else None


def build_morning_brief(pronoun, today_lines, sections, task_buttons=(),
                        checklist_lines=(), checklist_buttons=(),
                        stale_count=0, notify_followup=True,
                        notify_digest=True, show_stale=True, stale_names=(),
                        stale_listing_ids=(), demand_lines=(), demand_buttons=(),
                        funnel_lines=(), funnel_buttons=(),
                        market_lines=(), market_buttons=()):
    """Pure morning text/button assembly with one actionable stale fact.

    ``today_lines`` is already rendered text from the shared Today rows. The
    stale row belongs there; any legacy ``Tin cũ`` section is deliberately
    dropped so the fact cannot be duplicated.
    """
    visible = []
    stale_present = show_stale and (bool(stale_count) or any(
        "Tin cần làm mới" in line for line in today_lines))
    if show_stale and stale_count and not any("Tin cần làm mới" in line
                                               for line in today_lines):
        today_lines = list(today_lines) + [
            f"• Tin cần làm mới — {stale_count} căn quá 14 ngày"]
    if stale_names and stale_count:
        named = ", ".join(str(name) for name in list(stale_names)[:3])
        today_lines = [
            line + ": " + named if "Tin cần làm mới" in line else line
            for line in today_lines
        ]
    if today_lines:
        visible.append(("📌 Hôm nay", list(today_lines)))
    if funnel_lines:
        # H7 07/12: «Khách xem căn hôm qua» right after 📌 Hôm nay (spec 5.2); computed beforehand, only joined here.
        visible.append((FUNNEL_BRIEF["head"], list(funnel_lines)))
    visible.extend((heading, list(values)) for heading, values in sections
                   if heading != "🏠 Tin cũ")
    if checklist_lines:
        visible.append(("📌 Việc để lại từ hôm qua", list(checklist_lines)))
    if demand_lines:
        # DEMANDHOOK A-3: counts block; computed beforehand, only joined here.
        visible.append(("👀 Người đang tìm thuê", list(demand_lines)))
    if market_lines:
        visible.append(("📊 Bản tin thị trường", list(market_lines)))
    if not visible:
        return None

    text = _fit_morning_sections(pronoun, visible)

    specs = []
    if stale_present:
        if stale_listing_ids:
            listing_id = str(stale_listing_ids[0])
            specs.extend([
                {"text": "Mở căn", "web_app": "/listings/" + listing_id},
                {"text": "Vẫn còn", "callback_data": "stale:ok:" + listing_id},
                {"text": "Đã cho thuê", "callback_data": "stale:rented:" + listing_id},
            ])
            specs.append({"text": "Xử lý tin cũ", "callback_data": "stale:more:0"})
        else:
            specs.append({"text": "Xử lý tin cũ", "callback_data": "stale:more:0"})
    # BTNFIT2: a task button belongs to its numbered line; when the fitting cut
    # that line out of the text, the button goes too.
    shown = _shown_task_numbers(text)
    kept_buttons = [button for button in task_buttons
                    if _task_button_number(button) is None
                    or _task_button_number(button) in shown]
    specs.extend(spec for spec in (_button_spec(button) for button in kept_buttons[:3])
                 if spec.get("callback_data") != "stale:more:0")
    specs.extend(_button_spec(button) for button in checklist_buttons)
    # The block's own buttons and "Tắt bản tin sáng" have a reserved place: old buttons are cut to fit
    # around them, they are never pushed out (DEMANDHOOK review).
    demand_specs = ([dict(spec) for spec in funnel_buttons]
                    + [dict(spec) for spec in demand_buttons]
                    + [dict(spec) for spec in market_buttons])
    digest_off = ([{"text": "Tắt bản tin sáng", "callback_data": "notify:off:notify_digest"}]
                  if notify_digest else [])
    followup_off = ([{"text": "Tắt nhắc follow-up", "callback_data": "notify:off:notify_followup"}]
                    if notify_followup else [])
    room = max(0, 5 - len(digest_off))
    kept = (specs + followup_off)[:room]
    cut = min(len(specs), len(kept))
    return text, kept[:cut] + demand_specs + kept[cut:] + digest_off


# H7 07/12: the morning brief block «Khách xem căn hôm qua» (spec 5.2, approved verbatim). Every word of the block
# lives in this one table so a rewording never touches the logic below.
FUNNEL_BRIEF = {
    "head": "👀 Khách xem căn hôm qua",
    "totals": "• {opens} lượt mở link · {taps} lượt bấm liên hệ · {bookings} lịch hẹn",
    "hot": "• Xem nhiều, chưa ai đặt lịch: {title} ({opens} lượt mở / 7 ngày) — {hint}",
    "hint_price": "Giá cao hơn thị trường ~{pct}%",
    "hint_photos": "Mới có {count} ảnh",
    "hint_send": "Khách mở nhưng chưa hẹn",
    "btn_funnel": "Xem phễu",
    "btn_price": "Sửa giá",
    "btn_photos": "Thêm ảnh",
    "btn_send": "Gửi cho khách hợp",
    "untitled": "Căn {id}",
}


def funnel_brief_block(totals, hot_rows):
    """(lines, buttons) of the funnel block, or ([], []) when yesterday had no open (spec 3: no line just to say 0).

    totals = db.funnel.broker_funnel of yesterday (only opens / contact_taps / bookings are read: no client name ever
    reaches a pushed message, Khanh 8.1); hot_rows = db.funnel.hot_listings(limit=1). Lines are HTML-escaped."""
    from html import escape
    if not totals or int(totals.get("opens") or 0) < 1:
        return [], []
    t = FUNNEL_BRIEF
    lines = [t["totals"].format(opens=int(totals.get("opens") or 0), taps=int(totals.get("contact_taps") or 0),
                                bookings=int(totals.get("bookings") or 0))]
    buttons = [{"text": t["btn_funnel"], "web_app": "/dashboard?seen=brief"}]
    row = (list(hot_rows or []) or [None])[0]
    if row:
        lid = str(row["listing_id"])
        hint = row.get("hint") or {"kind": "send"}
        kind = hint.get("kind")
        if kind == "price":
            text = t["hint_price"].format(pct=int(hint.get("pct") or 0))
            button = {"text": t["btn_price"], "web_app": "/listings/%s/edit?field=price_vnd" % lid}
        elif kind == "photos":
            text = t["hint_photos"].format(count=int(hint.get("count") or 0))
            button = {"text": t["btn_photos"], "web_app": "/listings/%s/edit?field=photos" % lid}
        else:
            text = t["hint_send"]
            button = {"text": t["btn_send"], "web_app": "/listings/%s/clients" % lid}
        title = str(row.get("title") or "").strip() or t["untitled"].format(id=lid)
        lines.append(t["hot"].format(title=escape(title), opens=int(row.get("opens") or 0), hint=escape(text)))
        buttons.append(button)
    return lines, buttons


def _rows(conn, sql, values):
    return [dict(row) for row in conn.execute(sql, values).fetchall()]


def listings_created(broker_id, start_ts, end_ts, path=None):
    with closing(connect(path)) as conn:
        return conn.execute("SELECT COUNT(*) FROM tg_listings WHERE broker_id = ? AND status != 'draft' AND created_at >= ? AND created_at < ?", (broker_id, start_ts, end_ts)).fetchone()[0]


def listing_ids_created(broker_id, start_ts, end_ts, path=None):
    with closing(connect(path)) as conn:
        return [row[0] for row in conn.execute(
            "SELECT id FROM tg_listings WHERE broker_id = ? AND status != 'draft' "
            "AND created_at >= ? AND created_at < ?", (broker_id, start_ts, end_ts))]


def feedback_viewings(broker_id, now_ts, minimum_hours=1, maximum_hours=72, limit=5, path=None):
    with closing(connect(path)) as conn:
        return _rows(conn, "SELECT * FROM viewings WHERE broker_id = ? AND status = 'scheduled' AND scheduled_at <= ? AND scheduled_at > ? AND (feedback IS NULL OR feedback = '') ORDER BY scheduled_at DESC LIMIT ?", (broker_id, now_ts - minimum_hours * 3600, now_ts - maximum_hours * 3600, limit))


def deals_between(broker_id, start_ts, end_ts, path=None):
    with closing(connect(path)) as conn:
        return _rows(conn, "SELECT * FROM deals WHERE broker_id = ? AND closed_at >= ? AND closed_at < ? ORDER BY closed_at DESC", (broker_id, start_ts, end_ts))


def listing_brief(listing):
    try:
        parsed = json.loads(listing.get("parsed") or "{}")
    except (TypeError, ValueError):
        parsed = {}
    from .listing_rules import listing_display_name
    price = parsed.get("price_vnd")
    try:
        money = ("%g" % (float(price) / 1000000)) + "tr"
    except (TypeError, ValueError):
        money = "?"
    return listing_display_name(parsed) + " " + money
