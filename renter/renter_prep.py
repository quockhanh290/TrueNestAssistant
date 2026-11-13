"""Shared domain text and booked-viewing data for S8 renter preparation."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import datetime as dt
import json
from zoneinfo import ZoneInfo

import renter_offers
import renter_text
from db import post_lang


VN = ZoneInfo("Asia/Ho_Chi_Minh")
LANGS = ("vi", "en", "ru", "zh", "ko")
EVENING_KIND = "notice:prep_evening"
SOON_KIND = "notice:prep_soon"
QUESTION_KEYS = tuple(f"prep_q{number}" for number in range(1, 8))
CHECK_KEYS = tuple(f"prep_c{number}" for number in range(1, 5))
_WEEKDAYS = {
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "vi": ("T2", "T3", "T4", "T5", "T6", "T7", "CN"),
    "ru": ("пн", "вт", "ср", "чт", "пт", "сб", "вс"),
    "zh": ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
    "ko": ("월", "화", "수", "목", "금", "토", "일"),
}


def language(value):
    return value if value in LANGS else "vi"


def viewing_day(value):
    """Vietnam calendar day used as the evening notice's idempotency ref."""
    return dt.datetime.fromtimestamp(float(value), VN).date().isoformat()


def evening_due(value):
    day = dt.datetime.fromtimestamp(float(value), VN).date() - dt.timedelta(days=1)
    return dt.datetime.combine(day, dt.time(20), VN).timestamp()


def date_label(value, lang):
    local = dt.datetime.fromtimestamp(float(value), VN)
    lang = language(lang)
    return f"{_WEEKDAYS[lang][local.weekday()]} {local:%d/%m}"


def _listing_titles(conn, listing_ids, lang):
    titles = []
    for listing_id in listing_ids:
        row = conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
        if not row:
            continue
        try:
            parsed = json.loads(row["parsed"] or "{}")
        except (TypeError, ValueError):
            parsed = {}
        titles.append(renter_offers.safe_title(parsed, lang))
    return titles


def booked_viewings(conn, request_id, lang, *, day=None, viewing_id=None):
    """Return current booked viewings, with public names and language-safe titles."""
    rows = conn.execute(
        "SELECT i.viewing_id,i.broker_id,i.slot_at,b.display_name,b.name,v.listing_ids"
        " FROM renter_contact_intents i JOIN brokers b ON b.user_id=i.broker_id"
        " LEFT JOIN viewings v ON v.id=i.viewing_id"
        " WHERE i.request_id=? AND i.status='booked' AND i.viewing_id IS NOT NULL"
        " AND i.slot_at IS NOT NULL ORDER BY i.slot_at,i.viewing_id",
        (request_id,)).fetchall()
    result = []
    for row in rows:
        if day is not None and viewing_day(row["slot_at"]) != day:
            continue
        if viewing_id is not None and row["viewing_id"] != viewing_id:
            continue
        try:
            listing_ids = json.loads(row["listing_ids"] or "[]")
        except (TypeError, ValueError):
            listing_ids = []
        if not listing_ids:
            listing_ids = [item[0] for item in conn.execute(
                "SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?"
                " ORDER BY created_at,listing_id", (request_id, row["broker_id"]))]
        public_name = renter_offers.public_broker_name(
            row["display_name"] or row["name"] or "", language(lang))
        if language(lang) != "vi":
            public_name = post_lang.fold_place_name(public_name)
        result.append({"viewing_id": row["viewing_id"], "broker_id": row["broker_id"],
                       "slot_at": float(row["slot_at"]), "broker_name": public_name,
                       "titles": _listing_titles(conn, listing_ids, language(lang))})
    return result


def build_texts(lang, kind, viewings=()):
    """Build approved S8 copy for both Telegram and the renter mini app."""
    lang = language(lang)
    questions = [renter_text.get(key, lang) for key in QUESTION_KEYS]
    checks = [renter_text.get(key, lang) for key in CHECK_KEYS]
    common = {
        "questions_head": renter_text.get("prep_questions_head", lang),
        "questions": questions,
        "checks": checks,
        "view_schedule": renter_text.get("prep_view_schedule", lang),
        "show_questions": renter_text.get("prep_show_questions", lang),
        "tips_line": renter_text.get("prep_tips_line", lang),
    }
    if kind in ("schedule:tips", "callback:prep_questions"):
        body = common["questions_head"] + "\n" + "\n".join(
            f"{index}. {value}" for index, value in enumerate(questions, 1))
        return {**common, "body": body}
    viewings = list(viewings)
    if kind == EVENING_KIND:
        if not viewings:
            return {**common, "body": ""}
        first = viewings[0]
        head_key = "prep_evening_one" if len(viewings) == 1 else "prep_evening_many"
        lines = [renter_text.get(head_key, lang, date=date_label(first["slot_at"], lang),
                                 n=len(viewings))]
        for item in viewings:
            lines.append(renter_text.get(
                "prep_evening_item", lang,
                time=dt.datetime.fromtimestamp(item["slot_at"], VN).strftime("%H:%M"),
                homes=", ".join(item["titles"]), broker=item["broker_name"]))
        lines.extend(("", common["questions_head"]))
        lines.extend(f"{index}. {value}" for index, value in enumerate(questions, 1))
        return {**common, "body": "\n".join(lines)}
    if kind == SOON_KIND:
        if len(viewings) != 1:
            return {**common, "body": ""}
        item = viewings[0]
        lines = [renter_text.get(
            "prep_soon_head", lang, broker=item["broker_name"],
            time=dt.datetime.fromtimestamp(item["slot_at"], VN).strftime("%H:%M"))]
        lines.extend("✅ " + value for value in checks)
        return {**common, "body": "\n".join(lines)}
    raise KeyError(kind)
