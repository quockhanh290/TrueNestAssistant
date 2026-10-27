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
    return {"text": getattr(button, "text", ""),
            "callback_data": getattr(button, "callback_data", None)}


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


def build_morning_brief(pronoun, today_lines, sections, task_buttons=(),
                        checklist_lines=(), checklist_buttons=(),
                        stale_count=0, notify_followup=True,
                        notify_digest=True, show_stale=True, stale_names=(),
                        stale_listing_ids=()):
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
    visible.extend((heading, list(values)) for heading, values in sections
                   if heading != "🏠 Tin cũ")
    if checklist_lines:
        visible.append(("📌 Việc để lại từ hôm qua", list(checklist_lines)))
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
    specs.extend(spec for spec in (_button_spec(button) for button in task_buttons[:3])
                 if spec.get("callback_data") != "stale:more:0")
    specs.extend(_button_spec(button) for button in checklist_buttons)
    if notify_followup:
        specs.append({"text": "Tắt nhắc follow-up",
                      "callback_data": "notify:off:notify_followup"})
    if notify_digest:
        specs.append({"text": "Tắt bản tin sáng",
                      "callback_data": "notify:off:notify_digest"})
    return text, specs[:5]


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
    bedrooms = parsed.get("bedrooms")
    room = "Studio" if bedrooms == 0 else (str(int(bedrooms)) + "PN" if bedrooms else "?PN")
    place = parsed.get("building_name") or parsed.get("district") or "?"
    price = parsed.get("price_vnd")
    try:
        money = ("%g" % (float(price) / 1000000)) + "tr"
    except (TypeError, ValueError):
        money = "?"
    return room + " " + place + " " + money
