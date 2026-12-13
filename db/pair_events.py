"""PAIRLOG (01/12/2026): append-only log of every step between one renter request and one broker.

Spec: docs/design/pairlog-spec-2026-12-01.md.  One row per step, keyed by (request_id, broker_id).  The table only ever
gains rows (two triggers refuse UPDATE and DELETE).  Writing an event never breaks the real action: `record` catches
everything and logs.  Call sites use the module name (`pair_events.record(...)`, `pair_events.on_...`) so tests can
replace the pieces.

Backfill of old data is a hand-run command (never at startup):
    python -m db.pair_events backfill [--dry-run] [--db PATH]
"""
import json
import logging
import sqlite3
from contextlib import closing

from .core import connect, _now

log = logging.getLogger(__name__)           # name: db.pair_events

KINDS = ("home_picked", "home_unpicked", "broker_chosen", "times_sent", "times_updated", "invite_reopened",
         "invite_reminded", "invite_expired", "invite_closed", "viewing_confirmed", "contact_opened",
         "viewing_declined", "viewing_rescheduled", "viewing_cancelled", "viewing_closed", "home_rated",
         "broker_rated", "followup_answered", "deal_check_answered", "deal_created", "deal_cancelled",
         "listing_status_changed", "home_outcome", "confirmed_late", "question_asked", "question_answered",
         "renewal_answered", "renewal_mismatch")
ACTORS = ("renter", "broker", "admin", "system")
ACTOR_VI = {"renter": "Khách", "broker": "Môi giới", "admin": "Quản trị", "system": "Hệ thống"}

# kind -> (label shown to the admin, keys of `detail` that may be stored: no phone, no free text, no money)
SPEC = {
    "home_picked": ("Khách chọn căn", ("via",)),
    "home_unpicked": ("Khách bỏ chọn căn", ()),
    "broker_chosen": ("Khách chọn môi giới", ()),
    "times_sent": ("Khách gửi giờ rảnh", ("slot_count", "listing_count", "channel")),
    "times_updated": ("Khách gửi lại giờ rảnh", ("slot_count", "listing_count", "channel")),
    "invite_reopened": ("Mở lại lời mời", ("from_status", "reopen_count")),
    "invite_reminded": ("Nhắc môi giới trả lời", ()),
    "invite_expired": ("Lời mời hết hạn", ("after_hours",)),
    "invite_closed": ("Lời mời đóng", ("reason",)),
    "viewing_confirmed": ("Môi giới xác nhận lịch xem", ("slot_at",)),
    "contact_opened": ("Đã mở số cho hai bên", ("to",)),
    "viewing_declined": ("Môi giới từ chối", ()),
    "viewing_rescheduled": ("Môi giới đổi giờ xem", ("from_slot_at", "to_slot_at")),
    "viewing_cancelled": ("Hủy buổi xem", ("before_visit", "contact_revoked")),
    "viewing_closed": ("Buổi xem kết thúc", ("outcome",)),
    "home_rated": ("Khách đánh giá căn", ("verdict", "tags")),
    "broker_rated": ("Khách chấm sao môi giới", ("stars", "tags")),
    "followup_answered": ("Khách trả lời hỏi thăm", ("kind", "value")),
    "deal_check_answered": ("Khách báo tình trạng thuê", ("answer",)),
    "deal_created": ("Môi giới tạo deal", ("deal_id", "listing_rented")),
    "deal_cancelled": ("Môi giới hủy deal", ("deal_id",)),
    "listing_status_changed": ("Căn đổi trạng thái", ("from", "to")),
    "home_outcome": ("Môi giới báo kết quả căn", ("outcome",)),
    "confirmed_late": ("Môi giới xác nhận trễ", ("awake_minutes",)),     # BOOKALL 08/12: > 2 giờ thức sau khi khách đặt
    "question_asked": ("Khách hỏi thêm về căn", ()),             # SASKQ 08/12: /s/ link of a TrueNest renter; no free text kept
    "question_answered": ("Môi giới trả lời câu hỏi về căn", ()),
    # FEERENEW 13/12: the renter's answer to «sắp hết hạn, có ở tiếp không?» and the admin flag when the broker then
    # says «Khách không gia hạn» (db.deal_renewal)
    "renewal_answered": ("Khách trả lời hỏi gia hạn", ("answer", "deal_id")),
    "renewal_mismatch": ("Lệch gia hạn: khách báo ở tiếp, môi giới báo không gia hạn", ("deal_id",)),
}
assert tuple(SPEC) == KINDS

_STATUS_VI = {"submitted": "còn trống", "rented": "đã thuê", "negotiating": "đang thương lượng",
              "deposited": "đã cọc", "uncertain": "chưa chắc", "draft": "nháp", "pending_info": "thiếu thông tin"}
_VERDICT_VI = {"liked": "thích", "disliked": "không thích", "may_close": "có thể chốt", "not_viewed": "chưa xem được"}
_HOME_OUTCOME_VI = {"closed": "đã chốt", "closing": "sắp chốt", "considering": "khách đang cân nhắc", "dropped": "khách bỏ"}
_ANSWER_VI = {"deposited": "đã cọc", "negotiating": "đang thương lượng", "not_renting": "không thuê"}

DDL = """
CREATE TABLE IF NOT EXISTS pair_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id  TEXT    NOT NULL,
    broker_id   INTEGER NOT NULL,
    listing_id  TEXT,
    viewing_id  TEXT,
    kind        TEXT    NOT NULL,
    actor       TEXT    NOT NULL CHECK(actor IN ('renter','broker','admin','system')),
    detail      TEXT    NOT NULL DEFAULT '{}',
    source      TEXT    NOT NULL DEFAULT 'live' CHECK(source IN ('live','backfill')),
    dedup_key   TEXT,
    created_at  REAL    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_pair_events_pair    ON pair_events(request_id, broker_id, created_at);
CREATE INDEX IF NOT EXISTS ix_pair_events_broker  ON pair_events(broker_id, created_at);
CREATE INDEX IF NOT EXISTS ix_pair_events_listing ON pair_events(listing_id, created_at);
CREATE UNIQUE INDEX IF NOT EXISTS ux_pair_events_dedup ON pair_events(dedup_key) WHERE dedup_key IS NOT NULL;
CREATE TRIGGER IF NOT EXISTS pair_events_no_update BEFORE UPDATE ON pair_events
    BEGIN SELECT RAISE(ABORT, 'pair_events is append-only'); END;
CREATE TRIGGER IF NOT EXISTS pair_events_no_delete BEFORE DELETE ON pair_events
    BEGIN SELECT RAISE(ABORT, 'pair_events is append-only'); END;
"""


def migrate(path=None):
    with closing(connect(path)) as conn:
        conn.executescript(DDL)
        conn.commit()


def _clean_detail(kind, detail):
    allowed = SPEC[kind][1]
    return {k: v for k, v in (detail or {}).items() if k in allowed}


def _row(request_id, broker_id, kind, actor, listing_id, viewing_id, detail, created_at, source="live",
         dedup_key=None):
    return {"request_id": str(request_id), "broker_id": int(broker_id), "listing_id": listing_id,
            "viewing_id": viewing_id, "kind": kind, "actor": actor,
            "detail": json.dumps(_clean_detail(kind, detail), ensure_ascii=False, sort_keys=True),
            "source": source, "dedup_key": dedup_key, "created_at": float(created_at)}


def _write(conn, row):
    """The only INSERT into pair_events (a plain INSERT for live rows, INSERT OR IGNORE for dedup-keyed backfill)."""
    verb = "INSERT OR IGNORE" if row.get("dedup_key") else "INSERT"
    cur = conn.execute(
        verb + " INTO pair_events(request_id,broker_id,listing_id,viewing_id,kind,actor,detail,source,dedup_key,"
        "created_at) VALUES (:request_id,:broker_id,:listing_id,:viewing_id,:kind,:actor,:detail,:source,"
        ":dedup_key,:created_at)", row)
    return cur.rowcount


def record(conn=None, *, request_id, broker_id, kind, actor, listing_id=None, viewing_id=None, detail=None,
           now=None, path=None, dedup_key=None):
    """Add one event.  Never raises: a bad kind/actor or any error is logged and gives False.  With `conn` the row
    joins that transaction (the caller commits); without it a connection of its own writes and commits.  A `dedup_key`
    (live keys start "live:") makes a repeat of the same step a no-op (UNIQUE index, INSERT OR IGNORE)."""
    try:
        if kind not in KINDS or actor not in ACTORS:
            log.warning("pair_events: refused kind=%r actor=%r", kind, actor)
            return False
        if request_id is None or broker_id is None:
            return False
        row = _row(request_id, broker_id, kind, actor, listing_id, viewing_id, detail,
                   _now() if now is None else now, dedup_key=dedup_key)
        if conn is not None:
            _write(conn, row)
            return True
        with closing(connect(path)) as own:
            _write(own, row)
            own.commit()
        return True
    except Exception as exc:                                    # noqa: BLE001 - the real action must go on
        if isinstance(exc, sqlite3.OperationalError) and "no such table" in str(exc):
            log.debug("pair_events: table missing, event %s skipped", kind)
        else:
            log.warning("pair_events: could not write %s: %s", kind, exc, exc_info=True)
        return False


# ---- helpers used by call sites (each is one call; none raises) ---------------------------------------------------

def _safe(fn):
    def wrapped(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as exc:                                # noqa: BLE001
            if isinstance(exc, sqlite3.OperationalError) and "no such table" in str(exc):
                log.debug("pair_events: table missing in %s", fn.__name__)
            else:
                log.warning("pair_events: %s failed: %s", fn.__name__, exc, exc_info=True)
            return False
    wrapped.__name__ = fn.__name__
    wrapped.__doc__ = fn.__doc__
    return wrapped


def request_for_client(conn, broker_id, client_id):
    """The renter request this broker's client was made from (latest intent), or None."""
    if not client_id:
        return None
    row = conn.execute("SELECT request_id FROM renter_contact_intents WHERE broker_id=? AND client_id=?"
                       " ORDER BY created_at DESC LIMIT 1", (broker_id, client_id)).fetchone()
    return row[0] if row else None


def pair_of_viewing(conn, viewing_id):
    """(request_id, broker_id) of the intent holding this viewing, or None."""
    if not viewing_id:
        return None
    row = conn.execute("SELECT request_id,broker_id FROM renter_contact_intents WHERE viewing_id=?",
                       (viewing_id,)).fetchone()
    return (row[0], row[1]) if row else None


@_safe
def on_confirmed(conn, request_id, broker_id, viewing_id, slot_at, now=None):
    """The broker confirmed a viewing: the answer, then the numbers opened for both sides (no number stored)."""
    record(conn, request_id=request_id, broker_id=broker_id, kind="viewing_confirmed", actor="broker",
           viewing_id=viewing_id, detail={"slot_at": slot_at}, now=now)
    record(conn, request_id=request_id, broker_id=broker_id, kind="contact_opened", actor="system",
           viewing_id=viewing_id, detail={"to": "both"}, now=now)


@_safe
def on_viewing_changed(conn, intent, viewing_id, scheduled_at, cancelled, cancelled_by, revoked, now):
    """A viewing of a renter pair was cancelled, or got another hour (`intent` is its row from before the update)."""
    if cancelled:
        actor = cancelled_by if cancelled_by in ("renter", "broker") else "broker"
        before = scheduled_at is None or float(scheduled_at) > now
        record(conn, request_id=intent["request_id"], broker_id=intent["broker_id"], kind="viewing_cancelled",
               actor=actor, viewing_id=viewing_id, detail={"before_visit": before, "contact_revoked": bool(revoked)},
               now=now)
    elif intent["slot_at"] is not None and scheduled_at is not None and float(intent["slot_at"]) != float(scheduled_at):
        record(conn, request_id=intent["request_id"], broker_id=intent["broker_id"], kind="viewing_rescheduled",
               actor="broker", viewing_id=viewing_id,
               detail={"from_slot_at": intent["slot_at"], "to_slot_at": scheduled_at}, now=now)


@_safe
def on_confirmed_late(viewing_id, booked_at, confirmed_at, path=None):
    """BOOKALL: the broker confirmed a TrueNest-renter viewing more than 2 awake hours after the guest booked.
    Only the timeline hears it (no ops message); nothing is written when it was on time or no renter pair owns it."""
    from . import viewing_listings
    awake = viewing_listings.awake_seconds(booked_at, confirmed_at)
    if awake <= viewing_listings.LATE_AFTER_SECONDS:
        return
    with closing(connect(path)) as conn:
        pair = pair_of_viewing(conn, viewing_id)
        if pair:
            record(conn, request_id=pair[0], broker_id=pair[1], kind="confirmed_late", actor="system",
                   viewing_id=viewing_id, detail={"awake_minutes": int(awake // 60)}, now=confirmed_at,
                   dedup_key="live:confirmed_late:" + str(viewing_id))
        conn.commit()


@_safe
def on_viewing_closed(viewing_id, outcome, origin="broker", path=None):
    """A booked viewing ended as done / no_show (cancelling goes through on_viewing_changed)."""
    with closing(connect(path)) as conn:
        on_outcome_changed(conn, viewing_id, "viewing_closed", "broker" if origin == "broker" else "system", outcome)
        conn.commit()


@_safe
def on_outcome_changed(conn, viewing_id, kind, actor, outcome, listing_id=None, now=None):
    """viewing_closed / home_outcome: write the row only when `outcome` differs from the LAST recorded one of that
    kind for this viewing (and listing, for home_outcome).  A repeat adds nothing; a flip and a flip back each do,
    so the timeline always ends on what the database holds.  Whichever path reports first (close_viewing,
    deal_outcome) wins; the other sees the same last value and stays quiet."""
    sql = "SELECT detail FROM pair_events WHERE viewing_id=? AND kind=?"
    args = [viewing_id, kind]
    if listing_id is not None:
        sql += " AND listing_id=?"
        args.append(listing_id)
    last = conn.execute(sql + " ORDER BY id DESC LIMIT 1", args).fetchone()
    if last:
        try:
            if json.loads(last[0] or "{}").get("outcome") == outcome:
                return
        except (TypeError, ValueError):
            pass
    on_viewing_event(conn, viewing_id, kind, actor, {"outcome": outcome}, now=now, listing_id=listing_id)


def on_home_outcome(conn, viewing_id, listing_id, outcome, now=None):
    """The broker reported how one home of a viewing ended (deal_outcome.record_listing_outcome)."""
    return on_outcome_changed(conn, viewing_id, "home_outcome", "broker", outcome, listing_id=listing_id, now=now)


@_safe
def on_home_answer(conn, request_id, listing_id, viewing_id, kind, detail, now=None):
    """The renter answered about one home (follow-up question or deal check); the pair is the home's owner."""
    owner = conn.execute("SELECT broker_id FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
    if owner:
        record(conn, request_id=request_id, broker_id=owner[0], kind=kind, actor="renter", listing_id=listing_id,
               viewing_id=viewing_id, detail=detail, now=now)


@_safe
def on_viewing_event(conn, viewing_id, kind, actor, detail=None, now=None, listing_id=None, dedup_key=None):
    """Event of the pair that owns `viewing_id` (reschedule / cancel / close)."""
    pair = pair_of_viewing(conn, viewing_id)
    if pair:
        record(conn, request_id=pair[0], broker_id=pair[1], kind=kind, actor=actor, viewing_id=viewing_id,
               listing_id=listing_id, detail=detail, now=now, dedup_key=dedup_key)


@_safe
def on_deal_created(conn, broker_id, client_id, listing_id, deal_id, listing_rented, now=None):
    request_id = request_for_client(conn, broker_id, client_id)
    if request_id:
        record(conn, request_id=request_id, broker_id=broker_id, kind="deal_created", actor="broker",
               listing_id=listing_id, detail={"deal_id": deal_id, "listing_rented": bool(listing_rented)}, now=now)


@_safe
def on_deal_created_own(broker_id, client_id, listing_id, deal_id, listing_rented, now=None, path=None):
    """on_deal_created on a connection of its own (create_deal has already committed and closed its)."""
    with closing(connect(path)) as conn:
        on_deal_created(conn, broker_id, client_id, listing_id, deal_id, listing_rented, now)
        conn.commit()


@_safe
def on_deal_cancelled(conn, broker_id, client_id, listing_id, deal_id, now=None):
    request_id = request_for_client(conn, broker_id, client_id)
    if request_id:
        record(conn, request_id=request_id, broker_id=broker_id, kind="deal_cancelled", actor="broker",
               listing_id=listing_id, detail={"deal_id": deal_id}, now=now)


def shortlist_snapshot(conn, request_id):
    """{(broker_id, listing_id)} now ticked for the request; None when it cannot be read (the diff then skips)."""
    try:
        return {(r[0], r[1]) for r in conn.execute(
            "SELECT broker_id, listing_id FROM renter_shortlist WHERE request_id=?", (request_id,))}
    except Exception:                                            # noqa: BLE001
        return None


@_safe
def on_shortlist_changed(conn, request_id, before, now=None, via="offers"):
    """One home_picked per newly ticked home and one home_unpicked per dropped home (ticking again: nothing)."""
    if before is None:
        return
    after = shortlist_snapshot(conn, request_id) or set()
    for broker_id, listing_id in sorted(after - before):
        record(conn, request_id=request_id, broker_id=broker_id, kind="home_picked", actor="renter",
               listing_id=listing_id, detail={"via": via}, now=now)
    for broker_id, listing_id in sorted(before - after):
        record(conn, request_id=request_id, broker_id=broker_id, kind="home_unpicked", actor="renter",
               listing_id=listing_id, now=now)


@_safe
def on_broker_chosen(conn, page_token, listing_id, now=None):
    """The renter tapped "choose this broker" on a suggestions page (the broker is the home's owner)."""
    page = conn.execute("SELECT request_id FROM renter_suggestion_pages WHERE token=?", (page_token,)).fetchone()
    owner = conn.execute("SELECT broker_id FROM tg_listings WHERE id=?", (listing_id,)).fetchone() if listing_id else None
    if page and owner:
        record(conn, request_id=page[0], broker_id=owner[0], kind="broker_chosen", actor="renter",
               listing_id=listing_id, now=now)


def pairs_of_listing(conn, listing_id, broker_id):
    """Request ids whose pair with `broker_id` has this home (shortlist, a viewing, or an answered debrief)."""
    found = {r[0] for r in conn.execute(
        "SELECT request_id FROM renter_shortlist WHERE listing_id=? AND broker_id=?", (listing_id, broker_id))}
    found |= {r[0] for r in conn.execute(
        "SELECT request_id FROM renter_debrief WHERE listing_id=? AND broker_id=?", (listing_id, broker_id))}
    for r in conn.execute("SELECT i.request_id, v.listing_id AS one, v.listing_ids AS many"
                          " FROM renter_contact_intents i JOIN viewings v ON v.id=i.viewing_id"
                          " WHERE i.broker_id=?", (broker_id,)):
        try:
            ids = json.loads(r["many"] or "[]")
        except (TypeError, ValueError):
            ids = []
        if r["one"] == listing_id or listing_id in [str(x) for x in ids]:
            found.add(r["request_id"])
    return sorted(found)


@_safe
def on_listing_status(conn, listing_id, old_status, new_status, changed_by, now=None):
    """A home changed status: one event for each pair of this home's owner that has the home (not for a deal's own
    move to rented, which is `deal_created.listing_rented`, nor for edits / first creation)."""
    if (old_status is None or changed_by == "deal" or str(old_status).startswith("edit:")
            or str(new_status).startswith("edit:") or old_status == new_status):
        return
    owner = conn.execute("SELECT broker_id FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
    if not owner:
        return
    actor = "admin" if changed_by == "admin" else ("system" if str(changed_by).startswith(("system", "auto"))
                                                    else "broker")
    for request_id in pairs_of_listing(conn, listing_id, owner[0]):
        record(conn, request_id=request_id, broker_id=owner[0], kind="listing_status_changed", actor=actor,
               listing_id=listing_id, detail={"from": old_status, "to": new_status}, now=now)


# ---- reading --------------------------------------------------------------------------------------------------------

def _label(kind, d):
    base = SPEC[kind][0]
    if kind in ("listing_status_changed",):
        return "%s: %s → %s" % (base, _STATUS_VI.get(d.get("from"), d.get("from") or "?"),
                                _STATUS_VI.get(d.get("to"), d.get("to") or "?"))
    if kind == "home_rated" and d.get("verdict") in _VERDICT_VI:
        return "%s: %s" % (base, _VERDICT_VI[d["verdict"]])
    if kind == "broker_rated":
        return "%s: %s" % (base, ("%s sao" % d["stars"]) if d.get("stars") else "bỏ qua")
    if kind == "deal_check_answered" and d.get("answer") in _ANSWER_VI:
        return "%s: %s" % (base, _ANSWER_VI[d["answer"]])
    if kind == "viewing_closed" and d.get("outcome") == "unknown":
        return base + ": không rõ kết quả"
    if kind == "home_outcome" and d.get("outcome") in _HOME_OUTCOME_VI:
        return "%s: %s" % (base, _HOME_OUTCOME_VI[d["outcome"]])
    if kind == "viewing_cancelled" and d.get("before_visit") is False:
        return base + " (sau giờ hẹn)"
    return base


def _item(r):
    try:
        d = json.loads(r["detail"] or "{}")
        d = d if isinstance(d, dict) else {}
    except (TypeError, ValueError):
        d = {}
    return {"id": r["id"], "request_id": r["request_id"], "broker_id": int(r["broker_id"]),
            "listing_id": r["listing_id"], "viewing_id": r["viewing_id"], "kind": r["kind"], "actor": r["actor"],
            "source": r["source"], "created_at": r["created_at"], "detail": d,
            "label_vi": _label(r["kind"], d) if r["kind"] in SPEC else r["kind"],
            "actor_vi": ACTOR_VI.get(r["actor"], r["actor"])}


def _listing_labels(conn, items):
    ids = sorted({e["listing_id"] for e in items if e["listing_id"]})
    out = {}
    if not ids:
        return out
    try:
        from . import listing_rules
        for r in conn.execute("SELECT id, parsed FROM tg_listings WHERE id IN (%s)" % ",".join("?" * len(ids)), ids):
            try:
                out[r["id"]] = listing_rules.listing_display_name(json.loads(r["parsed"] or "{}"))
            except (TypeError, ValueError):
                out[r["id"]] = ""
    except Exception:                                            # noqa: BLE001 - labels are a nicety
        log.debug("pair_events: listing labels unavailable", exc_info=True)
    return out


def _fetch(conn, request_id=None, broker_id=None, listing_id=None, limit=200):
    where, args = [], []
    for col, val in (("request_id", request_id), ("broker_id", broker_id), ("listing_id", listing_id)):
        if val is not None:
            where.append(col + "=?")
            args.append(str(val) if col != "broker_id" else int(val))
    limit = max(1, min(int(limit), 1000))
    rows = conn.execute("SELECT * FROM pair_events WHERE " + " AND ".join(where)
                        + " ORDER BY created_at DESC, id DESC LIMIT ?", (*args, limit)).fetchall()
    items = [_item(r) for r in reversed(rows)]
    labels = _listing_labels(conn, items)
    for e in items:
        e["listing_label"] = labels.get(e["listing_id"]) or ""
    return items


def timeline(request_id=None, broker_id=None, listing_id=None, limit=200, path=None):
    """Events oldest first; the newest `limit` (cap 1000).  At least one filter; filters add up with AND."""
    if request_id is None and broker_id is None and listing_id is None:
        raise ValueError("a filter is needed")
    with closing(connect(path)) as conn:
        return _fetch(conn, request_id, broker_id, listing_id, limit)


GAP_AFTER_S = 3 * 86400
_GONE = ("rented", "deleted", "expired")


def _dm(ts):
    from . import vntime
    return vntime.from_ts(float(ts)).strftime("%d/%m")


def summarize(items, now=None):
    """What an admin wants to know about one pair, from its events alone: counts, the number-opened time, the deal and a
    signal (bad: the renter said deposited 3+ days ago and no deal; soon: a home went rented/deleted/expired after a
    viewing and no deal; ok: the broker recorded a deal; None: nothing to flag)."""
    now = _now() if now is None else now
    picked, deal, opened, viewings, answers, viewed_at, gone = {}, None, None, set(), {}, None, None
    for e in items:
        k = e["kind"]
        if k == "home_picked":
            picked[e["listing_id"]] = True
        elif k == "home_unpicked":
            picked.pop(e["listing_id"], None)
        elif k == "deal_created":
            deal = e
        elif k == "deal_cancelled":
            deal = None
        elif k == "contact_opened" and opened is None:
            opened = e["created_at"]
        elif k == "viewing_confirmed":
            viewings.add(e["viewing_id"] or e["id"])
            viewed_at = e["created_at"] if viewed_at is None else viewed_at
        elif k == "viewing_cancelled":
            viewings.discard(e["viewing_id"])
        elif k == "deal_check_answered":
            answers[e["listing_id"]] = e
        elif k == "listing_status_changed" and e["detail"].get("to") in _GONE and viewed_at is not None:
            gone = e
    out = {"chosen": len(picked), "views": len(viewings), "opened_at": opened,
           "deal_at": deal["created_at"] if deal else None, "signal": None, "act": False, "days": 0}
    dep = [e for e in answers.values() if e["detail"].get("answer") == "deposited"]
    if deal:
        out["signal"] = {"level": "ok", "title": "Không có dấu hiệu chốt ngoài",
                         "text": "MG đã ghi deal %s." % _dm(deal["created_at"])}
    elif dep and now - max(e["created_at"] for e in dep) >= GAP_AFTER_S:
        e = max(dep, key=lambda x: x["created_at"])
        days = int((now - e["created_at"]) // 86400)
        out.update(days=days, act=True, signal={
            "level": "bad", "title": "Có dấu hiệu chốt ngoài",
            "text": "Khách báo đã cọc %s ngày %s; sau %d ngày MG vẫn chưa ghi deal."
                    % (e.get("listing_label") or "căn", _dm(e["created_at"]), days)})
    elif gone:
        days = int((now - gone["created_at"]) // 86400)
        to = {"rented": "Đã thuê", "deleted": "Đã xóa", "expired": "Hết hạn"}[gone["detail"]["to"]]
        out.update(days=int((gone["created_at"] - viewed_at) // 86400), act=True, signal={
            "level": "soon", "title": "Căn đổi trạng thái, chưa có deal",
            "text": "%s chuyển «%s» ngày %s, sau buổi xem; MG chưa ghi deal."
                    % (gone.get("listing_label") or "Căn", to, _dm(gone["created_at"]))})
    return out


def pair_summary(request_id, broker_id, now=None, path=None):
    """{"renter_name", "broker_name", ...summarize()} for the header of one pair, or None when it has no events."""
    with closing(connect(path)) as conn:
        items = _fetch(conn, request_id, broker_id, None, 1000)
        if not items:
            return None
        out = summarize(items, now)
        r = conn.execute("SELECT name FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        b = conn.execute("SELECT display_name, name FROM brokers WHERE user_id=?", (broker_id,)).fetchone()
    out["renter_name"] = " ".join(str((r["name"] if r else "") or "").split())
    out["broker_name"] = str((b["display_name"] or b["name"]) if b else "") or str(broker_id)
    return out


def pair_list(search=None, limit=60, now=None, path=None, broker_id=None):
    """Pairs that have events for the admin picker: flagged pairs first (longest wait first), then the rest by last
    activity; `search` filters by renter name, broker name, request id or broker id; `broker_id` keeps only the pairs
    of exactly that broker (equality, never a substring)."""
    now = _now() if now is None else now
    only_broker = int(broker_id) if broker_id not in (None, "") else None
    needle = (search or "").strip().lower()
    out = []
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT e.request_id, e.broker_id, COUNT(*) AS n, MAX(e.created_at) AS last_at,"
            " r.name AS renter_name, COALESCE(NULLIF(b.display_name,''), b.name, '') AS broker_name"
            " FROM pair_events e LEFT JOIN renter_requests r ON r.id=e.request_id"
            " LEFT JOIN brokers b ON b.user_id=e.broker_id"
            + (" WHERE e.broker_id=?" if only_broker is not None else "") +
            " GROUP BY e.request_id, e.broker_id ORDER BY last_at DESC LIMIT 500",
            (only_broker,) if only_broker is not None else ()).fetchall()
        for r in rows:
            renter_name = " ".join(str(r["renter_name"] or "").split())
            broker_name = str(r["broker_name"] or "") or str(r["broker_id"])
            if needle and needle not in ("%s %s %s %s" % (renter_name, broker_name, r["request_id"],
                                                          r["broker_id"])).lower():
                continue
            items = _fetch(conn, r["request_id"], r["broker_id"], None, 1000)
            sm = summarize(items, now)
            home = next((e["listing_label"] for e in reversed(items) if e["listing_label"]), "")
            out.append({"request_id": r["request_id"], "broker_id": int(r["broker_id"]), "events": r["n"],
                        "last_at": r["last_at"], "renter_name": renter_name, "broker_name": broker_name,
                        "home_label": home, "signal": sm["signal"], "days": sm["days"], "deal_at": sm["deal_at"]})
    rank = {"bad": 0, "soon": 1}
    out.sort(key=lambda p: (rank.get((p["signal"] or {}).get("level"), 2) if p["signal"] and
                            p["signal"]["level"] != "ok" else 2,
                            -p["days"] if p["signal"] and p["signal"]["level"] != "ok" else -p["last_at"]))
    return out[:max(1, min(int(limit), 500))]


def remind_record_deal(request_id, broker_id, path=None):
    """Queue the broker one notice asking him to record the deal of this pair; the home is the latest one the pair
    touched.  Returns {"ok": True, ...} or None when the pair has no events.  Never creates a deal or a fee."""
    from . import brokers, notify
    items = timeline(request_id=request_id, broker_id=broker_id, limit=1000, path=path)
    if not items:
        return None
    day = 86400
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS pair_nudges (request_id TEXT NOT NULL, broker_id INTEGER NOT NULL,"
                     " at REAL NOT NULL)")
        last = conn.execute("SELECT MAX(at) FROM pair_nudges WHERE request_id=? AND broker_id=?",
                            (request_id, broker_id)).fetchone()[0]
        if last is not None and _now() - last < day:
            return {"ok": False, "error": "already_today"}
        conn.execute("INSERT INTO pair_nudges(request_id, broker_id, at) VALUES (?,?,?)",
                     (request_id, broker_id, _now()))
        conn.commit()
    homes = [e["listing_id"] for e in reversed(items) if e["listing_id"]]
    listing_id = homes[0] if homes else None
    with closing(connect(path)) as conn:
        who = conn.execute("SELECT name FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        client = conn.execute("SELECT client_id FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                              (request_id, broker_id)).fetchone()
        row = conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (listing_id,)).fetchone() if listing_id else None
    label = ""
    try:
        from . import listing_rules
        label = listing_rules.listing_display_name(json.loads(row["parsed"] or "{}")) if row else ""
    except Exception:                                            # noqa: BLE001
        label = ""
    pn = brokers.broker_pronoun(broker_id, path=path)
    cap = pn[:1].upper() + pn[1:]
    name = " ".join(str((who["name"] if who else "") or "").split())
    text = ("%s ơi, khách%s đã làm việc với %s qua TrueNest%s ạ.\n%s ghi giao dịch trong app giúp em nhé."
            % (cap, (" " + name) if name else "", pn, (" (căn " + label + ")") if label else "", cap))
    payload = {"broker_id": int(broker_id), "text": text, "parse_mode": None, "button": "deal_new"}
    if listing_id:
        payload["listing_id"] = listing_id
    client_id = client["client_id"] if client else None
    if client_id and not str(client_id).startswith("renter-client:"):
        payload["client_id"] = client_id
    notify.queue_notification("admin_action_notice", payload=payload, path=path)
    return {"ok": True, "queued": True, "text": text}


# ---- backfill (hand-run only) -------------------------------------------------------------------------------------

def _tags(value):
    try:
        out = json.loads(value or "[]")
        return out if isinstance(out, list) else []
    except (TypeError, ValueError):
        return []


def _backfill_rows(conn):
    """Every event that old tables still prove, as row dicts (dedup-keyed, source=backfill)."""
    def bf(table, key, kind, request_id, broker_id, actor, at, listing_id=None, viewing_id=None, detail=None):
        return _row(request_id, broker_id, kind, actor, listing_id, viewing_id, detail, at, "backfill",
                    "bf:%s:%s:%s" % (table, key, kind))

    out = []
    owner = {r[0]: r[1] for r in conn.execute("SELECT id, broker_id FROM tg_listings")}
    for r in conn.execute("SELECT * FROM renter_shortlist"):
        out.append(bf("shortlist", "%s:%s:%s" % (r["request_id"], r["broker_id"], r["listing_id"]), "home_picked",
                      r["request_id"], r["broker_id"], "renter", r["created_at"], listing_id=r["listing_id"],
                      detail={"via": "offers"}))
    for r in conn.execute("SELECT * FROM renter_contact_intents"):
        rid, bid = r["request_id"], r["broker_id"]
        key = "%s:%s" % (rid, bid)
        upd = r["updated_at"] or r["created_at"]
        out.append(bf("intent", key, "times_sent", rid, bid, "renter", r["created_at"],
                      detail={"listing_count": r["listing_count"]}))
        if (r["reopen_count"] or 0) > 0:
            out.append(bf("intent", key, "invite_reopened", rid, bid, "renter", upd,
                          detail={"reopen_count": r["reopen_count"]}))
        st = r["status"]
        if st == "booked":
            out.append(bf("intent", key, "viewing_confirmed", rid, bid, "broker", r["contact_released_at"] or upd,
                          viewing_id=r["viewing_id"], detail={"slot_at": r["slot_at"]}))
        elif st == "declined":
            out.append(bf("intent", key, "viewing_declined", rid, bid, "broker", upd))
        elif st == "cancelled":
            by = r["cancelled_by"]
            out.append(bf("intent", key, "viewing_cancelled", rid, bid,
                          by if by in ("renter", "broker") else "system", upd, viewing_id=r["viewing_id"]))
        elif st == "expired":
            out.append(bf("intent", key, "invite_expired", rid, bid, "system", upd, detail={"after_hours": 48}))
        elif st == "closed":
            out.append(bf("intent", key, "invite_closed", rid, bid, "system", upd, detail={"reason": "home_taken"}))
        if r["contact_released_at"]:
            out.append(bf("intent", key, "contact_opened", rid, bid, "system", r["contact_released_at"],
                          viewing_id=r["viewing_id"], detail={"to": "both"}))
    for r in conn.execute("SELECT * FROM renter_debrief"):
        out.append(bf("debrief", "%s:%s" % (r["viewing_id"], r["listing_id"]), "home_rated", r["request_id"],
                      r["broker_id"], "renter", r["updated_at"], listing_id=r["listing_id"],
                      viewing_id=r["viewing_id"], detail={"verdict": r["verdict"], "tags": _tags(r["tags"])}))
    for r in conn.execute("SELECT * FROM renter_broker_review"):
        out.append(bf("review", r["viewing_id"], "broker_rated", r["request_id"], r["broker_id"], "renter",
                      r["created_at"], viewing_id=r["viewing_id"],
                      detail={"stars": r["stars"], "tags": _tags(r["tags"])}))
    back = {"deposited": "deposited", "negotiating": "negotiating", "dropped": "not_renting"}
    from_states = set()
    for r in conn.execute("SELECT * FROM renter_home_states"):
        bid = owner.get(r["listing_id"])
        if bid is None:
            continue
        if r["source"] == "deal_check" and r["value"] in back:
            from_states.add((r["request_id"], r["listing_id"]))
            out.append(bf("home_states", r["id"], "deal_check_answered", r["request_id"], bid, "renter",
                          r["created_at"], listing_id=r["listing_id"], viewing_id=r["viewing_id"],
                          detail={"answer": back[r["value"]]}))
        elif r["source"] != "deal_check":
            out.append(bf("home_states", r["id"], "followup_answered", r["request_id"], bid, "renter",
                          r["created_at"], listing_id=r["listing_id"], viewing_id=r["viewing_id"],
                          detail={"kind": r["kind"], "value": r["value"]}))
    for r in conn.execute("SELECT * FROM renter_deal_checks"):
        bid = owner.get(r["listing_id"])
        if bid is not None and (r["request_id"], r["listing_id"]) not in from_states:
            out.append(bf("deal_checks", "%s:%s" % (r["request_id"], r["listing_id"]), "deal_check_answered",
                          r["request_id"], bid, "renter", r["answered_at"], listing_id=r["listing_id"],
                          detail={"answer": r["answer"]}))
    intents = {}
    for r in conn.execute("SELECT request_id, broker_id, client_id, created_at FROM renter_contact_intents"
                          " WHERE client_id IS NOT NULL"):
        intents[(r["broker_id"], r["client_id"])] = (r["request_id"], r["created_at"])
    for r in conn.execute("SELECT id, broker_id, client_id, listing_id, created_at FROM deals"
                          " WHERE client_id IS NOT NULL"):
        hit = intents.get((r["broker_id"], r["client_id"]))
        if hit:
            out.append(bf("deals", r["id"], "deal_created", hit[0], r["broker_id"], "broker", r["created_at"],
                          listing_id=r["listing_id"], detail={"deal_id": r["id"]}))
    for r in conn.execute("SELECT deal_id, broker_id, snapshot, at FROM deal_audit WHERE action='delete'"):
        try:
            snap = json.loads(r["snapshot"] or "{}")
        except (TypeError, ValueError):
            continue
        hit = intents.get((r["broker_id"], snap.get("client_id")))
        if hit:
            out.append(bf("deal_audit", r["deal_id"], "deal_cancelled", hit[0], r["broker_id"], "broker", r["at"],
                          listing_id=snap.get("listing_id"), detail={"deal_id": r["deal_id"]}))
    vpair = {r["viewing_id"]: (r["request_id"], r["broker_id"]) for r in conn.execute(
        "SELECT viewing_id, request_id, broker_id FROM renter_contact_intents WHERE viewing_id IS NOT NULL")}
    for r in conn.execute("SELECT viewing_id, happened, happened_at FROM deal_viewing_state WHERE happened IS NOT NULL"):
        hit = vpair.get(r["viewing_id"])
        if hit:
            out.append(bf("viewing_state", r["viewing_id"], "viewing_closed", hit[0], hit[1], "broker",
                          r["happened_at"] or 0, viewing_id=r["viewing_id"],
                          detail={"outcome": "done" if r["happened"] else "no_show"}))
    for r in conn.execute("SELECT viewing_id, listing_id, outcome, at FROM deal_outcomes"):
        hit = vpair.get(r["viewing_id"])
        if hit:
            out.append(bf("deal_outcomes", "%s:%s" % (r["viewing_id"], r["listing_id"]), "home_outcome", hit[0],
                          hit[1], "broker", r["at"], listing_id=r["listing_id"], viewing_id=r["viewing_id"],
                          detail={"outcome": r["outcome"]}))
    for r in conn.execute("SELECT id, updated_at FROM viewings WHERE status='done' AND (notes=? OR notes LIKE ?"
                          " OR notes LIKE ?)", ("Không rõ kết quả", "%\nKhông rõ kết quả", "Không rõ kết quả\n%")):
        hit = vpair.get(r["id"])
        if hit:
            out.append(bf("viewings_unknown", r["id"], "viewing_closed", hit[0], hit[1], "system", r["updated_at"],
                          viewing_id=r["id"], detail={"outcome": "unknown"}))
    starts = {(r["request_id"], r["broker_id"]): r["created_at"]
              for r in conn.execute("SELECT request_id, broker_id, created_at FROM renter_contact_intents")}
    for (rid, bid), since in starts.items():
        homes = {r[0] for r in conn.execute("SELECT listing_id FROM renter_shortlist WHERE request_id=? AND"
                                            " broker_id=?", (rid, bid))}
        homes |= {r[0] for r in conn.execute("SELECT listing_id FROM renter_debrief WHERE request_id=? AND"
                                             " broker_id=?", (rid, bid))}
        for lid in sorted(homes):
            for e in conn.execute("SELECT * FROM tg_events WHERE listing_id=? AND created_at>=? AND"
                                  " old_status IS NOT NULL AND old_status NOT LIKE 'edit:%' AND"
                                  " new_status NOT LIKE 'edit:%' AND changed_by!='deal'", (lid, since)):
                out.append(bf("tg_events", "%s:%s:%s" % (rid, bid, e["id"]), "listing_status_changed", rid, bid,
                              "admin" if e["changed_by"] == "admin" else "broker", e["created_at"],
                              listing_id=lid, detail={"from": e["old_status"], "to": e["new_status"]}))
    for r in conn.execute("SELECT e.id, e.listing_id, e.created_at, p.request_id FROM renter_page_events e"
                          " JOIN renter_suggestion_pages p ON p.token=e.page_token WHERE e.kind='choose_broker'"
                          " AND e.listing_id IS NOT NULL"):
        bid = owner.get(r["listing_id"])
        if bid is not None:
            out.append(bf("page_events", r["id"], "broker_chosen", r["request_id"], bid, "renter", r["created_at"],
                          listing_id=r["listing_id"]))
    return out


def backfill(path=None, dry_run=False, report=None):
    """Add the events old tables can still prove; returns how many rows were (or, with dry_run, would be) added.

    Pairs that already have a live row are skipped; reruns add nothing (UNIQUE dedup_key).  `report`, if a dict, is
    filled with {kind: count}.  dry_run writes nothing."""
    if not dry_run:
        migrate(path)
    added = 0
    with closing(connect(path)) as conn:
        if dry_run and not conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pair_events'").fetchone():
            live, have = set(), set()   # dry run on a database without the table: count, create nothing
        else:
            live = {(r[0], int(r[1])) for r in conn.execute(
                "SELECT DISTINCT request_id, broker_id FROM pair_events WHERE source='live'")}
            have = {r[0] for r in conn.execute("SELECT dedup_key FROM pair_events WHERE dedup_key IS NOT NULL")}
        seen = set()
        for row in _backfill_rows(conn):
            if (row["request_id"], row["broker_id"]) in live or row["dedup_key"] in have or row["dedup_key"] in seen:
                continue
            seen.add(row["dedup_key"])
            if not dry_run:
                if not _write(conn, row):
                    continue
            added += 1
            if report is not None:
                report[row["kind"]] = report.get(row["kind"], 0) + 1
        if not dry_run:
            conn.commit()
    return added


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog="python -m db.pair_events")
    sub = ap.add_subparsers(dest="cmd", required=True)
    bf = sub.add_parser("backfill", help="fill pair_events from the old tables (run by hand)")
    bf.add_argument("--dry-run", action="store_true", help="count only, write nothing")
    bf.add_argument("--db", default=None, help="SQLite file (default: the configured DB)")
    args = ap.parse_args(argv)
    report = {}
    n = backfill(args.db, dry_run=args.dry_run, report=report)
    for kind in KINDS:
        if kind in report:
            print("%-24s %d" % (kind, report[kind]))
    print("%s: %d rows" % ("DRY RUN, would add" if args.dry_run else "added", n))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
