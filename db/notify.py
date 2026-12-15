"""Outbox + notification prefs."""
from contextlib import closing
from .core import connect, _now, NOTIFY_PREFS, NOTIFY_PREF_LABELS, _migrate_match_notifications, _migrate_broker_notify_prefs, _migrate_broker_notify_web, NOTIFY_WEB_PREFS, QUIET_NIGHT, _migrate_outbox
import json
import uuid


def _quiet_night():
    """The "night" quiet preset (settings BROKER_QUIET_START / BROKER_QUIET_END, default 23:00-06:00)."""
    from . import settings
    return settings.get("BROKER_QUIET_START"), settings.get("BROKER_QUIET_END")

from .validate import to_bool, FieldError
import re



def was_notified(request_id, broker_id, path=None):
    """True if this broker was already proactively notified about this request."""
    with closing(connect(path)) as conn:
        _migrate_match_notifications(conn)
        row = conn.execute(
            "SELECT 1 FROM match_notifications WHERE request_id = ? AND broker_id = ?",
            (request_id, broker_id),
        ).fetchone()
        conn.close()
        return bool(row)


def mark_notified(request_id, broker_id, path=None):
    """Record that this broker was notified about this request."""
    with closing(connect(path)) as conn:
        _migrate_match_notifications(conn)
        conn.execute(
            "INSERT OR IGNORE INTO match_notifications (request_id, broker_id, sent_at)"
            " VALUES (?, ?, ?)",
            (request_id, broker_id, _now()),
        )
        conn.commit()
        conn.close()


def get_notify_prefs(broker_id, path=None):
    """Return {pref: bool} for a broker. Defaults all True for unknown brokers
    (the web-only notify_news flag defaults False)."""
    cols = list(NOTIFY_PREFS) + list(NOTIFY_WEB_PREFS)
    with closing(connect(path)) as conn:
        _migrate_broker_notify_prefs(conn)
        _migrate_broker_notify_web(conn)
        row = conn.execute(
            f"SELECT {', '.join(cols)} FROM brokers WHERE user_id = ?",
            (broker_id,),
        ).fetchone()
        conn.close()
        if not row:
            out = {p: True for p in NOTIFY_PREFS}
            out.update({p: False for p in NOTIFY_WEB_PREFS})
            return out
        return {p: bool(row[p]) for p in cols}


def set_notify_pref(broker_id, pref, value, path=None):
    """Set one notification preference. Returns False on unknown pref.
    value: bool, 0/1 or "true"/"false" ("false" is off; bool("false") was
    on). Anything else raises FieldError."""
    if pref not in NOTIFY_PREFS and pref not in NOTIFY_WEB_PREFS:
        return False
    value = to_bool(value, "enabled")
    with closing(connect(path)) as conn:
        _migrate_broker_notify_prefs(conn)
        _migrate_broker_notify_web(conn)
        conn.execute(
            f"UPDATE brokers SET {pref} = ?, updated_at = ? WHERE user_id = ?",
            (1 if value else 0, _now(), broker_id),
        )
        conn.commit()
        conn.close()
        return True


_HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def get_quiet_hours(broker_id, path=None):
    """{"mode": off|night|custom, "start", "end"} (Vietnam time). Saved only;
    the bot reads it through broker_quiet_until (SIMFIX 2)."""
    with closing(connect(path)) as conn:
        _migrate_broker_notify_web(conn)
        row = conn.execute(
            "SELECT quiet_mode, quiet_start, quiet_end FROM brokers WHERE user_id = ?",
            (broker_id,),
        ).fetchone()
        conn.close()
    mode = (row["quiet_mode"] if row else None) or "off"
    if mode == "night":
        return {"mode": "night", "start": _quiet_night()[0], "end": _quiet_night()[1]}
    if mode == "custom":
        return {"mode": "custom", "start": row["quiet_start"], "end": row["quiet_end"]}
    return {"mode": "off", "start": None, "end": None}


def broker_quiet_until(broker_id, now_ts, path=None):
    """SIMFIX 2: first moment (epoch) a proactive message may reach this broker. ``now_ts`` itself when the
    broker's own quiet hours (mode off/night/custom, Vietnam time) are off or do not cover it, else the
    moment they end."""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    try:
        quiet = get_quiet_hours(broker_id, path)
        if quiet["mode"] == "off" or not quiet["start"] or not quiet["end"]:
            return now_ts
        sh, sm = (int(x) for x in quiet["start"].split(":"))
        eh, em = (int(x) for x in quiet["end"].split(":"))
    except Exception:
        return now_ts
    start, end = sh * 60 + sm, eh * 60 + em
    if start == end:
        return now_ts
    tz = ZoneInfo("Asia/Ho_Chi_Minh")
    local = _dt.datetime.fromtimestamp(now_ts, tz)
    minute = local.hour * 60 + local.minute
    inside = (minute >= start or minute < end) if start > end else (start <= minute < end)
    if not inside:
        return now_ts
    day = local.date() + _dt.timedelta(days=1) if (start > end and minute >= start) else local.date()
    return _dt.datetime.combine(day, _dt.time(eh, em), tz).timestamp()


def set_quiet_hours(broker_id, value, path=None):
    """Validate then save quiet hours. value: {"mode": ..., "start", "end"}.
    Anything invalid raises FieldError (nothing is written)."""
    if not isinstance(value, dict):
        raise FieldError("quiet", "bad_type")
    mode = value.get("mode")
    if mode not in ("off", "night", "custom"):
        raise FieldError("quiet", "bad_mode")
    start = end = None
    if mode == "night":
        start, end = _quiet_night()
    elif mode == "custom":
        start, end = value.get("start"), value.get("end")
        for t in (start, end):
            if not isinstance(t, str) or not _HHMM.match(t):
                raise FieldError("quiet", "bad_time")
    with closing(connect(path)) as conn:
        _migrate_broker_notify_web(conn)
        conn.execute(
            "UPDATE brokers SET quiet_mode = ?, quiet_start = ?, quiet_end = ?,"
            " updated_at = ? WHERE user_id = ?",
            (mode, start, end, _now(), broker_id),
        )
        conn.commit()
        conn.close()
    return {"mode": mode, "start": start, "end": end}


def queue_notification(ntype, request_id=None, payload=None, path=None, not_before=None):
    """Queue a notification for the bot to send. Returns the notification id.
    ``not_before`` (epoch) keeps the row unsent until then (QUIETPRON: the broker's quiet hours)."""
    import uuid as _uuid
    with closing(connect(path)) as conn:
        _migrate_outbox(conn)
        nid = f"notif:{_uuid.uuid4().hex[:12]}"
        conn.execute(
            "INSERT INTO outbox_notifications (id, ntype, request_id, payload,"
            " created_at, not_before) VALUES (?, ?, ?, ?, ?, ?)",
            (nid, ntype, request_id, json.dumps(payload or {}), _now(), not_before),
        )
        conn.commit()
        conn.close()
        return nid


def pop_unsent_notifications(limit=20, path=None, exclude_ntypes=()):
    """Fetch unsent notifications (for the bot poller). Does NOT mark sent.

    `exclude_ntypes` leaves kinds that have their own lane (bridge rows, BRIDGELANE)
    to that lane, so the general poller neither reorders nor starves on them."""
    skip = tuple(exclude_ntypes or ())
    where = (" AND ntype NOT IN (%s)" % ",".join("?" * len(skip))) if skip else ""
    with closing(connect(path)) as conn:
        _migrate_outbox(conn)
        rows = conn.execute(
            "SELECT * FROM outbox_notifications WHERE sent_at IS NULL"
            " AND (not_before IS NULL OR not_before <= ?)" + where +
            " ORDER BY created_at ASC LIMIT ?",
            (_now(), *skip, limit),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["payload"] = json.loads(d.get("payload") or "{}")
            except (ValueError, TypeError):
                d["payload"] = {}
            out.append(d)
        return out


def claim_notification(nid, path=None):
    """Atomically claim an unsent notification. True only for the one caller
    that flipped sent_at from NULL; a concurrent run gets False."""
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE outbox_notifications SET sent_at = ?"
            " WHERE id = ? AND sent_at IS NULL",
            (_now(), nid),
        )
        conn.commit()
        return cur.rowcount == 1


def release_notification(nid, path=None):
    """Give a claimed notification back (sent_at NULL) so the next poll retries it."""
    with closing(connect(path)) as conn:
        conn.execute("UPDATE outbox_notifications SET sent_at = NULL WHERE id = ?", (nid,))
        conn.commit()


# QUIETPRON: web->bot outbox kinds that DM one broker unprompted (payload broker_id). Replies to something the
# broker just did (deal_fee_instructions, bridge_link_send, web_draft_saved, ...) and admin notices are not here.
QUIET_OUTBOX_KINDS = frozenset({"xbroker_notice", "xbroker_nudge", "listing_report", "listing_match", "client_match", "trial_expiring",
                                "velocity_warning", "pilot_ended", "kho_stale_remind", "broker_text",
                                "xrent_confirm", "renewal_ask", "renewal_remind"})


def outbox_quiet_due(ntype, payload, now_ts=None, path=None):
    """Epoch the row may go out when its target broker is in quiet hours now, else None."""
    if ntype not in QUIET_OUTBOX_KINDS:
        return None
    broker_id = (payload or {}).get("broker_id")
    if not broker_id:
        return None
    now_ts = _now() if now_ts is None else now_ts
    due = broker_quiet_until(broker_id, now_ts, path)
    return due if due > now_ts else None


def hold_text_if_quiet(broker_id, text, now_ts=None, path=None, **extra):
    """QUIETPRON: a text a job builds once (and cannot rebuild) goes to the outbox until the broker's quiet
    hours end. True when held (the caller must not send it now), False when the broker may be told now."""
    now_ts = _now() if now_ts is None else now_ts
    due = broker_quiet_until(broker_id, now_ts, path)
    if due <= now_ts:
        return False
    queue_notification("broker_text", None, {"broker_id": broker_id, "text": text, **extra},
                       path=path, not_before=due)
    return True


def defer_notification(nid, due, path=None):
    """Keep an unsent row (oldest created_at, so the order holds) out of the poll until ``due``."""
    with closing(connect(path)) as conn:
        conn.execute("UPDATE outbox_notifications SET not_before = ? WHERE id = ? AND sent_at IS NULL",
                     (due, nid))
        conn.commit()


def mark_notification_sent(nid, path=None):
    """Mark a notification as sent."""
    with closing(connect(path)) as conn:
        conn.execute(
            "UPDATE outbox_notifications SET sent_at = ? WHERE id = ?",
            (_now(), nid),
        )
        conn.commit()
        conn.close()


# FLOWFIX-B F9/F10: a failed outbox send is either worth another try (network, 429, 5xx) or never will work
# (the broker blocked the bot, the chat is gone, the text is refused). Logic only: no telegram import here,
# the error classes are recognised by name along their MRO.
OUTBOX_MAX_ATTEMPTS = 5
NOT_STARTED_PARK_UNTIL = 253402300799.0  # 9999-12-31; interaction clears it explicitly
_PERMANENT_ERROR_NAMES = frozenset({"Forbidden", "BadRequest", "ChatMigrated", "InvalidToken"})
_TRANSIENT_ERROR_NAMES = frozenset({"RetryAfter", "TimedOut", "NetworkError", "ConnectionError", "TimeoutError",
                                    "OperationalError"})
_TRANSIENT_WORDS = ("429", "too many requests", "bad gateway", "service unavailable", "gateway timeout",
                    "internal server error", "database is locked")


def classify_send_error(exc):
    """'transient' (try again later) or 'permanent' (drop and log). Unknown errors stay permanent: that is
    what the outbox did for every error before, and a code bug does not heal by repeating it."""
    names = {cls.__name__ for cls in type(exc).__mro__}
    if "Forbidden" in names:
        from . import outbox_block
        if outbox_block.is_not_started_error(exc):
            return "transient"
    if names & _PERMANENT_ERROR_NAMES:
        return "permanent"
    if names & _TRANSIENT_ERROR_NAMES:
        return "transient"
    text = str(exc).lower()
    if any(word in text for word in _TRANSIENT_WORDS):
        return "transient"
    return "permanent"


def outbox_backoff_seconds(attempts, exc=None):
    """Wait before try number ``attempts`` (1-based): 30 s, 60 s, 120 s ... capped at 10 minutes; a RetryAfter
    error names its own wait."""
    asked = getattr(exc, "retry_after", None)
    if asked is not None:
        asked = asked.total_seconds() if hasattr(asked, "total_seconds") else float(asked)
        if asked > 0:
            return min(max(asked, 1.0), 600.0)
    return float(min(600, 30 * 2 ** max(0, int(attempts) - 1)))


def retry_outbox_row(n, exc=None, path=None, now=None):
    """Put a claimed row back for a later poll (sent_at NULL, not_before pushed out, attempt counted in the
    payload). False when the cap is spent: the caller then drops the row and logs it."""
    payload = dict(n.get("payload") or {})
    if exc is not None:
        from . import outbox_block
        if outbox_block.is_not_started_error(exc):
            broker_id = outbox_block.target_broker(payload)
            if broker_id:
                outbox_block.mark_not_started(broker_id, str(exc), path)
                payload["_parked"] = "bot_not_started"
                with closing(connect(path)) as conn:
                    conn.execute(
                        "UPDATE outbox_notifications SET sent_at=NULL, not_before=?, payload=? WHERE id=?",
                        (NOT_STARTED_PARK_UNTIL, json.dumps(payload, ensure_ascii=False), n["id"]))
                    conn.commit()
                return True
    attempts = int(payload.get("_attempts") or 0) + 1
    if attempts >= OUTBOX_MAX_ATTEMPTS:
        return False
    payload["_attempts"] = attempts
    due = (_now() if now is None else now) + outbox_backoff_seconds(attempts, exc)
    with closing(connect(path)) as conn:
        conn.execute("UPDATE outbox_notifications SET sent_at = NULL, not_before = ?, payload = ? WHERE id = ?",
                     (due, json.dumps(payload, ensure_ascii=False), n["id"]))
        conn.commit()
    return True


def mark_notification_dropped(nid, reason, path=None):
    """Mark a row done without a delivery and keep the reason in its payload (unknown kind, permanent error)."""
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT payload FROM outbox_notifications WHERE id = ?", (nid,)).fetchone()
        try:
            payload = json.loads((row[0] if row else None) or "{}")
        except (ValueError, TypeError):
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        payload["_dropped"] = str(reason)[:120]
        conn.execute("UPDATE outbox_notifications SET sent_at = ?, payload = ? WHERE id = ?",
                     (_now(), json.dumps(payload, ensure_ascii=False), nid))
        conn.commit()
