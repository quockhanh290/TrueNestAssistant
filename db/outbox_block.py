"""OUTBOXDROP (02/12): what the broker bot does when a web->bot row cannot be delivered for good.

Two facts are kept here, both read back by the ops signals (account/ops_signals_outbox.py):
  * broker_bot_blocked: the broker blocked the bot (Forbidden), the chat is gone or the user was deactivated.
    While the flag stands no row is sent to that broker (skipped with a log line); it clears by itself when
    the broker next writes to the bot or presses /start (bot.record_last_seen).
  * outbox_drop_events: an outbox row of a kind no dispatcher knows (a programming error), once per kind per day.
Logic only: no Telegram import, errors are recognised by name along their MRO (like db.notify.classify_send_error).
Own small tables, created on first write: no change to the shared brokers table.
"""
import logging
import sqlite3
from contextlib import closing

from . import core
from . import vntime

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS broker_bot_blocked (
 broker_id INTEGER PRIMARY KEY, blocked_at REAL NOT NULL, reason TEXT
);
CREATE TABLE IF NOT EXISTS broker_bot_not_started (
 broker_id INTEGER PRIMARY KEY, parked_at REAL NOT NULL, reason TEXT
);
CREATE TABLE IF NOT EXISTS outbox_drop_events (
 kind TEXT NOT NULL, day TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 1, first_at REAL NOT NULL,
 PRIMARY KEY (kind, day)
);
"""


def _ensure(conn):
    conn.executescript(SCHEMA)


# OUTBOXDROP: only these web->bot kinds send a message to the chat of payload.broker_id. Admin notices
# (premium_request, sendlink_missing_address, admin_action_notice, deal_changed) and non-sending steps
# (referral_check, false_*_suspect, *_question_closed) must never be skipped or flag a broker.
BROKER_DM_NTYPES = frozenset({"xbroker_notice", "xrent_confirm", "xbroker_nudge", "bridge_link_send", "broker_text", "broker_phone_invite",
                              "listing_match", "client_match", "listing_report", "listing_default_offer", "web_draft_saved",
                              "trial_expiring", "velocity_warning", "deal_fee_instructions", "pilot_ended",
                              "kho_stale_remind", "booking_created", "renewal_ask", "renewal_remind"})


def is_not_started_error(exc):
    """Telegram's distinct Forbidden for a user who has never opened this bot."""
    names = {cls.__name__ for cls in type(exc).__mro__}
    text = str(exc).lower().replace("’", "'")
    return "Forbidden" in names and "bot can't initiate conversation with a user" in text


def is_blocked_error(exc):
    """True when no later try can reach the broker: Forbidden (blocked the bot, user deactivated, never
    started) or BadRequest 'chat not found'. Any other permanent error (text refused) is not a block."""
    names = {cls.__name__ for cls in type(exc).__mro__}
    if "Forbidden" in names:
        if is_not_started_error(exc):
            return False
        return True
    return "BadRequest" in names and "chat not found" in str(exc).lower()


def target_broker(payload):
    """The broker an outbox payload is addressed to, or None."""
    try:
        value = int((payload or {}).get("broker_id"))
    except (TypeError, ValueError, AttributeError):
        return None
    return value if value > 0 else None


def mark_blocked(broker_id, reason="", path=None):
    """Set the flag. True only the first time (the caller raises no second signal while it stands)."""
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        cur = conn.execute("INSERT OR IGNORE INTO broker_bot_blocked (broker_id, blocked_at, reason) VALUES (?,?,?)",
                           (int(broker_id), core._now(), str(reason)[:120]))
        conn.commit()
        return cur.rowcount == 1


def mark_not_started(broker_id, reason="", path=None):
    """Park proactive delivery until this broker first interacts with the new bot."""
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        cur = conn.execute(
            "INSERT OR IGNORE INTO broker_bot_not_started (broker_id, parked_at, reason) VALUES (?,?,?)",
            (int(broker_id), core._now(), str(reason)[:120]))
        conn.commit()
        return cur.rowcount == 1


def is_not_started(broker_id, path=None):
    try:
        with closing(core.connect(path)) as conn:
            return conn.execute("SELECT 1 FROM broker_bot_not_started WHERE broker_id=?",
                                (int(broker_id),)).fetchone() is not None
    except (sqlite3.OperationalError, TypeError, ValueError):
        return False


def is_blocked(broker_id, path=None):
    try:
        with closing(core.connect(path)) as conn:
            return conn.execute("SELECT 1 FROM broker_bot_blocked WHERE broker_id=?",
                                (int(broker_id),)).fetchone() is not None
    except (sqlite3.OperationalError, TypeError, ValueError):     # no table yet = nobody flagged
        return False


def clear(broker_id, path=None):
    """The broker wrote again: lift block/never-started flags and release parked work."""
    try:
        with closing(core.connect(path)) as conn:
            broker_id = int(broker_id)
            _ensure(conn)
            blocked = conn.execute("DELETE FROM broker_bot_blocked WHERE broker_id=?", (broker_id,)).rowcount
            parked = conn.execute("DELETE FROM broker_bot_not_started WHERE broker_id=?", (broker_id,)).rowcount
            if parked:
                # Only rows parked by db.notify.retry_outbox_row (not_before at the park marker): a row that waits
                # for quiet hours keeps its own not_before.
                conn.execute(
                    "UPDATE outbox_notifications SET sent_at=NULL, not_before=NULL "
                    "WHERE sent_at IS NULL AND not_before=? AND "
                    "CASE WHEN json_valid(payload) THEN json_extract(payload,'$.broker_id') END=?",
                    (253402300799.0, broker_id))
                try:
                    conn.execute(
                        "UPDATE send_queue SET next_try_at=0 WHERE broker_id=? AND status='queued' "
                        "AND next_try_at=?", (broker_id, 253402300799.0))
                except sqlite3.OperationalError:
                    pass
                # These rows must be regenerated/claimed normally after the interaction.
                conn.execute("DELETE FROM reminder_log WHERE broker_id=? AND status='skipped_not_started'",
                             (broker_id,))
                try:
                    # Only the retry timer: a notice that was really sent (notified_at) stays sent.
                    conn.execute(
                        "UPDATE feeblock_debt_state SET attempt_at=NULL WHERE broker_id=? AND notified_at IS NULL",
                        (broker_id,))
                except sqlite3.OperationalError:
                    pass
            conn.commit()
            return bool(blocked or parked)
    except sqlite3.OperationalError:
        return False


def blocked_rows(path=None):
    try:
        with closing(core.connect(path)) as conn:
            return [dict(r) for r in conn.execute(
                "SELECT broker_id, blocked_at, reason FROM broker_bot_blocked ORDER BY blocked_at")]
    except sqlite3.OperationalError:
        return []


def record_unknown_kind(kind, path=None, broker_id=None):
    """Remember that a row of an unknown kind was dropped today. True the first time for this kind and day.
    PILOTLOG 06/12: every drop also writes one pilot_errors row (source 'outbox', broker_id = the row's addressee
    when the caller knows it); that write never raises."""
    from . import pilot_log
    pilot_log.record_error("outbox", broker_id=broker_id, step="outbox " + str(kind)[:60], kind="unknown_kind",
                           path=path)
    now = core._now()
    day = vntime.fmt(now, "%Y-%m-%d")
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        cur = conn.execute("INSERT OR IGNORE INTO outbox_drop_events (kind, day, n, first_at) VALUES (?,?,1,?)",
                           (str(kind)[:60], day, now))
        if not cur.rowcount:
            conn.execute("UPDATE outbox_drop_events SET n=n+1 WHERE kind=? AND day=?", (str(kind)[:60], day))
        conn.commit()
        return cur.rowcount == 1


def unknown_kinds_on(day, path=None):
    try:
        with closing(core.connect(path)) as conn:
            return [dict(r) for r in conn.execute(
                "SELECT kind, n, first_at FROM outbox_drop_events WHERE day=? ORDER BY first_at", (day,))]
    except sqlite3.OperationalError:
        return []
