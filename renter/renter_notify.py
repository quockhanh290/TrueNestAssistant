"""Pure planning of renter-bound notifications; no transport imports."""
import datetime as dt
import json
import uuid
from contextlib import closing
import sqlite3
from zoneinfo import ZoneInfo

from db.core import connect, _now
from db import renter, viewing_bands
from renter import renter_offers
from renter import broker_review
from renter import renter_kept
from renter import renter_prep

VN = ZoneInfo("Asia/Ho_Chi_Minh")
NOT_STARTED_PARK_UNTIL = 253402300799.0


def mark_not_started(renter_telegram_id, reason="", path=None):
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS renter_bot_not_started ("
                     "renter_telegram_id INTEGER PRIMARY KEY, parked_at REAL NOT NULL, reason TEXT)")
        conn.execute("INSERT OR IGNORE INTO renter_bot_not_started VALUES (?,?,?)",
                     (int(renter_telegram_id), _now(), str(reason)[:120]))
        conn.commit()


def is_not_started(renter_telegram_id, path=None):
    try:
        with closing(connect(path)) as conn:
            return conn.execute("SELECT 1 FROM renter_bot_not_started WHERE renter_telegram_id=?",
                                (int(renter_telegram_id),)).fetchone() is not None
    except (sqlite3.OperationalError, TypeError, ValueError):
        return False


def release_not_started(renter_telegram_id, path=None):
    """A renter interacted with the new bot; make all parked notices due again."""
    try:
        with closing(connect(path)) as conn:
            renter_telegram_id = int(renter_telegram_id)
            changed = conn.execute(
                "DELETE FROM renter_bot_not_started WHERE renter_telegram_id=?",
                (renter_telegram_id,)).rowcount
            if changed:
                conn.execute(
                    "UPDATE renter_message_queue SET next_try_at=0 WHERE renter_telegram_id=? "
                    "AND sent_at IS NULL AND failed_at IS NULL AND next_try_at=?",
                    (renter_telegram_id, NOT_STARTED_PARK_UNTIL))
                # RC8 is claimed before transport; let it be claimed again after interaction.
                try:
                    conn.execute("DELETE FROM renter_consent_notice WHERE renter_telegram_id=?",
                                 (renter_telegram_id,))
                except sqlite3.OperationalError:
                    pass
            conn.commit()
            return bool(changed)
    except sqlite3.OperationalError:
        return False


def quiet_until(now, path=None):
    """The first moment a message may go out: ``now`` outside the quiet hours, else the end of them (ADMINCFG)."""
    from db import settings
    local = dt.datetime.fromtimestamp(now, VN)
    minute = local.hour * 60 + local.minute
    if not settings.is_quiet_minute(minute, path):
        return now
    start, end = settings.quiet_bounds(path)
    day = local.date() + dt.timedelta(days=1) if (start > end and minute >= start) else local.date()
    return dt.datetime.combine(day, dt.time(end // 60, end % 60), VN).timestamp()


def _minutes_setting(key, path=None):
    from db import settings
    return settings.get(key, path)


_quiet_until = quiet_until
# Kinds that go out at any hour. TIMESACKNIGHT (Khanh 03/12/2026): the "your free times were sent" receipt answers a tap
# the renter just made in the app, so it is not held until the end of the quiet hours like the other notices.
QUIET_EXEMPT_KINDS = frozenset((renter_prep.SOON_KIND, "notice:times_sent", "notice:askq_answer", "notice:request_created_web"))


def _add(conn, request, kind, ref, payload, now, next_try_at=None):
    ref = str(ref)
    cur = conn.execute("INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
                       (request["id"], kind, ref, now))
    if not cur.rowcount:
        return False
    conn.execute("INSERT INTO renter_message_queue"
                 " (id,renter_telegram_id,request_id,kind,payload,created_at,next_try_at) VALUES (?,?,?,?,?,?,?)",
                 ("rmq:" + uuid.uuid4().hex[:12], request["renter_telegram_id"], request["id"], kind,
                  json.dumps(payload, ensure_ascii=False), now,
                  now if next_try_at is None else float(next_try_at)))
    return True


def _add_or_refresh_prep_soon(conn, request, payload, now):
    """Keep one unsent reminder aligned with a rescheduled viewing."""
    viewing_id = payload["viewing_id"]
    if _add(conn, request, renter_prep.SOON_KIND, viewing_id, payload, now):
        return True
    queued = conn.execute(
        "SELECT id,sent_at FROM renter_message_queue WHERE request_id=?"
        " AND kind=? AND json_extract(payload,'$.viewing_id')=?"
        " ORDER BY created_at DESC LIMIT 1",
        (request["id"], renter_prep.SOON_KIND, viewing_id)).fetchone()
    if queued and queued["sent_at"] is None:
        conn.execute(
            "UPDATE renter_message_queue SET payload=?,next_try_at=?,failed_at=NULL,attempts=0"
            " WHERE id=?", (json.dumps(payload, ensure_ascii=False), now, queued["id"]))
    return False


def _new_offer_numbers(conn, request_id, now):
    """OFFERNEW2: homes new to the renter, by the one function the web uses (renter_offers.offer_stats).

    The cut is the later of the last Offers look (inside offer_stats) and the last proposals notice really sent.
    RENTERMSG2 (02/12): also the distinct agents behind exactly those homes ("new_brokers", same list)."""
    conn.commit()        # offer_stats writes through its own connection (opaque codes); free our write lock first
    row = renter.get_request(request_id)
    if not row:
        return {"new": 0, "new_brokers": 0}
    last = conn.execute("SELECT MAX(sent_at) FROM renter_message_queue"
                        " WHERE request_id=? AND kind='notice:proposals' AND sent_at IS NOT NULL",
                        (request_id,)).fetchone()[0]
    stats = renter_offers.offer_stats(row, now, after=last)
    return {"new": stats["new"], "new_brokers": stats["new_brokers"]}


def _new_offer_count(conn, request_id, now):
    return _new_offer_numbers(conn, request_id, now)["new"]


BROKER_SILENT_S = 86400     # an agent that has not answered a viewing request for a day: "agent silent" notice
PREP_SOON_S = 1800          # the "your viewing is soon" reminder goes this long before the viewing
SLOT_LEAD_S = viewing_bands.MIN_NOTICE_S   # a free time closer than this cannot be confirmed (one rule with /s/)
BUSY_BEFORE_S = 1800        # RENTERFIX1 K1: a confirmed viewing keeps "agent silent" quiet from 30 min before ...
BUSY_AFTER_S = 5400         # ... until 90 minutes after its start (the viewing itself plus the walk back)


def _in_viewing_window(conn, request_id, now):
    """True while the renter is about to view, or is viewing, a home already confirmed."""
    return bool(conn.execute(
        "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked' AND slot_at IS NOT NULL"
        " AND ?>=slot_at-? AND ?<=slot_at+?", (request_id, now, BUSY_BEFORE_S, now, BUSY_AFTER_S)).fetchone())


def _slots_all_passed(conn, request_id, now):
    """True when the renter offered times and every one of them is already behind us."""
    row = conn.execute("SELECT COUNT(*) n, COALESCE(MAX(slot_at),0) m FROM renter_availability WHERE request_id=?",
                       (request_id,)).fetchone()
    return bool(row["n"]) and row["m"] < now


def _already_viewed(conn, request_id, now):
    return bool(conn.execute(
        "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked' AND slot_at IS NOT NULL"
        " AND slot_at<?", (request_id, now)).fetchone())


def _deal_closed(conn, request_id):
    """COMMREC 29/11 (Khanh): a home of this request is closed - a deal recorded on it (DEAL30 renter_request_id) or the
    broker reported "closed" for one of its viewings. After that, "pick new times" for another agent is noise."""
    try:
        if conn.execute("SELECT 1 FROM deals WHERE renter_request_id=? LIMIT 1", (request_id,)).fetchone():
            return True
        return bool(conn.execute(
            "SELECT 1 FROM deal_outcomes o JOIN renter_contact_intents i ON i.viewing_id=o.viewing_id"
            " WHERE i.request_id=? AND o.outcome='closed' LIMIT 1", (request_id,)).fetchone())
    except sqlite3.OperationalError:          # renter-only test DB without the broker tables
        return False


def _debrief_viewing_answered(conn, request_id, intent):
    """Whether every shortlisted home in one viewing has a verdict."""
    missing = conn.execute(
        "SELECT 1 FROM renter_shortlist s LEFT JOIN renter_debrief d"
        " ON d.viewing_id=? AND d.listing_id=s.listing_id"
        " WHERE s.request_id=? AND s.broker_id=? AND d.listing_id IS NULL LIMIT 1",
        (intent["viewing_id"], request_id, intent["broker_id"])).fetchone()
    return not missing


def _debrief_question_payload(intents, day, through_slot=None):
    """Build the stable payload for one daily question or its single resend."""
    first = intents[0]
    return {"viewing_id": first["viewing_id"], "broker_id": first["broker_id"],
            "slot_at": first["slot_at"], "day": day,
            "through_slot": float(first["slot_at"] if through_slot is None else through_slot)}


def plan(now, path=None):
    """Persist every notice due at ``now`` and return the number created."""
    now = float(now)
    renter.migrate(path)
    from db import renter_ended
    from db import renter_consent
    renter_ended.settle(now, path=path)          # S5/S12 follow-up of any request that ended by another path
    made = 0
    with closing(connect(path)) as conn:
        conn.execute("DELETE FROM renter_contact_share WHERE created_at<?", (now - 3600,))
        rows = conn.execute("SELECT * FROM renter_requests").fetchall()
        for raw in rows:
            request = dict(raw)
            if renter_consent.enabled(path) and not renter_consent.has_current(request["renter_telegram_id"], path):
                continue
            status = request["status"]
            if status in ("closed", "expired"):
                asked = conn.execute("SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind=?",
                                     (request["id"], renter_kept.KEEP_ASK_KIND)).fetchone()
                if not asked and renter_kept.ask_due(conn, request):
                    # S12: an expired request gets ONE message, the expiry line followed by the keep question,
                    # so the plain expiry notice is logged as covered and not queued on its own.
                    expired_now = status == "expired" and conn.execute(
                        "INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at)"
                        " VALUES (?,'notice:expired','1',?)", (request["id"], now)).rowcount
                    made += _add(conn, request, renter_kept.KEEP_ASK_KIND, request["id"],
                                 {"expired": bool(expired_now)}, now, next_try_at=quiet_until(now))
                elif status == "expired":
                    made += _add(conn, request, "notice:expired", "1", {}, now)
                from renter import renter_debrief
                from renter import renter_followup
                renter_debrief.close_due(conn, request["id"], now)
                made += renter_followup.plan_followups(conn, request, now)
                continue
            booked = conn.execute(
                "SELECT viewing_id,broker_id,slot_at FROM renter_contact_intents"
                " WHERE request_id=? AND status='booked' AND viewing_id IS NOT NULL AND slot_at IS NOT NULL",
                (request["id"],)).fetchall()
            evening_days = {}
            for intent in booked:
                if float(intent["slot_at"]) > now + 3600:
                    evening_days.setdefault(renter_prep.viewing_day(intent["slot_at"]), []).append(intent)
                if float(intent["slot_at"]) - PREP_SOON_S <= now < float(intent["slot_at"]):
                    payload = {"viewing_id": intent["viewing_id"], "broker_id": intent["broker_id"],
                               "slot_at": intent["slot_at"]}
                    made += _add_or_refresh_prep_soon(conn, request, payload, now)
            for day, intents in evening_days.items():
                first_slot = min(float(intent["slot_at"]) for intent in intents)
                if now >= renter_prep.evening_due(first_slot):
                    made += _add(conn, request, renter_prep.EVENING_KIND, day, {"day": day}, now,
                                 next_try_at=quiet_until(now))
            debrief_days = {}
            for intent in booked:
                debrief_days.setdefault(renter_prep.viewing_day(intent["slot_at"]), []).append(intent)
            for day, intents in debrief_days.items():
                intents = sorted(intents, key=lambda item: float(item["slot_at"]))
                due = [intent for intent in intents if float(intent["slot_at"]) + 3600 <= now]
                first_payload = _debrief_question_payload(intents, day)
                made += _add(conn, request, "notice:debrief_ask", day, first_payload, now,
                             next_try_at=float(intents[0]["slot_at"]) + 3600)
                sent = conn.execute(
                    "SELECT sent_at,payload FROM renter_message_queue WHERE request_id=?"
                    " AND kind='notice:debrief_ask' AND json_extract(payload,'$.day')=?"
                    " AND sent_at IS NOT NULL ORDER BY sent_at LIMIT 1", (request["id"], day)).fetchone()
                if sent and due:
                    sent_payload = json.loads(sent["payload"] or "{}")
                    through = float(sent_payload.get("through_slot") or intents[0]["slot_at"])
                    covered = [intent for intent in due if float(intent["slot_at"]) <= through]
                    covered_done = bool(covered) and all(
                        _debrief_viewing_answered(conn, request["id"], intent) for intent in covered)
                    later = [intent for intent in due if float(intent["slot_at"]) > through]
                    if later:
                        payload = (_debrief_question_payload(later, day, due[-1]["slot_at"])
                                   if covered_done else sent_payload)
                        made += _add(conn, request, "notice:debrief_ask", day + ":second", payload, now)
                for intent in intents:
                    payload = {"viewing_id": intent["viewing_id"], "broker_id": intent["broker_id"],
                               "slot_at": intent["slot_at"], "day": day}
                    made += _add(conn, request, "notice:debrief_remind", intent["viewing_id"], payload, now,
                                 next_try_at=float(intent["slot_at"]) + 3600 + 86400)
            if booked:
                from renter import renter_debrief
                had_done = conn.execute(
                    "SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind='notice:debrief_done'",
                    (request["id"],)).fetchone()
                renter_debrief.close_due(conn, request["id"], now)
                if renter_debrief.finished(conn, request["id"], now):
                    added = _add(conn, request, "notice:debrief_done", request["id"], {"tap": False}, now)
                    made += int(bool(added or (not had_done and conn.execute(
                        "SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind='notice:debrief_done'",
                         (request["id"],)).fetchone())))
            from renter import renter_followup
            made += renter_followup.plan_followups(conn, request, now)
            match_ids = json.loads(request["match_request_ids"] or "[]")
            if status in ("open", "proposed") and match_ids:
                from db import lead_priority
                state = lead_priority.round_state(match_ids[0], now, path=path)
                held = conn.execute(
                    "SELECT COUNT(*) FROM match_responses WHERE request_id=?",
                    (match_ids[0],)).fetchone()[0]
                if held >= state["cap"]:
                    conn.execute(
                        "UPDATE lead_rounds SET full_at=COALESCE(full_at,?)"
                        " WHERE match_request_id=? AND round=?",
                        (now, match_ids[0], state["round"]))
                    made += _add(conn, request, "notice:round_full", state["round"],
                                 {"round": state["round"]}, now)
            offers = []
            if match_ids:
                marks = ",".join("?" for _ in match_ids)
                offers = conn.execute("SELECT created_at FROM match_responses"
                                      f" WHERE request_id IN ({marks}) AND listing_ids!='[]' ORDER BY created_at", match_ids).fetchall()
            made += _plan_stock_invite(conn, request, status, now, path)
            if offers:
                numbers = _new_offer_numbers(conn, request["id"], now)
                count = numbers["new"]
                previous = conn.execute("SELECT l.ref,l.created_at,q.payload FROM renter_notice_log l"
                                        " LEFT JOIN renter_message_queue q ON q.request_id=l.request_id AND q.kind=l.kind"
                                        " WHERE l.request_id=? AND l.kind='notice:proposals' ORDER BY CAST(l.ref AS INTEGER)",
                                        (request["id"],)).fetchall()
                if status == "chosen" and not previous:
                    previous = []
                    count = 0
                due = (not previous and now >= offers[0]["created_at"] + _minutes_setting("RENTER_FIRST_NOTICE_MINUTES", path) * 60) or (
                    previous and now >= previous[-1]["created_at"] + _minutes_setting("RENTER_NOTICE_GAP_MINUTES", path) * 60)
                unsent = conn.execute("SELECT 1 FROM renter_message_queue WHERE request_id=?"
                                      " AND kind='notice:proposals' AND sent_at IS NULL AND failed_at IS NULL",
                                      (request["id"],)).fetchone()
                if count and due and not unsent:   # a held/queued notice recounts at send time; never stack a second
                    made += _add(conn, request, "notice:proposals", len(previous) + 1, {"count": count, "brokers": numbers["new_brokers"]}, now)
                first = conn.execute("SELECT created_at FROM renter_notice_log WHERE request_id=?"
                                     " AND kind='notice:proposals' ORDER BY created_at LIMIT 1", (request["id"],)).fetchone()
                has_shortlist = conn.execute("SELECT 1 FROM renter_shortlist WHERE request_id=?", (request["id"],)).fetchone()
                if first and not has_shortlist and now >= first[0] + 86400:
                    made += _add(conn, request, "notice:nudge", "1", {}, now)
            pending = conn.execute("SELECT broker_id,notified_at,reopen_count FROM renter_contact_intents"
                                   " WHERE request_id=? AND status='pending'", (request["id"],)).fetchall()
            available = conn.execute("SELECT 1 FROM renter_availability WHERE request_id=? AND slot_at>=? LIMIT 1",
                                     (request["id"], now + SLOT_LEAD_S)).fetchone() if pending else True
            if pending and not available and _deal_closed(conn, request["id"]):
                continue                          # COMMREC 29/11: the request already closed a deal
            if pending and not available and _slots_all_passed(conn, request["id"], now) and _already_viewed(
                    conn, request["id"], now):
                # RENTERFIX1 K2: every offered time is behind us and the renter already went to a viewing:
                # "pick new times" would only be noise (it used to arrive days late, behind the debrief notices).
                continue
            if pending and not available:
                generation = request["availability_sent_at"] or 0
                prior_rows = conn.execute(
                    "SELECT payload FROM renter_message_queue WHERE request_id=? AND kind='notice:slots_gone'",
                    (request["id"],)).fetchall()
                seen_generation = any(json.loads(item["payload"] or "{}").get("submission") == generation
                                      for item in prior_rows)
                if not seen_generation:
                    ref = conn.execute("SELECT COUNT(*) FROM renter_notice_log WHERE request_id=?"
                                       " AND kind='notice:slots_gone'", (request["id"],)).fetchone()[0] + 1
                    made += _add(conn, request, "notice:slots_gone", ref, {"submission": generation}, now)
                continue
            for intent in pending:
                if _in_viewing_window(conn, request["id"], now):
                    break       # RENTERFIX1 K1: not while the renter is on the way to / at a confirmed viewing
                if intent["notified_at"] and now >= intent["notified_at"] + BROKER_SILENT_S:
                    ref = (str(intent["broker_id"]) if not intent["reopen_count"]
                           else f"{intent['broker_id']}:{intent['reopen_count']}")
                    made += _add(conn, request, "notice:broker_silent", ref,
                                 {"broker_id": intent["broker_id"]}, now)
        conn.commit()
    made += plan_auto_more(now, path)
    return made


def _plan_stock_invite(conn, request, status, now, path=None):
    """KHOINVITE (Khanh 09/12): ONE message per request suggesting the TrueNest stock; sending it also opens the stock in
    the mini app (renter_stock.stock_invited). Replaces the old 120 minute "no offer" message (same kind and ref "1", so
    an old row blocks a new one and two messages can never meet).
    Milestone 1: RENTER_NO_OFFER_INVITE_MINUTES (30) after the request, fewer than RENTER_STOCK_INVITE_MIN_OFFERS (3)
    homes offered -> stage 1. Enough homes: not now; milestone 2: RENTER_STOCK_INVITE_LATE_HOURS (24) after the request
    and no viewing confirmed -> stage 2. Needs at least one stock home for the request, else nothing is sent (and the
    check repeats on the next run).
    Counting: "offers" = renter_offers.offer_stats(...)["count"], the live homes of the renter's Offers page (the number the
    renter reads as "N homes"); "viewing confirmed" = a renter_contact_intents row of the request with status='booked' and
    a slot_at (the rows _in_viewing_window and _already_viewed read)."""
    if status not in ("open", "proposed"):
        return 0
    if not _minutes_setting("RENTER_STOCK_ENABLED", path):
        return 0                 # switch off: nothing is sent and nothing is marked, the milestones resume when it is on
    if now < request["created_at"] + _minutes_setting("RENTER_NO_OFFER_INVITE_MINUTES", path) * 60:
        return 0
    if conn.execute("SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind='notice:no_offer'",
                    (request["id"],)).fetchone():
        return 0
    conn.commit()        # offer_stats and the stock read through their own connections
    row = renter.get_request(request["id"]) or request
    homes = renter_offers.offer_stats(row, now)["count"]
    if homes < int(_minutes_setting("RENTER_STOCK_INVITE_MIN_OFFERS", path)):
        stage = 1
    else:
        if now < request["created_at"] + int(_minutes_setting("RENTER_STOCK_INVITE_LATE_HOURS", path)) * 3600:
            return 0
        if conn.execute("SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked'"
                        " AND slot_at IS NOT NULL", (request["id"],)).fetchone():
            return 0
        stage = 2
    from renter import renter_stock
    if not renter_stock.has_stock(row):
        return 0
    return int(bool(_add(conn, request, "notice:no_offer", "1", {"stage": stage}, now)))


def plan_auto_more(now, path=None):
    """OFFERBAL (Khanh 07/12, section 9): two hours on with fewer than AUTO_MORE_MIN_HOMES homes, find more agents
    (db.lead_more: remind, invite the close ones, next round when full) and tell the renter once per run (OB5); a run
    that finds nobody tells the renter the truth once. Each step is checked again under BEGIN IMMEDIATE, so two
    planners at once make one run. Returns the number of renter messages queued."""
    from db import lead_more
    from renter import renter_offers
    now = float(now)
    made = 0
    with closing(connect(path)) as conn:
        rows = [dict(row) for row in conn.execute(
            "SELECT * FROM renter_requests WHERE status IN ('open','proposed') AND expires_at>?", (now,))]
        candidates = []
        for request in rows:
            request["match_request_ids"] = json.loads(request.get("match_request_ids") or "[]")
            match_request_id = lead_more.due(conn, request, now, path=path)
            if match_request_id:
                candidates.append((request, match_request_id))
    for request, match_request_id in candidates:
        full = renter.get_request(request["id"], path=path)
        if not full:
            continue
        # «căn đang có» = the number the renter sees on the offers page and in the bot (mục 9, near homes count)
        if renter_offers.offer_stats(full, now)["count"] >= lead_more.min_homes(path):
            continue
        plan = lead_more.plan_more(match_request_id, full, now, path=path)
        if plan is None:
            continue
        with closing(connect(path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if lead_more.due(conn, full, now, path=path) != match_request_id:
                conn.rollback()                    # another planner ran it meanwhile
                continue
            done = lead_more.apply_more(conn, plan, match_request_id, now)
            if done.get("stale"):
                conn.rollback()
                continue
            if done["did"]:
                number = lead_more.runs(conn, request["id"]) + 1
                made += _add(conn, request, lead_more.MORE_KIND, number, {"run": number, "round": done["round"]},
                             now, next_try_at=quiet_until(now, path))
            elif conn.execute("SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind='notice:no_offer'",
                              (request["id"],)).fetchone() or not _add(
                    conn, request, lead_more.NONE_KIND, "1", {}, now, next_try_at=quiet_until(now, path)):
                # the 2 hour «no offer yet» message already told the renter nobody has a home; never a second one
                lead_more.log(conn, request["id"], lead_more.IDLE_KIND, repr(now), now)
            else:
                made += 1
            conn.commit()
    return made


NOTICE_PRIORITY = {"notice:viewing_changed": 0, "notice:debrief_ask": 0, "notice:debrief_done": 0, broker_review.ASK_KIND: 0,
                   "notice:deal_check": 0, "notice:followup_remind": 0, "notice:followup_movein": 0,
                   "notice:renew_ask": 0,                     # FEERENEW 13/12: dated question, never held back
                   renter_prep.EVENING_KIND: 0, renter_prep.SOON_KIND: 0,
                   "notice:booked": 1,
                   "notice:slots_gone": 2}


DEAL_CHECK_KIND = "notice:deal_check"      # DEAL30 D8
STOCK_INVITE_GAP_S = 600               # KHOINVITE 09/12: proposals and the stock suggestion never in the same minute
DEAL_CHECK_GAP_S = 3 * 3600                # DEAL30 D9: not within 3 hours after a message sent to the same renter
REVIEW_ASK_KIND = broker_review.ASK_KIND      # B8
RENEW_ASK_KIND = "notice:renew_ask"         # FEERENEW 13/12 (db.deal_renewal.KIND): months after the request closed
ENDED_KINDS = ("notice:expired", renter_kept.KEEP_ASK_KIND, DEAL_CHECK_KIND,
               "notice:followup_movein", broker_review.ASK_KIND, RENEW_ASK_KIND)


def queue_deal_check(request_id, listing_id, path=None):
    """DEAL30 D8: queue the ONE neutral question for (request, listing); never repeated. Domain function, no transport."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        request = conn.execute("SELECT id, renter_telegram_id FROM renter_requests WHERE id=?",
                               (request_id,)).fetchone()
        if not request:
            return False
        made = _add(conn, dict(request), DEAL_CHECK_KIND, listing_id, {"listing_id": listing_id}, _now())
        conn.commit()
    return made


def _still_due(conn, row, request, now):
    """Recheck a delayed notice against current persisted state."""
    kind = row["kind"]
    if kind == renter_kept.KEEP_ASK_KIND:
        return renter_kept.ask_due(conn, request)
    if request["status"] in ("closed", "expired") and kind not in ENDED_KINDS:
        return False
    if kind == RENEW_ASK_KIND:
        from db import deal_renewal
        return deal_renewal.still_due(conn, row)
    if kind in ("notice:followup_remind", "notice:followup_movein", DEAL_CHECK_KIND):
        from renter import renter_followup
        if not renter_followup.notice_still_due(conn, row, request):
            return False
    if kind == "notice:listing_changed":            # RENTNOTIFY3: recheck home / request / Skip at send time
        from renter import renter_listing_watch
        return renter_listing_watch.notice_still_due(conn, row, request)
    if kind == "notice:nudge" and conn.execute(
            "SELECT 1 FROM renter_shortlist WHERE request_id=?",
            (row["request_id"],)).fetchone():
        return False
    if kind == "notice:broker_silent":
        broker_id = json.loads(row["payload"] or "{}").get("broker_id")
        if not conn.execute(
                "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND broker_id=? AND status='pending'",
                (row["request_id"], broker_id)).fetchone():
            return False
    if kind == "notice:slots_gone":
        if _deal_closed(conn, row["request_id"]):
            return False                          # COMMREC 29/11: queued before the deal, dropped after it
        if conn.execute("SELECT 1 FROM renter_availability WHERE request_id=? AND slot_at>=?",
                        (row["request_id"], now + SLOT_LEAD_S)).fetchone():
            return False
        if _slots_all_passed(conn, row["request_id"], now):
            if _already_viewed(conn, row["request_id"], now):
                return False                  # RENTERFIX1 K2: all times gone and the renter already viewed
            payload = json.loads(row["payload"] or "{}")
            payload["passed"] = True          # the text says "have passed", not "too soon"
            row["payload"] = json.dumps(payload)
    if kind == "notice:proposals":
        numbers = _new_offer_numbers(conn, row["request_id"], now)
        count = numbers["new"]
        if not count:
            return False
        payload = json.loads(row["payload"] or "{}")
        payload["count"] = count
        payload["brokers"] = numbers["new_brokers"]       # RENTERMSG2: recounted with count, from the same list
        row["payload"] = json.dumps(payload)
    if kind == "notice:round_full":
        ids = json.loads(request["match_request_ids"] or "[]")
        payload = json.loads(row["payload"] or "{}")
        if not ids:
            return False
        from db import lead_priority
        state = lead_priority.round_state(ids[0], now)
        held = conn.execute(
            "SELECT COUNT(*) FROM match_responses WHERE request_id=?", (ids[0],)).fetchone()[0]
        if state["round"] != payload.get("round") or held < state["cap"]:
            return False
    if kind == "notice:times_sent" and conn.execute(
            "SELECT 1 FROM renter_message_queue WHERE request_id=? AND kind='notice:booked' AND created_at>=? LIMIT 1",
            (row["request_id"], row["created_at"])).fetchone():
        return False        # RENTERTIMESACK: held (quiet hours) until a viewing was booked: the booking says more, drop it
    if kind == "notice:booked":
        payload = json.loads(row["payload"] or "{}")
        current = conn.execute(
            "SELECT status,slot_at FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
            (row["request_id"], payload.get("broker_id"))).fetchone()
        if (not current or current["status"] != "booked"
                or float(current["slot_at"] or 0) != float(payload.get("slot_at") or 0)
                or float(current["slot_at"] or 0) <= now):
            return False
    if kind == "notice:viewing_changed":
        payload = json.loads(row["payload"] or "{}")
        current = conn.execute(
            "SELECT status,slot_at FROM renter_contact_intents WHERE viewing_id=?",
            (payload.get("viewing_id"),)).fetchone()
        cancelled = bool(payload.get("cancelled"))
        if not current or (current["status"] == "cancelled") != cancelled:
            return False
        if (not cancelled
                and float(current["slot_at"] or 0) != float(payload.get("slot_at") or 0)):
            return False
    if kind == renter_prep.EVENING_KIND:
        payload = json.loads(row["payload"] or "{}")
        current = renter_prep.booked_viewings(
            conn, row["request_id"], request["language"], day=payload.get("day"))
        due = any(item["slot_at"] > now + 3600 for item in current)
        if not due and any(item["slot_at"] <= now for item in current):
            payload["drop_reason"] = "viewing_time_passed"
            row["payload"] = json.dumps(payload, ensure_ascii=False)
        return due
    if kind == renter_prep.SOON_KIND:
        payload = json.loads(row["payload"] or "{}")
        current = renter_prep.booked_viewings(
            conn, row["request_id"], request["language"], viewing_id=payload.get("viewing_id"))
        same = (len(current) == 1
                and float(current[0]["slot_at"]) == float(payload.get("slot_at") or 0))
        if same and now >= current[0]["slot_at"]:
            payload["drop_reason"] = "viewing_time_passed"
            row["payload"] = json.dumps(payload, ensure_ascii=False)
        return same and now < current[0]["slot_at"]
    if kind in ("notice:debrief_ask", "notice:debrief_remind"):
        payload = json.loads(row["payload"] or "{}")
        current = conn.execute(
            "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND viewing_id=?"
            " AND broker_id=? AND status='booked' AND slot_at=?",
            (row["request_id"], payload.get("viewing_id"), payload.get("broker_id"),
             payload.get("slot_at"))).fetchone()
        if not current:
            return False
        if kind == "notice:debrief_ask" and not conn.execute(
                "SELECT 1 FROM renter_shortlist s JOIN renter_contact_intents i"
                " ON i.request_id=s.request_id AND i.broker_id=s.broker_id"
                " LEFT JOIN renter_debrief d ON d.viewing_id=i.viewing_id AND d.listing_id=s.listing_id"
                " WHERE i.viewing_id=? AND d.listing_id IS NULL LIMIT 1",
                (payload.get("viewing_id"),)).fetchone():
            return False
        if kind == "notice:debrief_remind" and conn.execute(
                "SELECT 1 FROM renter_debrief WHERE viewing_id=? LIMIT 1",
                (payload.get("viewing_id"),)).fetchone():
            return False
    if kind == broker_review.ASK_KIND:   # B8
        if not broker_review.due(conn, json.loads(row["payload"] or "{}").get("viewing_id"), now):
            return False
    if kind == "notice:debrief_done":
        from renter import renter_debrief
        if not renter_debrief.finished(conn, row["request_id"], now):
            return False
    return True


def outbox_batch(now, path=None):
    """Plan and claim notices that are ready for the transport layer."""
    now = float(now)
    plan(now, path=path)
    renter.migrate(path)
    with closing(connect(path)) as conn:
        rows = [dict(row) for row in conn.execute(
            "SELECT q.* FROM renter_message_queue q"
            " WHERE q.kind LIKE 'notice:%' AND q.sent_at IS NULL AND q.failed_at IS NULL"
            " AND q.next_try_at<=? ORDER BY q.created_at,q.id", (now,)).fetchall()]
        ended = {r[0] for r in conn.execute(
            "SELECT id FROM renter_requests WHERE status IN ('closed','expired')")} if rows else set()
        priorities = {}
        for row in rows:
            if row["request_id"] in ended and row["kind"] not in ENDED_KINDS:
                continue        # will be dropped by _still_due below; must not hold back the S12 question
            value = NOTICE_PRIORITY.get(row["kind"], 3)
            priorities[row["request_id"]] = min(
                priorities.get(row["request_id"], 3), value)
        due = []
        progress_sent = set()
        for row in rows:
            if row["request_id"] in ended and row["kind"] not in ENDED_KINDS:
                conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE id=?", (now, row["id"]))
                continue
            if NOTICE_PRIORITY.get(row["kind"], 3) != priorities.get(row["request_id"], 3):
                continue
            payload = json.loads(row["payload"] or "{}")
            quiet_due = (now if row["kind"] in QUIET_EXEMPT_KINDS
                         or (row["kind"] == "notice:debrief_done" and payload.get("tap"))
                         else quiet_until(now))
            if quiet_due > now:
                conn.execute("UPDATE renter_message_queue SET next_try_at=? WHERE id=?",
                             (quiet_due, row["id"]))
                continue
            if row["kind"] == DEAL_CHECK_KIND:
                last = conn.execute("SELECT MAX(sent_at) FROM renter_message_queue"
                                    " WHERE renter_telegram_id=? AND sent_at IS NOT NULL",
                                    (row["renter_telegram_id"],)).fetchone()[0]
                if last and now < float(last) + DEAL_CHECK_GAP_S:
                    conn.execute("UPDATE renter_message_queue SET next_try_at=? WHERE id=?",
                                 (float(last) + DEAL_CHECK_GAP_S, row["id"]))
                    continue
            if row["kind"] in ("notice:no_offer", "notice:proposals"):
                # KHOINVITE 09/12: the stock suggestion (30 minutes) and the "new homes" message (first 1 minute after the
                # first offer, then every 30 minutes) must not land in the same minute: the one that comes second waits
                # STOCK_INVITE_GAP_S after the other one was sent. no_offer waits after any proposals message sent
                # to this renter in the same request; proposals wait after the no_offer message.
                other = "notice:proposals" if row["kind"] == "notice:no_offer" else "notice:no_offer"
                last = conn.execute("SELECT MAX(sent_at) FROM renter_message_queue WHERE request_id=? AND kind=?"
                                    " AND sent_at IS NOT NULL", (row["request_id"], other)).fetchone()[0]
                if any(d["row"]["request_id"] == row["request_id"] and d["row"]["kind"] == other for d in due):
                    last = now                  # both due in this very batch: the later one in line waits
                if last and now < float(last) + STOCK_INVITE_GAP_S:
                    conn.execute("UPDATE renter_message_queue SET next_try_at=? WHERE id=?",
                                 (float(last) + STOCK_INVITE_GAP_S, row["id"]))
                    continue
            request = conn.execute("SELECT * FROM renter_requests WHERE id=?",
                                   (row["request_id"],)).fetchone()
            if not request or not _still_due(conn, row, request, now):
                conn.execute("UPDATE renter_message_queue SET failed_at=?,payload=? WHERE id=?",
                             (now, row["payload"], row["id"]))
                continue
            if row["kind"] in ("notice:followup_remind", "notice:followup_movein", DEAL_CHECK_KIND):
                from renter import renter_followup
                listing_id = json.loads(row["payload"] or "{}").get("listing_id")
                key = (row["request_id"], str(listing_id))
                if listing_id and (key in progress_sent or renter_followup.asked_today(
                        conn, row["request_id"], listing_id, now)):
                    tomorrow = quiet_until(renter_followup.next_vn_day(now), path)
                    conn.execute("UPDATE renter_message_queue SET next_try_at=? WHERE id=?",
                                 (tomorrow, row["id"]))
                    continue
                if listing_id:
                    progress_sent.add(key)
            if row["kind"] == "notice:broker_silent":
                # RENTERFIX1 K1: several silent agents are ONE message for the request ("N agents ..."),
                # not one identical message each. The merged rows stay in the queue, marked dropped.
                head = next((d for d in due if d["row"]["kind"] == "notice:broker_silent"
                             and d["row"]["request_id"] == row["request_id"]), None)
                if head is not None:
                    head_payload = json.loads(head["row"]["payload"] or "{}")
                    head_payload["count"] = int(head_payload.get("count", 1)) + 1
                    head["row"]["payload"] = json.dumps(head_payload)
                    conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE id=?", (now, row["id"]))
                    continue
            due.append({"row": row, "request": dict(request)})
        conn.commit()
    return due


def booking_details(request_id, broker_id, path=None):
    """Load the contact and home labels required to render a booked notice."""
    with closing(connect(path)) as conn:
        broker = conn.execute(
            "SELECT display_name,name,phone FROM brokers WHERE user_id=?",
            (broker_id,)).fetchone()
        titles = []
        for item in conn.execute(
                "SELECT l.parsed FROM renter_shortlist s JOIN tg_listings l ON l.id=s.listing_id"
                " WHERE s.request_id=? AND s.broker_id=?", (request_id, broker_id)):
            try:
                parsed = json.loads(item[0] or "{}")
            except ValueError:
                parsed = {}
            titles.append(parsed.get("building_name") or parsed.get("title") or "")
    return dict(broker) if broker else None, titles


def previous_booked_slot(request_id, broker_id, before, path=None):
    """RENTERFIX1 K4: the time of the renter's earlier confirmed viewing with this broker (cancelled since), or None."""
    with closing(connect(path)) as conn:
        for old in conn.execute(
                "SELECT payload FROM renter_message_queue WHERE request_id=? AND kind='notice:booked'"
                " AND created_at<? ORDER BY created_at DESC", (request_id, before)):
            payload = json.loads(old["payload"] or "{}")
            if payload.get("broker_id") == broker_id and payload.get("slot_at"):
                return payload["slot_at"]
    return None


def prep_content(request_id, lang, kind, payload, now=None, path=None):
    """Load current viewing state and call the shared bot/web S8 text builder."""
    payload = payload if isinstance(payload, dict) else {}
    with closing(connect(path)) as conn:
        if kind == renter_prep.EVENING_KIND:
            viewings = renter_prep.booked_viewings(
                conn, request_id, lang, day=payload.get("day"))
            if now is not None:
                viewings = [item for item in viewings if item["slot_at"] > float(now) + 3600]
        elif kind == renter_prep.SOON_KIND:
            viewings = renter_prep.booked_viewings(
                conn, request_id, lang, viewing_id=payload.get("viewing_id"))
        else:
            raise KeyError(kind)
    return renter_prep.build_texts(lang, kind, viewings)


def mark_sent(row_id, now, path=None):
    with closing(connect(path)) as conn:
        conn.execute("UPDATE renter_message_queue SET sent_at=? WHERE id=?", (now, row_id))
        conn.commit()


def mark_failed(row_id, now, error_name, retry_after=0, path=None, error=None):
    """Persist the transport retry policy for one notice."""
    from tgkit import tg_retry
    from db import outbox_block
    not_started = error is not None and outbox_block.is_not_started_error(error)
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT attempts,transient_attempts,kind,payload,renter_telegram_id "
                           "FROM renter_message_queue WHERE id=?",
                           (row_id,)).fetchone()
        if not row:
            return
        if not_started:
            mark_not_started(row["renter_telegram_id"], str(error), path)
            conn.execute("UPDATE renter_message_queue SET next_try_at=? WHERE id=?",
                         (NOT_STARTED_PARK_UNTIL, row_id))
            conn.commit()
            return
        transient = tg_retry.is_transient(error) if error is not None else error_name == "RetryAfter"
        attempts = int(row["attempts"] or 0) + (0 if transient else 1)
        transient_attempts = int(row["transient_attempts"] or 0) + (1 if transient else 0)
        if not transient:
            transient_attempts = 0
        if transient and error_name == "RetryAfter" and retry_after:
            delay = min(300.0, max(1.0, float(retry_after)))
        elif transient:
            delay = min(300.0, 30.0 * (2 ** min(transient_attempts - 1, 4)))
        else:
            delay = 30.0 * (2 ** (attempts - 1))
        retry_at = float(now) + delay
        payload = json.loads(row["payload"] or "{}")
        next_try = (retry_at if row["kind"] in QUIET_EXEMPT_KINDS
                    or (row["kind"] == "notice:debrief_done" and payload.get("tap"))
                    else quiet_until(retry_at))
        failed = now if not transient and (error_name == "Forbidden" or attempts >= 5) else None
        if failed and row["kind"] == "notice:no_offer":
            # KHOINVITE: the stock opens in the app even when the message could not be delivered; keep why.
            payload["fail_reason"] = error_name
            conn.execute("UPDATE renter_message_queue SET payload=? WHERE id=?",
                         (json.dumps(payload, ensure_ascii=False), row_id))
        conn.execute(
            "UPDATE renter_message_queue SET attempts=?,transient_attempts=?,next_try_at=?,failed_at=? WHERE id=?",
            (attempts, transient_attempts, next_try, failed, row_id))
        conn.commit()
