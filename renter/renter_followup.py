"""Domain rules for renter progress after a viewing (S9B).

This module owns persistence, transitions, dates and reminder eligibility.  It
has no Telegram or web imports; the bot modules only render its decisions.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import calendar
import datetime as dt
import json
from contextlib import closing
from zoneinfo import ZoneInfo

from db import renter
from db.core import _now, connect


VN = ZoneInfo("Asia/Ho_Chi_Minh")
FOLLOWUP_T5_HOUR = 9
PROGRESS = ("deposited", "negotiating", "thinking", "dropped")
MOVE_IN = ("this_week", "next_week", "this_month", "unsure")
MOVED = ("moved_in", "not_yet", "fell_through")
VALUES = {"progress": PROGRESS, "move_in": MOVE_IN, "close": ("yes", "no"), "moved": MOVED}
SOURCES = {"progress": ("t1", "t4", "deal_check"), "move_in": ("t2",),
           "close": ("t3",), "moved": ("t5",)}
# Callback/body codes shared by the bot buttons and the web door (S9B 13).
CODES = {
    "progress": {"d": "deposited", "n": "negotiating", "t": "thinking", "x": "dropped"},
    "move_in": {"w": "this_week", "x": "next_week", "m": "this_month", "u": "unsure"},
    "close": {"y": "yes", "n": "no"},
    "moved": {"y": "moved_in", "n": "not_yet", "f": "fell_through"},
}
WEB_SOURCES = {"progress": "t1", "move_in": "t2", "close": "t3"}
PROGRESS_NOTICE_KINDS = ("notice:followup_remind", "notice:followup_movein", "notice:deal_check")


def move_in_date(choice, answered_at):
    """Map one approximate choice to a date strictly after the Vietnam answer day."""
    if choice == "unsure":
        return None
    if choice not in MOVE_IN:
        raise ValueError("bad_move_in_choice")
    answered = dt.datetime.fromtimestamp(float(answered_at), VN).date()
    if choice == "this_week":
        result = answered + dt.timedelta(days=6 - answered.weekday())
    elif choice == "next_week":
        result = answered + dt.timedelta(days=13 - answered.weekday())
    else:
        result = answered.replace(day=calendar.monthrange(answered.year, answered.month)[1])
    return result if result > answered else answered + dt.timedelta(days=1)


def _home(conn, request_id, home_key):
    code = conn.execute(
        "SELECT target FROM renter_offer_codes WHERE request_id=? AND kind='home' AND code=?",
        (request_id, home_key)).fetchone()
    if not code:
        return None
    listing_id = str(code["target"])
    viewing = conn.execute(
        "SELECT i.viewing_id FROM renter_shortlist s JOIN renter_contact_intents i"
        " ON i.request_id=s.request_id AND i.broker_id=s.broker_id"
        " WHERE s.request_id=? AND s.listing_id=? AND i.viewing_id IS NOT NULL"
        " ORDER BY i.slot_at DESC LIMIT 1", (request_id, listing_id)).fetchone()
    return {"listing_id": listing_id, "viewing_id": viewing["viewing_id"] if viewing else None}


def home_context(tg_id, request_id, home_key, path=None):
    """Return the owned home ids and persisted debrief placement used by bot rendering."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        request = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not request or request["renter_telegram_id"] != tg_id:
            return None
        home = _home(conn, request_id, home_key)
        if not home:
            return None
        debrief = conn.execute(
            "SELECT d.verdict,i.broker_id FROM renter_debrief d"
            " JOIN renter_contact_intents i ON i.viewing_id=d.viewing_id"
            " WHERE d.request_id=? AND d.listing_id=? ORDER BY d.updated_at DESC LIMIT 1",
            (request_id, home["listing_id"])).fetchone()
        if not debrief:
            return None
        remaining = conn.execute(
            "SELECT 1 FROM renter_shortlist s LEFT JOIN renter_debrief d"
            " ON d.viewing_id=? AND d.listing_id=s.listing_id"
            " WHERE s.request_id=? AND s.broker_id=? AND d.listing_id IS NULL LIMIT 1",
            (home["viewing_id"], request_id, debrief["broker_id"])).fetchone()
        return {**home, "last": not bool(remaining), "status": request["status"]}


def _rows(conn, request_id, listing_id):
    return conn.execute(
        "SELECT * FROM renter_home_states WHERE request_id=? AND listing_id=? ORDER BY id",
        (request_id, str(listing_id))).fetchall()


def history(request_id, listing_id, path=None):
    renter.migrate(path)
    with closing(connect(path)) as conn:
        return [dict(row) for row in _rows(conn, request_id, listing_id)]


def _current(conn, request_id, listing_id):
    result = {}
    for row in _rows(conn, request_id, listing_id):
        result[row["kind"]] = dict(row)
    return result


def current(request_id, listing_id, path=None):
    renter.migrate(path)
    with closing(connect(path)) as conn:
        return _current(conn, request_id, listing_id)


def seen_count(request_id, listing_id, path=None):
    renter.migrate(path)
    with closing(connect(path)) as conn:
        return len(_rows(conn, request_id, listing_id))


def record(tg_id, request_id, home_key, kind, value, seen, source, now=None, path=None):
    """Append one owned answer if its callback still sees the current history length."""
    if kind not in VALUES or value not in VALUES[kind] or source not in SOURCES[kind]:
        return {"error": "bad_answer"}, 400
    try:
        seen = int(seen)
    except (TypeError, ValueError):
        return {"error": "stale"}, 409
    stamp = float(_now() if now is None else now)
    renter.migrate(path)
    close_after = False
    with closing(connect(path)) as conn:
        request = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not request or request["renter_telegram_id"] != tg_id:
            return {"error": "not_found"}, 404
        home = _home(conn, request_id, home_key)
        if not home or len(_rows(conn, request_id, home["listing_id"])) != seen:
            return {"error": "stale"}, 409
        date = move_in_date(value, stamp).isoformat() if kind == "move_in" and value != "unsure" else None
        conn.execute(
            "INSERT INTO renter_home_states"
            " (request_id,listing_id,viewing_id,kind,value,move_in_date,source,created_at)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (request_id, home["listing_id"], home["viewing_id"], kind, value, date, source, stamp))
        conn.commit()
        close_after = kind == "close" and value == "yes"
        body = {"ok": True, **home, "kind": kind, "value": value, "source": source,
                "seen": seen + 1, "move_in_date": date}
    if close_after:
        import renter_rules
        body["close_status"] = renter_rules.close_request_for(tg_id, request_id, stamp)
    return body, 200


def append_deal_check(request_id, listing_id, answer, answered_at=None, path=None):
    """Append the S9B projection of a stored DEAL30 renter answer."""
    mapped = {"deposited": "deposited", "negotiating": "negotiating", "not_renting": "dropped"}
    value = mapped.get(answer)
    if not value:
        raise ValueError("bad_answer")
    renter.migrate(path)
    with closing(connect(path)) as conn:
        viewing = conn.execute(
            "SELECT i.viewing_id FROM renter_shortlist s JOIN renter_contact_intents i"
            " ON i.request_id=s.request_id AND i.broker_id=s.broker_id"
            " WHERE s.request_id=? AND s.listing_id=? AND i.viewing_id IS NOT NULL"
            " ORDER BY i.slot_at DESC LIMIT 1", (request_id, str(listing_id))).fetchone()
        conn.execute(
            "INSERT INTO renter_home_states"
            " (request_id,listing_id,viewing_id,kind,value,move_in_date,source,created_at)"
            " VALUES (?,?,?,'progress',?,NULL,'deal_check',?)",
            (request_id, str(listing_id), viewing["viewing_id"] if viewing else None,
             value, float(_now() if answered_at is None else answered_at)))
        conn.commit()
    return value


def next_step(kind, value, progress=None, request_status="open"):
    """Choose the next bot screen without rendering it."""
    if kind == "progress":
        return "move_in" if value in ("deposited", "negotiating") else "end"
    if kind == "move_in":
        return "close" if progress == "deposited" and request_status not in ("closed", "expired") else "end"
    return "end"


def _day_bounds(now):
    local = dt.datetime.fromtimestamp(float(now), VN)
    start = dt.datetime.combine(local.date(), dt.time(), VN).timestamp()
    return start, start + 86400


def asked_today(conn, request_id, listing_id, now):
    """Whether this home already received a progress question on the current Vietnam date."""
    start, end = _day_bounds(now)
    listing_id = str(listing_id)
    if conn.execute(
            "SELECT 1 FROM renter_home_states WHERE request_id=? AND listing_id=?"
            " AND source='t1' AND created_at>=? AND created_at<? LIMIT 1",
            (request_id, listing_id, start, end)).fetchone():
        return True
    if conn.execute(
            "SELECT 1 FROM renter_debrief WHERE request_id=? AND listing_id=?"
            " AND verdict='may_close' AND updated_at>=? AND updated_at<? LIMIT 1",
            (request_id, listing_id, start, end)).fetchone():
        return True
    for row in conn.execute(
            "SELECT kind,payload FROM renter_message_queue WHERE request_id=?"
            " AND kind IN (?,?,?) AND sent_at>=? AND sent_at<?",
            (request_id, *PROGRESS_NOTICE_KINDS, start, end)).fetchall():
        try:
            payload = json.loads(row["payload"] or "{}")
        except (TypeError, ValueError):
            payload = {}
        if str(payload.get("listing_id") or "") == listing_id:
            return True
    return False


def next_vn_day(now):
    local = dt.datetime.fromtimestamp(float(now), VN)
    return dt.datetime.combine(local.date() + dt.timedelta(days=1), dt.time(7), VN).timestamp()


def _t4_due(conn, request, listing_id):
    if request["status"] in ("closed", "expired"):
        return False
    state = _current(conn, request["id"], listing_id).get("progress")
    if state:
        return state["value"] in ("negotiating", "thinking")
    return bool(conn.execute(
        "SELECT 1 FROM renter_debrief WHERE request_id=? AND listing_id=? AND verdict='may_close'",
        (request["id"], str(listing_id))).fetchone())


def _t5_due(conn, request, listing_id):
    state = _current(conn, request["id"], listing_id)
    progress = state.get("progress")
    if not progress or progress["value"] not in ("deposited", "negotiating"):
        return False
    moved = state.get("moved")
    return not moved or moved["value"] == "not_yet"


def notice_still_due(conn, row, request):
    """Recheck S9B and DEAL30 notices against the latest append-only state."""
    try:
        payload = json.loads(row["payload"] or "{}")
    except (TypeError, ValueError):
        payload = {}
    listing_id = payload.get("listing_id")
    if not listing_id:
        return False
    if row["kind"] == "notice:followup_remind":
        return _t4_due(conn, request, listing_id)
    if row["kind"] == "notice:followup_movein":
        return _t5_due(conn, request, listing_id)
    if row["kind"] == "notice:deal_check":
        progress = _current(conn, request["id"], listing_id).get("progress")
        return not progress or progress["value"] not in ("deposited", "dropped")
    return True


def _at_nine(date):
    return dt.datetime.combine(date, dt.time(FOLLOWUP_T5_HOUR), VN).timestamp()


def plan_followups(conn, request, now):
    """Persist due T4/T5 notices; called for open and ended requests alike."""
    import renter_notify
    made = 0
    rid = request["id"]
    viewed = conn.execute(
        "SELECT d.listing_id,d.viewing_id,c.closed_at FROM renter_debrief d"
        " JOIN renter_debrief_closed c ON c.viewing_id=d.viewing_id"
        " WHERE d.request_id=? AND d.verdict='may_close' GROUP BY d.listing_id,d.viewing_id,c.closed_at",
        (rid,)).fetchall()
    for home in viewed:
        if _t4_due(conn, request, home["listing_id"]):
            for step, delay in (("24h", 86400), ("3d", 3 * 86400)):
                due = float(home["closed_at"]) + delay
                if now >= due:
                    payload = {"listing_id": str(home["listing_id"]), "viewing_id": home["viewing_id"],
                               "step": step}
                    made += int(renter_notify._add(
                        conn, request, "notice:followup_remind", f"{home['listing_id']}:{step}",
                        payload, now, next_try_at=renter_notify.quiet_until(due)))

    listings = conn.execute(
        "SELECT DISTINCT listing_id FROM renter_home_states WHERE request_id=? AND kind='move_in'",
        (rid,)).fetchall()
    for item in listings:
        listing_id = str(item["listing_id"])
        state = _current(conn, rid, listing_id)
        move = state.get("move_in")
        if not move or not move.get("move_in_date") or not _t5_due(conn, request, listing_id):
            continue
        moved_rows = conn.execute(
            "SELECT * FROM renter_home_states WHERE request_id=? AND listing_id=? AND kind='moved' ORDER BY id",
            (rid, listing_id)).fetchall()
        if not moved_rows:
            due = _at_nine(dt.date.fromisoformat(move["move_in_date"]))
            ref = listing_id
        elif len(moved_rows) == 1 and moved_rows[0]["value"] == "not_yet":
            answered = dt.datetime.fromtimestamp(float(moved_rows[0]["created_at"]), VN).date()
            due = _at_nine(answered + dt.timedelta(days=3))
            ref = listing_id + ":again"
        else:
            continue
        if now >= due:
            made += int(renter_notify._add(
                conn, request, "notice:followup_movein", ref, {"listing_id": listing_id}, now,
                next_try_at=renter_notify.quiet_until(due)))
    return made



def web_state(conn, request_id, listing_id, now=None):
    """Read-only web step of one home: the step comes from ``next_step``, the same rule the bot uses."""
    listing_id = str(listing_id)
    rows = _rows(conn, request_id, listing_id)
    state = _current(conn, request_id, listing_id)
    progress = (state.get("progress") or {}).get("value")
    step = None
    if not rows:
        verdict = conn.execute(
            "SELECT verdict FROM renter_debrief WHERE request_id=? AND listing_id=?"
            " ORDER BY updated_at DESC, rowid DESC LIMIT 1", (request_id, listing_id)).fetchone()
        if verdict and verdict["verdict"] == "may_close":
            step = "t1"
    else:
        last = rows[-1]
        if last["source"] != "deal_check":
            request = conn.execute("SELECT status FROM renter_requests WHERE id=?", (request_id,)).fetchone()
            status = request["status"] if request else "open"
            step = {"move_in": "t2", "close": "t3"}.get(next_step(last["kind"], last["value"], progress, status))
    return {"step": step, "n": len(rows), "progress": progress}


def web_answer(tg_id, request_id, body, now=None, path=None):
    """Web door of T1/T2/T3: validate, check ownership and current step, then ``record``."""
    if not isinstance(body, dict):
        return {"error": "bad_answer"}, 400
    kind, code, source = body.get("kind"), body.get("code"), body.get("source")
    table = CODES.get(kind) if kind in WEB_SOURCES else None
    if (table is None or source != WEB_SOURCES[kind] or not isinstance(code, str)
            or code not in table or (kind == "progress" and code == "x")):
        return {"error": "bad_answer"}, 400
    value = table[code]
    home_key = body.get("home")
    stamp = float(_now() if now is None else now)
    renter.migrate(path)
    with closing(connect(path)) as conn:
        request = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not request or request["renter_telegram_id"] != tg_id:
            return {"error": "not_found"}, 404
        home = _home(conn, request_id, home_key) if isinstance(home_key, str) else None
        if not home:
            return {"error": "stale"}, 409
        try:
            seen_ok = len(_rows(conn, request_id, home["listing_id"])) == int(body.get("seen"))
        except (TypeError, ValueError):
            seen_ok = False
        if not seen_ok or web_state(conn, request_id, home["listing_id"], stamp)["step"] != source:
            return {"error": "stale"}, 409
    result, status = record(tg_id, request_id, home_key, kind, value, body.get("seen"), source,
                            now=stamp, path=path)
    if status != 200:
        return result, status
    with closing(connect(path)) as conn:
        follow = web_state(conn, request_id, result["listing_id"], stamp)
    return {**result, "home": {"key": home_key, "followup": follow}}, 200
