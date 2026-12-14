"""Persistent paced queue for broker-bound messages."""
import json
import logging

log = logging.getLogger(__name__)
from contextlib import closing

from .core import connect, _now
from . import renter

MAX_ATTEMPTS = 5
SHARE_BOOKING_KINDS = ("share_booking_created", "share_booking_nudge", "share_booking_expired",
                       "share_booking_cancelled")
OVERALL_PER_SECOND = 25
# Cancellations change what the broker does today, so they are never held (like the viewing reminder).
QUIET_EXEMPT_KINDS = {"renter_viewing_cancelled", "share_booking_cancelled"}
REQUEUE_KINDS = {"renter_viewing_ask", "renter_viewing_nudge",
                 "renter_viewing_cancelled", "renter_invite_ended", "renter_home_reply"}


def remember_message_id(kind, request_id, broker_id, message_id, path=None):
    """FLOWFIX-A F2: keep the Telegram message id of a sent invitation so its button can be taken off later."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        conn.execute("UPDATE send_queue SET payload=json_set(COALESCE(NULLIF(payload,''),'{}'),'$.message_id',?)"
                     " WHERE request_id=? AND broker_id=? AND kind=?", (message_id, request_id, broker_id, kind))
        conn.commit()


def invite_message_ids(request_id, broker_id, path=None):
    """Message ids of the invitation / reminder messages this broker was sent for the request."""
    renter.migrate(path)
    with closing(connect(path)) as conn:
        return [int(row[0]) for row in conn.execute(
            "SELECT json_extract(payload,'$.message_id') FROM send_queue WHERE request_id=? AND broker_id=?"
            " AND kind IN ('renter_viewing_ask','renter_viewing_nudge') AND status='sent'"
            " AND json_extract(payload,'$.message_id') IS NOT NULL", (request_id, broker_id))]


def enqueue(kind, request_id, broker_id, payload=None, *, now=None, path=None):
    if not isinstance(broker_id, int) or broker_id <= 0:
        return False
    renter.migrate(path)
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        values = (kind, request_id, broker_id,
                  json.dumps(payload or {}, ensure_ascii=False), now)
        if kind in REQUEUE_KINDS:
            cur = conn.execute(
                "INSERT INTO send_queue"
                " (kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                " VALUES (?,?,?,?, 'queued',0,?)"
                " ON CONFLICT(request_id,broker_id,kind) DO UPDATE SET payload=excluded.payload,"
                " status='queued',attempts=0,next_try_at=excluded.next_try_at,sent_at=NULL,attempted_at=NULL",
                values)
        else:
            cur = conn.execute(
                "INSERT OR IGNORE INTO send_queue"
                " (kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                " VALUES (?,?,?,?, 'queued',0,?)", values)
        conn.commit()
        return bool(cur.rowcount)


def _retry_seconds(exc):
    value = getattr(exc, "retry_after", 0)
    return value.total_seconds() if hasattr(value, "total_seconds") else float(value)


async def send_due(send, *, now=None, path=None):
    """Send one due slice. Pacing is persisted and derived only from ``now``."""
    renter.migrate(path)
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        attempted_recent = conn.execute(
            "SELECT COUNT(*) FROM send_queue WHERE attempted_at>?", (now - 1,)).fetchone()[0]
        allowance = max(0, OVERALL_PER_SECOND - attempted_recent)
        fetch_limit = max(100, allowance * 4)
        rows = conn.execute(
            "SELECT * FROM send_queue q WHERE status='queued' AND next_try_at<=?"
            " AND broker_id!=?"
            " AND NOT EXISTS (SELECT 1 FROM send_queue s WHERE s.broker_id=q.broker_id"
            "   AND s.attempted_at>?)"
            " ORDER BY id LIMIT ?",
            (now, renter.PLATFORM_BROKER_ID, now - 1, fetch_limit)).fetchall()
    from . import gate
    sources = {}

    def _source_first(row):
        """SHAREENTRY 09/12: round-1 lead to the broker whose /s/ page the renter came in from goes before Premium."""
        if row["kind"] != "renter_lead":
            return 1
        rid = row["request_id"]
        if rid not in sources:
            from . import share_entry
            sources[rid] = share_entry.request_source(rid, path=path)
        if sources[rid] != row["broker_id"]:
            return 1
        try:
            return 0 if int(json.loads(row["payload"] or "{}").get("round") or 1) == 1 else 1
        except (TypeError, ValueError):
            return 0

    rows = sorted(
        rows,
        key=lambda row: (
            _source_first(row),
            1 if row["kind"] == "renter_lead"
            and not gate.tier_allows(row["broker_id"], "premium", path=path) else 0,
            row["id"],
        ),
    )[:allowance]
    processed = 0
    seen_chats = set()
    for raw in rows:
        row = dict(raw)
        priority_has_window = None
        if row["broker_id"] in seen_chats:
            continue
        seen_chats.add(row["broker_id"])
        with closing(connect(path)) as conn:
            fresh = conn.execute("SELECT * FROM send_queue WHERE id=?", (row["id"],)).fetchone()
        if not fresh or fresh["status"] != "queued":
            continue
        row = dict(fresh)
        # BOOKALL 08/12: share_booking_nudge answers a /s/ guest's booking to the BROKER; the renter-bot quiet hours
        # never applied to it (it only has the broker's own, below). NIGHTMSG 13/12: share_booking_expired (also to the broker)
        # is the exception: it is held in the shared 23:00-06:00 window (a broker without own quiet hours got it at 23:30).
        if row["kind"] in ("renter_viewing_nudge", "renter_request_ended", "renter_proposal_closed",
                           "share_booking_expired"):
            from renter import renter_notify
            due = renter_notify.quiet_until(now)
            if due > now:
                with closing(connect(path)) as conn:
                    conn.execute("UPDATE send_queue SET next_try_at=? WHERE id=?", (due, row["id"]))
                    conn.commit()
                continue
        if row["kind"] not in QUIET_EXEMPT_KINDS:      # SIMFIX 2: the broker's own quiet hours
            from . import notify
            due = notify.broker_quiet_until(row["broker_id"], now, path)
            if due > now:
                with closing(connect(path)) as conn:
                    conn.execute("UPDATE send_queue SET next_try_at=? WHERE id=?", (due, row["id"]))
                    conn.commit()
                continue
        if row["kind"] in ("renter_viewing_ask", "renter_viewing_nudge"):
            with closing(connect(path)) as conn:
                eligible = conn.execute(
                    "SELECT 1 FROM renter_contact_intents i JOIN renter_requests r ON r.id=i.request_id"
                    " WHERE i.request_id=? AND i.broker_id=? AND i.status='pending' AND r.status='chosen'",
                    (row["request_id"], row["broker_id"])).fetchone()
            if not eligible:
                with closing(connect(path)) as conn:
                    conn.execute("UPDATE send_queue SET status='failed' WHERE id=?", (row["id"],))
                    conn.commit()
                processed += 1
                continue
        if row["kind"] == "renter_lead":
            from . import lead_priority, match, renter_owner, renter_scan
            if not renter_scan.lead_still_due(row["request_id"], row["broker_id"],
                                              now=now, path=path):
                with closing(connect(path)) as conn:
                    conn.execute("UPDATE send_queue SET status='failed' WHERE id=?", (row["id"],))
                    conn.commit()
                processed += 1
                continue
            try:
                gate_payload = json.loads(row["payload"] or "{}")
            except (TypeError, ValueError):
                gate_payload = {}
            if not renter_scan.lead_payload_current(
                    row["request_id"], gate_payload, path=path):
                with closing(connect(path)) as conn:
                    conn.execute(
                        "UPDATE send_queue SET status='failed', attempts=0 WHERE id=?",
                        (row["id"],))
                    conn.commit()
                processed += 1
                continue
            request = match.get_match_request(row["request_id"], path=path)
            priority_lead = bool(
                "round" in gate_payload
                and request
                and renter_owner.is_virtual_owner(request.get("broker_id"))
                and str(request.get("client_id") or "").startswith(renter.VIRTUAL_CLIENT_PREFIX))
            if priority_lead:
                priority_state = lead_priority.round_state(
                    row["request_id"], now, path=path)
                if priority_state["has_window"] is None:
                    priority_state = lead_priority.prospective_round_state(
                        row["request_id"], now, path=path)
                    renter_scan.refresh_leads(
                        row["request_id"], now=now, path=path,
                        priority_state=priority_state)
                    with closing(connect(path)) as conn:
                        fresh = conn.execute(
                            "SELECT * FROM send_queue WHERE id=?", (row["id"],)).fetchone()
                    if not fresh or fresh["status"] != "queued":
                        continue
                    row = dict(fresh)
                priority_has_window = bool(priority_state["has_window"])
        from . import outbox_block
        if outbox_block.is_blocked(row["broker_id"], path):      # OUTBOXDROP: he blocked the bot; closed, not sent
            log.info("send_queue %s skipped: broker %s blocked the bot", row["id"], row["broker_id"])
            with closing(connect(path)) as conn:
                conn.execute("UPDATE send_queue SET status='failed' WHERE id=?", (row["id"],))
                conn.commit()
            processed += 1
            continue
        attempts = int(row["attempts"] or 0) + 1
        with closing(connect(path)) as conn:
            conn.execute("UPDATE send_queue SET attempted_at=? WHERE id=?", (now, row["id"]))
            conn.commit()
        try:
            payload = json.loads(row["payload"] or "{}")
            payload["_kind"] = row["kind"]
            await send(row["broker_id"], payload)
        except Exception as exc:
            error_name = type(exc).__name__
            not_started = outbox_block.is_not_started_error(exc)
            if not_started:
                outbox_block.mark_not_started(row["broker_id"], str(exc), path)
                status = "queued"
                next_try = 253402300799.0
                attempts -= 1
            elif error_name == "RetryAfter":
                status = "queued"
                next_try = now + _retry_seconds(exc)
            else:
                fatal = (error_name == "Forbidden"
                         or (error_name == "BadRequest"
                             and "chat not found" in str(exc).lower()))
                status = "failed" if fatal or attempts >= MAX_ATTEMPTS else "queued"
                if fatal:
                    try:
                        outbox_block.mark_blocked(row["broker_id"], error_name, path)
                    except Exception as exc2:
                        log.warning("broker %s not flagged: %s", row["broker_id"], exc2)
                next_try = now + 60
                if status == "failed" and row["kind"] in SHARE_BOOKING_KINDS:
                    log.warning("share_booking_failed kind=%s booking=%s broker=%s attempts=%s error=%s",
                                row["kind"], row["request_id"], row["broker_id"], attempts, error_name)
            with closing(connect(path)) as conn:
                conn.execute(
                    "UPDATE send_queue SET attempts=?, status=?, next_try_at=? WHERE id=?",
                    (attempts, status, next_try, row["id"]))
                conn.commit()
        else:
            with closing(connect(path)) as conn:
                if row["kind"] == "renter_lead" and priority_has_window is not None:
                    from . import lead_priority
                    lead_priority.mark_first_sent(
                        row["request_id"], now, path=path, conn=conn,
                        has_window=priority_has_window)
                conn.execute(
                    "UPDATE send_queue SET attempts=?, status='sent', sent_at=? WHERE id=?",
                    (attempts, now, row["id"]))
                conn.commit()
            if row["kind"] == "renter_lead":
                from . import notify
                notify.mark_notified(row["request_id"], row["broker_id"], path=path)
        processed += 1
    return processed
