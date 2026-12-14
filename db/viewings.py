"""Viewing appointments."""
from contextlib import closing
import datetime
import html
import re
import sqlite3
import uuid

from .core import connect, _now
from .vntime import VN_TZ
import json

from .validate import choice, to_epoch, to_id_list



VIEWING_STATUSES = ("scheduled", "pending", "done", "cancelled")
# "pending" = booked by the end client on the public share page, waiting for
# the broker (Chờ xác nhận). It is open like "scheduled" and shows in every
# list, but it never counts for the overlap warning and never gets a
# reminder: every reminder query reads status = 'scheduled' only.
OPEN_VIEWING_STATUSES = ("scheduled", "pending")
_STATUS_LABELS = {"scheduled": "Đã hẹn", "pending": "Chờ xác nhận",
                  "done": "Đã xem", "cancelled": "Đã hủy",
                  "past": "Đã qua giờ hẹn"}
# A scheduled viewing in the past without feedback is "awaiting feedback"
# for this long, then it moves to "past".
AWAITING_FEEDBACK_HOURS = 72

# VIEWFUTURE: a result (happened / no_show / per-home outcome) is written only from RESULT_EARLY_GRACE_S before the
# appointment on (the renter may arrive early, clocks drift). One rule for bot, web and domain writers.
RESULT_EARLY_GRACE_S = 15 * 60
RESULT_TOO_EARLY_TEXT = "Chưa tới giờ hẹn nên chưa ghi kết quả được ạ. Sau giờ hẹn mình ghi nhé."


def result_too_early(scheduled_at, now=None):
    """True when a viewing at scheduled_at (epoch, None = no time) is still more than the grace before its time."""
    if scheduled_at is None:
        return False
    now = _now() if now is None else now
    try:
        return float(now) < float(scheduled_at) - RESULT_EARLY_GRACE_S
    except (TypeError, ValueError):
        return False


def day_part(scheduled_at, now=None):
    """Return the broker-facing Vietnam day phrase for a viewing."""
    if now is None:
        from . import vntime
        now = vntime.now()
    day = datetime.datetime.fromtimestamp(scheduled_at, VN_TZ).date()
    today = now.astimezone(VN_TZ).date()
    if day == today:
        hour = datetime.datetime.fromtimestamp(scheduled_at, VN_TZ).hour
        if hour < 12:
            return "Sáng nay"
        if hour < 18:
            return "Chiều nay"
        return "Tối nay"
    if (today - day).days == 1:
        return "Hôm qua"
    weekdays = ("Chủ nhật", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7")
    return f"{weekdays[day.weekday() + 1 if day.weekday() < 6 else 0]}, {day:%d/%m}"


def status_label(status):
    """One public/bot label for a viewing status."""
    return _STATUS_LABELS.get(status, status)


def _timestamp(value):
    """Return an epoch value for either a datetime or an existing epoch."""
    if value is None:
        from . import vntime
        value = vntime.now()
    return value.timestamp() if hasattr(value, "timestamp") else float(value)


def _has_seen_answer(conn, viewing_id):
    """Whether this viewing currently has a renter answer proving a visit."""
    if not viewing_id:
        return False
    try:
        return conn.execute(
            "SELECT 1 FROM renter_debrief WHERE viewing_id = ?"
            " AND verdict != 'not_viewed' LIMIT 1", (viewing_id,)
        ).fetchone() is not None
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc).lower():
            raise
        return False


def viewing_state(viewing, now=None, conn=None, path=None):
    """Work out the broker-facing state without changing stored data."""
    viewing = viewing or {}
    status = viewing.get("status")
    if status != "scheduled":
        return status

    def calculate(connection):
        if _has_seen_answer(connection, viewing.get("id")):
            return "done"
        scheduled_at = viewing.get("scheduled_at")
        if scheduled_at is not None and _timestamp(now) >= float(scheduled_at) + 3600:
            return "past"
        return "scheduled"

    if conn is not None:
        return calculate(conn)
    with closing(connect(path)) as connection:
        return calculate(connection)


def seen_listing_ids(client, conn=None, path=None):
    """Union stored viewed homes with this client's currently seen S9 homes."""
    client = client or {}
    values = list(client.get("viewed_listings") or [])
    seen = {str(v.get("id") if isinstance(v, dict) else v) for v in values}

    def add_answers(connection):
        try:
            rows = connection.execute(
                "SELECT DISTINCT d.listing_id FROM renter_debrief d"
                " JOIN viewings v ON v.id = d.viewing_id"
                " WHERE v.client_id = ? AND d.verdict != 'not_viewed'"
                " ORDER BY d.listing_id", (client.get("id"),)
            ).fetchall()
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc).lower():
                raise
            rows = []
        for row in rows:
            listing_id = row["listing_id"]
            if str(listing_id) not in seen:
                seen.add(str(listing_id))
                values.append(listing_id)
        return values

    if not client.get("id"):
        return values
    if conn is not None:
        return add_answers(conn)
    with closing(connect(path)) as connection:
        return add_answers(connection)


class _StatusLabelAlias(dict):
    """Legacy mapping whose reads still use the public label owner.

    Bot screens in earlier rounds import ``VIEWING_STATUS_LABEL`` directly.
    Keep that compatibility alias while ensuring their visible status labels
    have the same owner as the web payloads.
    """
    def __getitem__(self, status):
        return status_label(status)

    def get(self, status, default=None):
        label = status_label(status)
        return default if label is None else label


# Compatibility alias used by feat_viewings.py, feat_clients.py and existing
# tests; new callers must use status_label().
VIEWING_STATUS_LABEL = _StatusLabelAlias(_STATUS_LABELS)


def _share_date_text(value):
    """Broker-facing short date, always using the Vietnam calendar."""
    try:
        day = datetime.date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return str(value or "chưa chọn ngày")
    weekdays = ("Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật")
    return f"{weekdays[day.weekday()]}, {day.day}/{day.month}"


_SHARE_STATUS_TEXT = {
    "submitted": "đang đăng", "uncertain": "cần xác nhận", "active": "đang trống",
    "negotiating": "đang đàm phán", "deposited": "đã cọc",
}


def format_share_booking_lines(booking):
    """Build HTML-safe broker notification lines for feat_notify to use."""
    booking = dict(booking or {})
    label = booking.get("listing_label")
    if not label and booking.get("listing_id"):
        try:
            from . import deals
            label = deals.deal_listing_label(
                booking.get("broker_id"), {"listing_id": booking.get("listing_id")})
        except Exception:
            label = ""
        # Legacy payloads may still contain the old placeholder suffix.  It is
        # not a usable display name, so resolve the canonical listing name.
        if isinstance(label, str) and label.rstrip().endswith("?"):
            label = ""
        if not label:
            try:
                from .listings import get_listing
                row = get_listing(booking.get("listing_id")) or {}
                from .listing_rules import listing_display_name
                label = listing_display_name(row.get("parsed") or {})
            except Exception:
                label = ""
    if not label:
        from .listing_rules import listing_display_name
        label = listing_display_name({})
    home = viewing_homes(
        booking.get("broker_id"), [booking.get("listing_id")]
    ) if booking.get("broker_id") and booking.get("listing_id") else []
    home = home[0] if home else {}
    label = html.escape(str(home.get("title") or label))
    price = html.escape(str(home.get("price") or ""))
    address = html.escape(str(home.get("address_short") or ""))
    name = html.escape(str(booking.get("name") or ""))
    phone = html.escape(str(booking.get("phone") or ""))
    from .share import CONTACT_CHANNEL_LABEL
    channel = CONTACT_CHANNEL_LABEL.get(booking.get("contact_channel") or "call", "Gọi")
    if booking.get("phone_hidden"):
        from .brokers import broker_pronoun
        you = broker_pronoun(booking.get("broker_id"))
        phone += f" · Khách chọn {html.escape(channel)}, số hiện sau khi {you} xác nhận"
    elif booking.get("contact_channel"):
        phone += f" · Khách chọn {html.escape(channel)}"
    preferred_date = booking.get("display_date") or _share_date_text(
        booking.get("preferred_date"))
    from .viewing_bands import band_line_vi
    band_line = band_line_vi(booking.get("preferred_band"), booking.get("preferred_from"))
    wanted = html.escape(str(preferred_date)) + (f" · {html.escape(band_line)}" if band_line else "")
    lines = [
        "📅 <b>Khách vừa đặt lịch xem!</b>", "", f"👤 {name}",
        f"📱 {phone}", f"🏠 {label}" + (f" · {price}" if price else ""),
        f"📅 Muốn xem: {wanted}",
    ]
    if address:
        lines.insert(5, f"📍 {address}")
    status = _SHARE_STATUS_TEXT.get(booking.get("listing_status"))
    if status:
        lines.append(f"📌 Trạng thái tin: {html.escape(status)}")
    note = booking.get("note")
    if isinstance(note, str) and note:
        lines.append(f"📝 Ghi chú: {html.escape(note)}")
    return lines


def viewing_homes(broker_id, listing_ids, *, photo_token=None, path=None):
    """Broker-owned, non-deleted homes attached to a viewing, in viewing order."""
    ids = list(dict.fromkeys(x for x in (listing_ids or []) if isinstance(x, str) and x))
    if not ids or broker_id is None:
        return []
    marks = ",".join("?" for _ in ids)
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT * FROM tg_listings WHERE broker_id=? AND status!='deleted' "
                f"AND id IN ({marks})", [broker_id, *ids]
            ).fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc).lower():
            raise
        return []
    by_id = {}
    from . import listing_rules, money
    from .listings import _listing_dict
    for raw in rows:
        row = _listing_dict(raw)
        parsed = row.get("parsed") or {}
        summary = listing_rules.listing_summary_fields(
            row, photo_token=photo_token, viewer_id=broker_id)
        photo = next((p for p in summary.get("photos") or [] if p.get("web_url")), None)
        street = str(parsed.get("street") or "").strip()
        area = str(parsed.get("ward") or parsed.get("district") or "").strip()
        address = ", ".join(x for x in (street, area) if x)[:60]
        by_id[row["id"]] = {
            "id": row["id"],
            "title": listing_rules.listing_display_name(parsed),
            "price": money.price_text(parsed) or "",
            "address_short": address,
            "thumb": ((photo.get("thumbnail") or photo.get("web_url")) if photo else None),
        }
    return [by_id[lid] for lid in ids if lid in by_id]


def _notice_context(viewing, path=None):
    """Share-page language and contact names used by the broker's copy-ready notice."""
    from . import brokers, share, send_message
    booking = share.booking_for_viewing(viewing.get("id"), path=path)
    page = share.get_share_page_any(booking.get("token"), path=path) if booking else None
    broker = brokers.get_broker(viewing.get("broker_id"), path=path) or {}
    lang = share.booking_language(booking, page)      # NOTICELANG 13/12: link lang, else the renter's consent_lang, else vi
    # No name on file: address the renter like every other renter text (unknown gender -> "anh/chị").
    fallback = send_message.client_pronoun(None) if lang == "vi" else "there"
    return {
        "name": (booking or {}).get("name") or viewing.get("client_name") or fallback,
        "broker": brokers.broker_display_name(broker) or "môi giới",
        "phone": broker.get("phone") or broker.get("zalo") or "",
        "lang": lang,
        "has_name": bool((booking or {}).get("name") or viewing.get("client_name")),
    }


_NOTICE_WEEKDAYS = {
    "vi": ("Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"),
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "ru": ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"),
    "ko": ("월", "화", "수", "목", "금", "토", "일"),
    "zh": ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
}


def time_notice_text(viewing, homes, *, lang=None, path=None):
    """Copy-ready confirmed-viewing notice; Telegram copy_text allows at most 256 characters."""
    viewing = dict(viewing or {})
    if viewing.get("status") != "scheduled" or viewing.get("scheduled_at") is None:
        return None
    ctx = _notice_context(viewing, path=path)
    code = lang or ctx["lang"]
    code = code if code in _NOTICE_WEEKDAYS else "en"
    use_vi = code == "vi"
    at = datetime.datetime.fromtimestamp(float(viewing["scheduled_at"]), VN_TZ)
    weekday = _NOTICE_WEEKDAYS[code][at.weekday()]
    # NOTICELANG2 13/12: Korean puts the weekday in brackets.
    when = (f"{at:%H:%M} ({weekday}) {at:%d/%m}" if code == "ko"
            else f"{at:%H:%M} {weekday} {at:%d/%m}")
    name, named = ctx["name"], ctx.get("has_name", True)
    home = (homes or [{}])[0]
    title, price = str(home.get("title") or ""), str(home.get("price") or "")
    address = str(home.get("address_short") or "")

    def build(with_price=True, addr=address):
        home_line = f"🏠 {title}" + (f" · {price}" if with_price and price else "")
        address_line = f"📍 {addr}" if addr else ""
        if use_vi:
            lines = [f"Chào {ctx['name']}, em chốt lịch xem nhà {when}.", home_line,
                     address_line, f"Có gì {ctx['name']} gọi em: {ctx['broker']} {ctx['phone']}."]
        elif code == "ru":
            first = (f"Здравствуйте, {name}! Просмотр подтверждён: {when}." if named
                     else f"Здравствуйте! Просмотр подтверждён: {when}.")
            lines = [first, home_line, address_line,
                     f"Вопросы? Звоните: {ctx['broker']} {ctx['phone']}."]
        elif code == "ko":
            first = (f"{name}님, 안녕하세요. 집 보기 일정이 {when}(으)로 확정되었습니다." if named
                     else f"안녕하세요. 집 보기 일정이 {when}(으)로 확정되었습니다.")
            lines = [first, home_line, address_line, f"문의: {ctx['broker']} {ctx['phone']}"]
        elif code == "zh":
            first = (f"{name}您好，看房时间已确认：{when}。" if named
                     else f"您好，看房时间已确认：{when}。")
            lines = [first, home_line, address_line,
                     f"如有问题请联系：{ctx['broker']} {ctx['phone']}。"]
        else:
            lines = [f"Hi {ctx['name']}, your viewing is confirmed for {when}.", home_line,
                     address_line, f"Questions? Call me: {ctx['broker']} {ctx['phone']}."]
        return "\n".join(x for x in lines if x)

    text = build()
    if len(text) > 256:
        text = build(False)
    if len(text) > 256 and address:
        overflow = len(text) - 256
        text = build(False, address[:max(0, len(address) - overflow - 1)].rstrip() + "…")
    return text[:256]


def create_viewing(broker_id, client_id=None, client_name="", listing_id=None,
                   listing_ids=None, scheduled_at=None, notes="", path=None,
                   status="scheduled", connection=None):
    """Create a viewing. listing_ids (list) is the multi-listing field;
    listing_id is kept for backward compatibility (first of the list).
    status is "scheduled" (broker) or "pending" (end-client booking)."""
    choice(status, "status", OPEN_VIEWING_STATUSES)
    viewing_id = "vw:" + uuid.uuid4().hex[:12]
    now = _now()
    ids = to_id_list(listing_ids, "listing_ids")
    scheduled_at = to_epoch(scheduled_at, "scheduled_at")
    if listing_id is not None and not isinstance(listing_id, str):
        to_id_list(listing_id, "listing_id")     # raises FieldError
    if listing_id and listing_id not in ids:
        ids.insert(0, listing_id)
    def insert(conn):
        if client_id:
            owned = conn.execute(
                "SELECT 1 FROM clients WHERE id = ? AND broker_id = ?",
                (client_id, broker_id),
            ).fetchone()
            if not owned:
                return None
        conn.execute(
            "INSERT INTO viewings (id, broker_id, client_id, client_name,"
            " listing_id, listing_ids, scheduled_at, status, notes, feedback,"
            " created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)",
            (viewing_id, broker_id, client_id, client_name, ids[0] if ids else None,
             json.dumps(ids, ensure_ascii=False), scheduled_at or now, status, notes,
             now, now),
        )
        try:        # BOOKALL: one row per home, state follows the visit
            from . import viewing_listings
            viewing_listings.insert_rows(conn, viewing_id, ids, viewing_listings.state_for_status(status), now=now)
        except sqlite3.OperationalError:
            pass
        return viewing_id
    if connection is None:
        with closing(connect(path)) as conn:
            result = insert(conn)
            conn.commit()
            return result
    return insert(connection)


# BWFIX2 C (28/11): the booking note "Khách chưa chọn giờ, anh gọi khách để chốt giờ." only holds while
# the booking waits for the broker.  Once the broker picked the hour it is false, so it is dropped on
# confirm/reschedule and never shown for a viewing that is no longer pending (older rows too).
_NO_TIME_HEAD = "Khách chưa chọn giờ, "
_NO_TIME_TAIL = " gọi khách để chốt giờ."


def drop_no_time_note(notes):
    """notes without the "Khách chưa chọn giờ" line (any pronoun in the middle)."""
    lines = str(notes or "").split("\n")
    kept = [line for line in lines
            if not (line.startswith(_NO_TIME_HEAD) and line.endswith(_NO_TIME_TAIL)
                    and len(line) <= len(_NO_TIME_HEAD) + len(_NO_TIME_TAIL) + 12)]
    return "\n".join(kept).strip("\n")


def _parse_viewing_row(row):
    d = dict(row)
    if d.get("status") not in (None, "pending") and isinstance(d.get("notes"), str):
        d["notes"] = drop_no_time_note(d["notes"])
    # Legacy share bookings stored a private sb:<hex> id in the note.  Keep
    # the provenance label for broker/client reads, but never expose the id.
    if isinstance(d.get("notes"), str):
        import re
        d["notes"] = re.sub(
            r"(Đặt từ trang chia sẻ)\s*:\s*sb:[0-9a-fA-F]+",
            r"\1", d["notes"])
    try:
        d["listing_ids"] = json.loads(d.get("listing_ids") or "[]")
    except (ValueError, TypeError):
        d["listing_ids"] = []
    if not d["listing_ids"] and d.get("listing_id"):
        d["listing_ids"] = [d["listing_id"]]
    return d


def get_viewing(viewing_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM viewings WHERE id = ?", (viewing_id,)
        ).fetchone()
        conn.close()
        return _parse_viewing_row(row) if row else None


def list_viewings(broker_id, upcoming_only=True, limit=20, path=None):
    """Upcoming viewings, soonest first: scheduled ones in the future, plus
    every pending (end-client booking) one, whatever its time, so a booking
    waiting for the broker never drops out of the list."""
    with closing(connect(path)) as conn:
        if upcoming_only:
            rows = conn.execute(
                "SELECT * FROM viewings WHERE broker_id = ?"
                " AND (status = 'pending' OR (status = 'scheduled'"
                " AND scheduled_at >= ?)) ORDER BY scheduled_at ASC LIMIT ?",
                (broker_id, _now(), limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM viewings WHERE broker_id = ?"
                " ORDER BY scheduled_at DESC LIMIT ?",
                (broker_id, limit),
            ).fetchall()
        conn.close()
        return [_parse_viewing_row(r) for r in rows]


def update_viewing(viewing_id, path=None, **fields):
    allowed = {"client_id", "client_name", "listing_id", "listing_ids",
               "scheduled_at", "status", "notes", "feedback",
               "preferred_band"}
    if "listing_ids" in fields:
        fields["listing_ids"] = json.dumps(
            to_id_list(fields["listing_ids"], "listing_ids"),
            ensure_ascii=False)
    if "scheduled_at" in fields:
        fields["scheduled_at"] = to_epoch(fields["scheduled_at"],
                                          "scheduled_at", allow_none=False)
    if "status" in fields:
        choice(fields["status"], "status", VIEWING_STATUSES)
    sets = ", ".join(f"{k} = ?" for k in fields if k in allowed)
    if not sets:
        return False
    vals = [fields[k] for k in fields if k in allowed]
    sets += ", updated_at = ?"
    vals.append(_now())
    vals.append(viewing_id)
    with closing(connect(path)) as conn:
        cur = conn.execute(
            f"UPDATE viewings SET {sets} WHERE id = ?", vals
        )
        conn.commit()
        conn.close()
        changed = cur.rowcount > 0
    if changed and "listing_ids" in fields:        # BOOKALL: viewing_listings follows the list
        from . import viewing_listings
        status = (get_viewing(viewing_id, path=path) or {}).get("status")
        viewing_listings.sync_listing_ids(viewing_id, json.loads(fields["listing_ids"]), status, path=path)
    return changed


def is_no_show(viewing):
    """Whether a closed viewing carries the shared no-show outcome."""
    return "Khách không đến" in str((viewing or {}).get("notes") or "")


def delete_viewing(viewing_id, path=None):
    with closing(connect(path)) as conn:
        cur = conn.execute("DELETE FROM viewings WHERE id = ?", (viewing_id,))
        try:
            conn.execute("DELETE FROM viewing_listings WHERE viewing_id = ?", (viewing_id,))
        except sqlite3.OperationalError:
            pass
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def due_viewings(within_seconds=3600, path=None):
    """Scheduled viewings starting within the next N seconds — for reminders."""
    now = _now()
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT v.*, b.username, b.display_name FROM viewings v"
            " JOIN brokers b ON b.user_id = v.broker_id"
            " WHERE v.status = 'scheduled'"
            " AND v.scheduled_at > ? AND v.scheduled_at <= ?"
            " ORDER BY v.scheduled_at ASC",
            (now, now + within_seconds),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def due_feedback_viewings(hours_after=0, hours_before=24, path=None):
    """Viewings that ended hours_after..hours_before ago, still scheduled
    and without feedback — prompt the broker for post-viewing feedback."""
    now = _now()
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT v.*, b.username, b.display_name FROM viewings v"
            " JOIN brokers b ON b.user_id = v.broker_id"
            " WHERE v.status = 'scheduled'"
            " AND v.scheduled_at <= ? AND v.scheduled_at > ?"
            " AND (v.feedback IS NULL OR v.feedback = '')"
            " ORDER BY v.scheduled_at DESC",
            (now - hours_after * 3600, now - hours_before * 3600),
        ).fetchall()
        conn.close()
        return [_parse_viewing_row(r) for r in rows]


def unfeedbacked_viewings(broker_id, min_hours=24, max_hours=72, path=None):
    """Past viewings (min..max hours ago) still missing feedback — nag list."""
    now = _now()
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE broker_id = ? AND status = 'scheduled'"
            " AND scheduled_at <= ? AND scheduled_at > ?"
            " AND (feedback IS NULL OR feedback = '')"
            " ORDER BY scheduled_at DESC",
            (broker_id, now - min_hours * 3600, now - max_hours * 3600),
        ).fetchall()
        conn.close()
        return [_parse_viewing_row(r) for r in rows]


def client_viewings(client_id, path=None, broker_id=None):
    """All viewings for a client, newest first, including the ones without
    a listing (a listing is optional, RV V4)."""
    with closing(connect(path)) as conn:
        sql = "SELECT * FROM viewings WHERE client_id = ?"
        vals = [client_id]
        if broker_id is not None:
            sql += " AND broker_id = ?"
            vals.append(broker_id)
        sql += " ORDER BY scheduled_at DESC"
        rows = conn.execute(sql, vals).fetchall()
        conn.close()
        return [_parse_viewing_row(r) for r in rows]


def viewings_between(broker_id, start_ts, end_ts, path=None):
    """Viewings scheduled within [start_ts, end_ts) — for daily summary."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE broker_id = ?"
            " AND scheduled_at >= ? AND scheduled_at < ?"
            " ORDER BY scheduled_at ASC",
            (broker_id, start_ts, end_ts),
        ).fetchall()
        conn.close()
        return [_parse_viewing_row(r) for r in rows]


def list_viewings_between(broker_id, start_ts, end_ts, limit=200, path=None):
    """All of a broker's viewings with start_ts <= scheduled_at < end_ts,
    any status, earliest first (used for "today" in Vietnam time)."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE broker_id = ?"
            " AND scheduled_at >= ? AND scheduled_at < ?"
            " ORDER BY scheduled_at ASC LIMIT ?",
            (broker_id, start_ts, end_ts, limit),
        ).fetchall()
        conn.close()
        return [_parse_viewing_row(r) for r in rows]


def overlapping_viewings(broker_id, scheduled_at, *, exclude_id=None,
                         window=3600, path=None):
    """Scheduled (confirmed) viewings within [t - window, t + window).
    Cancelled, done and pending viewings never count (RV V10)."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE broker_id = ? AND status = 'scheduled'"
            " AND scheduled_at >= ? AND scheduled_at < ? AND id != ?"
            " ORDER BY scheduled_at ASC",
            (broker_id, scheduled_at - window, scheduled_at + window,
             exclude_id or ""),
        ).fetchall()
        conn.close()
        return [_parse_viewing_row(r) for r in rows]


def viewings_overview(broker_id, now=None, past_limit=50, path=None):
    """The one viewing overview for the bot /viewings screen and
    GET /api/viewings: {"upcoming", "awaiting_feedback", "past"}.

    upcoming: list_viewings(upcoming_only=True) (scheduled in the future,
    every pending one), soonest first.
    awaiting_feedback: scheduled, already started less than
    AWAITING_FEEDBACK_HOURS ago, no feedback yet, newest first.
    past: everything else, newest first, at most past_limit rows.
    answered_unrecorded: scheduled viewings the renter answered (state done)
    that the broker has not recorded; they also sit in past, never in
    awaiting_feedback (VIEWDONEFIX)."""
    import time as _time
    now = _time.time() if now is None else now
    upcoming = list_viewings(broker_id, upcoming_only=True, limit=10000,
                             path=path)
    seen = {v["id"] for v in upcoming}
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE broker_id = ?"
            " ORDER BY scheduled_at DESC", (broker_id,)).fetchall()
        conn.close()
    awaiting, past, answered = [], [], []
    floor = now - AWAITING_FEEDBACK_HOURS * 3600
    with closing(connect(path)) as conn:
        for row in rows:
            v = _parse_viewing_row(row)
            if v["id"] in seen:
                continue
            waiting = (v.get("status") == "scheduled"
                       and floor < (v.get("scheduled_at") or 0) < now
                       and not (v.get("feedback") or "").strip())
            if waiting and _has_seen_answer(conn, v["id"]):
                # The renter answered S9 (state done): not "waiting" any more, but
                # the broker may still record feedback, so it is listed apart.
                answered.append(v)
                past.append(v)
                continue
            if waiting:
                awaiting.append(v)
            elif len(past) < past_limit:
                past.append(v)
    return {"upcoming": upcoming, "awaiting_feedback": awaiting, "past": past,
            "answered_unrecorded": answered}


def viewing_listing_candidates(broker_id, client_id, path=None):
    """Compatibility wrapper around the canonical picker order."""
    from .send_rules import picker_listing_ids
    return picker_listing_ids(broker_id, client_id, path=path)
