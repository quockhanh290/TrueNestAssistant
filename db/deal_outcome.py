"""DEAL30: what the broker reports after a TrueNest viewing, the rented-by question, silence and review flags.

Domain layer (R24): no telegram, no webapp. Bot (feat_viewings, feat_remind_viewings, feat_listings...) and web
(webapp/api.py, webapp/api_clients_deals.py) both call these functions. Time comes from db.core._now (= time.time).
"""
from contextlib import closing
import json
import sqlite3

from .core import connect, _now
from . import deal_source
from . import pair_events

OUTCOMES = ("closed", "closing", "considering", "dropped")
RENTER_ASKING = ("closed", "closing")          # only these two ask the renter (D8)
NUDGE_AFTER_S = (24 * 3600, 72 * 3600)         # D10: first ask + 24 h, + 72 h
SILENCE_AFTER_S = 96 * 3600                    # D10: first ask + 96 h
SILENCE_FLAG_COUNT = 3
SILENCE_FLAG_WINDOW_S = 90 * 86400
MAX_CANDIDATES = 3


# ------------------------------------------------------------------ viewing helpers
def _viewing(conn, viewing_id):
    row = conn.execute("SELECT id, broker_id, status, client_id, client_name, listing_ids, listing_id, scheduled_at"
                       " FROM viewings WHERE id = ?", (viewing_id,)).fetchone()
    if not row:
        return None
    value = dict(row)
    try:
        ids = json.loads(value.get("listing_ids") or "[]")
    except (TypeError, ValueError):
        ids = []
    if not ids and value.get("listing_id"):
        ids = [value["listing_id"]]
    value["listing_ids"] = ids
    return value


def _intent(conn, viewing_id):
    try:
        row = conn.execute(
            "SELECT i.request_id, i.broker_id, i.viewing_id, i.client_id, i.contact_released_at, r.name AS renter_name"
            " FROM renter_contact_intents i LEFT JOIN renter_requests r ON r.id = i.request_id"
            " WHERE i.viewing_id = ? AND i.contact_released_at IS NOT NULL", (viewing_id,)).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(row) if row else None


def _owned_truenest(conn, broker_id, viewing_id):
    """(viewing, intent) of a TrueNest viewing this broker owns, else LookupError (another broker, own client...)."""
    viewing = _viewing(conn, viewing_id)
    intent = _intent(conn, viewing_id) if viewing else None
    if not viewing or not intent or viewing["broker_id"] != broker_id or intent["broker_id"] != broker_id:
        raise LookupError("viewing_not_found")
    return viewing, intent


def is_truenest_viewing(viewing_id, broker_id=None, path=None):
    """True when the viewing belongs to a released TrueNest contact (and to this broker, when given)."""
    with closing(connect(path)) as conn:
        viewing = _viewing(conn, viewing_id)
        intent = _intent(conn, viewing_id) if viewing else None
        return bool(viewing and intent and (broker_id is None or viewing["broker_id"] == broker_id))


def truenest_viewing_info(broker_id, viewing_id, path=None):
    """{"viewing", "intent", "outcomes", "happened"} for an owned TrueNest viewing, else None."""
    with closing(connect(path)) as conn:
        try:
            viewing, intent = _owned_truenest(conn, broker_id, viewing_id)
        except LookupError:
            return None
        state = _state(conn, viewing_id)
        return {"viewing": viewing, "intent": intent, "outcomes": _outcomes(conn, viewing_id),
                "happened": None if state is None or state["happened"] is None else bool(state["happened"])}


OUTCOME_DONE_VI = {"closed": "khách đã chốt", "closing": "đang tiến tới chốt",
                   "considering": "khách còn cân nhắc", "dropped": "khách đã loại"}


def truenest_flags(broker_id, viewing_ids, path=None):
    """OUTCOMEUI: {viewing_id: {"truenest": True, "open": bool}} for the owned TrueNest viewings among viewing_ids.

    open = the D6 question still has something to ask (same rule as the bot: not is_answered)."""
    out = {}
    with closing(connect(path)) as conn:
        for vid in dict.fromkeys(v for v in viewing_ids if v):
            try:
                _owned_truenest(conn, broker_id, vid)
            except LookupError:
                continue
            state = _state(conn, vid)
            answered = state is not None and state["happened"] is not None and not _unanswered(conn, vid)
            out[vid] = {"truenest": True, "open": not answered,
                        "happened": None if state is None or state["happened"] is None else bool(state["happened"])}
    return out


def _state(conn, viewing_id):
    row = conn.execute("SELECT * FROM deal_viewing_state WHERE viewing_id = ?", (viewing_id,)).fetchone()
    return dict(row) if row else None


def _outcomes(conn, viewing_id):
    return {r["listing_id"]: r["outcome"] for r in conn.execute(
        "SELECT listing_id, outcome FROM deal_outcomes WHERE viewing_id = ?", (viewing_id,))}


def _late(conn, viewing_id):
    """A late answer (after the silence event) marks the event answered_late = 1; answers are never refused."""
    conn.execute("UPDATE deal_silence SET answered_late = 1 WHERE viewing_id = ?", (viewing_id,))


def _ensure_state(conn, broker_id, viewing_id):
    conn.execute("INSERT OR IGNORE INTO deal_viewing_state (viewing_id, broker_id) VALUES (?, ?)",
                 (viewing_id, broker_id))


# ------------------------------------------------------------------ D6 answers
def _pairlog_closed(conn, viewing_id, outcome):
    """PAIRLOG: the broker's first answer closes the viewing in the pair timeline (same transaction; never raises;
    a repeat of the last recorded outcome is ignored, a changed answer is written again)."""
    pair_events.on_outcome_changed(conn, viewing_id, "viewing_closed", "broker", outcome)


TOO_EARLY = "viewing_too_early"


def _refuse_if_early(viewing):
    """VIEWFUTURE: no result before the appointment (minus the grace); every writer below goes through this."""
    from . import viewings as viewing_rules
    if viewing_rules.result_too_early(viewing.get("scheduled_at")):
        raise ValueError(TOO_EARLY)


def record_happened(broker_id, viewing_id, happened, source, path=None, first_only=False):
    """The broker says whether the TrueNest viewing took place (source: bot | webapp).

    ValueError("viewing_too_early") when the appointment is still in the future."""
    with closing(connect(path)) as conn:
        viewing, _ = _owned_truenest(conn, broker_id, viewing_id)
        _refuse_if_early(viewing)
        _ensure_state(conn, broker_id, viewing_id)
        sql = "UPDATE deal_viewing_state SET happened = ?, happened_at = ? WHERE viewing_id = ?"
        if first_only:
            sql += " AND happened IS NULL"
        changed = conn.execute(sql, (1 if happened else 0, _now(), viewing_id)).rowcount == 1
        if changed:
            _late(conn, viewing_id)
            _pairlog_closed(conn, viewing_id, "done" if happened else "no_show")
        conn.commit()
    return {"viewing_id": viewing_id, "happened": bool(happened), "source": source,
            "changed": changed}


def change_rented_client_status(broker_id, client_id, status, path=None):
    """Move an owned client away from rented once after a deal is deleted."""
    if status not in ("negotiating", "deposited"):
        return False
    with closing(connect(path)) as conn:
        changed = conn.execute(
            "UPDATE clients SET status = ?, updated_at = ?"
            " WHERE id = ? AND broker_id = ? AND status = 'rented'",
            (status, _now(), client_id, broker_id),
        ).rowcount == 1
        if changed:
            conn.commit()
        return changed


def _write_outcome(conn, broker_id, viewing_id, listing_id, outcome, source):
    _ensure_state(conn, broker_id, viewing_id)
    conn.execute("UPDATE deal_viewing_state SET happened = 1, happened_at = COALESCE(happened_at, ?)"
                 " WHERE viewing_id = ? AND happened IS NULL", (_now(), viewing_id))
    conn.execute("INSERT INTO deal_outcomes (viewing_id, listing_id, broker_id, outcome, source, at)"
                 " VALUES (?,?,?,?,?,?) ON CONFLICT(viewing_id, listing_id) DO UPDATE SET"
                 " outcome = excluded.outcome, source = excluded.source, at = excluded.at",
                 (viewing_id, listing_id, broker_id, outcome, source, _now()))
    _late(conn, viewing_id)


def record_listing_outcome(broker_id, viewing_id, listing_id, outcome, source, path=None, strict=True):
    """One outcome for one home of an owned TrueNest viewing. closed / closing queue the neutral renter question once."""
    if outcome not in OUTCOMES:
        raise ValueError("bad_outcome")
    with closing(connect(path)) as conn:
        viewing, intent = _owned_truenest(conn, broker_id, viewing_id)
        if strict and listing_id not in viewing["listing_ids"]:
            raise ValueError("listing_not_in_viewing")
        if strict:          # strict=False is answer_rented_by: a rented-by fact about the home, not a viewing result
            _refuse_if_early(viewing)
        state = _state(conn, viewing_id)
        if state is not None and state["happened"] == 0:
            raise ValueError("viewing_no_show")
        first_answer = state is None or state["happened"] is None      # a home result implies "it happened"
        _write_outcome(conn, broker_id, viewing_id, listing_id, outcome, source)
        if first_answer:
            _pairlog_closed(conn, viewing_id, "done")
        pair_events.on_home_outcome(conn, viewing_id, listing_id, outcome)
        conn.commit()
    from . import xbroker_rent
    xrent = None
    if outcome == "closed":
        # XRENTCONFIRM: closing another broker's listing asks its owner; nothing changes before his yes.
        xrent = xbroker_rent.report_rented(broker_id, listing_id, source="outcome", path=path)
    else:
        xbroker_rent.withdraw(broker_id, listing_id, source="outcome", path=path)   # A took the report back
    if outcome in RENTER_ASKING:
        from renter import renter_notify
        renter_notify.queue_deal_check(intent["request_id"], listing_id, path=path)
    result = {"viewing_id": viewing_id, "listing_id": listing_id, "outcome": outcome,
              "offer_deal": outcome == "closed", "client_id": intent["client_id"]}
    if xrent and xrent.get("text_vi"):
        result["owner_asked_text"] = xrent["text_vi"]       # shown to A: "đã hỏi MG chủ căn xác nhận"
    return result


def listing_outcomes(viewing_id, path=None):
    """{listing_id: code} for one viewing."""
    try:
        with closing(connect(path)) as conn:
            return _outcomes(conn, viewing_id)
    except sqlite3.OperationalError:
        return {}


def unanswered_homes(viewing_id, path=None):
    """Indexes (into viewing.listing_ids) of homes without an outcome; [] when happened is False or nothing is left."""
    with closing(connect(path)) as conn:
        return _unanswered(conn, viewing_id)


def _unanswered(conn, viewing_id):
    viewing = _viewing(conn, viewing_id)
    state = _state(conn, viewing_id)
    if not viewing:
        return []
    if state is not None and state["happened"] == 0:
        return []
    if state is None or state["happened"] is None:
        return list(range(len(viewing["listing_ids"]))) or [0]
    done = _outcomes(conn, viewing_id)
    return [i for i, lid in enumerate(viewing["listing_ids"]) if lid not in done]


def is_answered(viewing_id, path=None):
    """True when the broker has already given everything the D6 question asks (nothing left to ask)."""
    with closing(connect(path)) as conn:
        state = _state(conn, viewing_id)
        return state is not None and state["happened"] is not None and not _unanswered(conn, viewing_id)


def can_record_no_show(broker_id, viewing_id, path=None):
    """Whether an owned TrueNest viewing can still be marked no-show."""
    with closing(connect(path)) as conn:
        try:
            viewing, _ = _owned_truenest(conn, broker_id, viewing_id)
        except LookupError:
            return {"ok": False, "reason": "not_found"}
        from . import viewings as viewing_rules
        if viewing_rules.result_too_early(viewing.get("scheduled_at")):
            return {"ok": False, "reason": "too_early"}
        if _outcomes(conn, viewing_id):
            return {"ok": False, "reason": "has_outcome"}
        state = _state(conn, viewing_id)
        if state is not None and state["happened"] == 1:
            return {"ok": False, "reason": "happened"}
        return {"ok": True}


def _ensure_home_messages(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS deal_outcome_messages ("
        "viewing_id TEXT NOT NULL, home_index INTEGER NOT NULL, chat_id INTEGER NOT NULL, "
        "message_id INTEGER NOT NULL, sent_at REAL NOT NULL, "
        "PRIMARY KEY (chat_id, message_id))")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_deal_outcome_messages_viewing "
        "ON deal_outcome_messages(viewing_id)")


def record_home_message(viewing_id, home_index, chat_id, message_id, path=None):
    """Remember a sent per-home question so a whole-viewing no-show can retire it."""
    with closing(connect(path)) as conn:
        _ensure_home_messages(conn)
        conn.execute(
            "INSERT OR REPLACE INTO deal_outcome_messages "
            "(viewing_id, home_index, chat_id, message_id, sent_at) VALUES (?,?,?,?,?)",
            (viewing_id, int(home_index), int(chat_id), int(message_id), _now()))
        conn.commit()


def home_messages(viewing_id, path=None):
    """All sent per-home question message coordinates for a viewing."""
    try:
        with closing(connect(path)) as conn:
            _ensure_home_messages(conn)
            return [dict(row) for row in conn.execute(
                "SELECT home_index, chat_id, message_id FROM deal_outcome_messages "
                "WHERE viewing_id = ? ORDER BY sent_at, message_id", (viewing_id,))]
    except sqlite3.OperationalError:
        return []


# ------------------------------------------------------------------ D7 rented question
def rented_by_candidates(broker_id, listing_id, path=None):
    """TrueNest renters who had this home in a released contact of this broker, newest first, at most 3."""
    since = _now() - deal_source.window_seconds(path)
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT i.request_id, i.viewing_id, r.name AS renter_name FROM renter_contact_intents i"
                " JOIN renter_shortlist s ON s.request_id = i.request_id AND s.broker_id = i.broker_id"
                " LEFT JOIN renter_requests r ON r.id = i.request_id"
                " WHERE i.broker_id = ? AND s.listing_id = ? AND i.contact_released_at IS NOT NULL"
                " AND " + deal_source.FIRST_RELEASE_SQL + " >= ?"      # FEEWINDOW 07/12: first introduction
                " ORDER BY i.contact_released_at DESC LIMIT ?",
                (broker_id, listing_id, since, MAX_CANDIDATES)).fetchall()
    except sqlite3.OperationalError:
        return []
    return [{"request_id": r["request_id"], "renter_name": r["renter_name"] or "", "viewing_id": r["viewing_id"]}
            for r in rows]


def open_viewings_of_listing(broker_id, listing_id, limit=200, path=None):
    """FLOWFIX-D F16: the broker's open viewings (booked or waiting, from now on) that include this home, soonest
    first: [{"id", "scheduled_at", "client_name", "status", "status_label"}].  The one list behind the bot's
    "căn này còn N lịch xem" notice and the web answer of a rented mark."""
    from . import viewings
    return [{"id": v["id"], "scheduled_at": v["scheduled_at"], "client_name": v.get("client_name") or "",
             "status": v.get("status"), "status_label": viewings.status_label(v.get("status"))}
            for v in viewings.list_viewings(broker_id, upcoming_only=True, limit=limit, path=path)
            if listing_id in (v.get("listing_ids") or [])]


RENTED_VIEWINGS_HEAD_VI = "⚠️ Căn này còn {n} lịch xem sắp tới:"
RENTED_VIEWINGS_ASK_VI = ("Căn đã cho thuê. {Pn} có muốn hủy các lịch xem này không ạ? "
                          "Em chưa hủy lịch hay thông báo cho khách.")
RENTED_BY_ASK_VI = "Có phải khách {names} thuê căn này không ạ?"


def after_rented_followup(broker_id, listing_id, result_kind, path=None):
    """FLOWFIX-D F16: everything a "marked rented" must ask next, for bot AND web: {"ask_renter": [{request_id,
    name}], "open_viewings": [...], and the fixed sentences}.  Empty lists unless the status really changed
    (result_kind "changed")."""
    if result_kind != "changed" or not listing_id:
        return {"ask_renter": [], "open_viewings": [], "ask_renter_text_vi": "",
                "viewings_head_vi": "", "viewings_ask_vi": ""}
    from .brokers import broker_pronoun
    renters = [{"request_id": c["request_id"], "name": c["renter_name"]}
               for c in rented_by_candidates(broker_id, listing_id, path=path)]
    viewings = open_viewings_of_listing(broker_id, listing_id, path=path)
    return {"ask_renter": renters, "open_viewings": viewings,
            "ask_renter_text_vi": (RENTED_BY_ASK_VI.format(names=", ".join((r["name"] or "khách") for r in renters))
                                   if renters else ""),
            "viewings_head_vi": RENTED_VIEWINGS_HEAD_VI.format(n=len(viewings)) if viewings else "",
            "viewings_ask_vi": (RENTED_VIEWINGS_ASK_VI.format(Pn=broker_pronoun(broker_id, path=path).capitalize())
                                if viewings else "")}


def _flag(conn, broker_id, request_id, listing_id, reason):
    conn.execute("INSERT OR IGNORE INTO deal_review_flags (request_id, listing_id, reason, broker_id, at)"
                 " VALUES (?,?,?,?,?)", (request_id, listing_id, reason, broker_id, _now()))


def answer_rented_by(broker_id, listing_id, request_id, source, path=None):
    """The broker's answer to "is it {renter}?": a request id = yes (outcome closed, same as D6); None = "another
    client": flag for Khanh (D12), nothing automatic, and the renter is still asked the neutral question."""
    candidates = rented_by_candidates(broker_id, listing_id, path=path)
    if request_id:
        match = [c for c in candidates if c["request_id"] == request_id]
        if not match or not match[0]["viewing_id"]:
            raise LookupError("candidate_not_found")
        record_listing_outcome(broker_id, match[0]["viewing_id"], listing_id, "closed", source, path=path,
                               strict=False)
        return {"closed": True, "request_id": request_id, "viewing_id": match[0]["viewing_id"]}
    from renter import renter_notify
    with closing(connect(path)) as conn:
        for cand in candidates:
            _flag(conn, broker_id, cand["request_id"], listing_id, "other_client")
        conn.commit()
    for cand in candidates:
        renter_notify.queue_deal_check(cand["request_id"], listing_id, path=path)
    return {"closed": False, "flagged": len(candidates)}


def flag_other_card(broker_id, client_id, listing_id, path=None):
    """D12: a deal on a card that is not the renter's, for a home shown to a TrueNest renter inside the window, with no
    closed report: flag it (reason other_card) and ask the renter the neutral question. No fee, nothing automatic."""
    if not listing_id:
        return 0
    flagged = 0
    for it in deal_source.released_intents(broker_id, path):
        if client_id and it["client_id"] == client_id:
            continue
        with closing(connect(path)) as conn:
            shown = conn.execute("SELECT 1 FROM renter_shortlist WHERE request_id = ? AND broker_id = ?"
                                 " AND listing_id = ?", (it["request_id"], broker_id, listing_id)).fetchone()
            if not shown:
                continue
            _flag(conn, broker_id, it["request_id"], listing_id, "other_card")
            conn.commit()
        from renter import renter_notify      # lazy: it pulls in the renter modules, only needed when something is flagged
        renter_notify.queue_deal_check(it["request_id"], listing_id, path=path)
        flagged += 1
    return flagged


def review_flags(since_ts=0, path=None):
    """Flags for Khanh (admin only): [{"broker_id", "listing_id", "request_id", "reason", "at"}]."""
    try:
        with closing(connect(path)) as conn:
            return [dict(r) for r in conn.execute(
                "SELECT broker_id, listing_id, request_id, reason, at FROM deal_review_flags WHERE at >= ?"
                " ORDER BY at, request_id", (since_ts,))]
    except sqlite3.OperationalError:
        return []


# ------------------------------------------------------------------ D10 asks, nudges, silence
def mark_first_ask(broker_id, viewing_id, now_ts, path=None):
    with closing(connect(path)) as conn:
        _ensure_state(conn, broker_id, viewing_id)
        conn.execute("UPDATE deal_viewing_state SET first_ask_at = ? WHERE viewing_id = ? AND first_ask_at IS NULL",
                     (now_ts, viewing_id))
        conn.commit()


def mark_nudged(viewing_id, n, path=None):
    with closing(connect(path)) as conn:
        conn.execute("UPDATE deal_viewing_state SET nudges = MAX(nudges, ?) WHERE viewing_id = ?", (n, viewing_id))
        conn.commit()


def outcome_tick(now_ts, path=None):
    """Record the silence events that are due and return the nudges to send:
    {"nudges": [{"viewing_id", "broker_id", "n", "happened", "homes": [index...]}], "silenced": [viewing_id...]}.
    First ask + 24 h and + 72 h only while something is unanswered; first ask + 96 h with no answer = one silence event."""
    nudges, silenced = [], []
    try:
        conn_cm = closing(connect(path))
        conn = conn_cm.__enter__()
    except sqlite3.OperationalError:
        return {"nudges": nudges, "silenced": silenced}
    try:
        rows = conn.execute(
            "SELECT s.* FROM deal_viewing_state s JOIN viewings v ON v.id = s.viewing_id"
            " WHERE s.first_ask_at IS NOT NULL AND v.status = 'scheduled'"
            " AND NOT EXISTS (SELECT 1 FROM deal_silence d WHERE d.viewing_id = s.viewing_id)").fetchall()
        for state in rows:
            homes = _unanswered(conn, state["viewing_id"])
            if not homes:
                continue
            elapsed = now_ts - state["first_ask_at"]
            if elapsed >= SILENCE_AFTER_S:
                conn.execute("INSERT OR IGNORE INTO deal_silence (viewing_id, broker_id, at, answered_late)"
                             " VALUES (?,?,?,0)", (state["viewing_id"], state["broker_id"], now_ts))
                silenced.append(state["viewing_id"])
                continue
            due_n = sum(1 for after in NUDGE_AFTER if elapsed >= after)
            if due_n > state["nudges"]:
                nudges.append({"viewing_id": state["viewing_id"], "broker_id": state["broker_id"], "n": due_n,
                               "happened": None if state["happened"] is None else bool(state["happened"]),
                               "homes": homes})
        conn.commit()
    finally:
        conn_cm.__exit__(None, None, None)
    return {"nudges": nudges, "silenced": silenced}


NUDGE_AFTER = NUDGE_AFTER_S

# FLOWFIX-D F17 (Khanh 29/11): at first ask + 96 h with no answer the silence event is written (above) AND the
# viewing is closed as "không rõ kết quả".  The viewing status set has no "unknown": it is stored as "done"
# (no contact record, no client move - only db.update_viewing) with this note, so every list shows it closed.
UNKNOWN_RESULT_NOTE = "Không rõ kết quả"
UNKNOWN_RESULT_TEXT_VI = ("Em đã hỏi kết quả buổi xem nhà với {client} ngày {when} nhưng sau 4 ngày vẫn chưa nhận được phản hồi.\n\n"
                          "Em đã đóng lịch với trạng thái «Không rõ kết quả».\n\n"
                          "{Pn} vẫn có thể cập nhật kết quả bằng nút bên dưới.")
UNKNOWN_RESULT_NOTICE_DAYS = 7


def close_unknown_result(viewing_id, path=None):
    """Close one still-open viewing as "không rõ kết quả"; returns the viewing row as it was, or None when it was
    already closed or is gone (a repeat is a no-op).  Nothing is sent to anyone here."""
    from . import viewings
    v = viewings.get_viewing(viewing_id, path=path)
    if not v or v.get("status") not in viewings.OPEN_VIEWING_STATUSES:
        return None
    lines = [x for x in (v.get("notes") or "").splitlines() if x.strip()]
    if UNKNOWN_RESULT_NOTE not in lines:
        lines.append(UNKNOWN_RESULT_NOTE)
    viewings.update_viewing(viewing_id, path=path, status="done", notes="\n".join(lines))
    pair_events.on_viewing_closed(viewing_id, "unknown", origin="system", path=path)
    return v


def silenced_open_viewings(now_ts, path=None):
    """F17: viewings that have a silence event (written by outcome_tick at + 96 h) but are still "scheduled":
    [{"viewing": row, "notify": bool}], oldest first.  notify is True when the silence is recent (<= 7 days), so
    the broker is told once; older ones (from before this rule) are closed without a message."""
    from . import viewings
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT d.viewing_id, d.at FROM deal_silence d JOIN viewings v ON v.id = d.viewing_id"
                " WHERE v.status = 'scheduled' ORDER BY d.at, d.viewing_id").fetchall()
    except sqlite3.OperationalError:
        return []
    out = []
    for row in rows:
        v = viewings.get_viewing(row["viewing_id"], path=path)
        if v:
            out.append({"viewing": v, "notify": now_ts - row["at"] <= UNKNOWN_RESULT_NOTICE_DAYS * 86400})
    return out


def silence_events(broker_id, since_ts, path=None):
    """[{"viewing_id", "at", "answered_late"}] of this broker since `since_ts`, oldest first."""
    try:
        with closing(connect(path)) as conn:
            return [{"viewing_id": r["viewing_id"], "at": r["at"], "answered_late": int(r["answered_late"])}
                    for r in conn.execute("SELECT viewing_id, at, answered_late FROM deal_silence"
                                          " WHERE broker_id = ? AND at >= ? ORDER BY at, viewing_id",
                                          (broker_id, since_ts))]
    except sqlite3.OperationalError:
        return []


def silence_flag(broker_id, now, path=None):
    """True when the broker has >= 3 silence events in the last 90 days. Shown only to the admin; it never touches
    matching, scheduling, debt or tier (owner points 9, 10)."""
    return len(silence_events(broker_id, now - SILENCE_FLAG_WINDOW_S, path)) >= SILENCE_FLAG_COUNT
