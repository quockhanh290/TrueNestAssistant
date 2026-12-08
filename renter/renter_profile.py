"""Renter profile aggregation and erasure rules; no HTTP or Telegram imports."""
from contextlib import closing

from db import renter, renter_ended
from db.core import connect, _now
from renter import broker_review
from renter import renter_hub
from renter import renter_kept
from renter import renter_rules
from renter import renter_stock
from renter import renter_text


def _stamp(value):
    return value.timestamp() if hasattr(value, "timestamp") else float(value)


LANGUAGE_NAMES = {"vi": "Tiếng Việt", "en": "English", "ru": "Русский", "zh": "中文", "ko": "한국어"}


def _money_range(view, lang):
    values = []
    for key in ("min_price", "max_price"):
        value = view.get(key)
        if value is not None:
            values.append(renter_text.money(value / 1_000_000, lang, short=True))
    return " - ".join(values) if values else "—"


def _move_in_month(value, lang, created_at=None):
    import datetime as dt
    try:
        day = dt.date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return "—"
    # UXFIX 21/11: a move-in month before the month the request was made is a guessed year (staging stored Dec 2024 for
    # "early December", fixed at the source by PRODFIX 19/11 for new requests); never show it as the renter's wish.
    try:
        made = dt.datetime.fromtimestamp(float(created_at), dt.timezone(dt.timedelta(hours=7)))
    except (TypeError, ValueError, OverflowError, OSError):
        made = None
    if made and (day.year, day.month) < (made.year, made.month):
        return "—"
    if lang == "en":
        return f"{renter_text._MONTHS_EN[day.month - 1]} {day.year}"
    if lang == "ru":
        return f"{day.month:02d}.{day.year}"
    if lang == "zh":
        return f"{day.year}年{day.month}月"
    if lang == "ko":
        return f"{day.year}년 {day.month}월"
    return f"{day.month:02d}/{day.year}"


def page(tg_id, first_name=None, now=None, path=None):
    """Build the profile from the newest live request, else the newest ended request."""
    renter.migrate(path)
    stamp = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM renter_requests WHERE renter_telegram_id=?"
            " ORDER BY CASE WHEN status IN ('open','proposed','chosen') THEN 0 ELSE 1 END,"
            " created_at DESC,rowid DESC", (tg_id,)).fetchall()
        if not rows:
            lang = renter_rules.preferred_language(tg_id, fallback="en")
            return {"lang": lang, "texts": renter_text.hub_texts(lang, preserve_profile_slots=True), "profile": None}
        newest = dict(rows[0])
        lang = renter_rules.preferred_language(request=newest, fallback="en")
        live = {"open", "proposed", "chosen"}
        open_count = sum(1 for row in rows if row["status"] in live)
        closed_count = len(rows) - open_count
    request = renter.get_request(newest["id"])
    view = renter_rules.edit_view(request)
    history = renter_hub.history(tg_id, newest["id"], stamp) or {"homes": []}
    homes = history["homes"]
    name = renter_rules.redact_phones(str(first_name or "").strip())[:40].strip() or None
    rid = newest["id"]
    kept = renter_kept.page(tg_id, rid, stamp) or {"homes": []}
    profile = {
        "name": name,
        "language": lang,                     # LANGMIX: the language the screen is in, not the request's own
        "language_text": LANGUAGE_NAMES.get(lang, lang.upper()),
        "need": {"request_id": rid, "status": newest["status"], "open": newest["status"] in live,
                 "summary": renter_stock._summary(request, lang), "areas": [renter_rules.place_label(area, lang) for area in view["areas"]],
                 "bedrooms": view["accepted_bedrooms"], "budget_text": _money_range(view, lang),
                 "move_in": view["move_in"], "move_in_text": _move_in_month(view["move_in"], lang, newest.get("created_at")),
                 "pets": view["pets"] == "allowed"},
        "kept": {"path": "/kept/" + rid, "count": len(kept["homes"])},
        "requests": {"path": "/request/" + rid, "open": open_count, "closed": closed_count},
        "viewings": {"path": "/history/" + rid, "viewings": len(homes),
                     "answers": sum(1 for home in homes if home.get("verdict"))},
        "logs": renter_hub.contact_logs(tg_id, stamp),
        "retention": "until_deleted",
    }
    return {"lang": lang, "texts": renter_text.hub_texts(lang, preserve_profile_slots=True), "profile": profile}


def delete(tg_id, now=None, path=None):
    """Erase renter-owned data while retaining anonymised broker evidence and fee links."""
    renter.migrate(path)
    from db import renter_consent
    renter_consent.delete(tg_id, path)
    stamp = _stamp(_now() if now is None else now)
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT id,status FROM renter_requests WHERE renter_telegram_id=?"
                            " ORDER BY created_at DESC,rowid DESC", (tg_id,)).fetchall()
    if not rows:
        return {"error": "not_found"}, 404
    closed = []
    for row in rows:
        if row["status"] not in ("closed", "expired"):
            if renter_rules.close_request_for(tg_id, row["id"], stamp) == "closed":
                closed.append(row["id"])
    renter_ended.settle(stamp, path)
    request_ids = [row["id"] for row in rows]
    with closing(connect(path)) as conn:
        marks = ",".join("?" for _ in request_ids)
        clients = conn.execute(
            f"SELECT DISTINCT broker_id,client_id FROM renter_contact_intents WHERE request_id IN ({marks})"
            " AND client_id IS NOT NULL", request_ids).fetchall()
        client_cols = {row["name"] for row in conn.execute("PRAGMA table_info(clients)")}
        for linked in clients:
            sets, values = ["name=?"], [renter_text.DELETED_RENTER_NAME]
            for column in ("phone", "zalo", "facebook", "telegram", "notes"):
                if column in client_cols:
                    sets.append(column + "=?")
                    values.append("")
            values.extend((linked["client_id"], linked["broker_id"]))
            conn.execute("UPDATE clients SET " + ",".join(sets) + " WHERE id=? AND broker_id=?", values)
        for table in ("renter_shortlist", "renter_availability", "renter_offer_skips", "renter_page_seen",
                      "renter_notice_log", "renter_deal_checks", "renter_debrief_closed", "renter_offer_codes",
                      "renter_shadow_runs", "renter_ask_prices"):
            conn.execute(f"DELETE FROM {table} WHERE request_id IN ({marks})", request_ids)
        tokens = conn.execute(f"SELECT token FROM renter_suggestion_pages WHERE request_id IN ({marks})",
                              request_ids).fetchall()
        if tokens:
            token_marks = ",".join("?" for _ in tokens)
            conn.execute(f"DELETE FROM renter_page_events WHERE page_token IN ({token_marks})",
                         [row["token"] for row in tokens])
        conn.execute(f"DELETE FROM renter_suggestion_pages WHERE request_id IN ({marks})", request_ids)
        conn.execute(f"UPDATE renter_debrief SET tags='[]',reason=NULL,note=NULL WHERE request_id IN ({marks})",
                     request_ids)
        broker_review.clear_tags_for(conn, request_ids)  # B8 Q3: keep stars + broker + date, drop the chips
        conn.execute(f"UPDATE renter_contact_intents SET confirmed_contact=NULL WHERE request_id IN ({marks})",
                     request_ids)
        # PRODFIX 19/11 viec 8 (K7, RB-41b): intents go like the shortlist; a row whose number was released is the
        # broker's fee/contact evidence (deal_source, deal_outcome) and stays, anonymised above.
        conn.execute(f"DELETE FROM renter_contact_intents WHERE request_id IN ({marks})"
                     " AND contact_released_at IS NULL", request_ids)
        conn.execute("DELETE FROM renter_message_queue WHERE renter_telegram_id=?", (tg_id,))
        conn.execute("DELETE FROM renter_drafts WHERE renter_telegram_id=?", (tg_id,))
        conn.execute("DELETE FROM renter_contact_share WHERE renter_telegram_id=?", (tg_id,))
        conn.execute(f"UPDATE renter_requests SET renter_telegram_id=0,name='',phone=NULL,contact_channel=NULL,"
                     f" original_text='',parsed_fields='{{}}' WHERE id IN ({marks})", request_ids)
        conn.commit()
    return {"deleted": True, "closed": closed}, 200
