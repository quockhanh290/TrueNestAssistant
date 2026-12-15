"""FEERENEW 13/12 (Khanh duyet 13/12): the lease-renewal question and the renewal deal (domain layer, no telegram).

Điều khoản 2.1: «Gia hạn hợp đồng với khách đó tính phí như một giao dịch mới, theo số tháng gia hạn, kể cả khi gia hạn
sau {90} ngày kể từ Ngày giới thiệu.»

Flow:
1. A TrueNest "rent" deal with fee_full_months (renewal deals too) queues ONE renter notice KIND about 7 days before
   the lease ends: end = (move_in_date, else closed_at) + (lease_months, blank = 12) months. Editing the deal moves
   the unsent notice (schedule() is called after create_deal and update_deal).
2. The renter (only the request's owner) answers stay / leave -> deal_renewals.renter_answer.
3. "stay" queues ONE broker outbox row NTYPE (bot lane, broker_clients.feat_renewal sends it).
4. The broker (only the deal's broker) picks the months -> a new deal, renewal_of = the asked deal, no 90-day window,
   fee on the months like fee_terms, listing status untouched; one renewal deal per question.
5. "not renewing" after the renter said "stay" -> deal_renewals.mismatch_at + pair_events "renewal_mismatch".
"""
import calendar
import datetime as dt
import json
import logging
import uuid
from contextlib import closing

from .core import connect, _now
from . import pair_events, settings, vntime

log = logging.getLogger(__name__)

KIND = "notice:renew_ask"          # renter_message_queue kind (renter bot)
NTYPE = "renewal_ask"              # outbox_notifications ntype (broker bot)
ASK_DAYS_BEFORE = 7
ASK_HOUR = 9                        # Vietnam time; the renter queue still holds it for quiet hours
DEFAULT_LEASE_MONTHS = 12
ANSWERS = ("stay", "leave")
CODES = {"s": "stay", "l": "leave"}
MONTHS_MIN, MONTHS_MAX = 1, 60

DDL = """
CREATE TABLE IF NOT EXISTS deal_renewals (
    deal_id            TEXT PRIMARY KEY,
    request_id         TEXT,
    broker_id          INTEGER,
    renter_answer      TEXT,
    renter_answered_at REAL,
    broker_asked_at    REAL,
    broker_answer      TEXT,
    broker_answered_at REAL,
    months             INTEGER,
    renewal_deal_id    TEXT,
    mismatch_at        REAL
);
"""


def _migrate(conn):
    conn.executescript(DDL)


def _hex(deal_id):
    return str(deal_id or "").split(":", 1)[-1]


def deal_id_of(hexid):
    return "deal:" + str(hexid or "")


def _add_months(day, months):
    total = day.month - 1 + int(months)
    year, month = day.year + total // 12, total % 12 + 1
    return dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def lease_end(deal):
    """The day the lease ends: (move_in_date, else the deal's closing day) + (lease_months, blank = 12) months."""
    start = None
    if deal.get("move_in_date"):
        try:
            start = dt.date.fromisoformat(str(deal["move_in_date"]))
        except ValueError:
            start = None
    if start is None:
        start = vntime.from_ts(float(deal.get("closed_at") or deal.get("created_at") or _now())).date()
    months = deal.get("lease_months")
    if not isinstance(months, int) or isinstance(months, bool) or months <= 0:
        months = DEFAULT_LEASE_MONTHS
    return _add_months(start, months)


def ask_at(deal):
    """Epoch of the renter question: ASK_DAYS_BEFORE days before lease_end, ASK_HOUR Vietnam time."""
    day = lease_end(deal) - dt.timedelta(days=ASK_DAYS_BEFORE)
    return vntime.to_ts(dt.datetime(day.year, day.month, day.day, ASK_HOUR, 0))


def eligible(deal):
    return bool(deal and deal.get("source") == "truenest" and deal.get("fee_basis") == "rent"
                and deal.get("fee_full_months") and deal.get("renter_request_id"))


def _deal(conn, deal_id):
    row = conn.execute("SELECT * FROM deals WHERE id = ?", (deal_id,)).fetchone()
    return dict(row) if row else None


def schedule(deal_id, path=None):
    """Queue (or move, when not sent yet) the renter question of one deal. True when a row was added or moved.
    Never raises: the deal write that calls it must go on. RENEWMG 14/12: also moves/queues the broker reminders."""
    try:
        schedule_reminders(deal_id, path)
    except Exception:  # noqa: BLE001
        log.exception("renewal reminder schedule failed for %s", deal_id)
    try:
        return _schedule(deal_id, path)
    except Exception:  # noqa: BLE001
        log.exception("renewal schedule failed for %s", deal_id)
        return False


def _schedule(deal_id, path):
    from db import renter
    renter.migrate(path)
    with closing(connect(path)) as conn:
        deal = _deal(conn, deal_id)
        if not eligible(deal):
            return False
        end = lease_end(deal)
        if vntime.to_ts(dt.datetime(end.year, end.month, end.day)) <= _now():
            return False                     # lease already over when recorded: nothing to ask
        when = ask_at(deal)
        request = conn.execute("SELECT id, renter_telegram_id FROM renter_requests WHERE id = ?",
                               (deal["renter_request_id"],)).fetchone()
        if not request:
            return False
        logged = conn.execute("SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind=? AND ref=?",
                              (request["id"], KIND, deal_id)).fetchone()
        if logged:
            cur = conn.execute(
                "UPDATE renter_message_queue SET next_try_at=?, payload=? WHERE request_id=? AND kind=?"
                " AND sent_at IS NULL AND failed_at IS NULL AND json_extract(payload, '$.deal_id')=?",
                (when, json.dumps(_payload(deal), ensure_ascii=False), request["id"], KIND, deal_id))
            conn.commit()
            return bool(cur.rowcount)
        from renter import renter_notify
        made = renter_notify._add(conn, dict(request), KIND, deal_id, _payload(deal), _now(), next_try_at=when)
        conn.commit()
        return made


def _payload(deal):
    return {"deal_id": deal["id"], "listing_id": deal.get("listing_id"), "ends": lease_end(deal).isoformat()}


def still_due(conn, row):
    """Recheck at send time: the deal still exists and the renter has not answered yet."""
    payload = json.loads(row["payload"] or "{}")
    deal = _deal(conn, payload.get("deal_id"))
    if not eligible(deal):
        return False
    _migrate(conn)
    got = conn.execute("SELECT renter_answer FROM deal_renewals WHERE deal_id=?", (deal["id"],)).fetchone()
    return not (got and got["renter_answer"])


def request_of(deal_id, path=None):
    """The renter request of the deal (dict) or None."""
    with closing(connect(path)) as conn:
        deal = _deal(conn, deal_id)
        if not deal or not deal.get("renter_request_id"):
            return None
        row = conn.execute("SELECT * FROM renter_requests WHERE id=?", (deal["renter_request_id"],)).fetchone()
        return dict(row) if row else None


def home_label(listing_id):
    import db
    from db import listing_rules
    listing = db.get_listing(listing_id) if listing_id else None
    return listing_rules.listing_display_name((listing or {}).get("parsed") or {}) if listing else ""


# ---------------------------------------------------------------- renter answer

def record_renter_answer(renter_tg, deal_id, answer, path=None):
    """Store the renter's stay / leave. Only the request's renter (PermissionError otherwise). "stay" queues the broker
    question once. Returns {"answer", "changed", "broker_asked"}."""
    if answer not in ANSWERS:
        raise ValueError("bad_answer")
    now = _now()
    with closing(connect(path)) as conn:
        _migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        deal = _deal(conn, deal_id)
        if not eligible(deal):
            conn.rollback()
            raise LookupError("deal_not_found")
        req = conn.execute("SELECT renter_telegram_id FROM renter_requests WHERE id=?",
                           (deal["renter_request_id"],)).fetchone()
        if not req:
            conn.rollback()
            raise LookupError("request_not_found")
        if req["renter_telegram_id"] != renter_tg:
            conn.rollback()
            raise PermissionError("not_your_request")
        old = conn.execute("SELECT * FROM deal_renewals WHERE deal_id=?", (deal_id,)).fetchone()
        changed = not old or old["renter_answer"] != answer
        conn.execute(
            "INSERT INTO deal_renewals (deal_id, request_id, broker_id, renter_answer, renter_answered_at)"
            " VALUES (?,?,?,?,?) ON CONFLICT(deal_id) DO UPDATE SET renter_answer=excluded.renter_answer,"
            " renter_answered_at=excluded.renter_answered_at",
            (deal_id, deal["renter_request_id"], deal["broker_id"], answer, now))
        ask_broker = answer == "stay" and not (old and old["broker_asked_at"])
        if ask_broker:
            conn.execute("UPDATE deal_renewals SET broker_asked_at=? WHERE deal_id=?", (now, deal_id))
        if changed:
            pair_events.record(conn, request_id=deal["renter_request_id"], broker_id=deal["broker_id"],
                               kind="renewal_answered", actor="renter", listing_id=deal.get("listing_id"),
                               detail={"answer": answer, "deal_id": deal_id}, now=now)
        conn.commit()
    if ask_broker:
        from db import notify
        notify.queue_notification(NTYPE, deal["renter_request_id"],
                                  {"broker_id": deal["broker_id"], "deal_id": deal_id}, path=path)
    return {"answer": answer, "changed": changed, "broker_asked": ask_broker}


# ---------------------------------------------------------------- broker answer

def question_due(deal_id, path=None):
    """The broker question still worth sending: renter said stay, broker has not answered."""
    try:
        with closing(connect(path)) as conn:
            _migrate(conn)
            row = conn.execute("SELECT * FROM deal_renewals WHERE deal_id=?", (deal_id,)).fetchone()
            return bool(row and row["renter_answer"] == "stay" and not row["broker_answer"]
                        and _deal(conn, deal_id))
    except Exception:  # noqa: BLE001
        return False


def question_view(deal_id, path=None):
    """{"broker_id", "client_name", "home", "deal"} for the broker message, or None."""
    with closing(connect(path)) as conn:
        deal = _deal(conn, deal_id)
        if not deal:
            return None
        name = deal.get("client_name") or ""
        if not name and deal.get("renter_request_id"):
            req = conn.execute("SELECT name FROM renter_requests WHERE id=?", (deal["renter_request_id"],)).fetchone()
            name = (req["name"] if req else "") or ""
    return {"broker_id": deal["broker_id"], "client_name": " ".join(str(name).split()),
            "home": home_label(deal.get("listing_id")), "deal": deal}


def _owned_question(conn, broker_id, deal_id):
    deal = _deal(conn, deal_id)
    if not deal:
        raise LookupError("deal_not_found")
    if int(deal["broker_id"]) != int(broker_id):
        raise PermissionError("not_your_deal")
    row = conn.execute("SELECT * FROM deal_renewals WHERE deal_id=?", (deal_id,)).fetchone()
    if not row or not row["broker_asked_at"]:
        raise LookupError("not_asked")
    return deal, row


def renewal_terms(deal, months, path=None):
    """The fee columns of the renewal deal: like fee_terms on rent, without the 90-day window."""
    from .deal_source import FULL_LEASE_MONTHS, _listing_price, fee_reason_now, rent_fee_vnd
    reason = fee_reason_now(path)
    base, source = _listing_price(deal.get("listing_id"), path), "listing"
    if base <= 0:
        base, source = int(deal.get("fee_base_vnd") or 0), deal.get("fee_base_source") or "declared"
    if base <= 0:
        source = "missing"
    rate = float(settings.get("TRUENEST_FEE_RATE", path))
    floor = int(settings.get("TRUENEST_FEE_FLOOR_VND", path))
    cap = int(settings.get("TRUENEST_FEE_CAP_VND", path))
    short = int(settings.get("TRUENEST_FEE_SHORT_LEASE_MONTHS", path))
    round_to = int(settings.get("TRUENEST_FEE_ROUND_VND", path))
    share = float(settings.get("TRUENEST_FEE_MAX_SHARE", path))
    fee = 0
    if base > 0 and reason in ("pilot", "charged"):
        fee = rent_fee_vnd(base, months, rate, floor, cap, short_months=short, round_vnd=round_to, max_share=share,
                           full_months=FULL_LEASE_MONTHS)
    return {"fee_reason": reason, "fee_rate": rate if reason != "switch_off" else 0.0,
            "fee_vnd": fee if reason == "charged" else 0, "fee_shadow_vnd": fee if reason == "pilot" else 0,
            "fee_basis": "rent", "fee_base_vnd": base or None, "fee_base_source": source,
            "fee_floor_vnd": floor, "fee_cap_vnd": cap, "fee_short_months": short, "fee_round_vnd": round_to,
            "fee_max_share": share, "fee_full_months": FULL_LEASE_MONTHS}


def record_renewal(broker_id, deal_id, months, path=None):
    """The broker's months: a new deal renewal_of = deal_id. {"kind": "created"|"already", "deal_id", "months"}.
    LookupError / PermissionError / ValueError on a bad tap."""
    if isinstance(months, bool) or not isinstance(months, int) or not MONTHS_MIN <= months <= MONTHS_MAX:
        raise ValueError("bad_months")
    now = _now()
    with closing(connect(path)) as conn:
        _migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        try:
            deal, row = _owned_question(conn, broker_id, deal_id)
        except (LookupError, PermissionError):
            conn.rollback()
            raise
        if row["renewal_deal_id"] or row["broker_answer"]:
            conn.rollback()
            return {"kind": "already", "deal_id": row["renewal_deal_id"], "months": row["months"],
                    "answer": row["broker_answer"]}
        if deal.get("source") == "truenest" and deal.get("fee_basis") == "rent":
            terms = renewal_terms(deal, months, path)
        else:     # RENEWMG: an own-client deal (or a non-rent TrueNest deal) renews without an automatic fee
            terms = {"fee_reason": "own_client", "fee_rate": 0.0, "fee_vnd": 0, "fee_shadow_vnd": 0,
                     "fee_basis": deal.get("fee_basis")}
        new_id = "deal:" + uuid.uuid4().hex[:12]
        start = lease_end(deal).isoformat()          # the renewal starts the day the old lease ends
        cols = {"id": new_id, "broker_id": deal["broker_id"], "client_id": deal.get("client_id"),
                "client_name": deal.get("client_name") or "", "listing_id": deal.get("listing_id"),
                "commission_vnd": None, "closed_at": now, "notes": "", "created_at": now, "updated_at": now,
                "source": "truenest" if deal.get("source") == "truenest" else "own",
                "renter_request_id": deal.get("renter_request_id"),
                "viewing_id": deal.get("viewing_id"), "rent_price_vnd": deal.get("rent_price_vnd"),
                "move_in_date": start, "lease_months": months, "renewal_of": deal_id, **terms}
        conn.execute("INSERT INTO deals (%s) VALUES (%s)" % (", ".join(cols), ", ".join("?" * len(cols))),
                     tuple(cols.values()))
        conn.execute("UPDATE deal_renewals SET broker_answer='renewed', broker_answered_at=?, months=?,"
                     " renewal_deal_id=? WHERE deal_id=?", (now, months, new_id, deal_id))
        if deal.get("renter_request_id"):
            pair_events.record(conn, request_id=deal["renter_request_id"], broker_id=deal["broker_id"],
                               kind="deal_created", actor="broker", listing_id=deal.get("listing_id"),
                               detail={"deal_id": new_id, "listing_rented": False}, now=now)
        conn.commit()
    cancel_reminders(deal_id, path)                  # RENEWMG: the old lease is settled
    schedule(new_id, path)                           # the renewal deal asks again before ITS end
    return {"kind": "created", "deal_id": new_id, "months": months}


def record_not_renewing(broker_id, deal_id, path=None):
    """«Khách không gia hạn». After the renter said "stay" this is a mismatch the admin sees (mismatch_at +
    pair_events renewal_mismatch). {"kind": "recorded"|"already", "mismatch": bool}."""
    now = _now()
    with closing(connect(path)) as conn:
        _migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        try:
            deal, row = _owned_question(conn, broker_id, deal_id)
        except (LookupError, PermissionError):
            conn.rollback()
            raise
        if row["renewal_deal_id"] or row["broker_answer"]:
            conn.rollback()
            return {"kind": "already", "deal_id": row["renewal_deal_id"], "months": row["months"],
                    "answer": row["broker_answer"], "mismatch": bool(row["mismatch_at"])}
        mismatch = row["renter_answer"] == "stay"
        conn.execute("UPDATE deal_renewals SET broker_answer='not_renewing', broker_answered_at=?, mismatch_at=?"
                     " WHERE deal_id=?", (now, now if mismatch else None, deal_id))
        if mismatch and deal.get("renter_request_id"):
            pair_events.record(conn, request_id=deal["renter_request_id"], broker_id=deal["broker_id"],
                               kind="renewal_mismatch", actor="broker", listing_id=deal.get("listing_id"),
                               detail={"deal_id": deal_id}, now=now)
        conn.commit()
    cancel_reminders(deal_id, path)
    return {"kind": "recorded", "mismatch": mismatch}


def mismatches(path=None):
    """Admin query: renewals where the renter said "stay" and the broker said "not renewing" (newest first)."""
    try:
        with closing(connect(path)) as conn:
            _migrate(conn)
            return [dict(r) for r in conn.execute(
                "SELECT * FROM deal_renewals WHERE mismatch_at IS NOT NULL ORDER BY mismatch_at DESC")]
    except Exception:  # noqa: BLE001
        return []


def open_mismatches(limit=50, path=None):
    """RENEWCARD 13/12, admin card: pairs where the renter said "stay" and the broker said "not renewing" and no renewal
    deal was recorded after it (newest first). Each item: deal_id, request_id, broker_id, renter_name, broker_name,
    home_label, renter_answer, broker_answer, renter_answered_at, broker_answered_at, mismatch_at."""
    limit = max(1, min(int(limit), 200))
    try:
        with closing(connect(path)) as conn:
            _migrate(conn)
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM deal_renewals WHERE mismatch_at IS NOT NULL AND renewal_deal_id IS NULL"
                " AND request_id IS NOT NULL ORDER BY mismatch_at DESC LIMIT ?", (limit,))]

            def one(sql, arg):               # a table another module creates lazily may not exist yet
                try:
                    r = conn.execute(sql, (arg,)).fetchone()
                    return r[0] if r else None
                except Exception:  # noqa: BLE001
                    return None
            for r in rows:
                r["renter_name"] = " ".join(str(one("SELECT name FROM renter_requests WHERE id=?", r["request_id"]) or "").split())
                r["broker_name"] = str(one("SELECT COALESCE(NULLIF(display_name,''), name, '') FROM brokers WHERE user_id=?",
                                           r["broker_id"]) or "") or str(r["broker_id"])
                r["listing_id"] = one("SELECT listing_id FROM deals WHERE id=?", r["deal_id"])
    except Exception:  # noqa: BLE001
        return []
    out = []
    for r in rows:
        try:
            home = home_label(r["listing_id"])
        except Exception:  # noqa: BLE001
            home = ""
        out.append({"deal_id": r["deal_id"], "request_id": r["request_id"], "broker_id": int(r["broker_id"] or 0),
                    "renter_name": r["renter_name"], "broker_name": r["broker_name"], "home_label": home or "",
                    "renter_answer": r["renter_answer"], "broker_answer": r["broker_answer"],
                    "renter_answered_at": r["renter_answered_at"], "broker_answered_at": r["broker_answered_at"],
                    "mismatch_at": r["mismatch_at"]})
    return out


# ---------------------------------------------------------------- RENEWMG 14/12: reminders to the broker
# Khanh 14/12: EVERY rental deal the broker recorded (also a renter without Telegram) is reminded to its broker 30 and
# 7 days before the lease ends, one outbox row (ntype renewal_remind, the broker bot lane) per mark.
# "Rental deal" = source truenest|own AND (rent_price_vnd > 0 OR move_in_date OR lease_months OR (truenest AND
# fee_basis = rent)): the deals table has no sale type; fee_basis alone only mirrors the admin switch on the day the
# deal was written, so an old deal with no lease field at all is left alone (its end date would be a pure guess).
REMIND_NTYPE = "renewal_remind"
REMIND_DAYS = (30, 7)
FINAL_DAYS = 2                     # the one extra reminder after «Chưa chắc» on the 7-day mark
REMIND_HOUR = 9                    # Vietnam time; the outbox poller moves it out of the broker's quiet hours

REMIND_DDL = """
CREATE TABLE IF NOT EXISTS deal_renew_reminders (
    deal_id   TEXT NOT NULL,
    days      INTEGER NOT NULL,
    ends      TEXT NOT NULL,
    outbox_id TEXT,
    due_at    REAL,
    PRIMARY KEY (deal_id, days)
);
"""


def remind_eligible(deal):
    if not deal or deal.get("source") not in ("truenest", "own"):
        return False
    if (deal.get("rent_price_vnd") or 0) > 0 or deal.get("move_in_date") or deal.get("lease_months"):
        return True
    return deal.get("source") == "truenest" and deal.get("fee_basis") == "rent"


def _remind_conn(conn):
    from .core import _migrate_outbox
    conn.executescript(REMIND_DDL)
    _migrate_outbox(conn)
    _migrate(conn)


def _unsent_outbox(conn, outbox_id):
    return bool(outbox_id and conn.execute(
        "SELECT 1 FROM outbox_notifications WHERE id=? AND sent_at IS NULL", (outbox_id,)).fetchone())


def _drop_unsent(conn, row):
    if _unsent_outbox(conn, row["outbox_id"]):
        conn.execute("DELETE FROM outbox_notifications WHERE id=? AND sent_at IS NULL", (row["outbox_id"],))
        conn.execute("DELETE FROM deal_renew_reminders WHERE deal_id=? AND days=?", (row["deal_id"], row["days"]))


def _renewal_closed(conn, deal_id):
    """True when the broker was already asked the months / answered, or the renter said he leaves."""
    row = conn.execute("SELECT * FROM deal_renewals WHERE deal_id=?", (deal_id,)).fetchone()
    return bool(row and (row["broker_asked_at"] or row["broker_answer"] or row["renewal_deal_id"]
                         or row["renter_answer"] == "leave"))


def schedule_reminders(deal_id, path=None):
    """Queue / move the unsent 30- and 7-day broker reminders of one deal; drop them when the deal is gone, is not a
    rental, the lease is over or the renewal question is settled. A mark already past is not queued (no catch-up
    burst); a mark already sent stays sent unless the lease end moved."""
    from . import notify
    now = _now()
    with closing(connect(path)) as conn:
        _remind_conn(conn)
        deal = _deal(conn, deal_id)
        have = {r["days"]: dict(r) for r in conn.execute(
            "SELECT * FROM deal_renew_reminders WHERE deal_id=?", (deal_id,))}
        wanted, end = {}, None
        if remind_eligible(deal) and not _renewal_closed(conn, deal_id):
            end = lease_end(deal)
            if vntime.to_ts(dt.datetime(end.year, end.month, end.day)) > now:
                for days in REMIND_DAYS:
                    day = end - dt.timedelta(days=days)
                    due = vntime.to_ts(dt.datetime(day.year, day.month, day.day, REMIND_HOUR, 0))
                    if due > now:
                        wanted[days] = due
        conn.execute("BEGIN IMMEDIATE")
        for days in REMIND_DAYS:
            row = have.get(days)
            if days not in wanted:
                if row:
                    _drop_unsent(conn, row)
                continue
            due = wanted[days]
            not_before = notify.broker_quiet_until(deal["broker_id"], due, path)
            payload = json.dumps({"broker_id": deal["broker_id"], "deal_id": deal_id, "days": days,
                                  "ends": end.isoformat()}, ensure_ascii=False)
            if row and row["ends"] == end.isoformat():
                if _unsent_outbox(conn, row["outbox_id"]):
                    conn.execute("UPDATE outbox_notifications SET not_before=?, payload=? WHERE id=?",
                                 (not_before, payload, row["outbox_id"]))
                    conn.execute("UPDATE deal_renew_reminders SET due_at=? WHERE deal_id=? AND days=?",
                                 (due, deal_id, days))
                continue                          # sent (or consumed) for this very end date: never twice
            if row:
                _drop_unsent(conn, row)
            nid = "notif:" + uuid.uuid4().hex[:12]
            conn.execute("INSERT INTO outbox_notifications (id, ntype, request_id, payload, created_at, not_before)"
                         " VALUES (?,?,?,?,?,?)", (nid, REMIND_NTYPE, deal.get("renter_request_id"), payload, now,
                                                   not_before))
            conn.execute("INSERT OR REPLACE INTO deal_renew_reminders (deal_id, days, ends, outbox_id, due_at)"
                         " VALUES (?,?,?,?,?)", (deal_id, days, end.isoformat(), nid, due))
        row = have.get(FINAL_DAYS)             # the final reminder exists only after «Chưa chắc»; it follows the dates
        if row:
            final = end - dt.timedelta(days=FINAL_DAYS) if end else None
            due = vntime.to_ts(dt.datetime(final.year, final.month, final.day, REMIND_HOUR, 0)) if final else 0
            if end and end.isoformat() == row["ends"] and FINAL_DAYS and due > now and deal:
                if _unsent_outbox(conn, row["outbox_id"]):
                    conn.execute("UPDATE outbox_notifications SET not_before=? WHERE id=?",
                                 (notify.broker_quiet_until(deal["broker_id"], due, path), row["outbox_id"]))
            else:
                _drop_unsent(conn, row)
        conn.commit()


def cancel_reminders(deal_id, path=None):
    """Drop every unsent reminder of the deal (deal deleted / cancelled, renewed, client moved out). Never raises."""
    try:
        with closing(connect(path)) as conn:
            _remind_conn(conn)
            conn.execute("BEGIN IMMEDIATE")
            for r in [dict(r) for r in conn.execute("SELECT * FROM deal_renew_reminders WHERE deal_id=?", (deal_id,))]:
                _drop_unsent(conn, r)
            conn.commit()
    except Exception:  # noqa: BLE001
        log.exception("renewal reminder cancel failed for %s", deal_id)


def remind_due(deal_id, ends, days=None, path=None):
    """Send-time recheck: deal still there and a rental, lease end unchanged and not over, nothing answered yet and
    the broker not already asked the months (the renter said "stay" first -> the months question went out). A mark
    that a later mark has overtaken (the bot was down) is not sent: no burst."""
    try:
        with closing(connect(path)) as conn:
            _migrate(conn)
            deal = _deal(conn, deal_id)
            if not remind_eligible(deal) or _renewal_closed(conn, deal_id):
                return False
            end = lease_end(deal)
            if end.isoformat() != ends or vntime.to_ts(dt.datetime(end.year, end.month, end.day)) <= _now():
                return False
            later = [d for d in REMIND_DAYS if days and d < days]
            if later:
                day = end - dt.timedelta(days=max(later))
                if _now() >= vntime.to_ts(dt.datetime(day.year, day.month, day.day, REMIND_HOUR, 0)):
                    return False
            return True
    except Exception:  # noqa: BLE001
        return False


def _owned_deal(conn, broker_id, deal_id):
    deal = _deal(conn, deal_id)
    if not deal:
        raise LookupError("deal_not_found")
    if int(deal["broker_id"]) != int(broker_id):
        raise PermissionError("not_your_deal")
    return deal


def _settled(row):
    return {"kind": "already", "deal_id": row["renewal_deal_id"], "months": row["months"],
            "answer": row["broker_answer"]}


def ask_months(broker_id, deal_id, path=None):
    """«Khách ở tiếp — gia hạn»: opens the months question of the existing flow (record_renewal) for the deal's broker
    (PermissionError otherwise). {"kind": "ask"} or, when already answered, {"kind": "already", "answer", "months"}."""
    now = _now()
    with closing(connect(path)) as conn:
        _migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        try:
            deal = _owned_deal(conn, broker_id, deal_id)
        except (LookupError, PermissionError):
            conn.rollback()
            raise
        row = conn.execute("SELECT * FROM deal_renewals WHERE deal_id=?", (deal_id,)).fetchone()
        if row and (row["renewal_deal_id"] or row["broker_answer"]):
            conn.rollback()
            return _settled(row)
        conn.execute(
            "INSERT INTO deal_renewals (deal_id, request_id, broker_id, broker_asked_at) VALUES (?,?,?,?)"
            " ON CONFLICT(deal_id) DO UPDATE SET broker_asked_at=COALESCE(broker_asked_at, excluded.broker_asked_at)",
            (deal_id, deal.get("renter_request_id"), deal["broker_id"], now))
        conn.commit()
    return {"kind": "ask"}


def record_moved_out(broker_id, deal_id, path=None):
    """«Khách dọn đi»: stored like «Khách không gia hạn», the remaining reminders are dropped; after the renter said
    "stay" it is a mismatch (pair_events renewal_mismatch) as in record_not_renewing."""
    now = _now()
    with closing(connect(path)) as conn:
        _migrate(conn)
        conn.execute("BEGIN IMMEDIATE")
        try:
            deal = _owned_deal(conn, broker_id, deal_id)
        except (LookupError, PermissionError):
            conn.rollback()
            raise
        row = conn.execute("SELECT * FROM deal_renewals WHERE deal_id=?", (deal_id,)).fetchone()
        if row and (row["renewal_deal_id"] or row["broker_answer"]):
            conn.rollback()
            out = _settled(row)
            out["mismatch"] = bool(row["mismatch_at"])
            return out
        mismatch = bool(row and row["renter_answer"] == "stay")
        conn.execute(
            "INSERT INTO deal_renewals (deal_id, request_id, broker_id, broker_answer, broker_answered_at, mismatch_at)"
            " VALUES (?,?,?,'not_renewing',?,?) ON CONFLICT(deal_id) DO UPDATE SET broker_answer='not_renewing',"
            " broker_answered_at=excluded.broker_answered_at, mismatch_at=excluded.mismatch_at",
            (deal_id, deal.get("renter_request_id"), deal["broker_id"], now, now if mismatch else None))
        if mismatch and deal.get("renter_request_id"):
            pair_events.record(conn, request_id=deal["renter_request_id"], broker_id=deal["broker_id"],
                               kind="renewal_mismatch", actor="broker", listing_id=deal.get("listing_id"),
                               detail={"deal_id": deal_id}, now=now)
        conn.commit()
    cancel_reminders(deal_id, path)
    return {"kind": "recorded", "mismatch": mismatch}


def not_sure(broker_id, deal_id, days, path=None):
    """«Chưa chắc» (RENEWMG lượt 2): writes nothing on the deal. On the last regular mark (7 days) ONE final reminder is
    queued for 09:00 two days before the end (quiet hours kept), once. PermissionError / LookupError on a bad tap.
    {"kind": "noted"|"already", "final": bool}."""
    from . import notify
    now = _now()
    with closing(connect(path)) as conn:
        _remind_conn(conn)
        deal = _owned_deal(conn, broker_id, deal_id)
        row = conn.execute("SELECT * FROM deal_renewals WHERE deal_id=?", (deal_id,)).fetchone()
        if row and (row["renewal_deal_id"] or row["broker_answer"]):
            out = _settled(row)
            return out
        final = False
        if int(days or 0) == min(REMIND_DAYS) and remind_eligible(deal) and not _renewal_closed(conn, deal_id):
            end = lease_end(deal)
            day = end - dt.timedelta(days=FINAL_DAYS)
            due = vntime.to_ts(dt.datetime(day.year, day.month, day.day, REMIND_HOUR, 0))
            have = conn.execute("SELECT * FROM deal_renew_reminders WHERE deal_id=? AND days=?",
                                (deal_id, FINAL_DAYS)).fetchone()
            if due > now and not (have and have["ends"] == end.isoformat()):
                nid = "notif:" + uuid.uuid4().hex[:12]
                payload = json.dumps({"broker_id": deal["broker_id"], "deal_id": deal_id, "days": FINAL_DAYS,
                                      "ends": end.isoformat()}, ensure_ascii=False)
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("INSERT INTO outbox_notifications (id, ntype, request_id, payload, created_at, not_before)"
                             " VALUES (?,?,?,?,?,?)", (nid, REMIND_NTYPE, deal.get("renter_request_id"), payload, now,
                                                       notify.broker_quiet_until(deal["broker_id"], due, path)))
                conn.execute("INSERT OR REPLACE INTO deal_renew_reminders (deal_id, days, ends, outbox_id, due_at)"
                             " VALUES (?,?,?,?,?)", (deal_id, FINAL_DAYS, end.isoformat(), nid, due))
                conn.commit()
                final = True
    return {"kind": "noted", "final": final}
