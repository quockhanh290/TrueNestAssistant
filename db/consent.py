"""Broker consent state and append-only evidence (CONSENTGATE)."""
from __future__ import annotations

import sqlite3
import json
from contextlib import closing
from datetime import datetime, timezone, timedelta

from core import config
from .core import _now, connect

TOS_VERSION = "2026-12-04"
PRIVACY_VERSION = "2026-12-04"
RULE_MARK = "consent_rule"
GRACE_DAYS = 7

_SCHEMA = """
CREATE TABLE IF NOT EXISTS broker_consent (
 broker_id INTEGER NOT NULL, doc TEXT NOT NULL CHECK(doc IN ('tos','privacy')),
 version TEXT NOT NULL, accepted_at REAL NOT NULL, channel TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS broker_consent_no_update BEFORE UPDATE ON broker_consent
BEGIN SELECT RAISE(ABORT, 'broker_consent is append only'); END;
CREATE TRIGGER IF NOT EXISTS broker_consent_no_delete BEFORE DELETE ON broker_consent
BEGIN SELECT RAISE(ABORT, 'broker_consent is append only'); END;
"""


def enabled(path=None):
    from . import settings
    return bool(settings.get("CONSENT_GATE_ENABLED", path=path))


def rule_since(now=None, path=None):
    from .ops_act import MARK_DAY, signal_mark
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day=?", (RULE_MARK, MARK_DAY)).fetchone()
        except sqlite3.OperationalError:
            row = None
    if row:
        return int(row[0])
    if not enabled(path):
        return None
    since = signal_mark(RULE_MARK, now=_now() if now is None else now, path=path)
    _schedule_grace_notices(since, path)
    return since


def _schedule_grace_notices(since, path=None):
    """Exactly two durable reminders for every pre-rule broker, claimed once across processes."""
    from . import notify, outbox_block
    marker = RULE_MARK + ":notices"
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS ops_counters (name TEXT NOT NULL, day TEXT NOT NULL, "
                     "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(name,day))")
        claimed = conn.execute("INSERT OR IGNORE INTO ops_counters(name,day,n) VALUES (?,'scheduled',1)",
                               (marker,)).rowcount == 1
        conn.commit()
        if not claimed:
            return
        brokers = [int(r[0]) for r in conn.execute("SELECT user_id FROM brokers WHERE user_id > 0 AND created_at<?", (since,))]
    deadline = since + GRACE_DAYS * 86400
    for broker_id in brokers:
        if outbox_block.is_blocked(broker_id, path):
            continue
        payload = {"broker_id": broker_id, "deadline": deadline}
        notify.queue_notification("consent_grace", payload=payload, path=path)
        notify.queue_notification("consent_grace", payload=payload, path=path,
                                  not_before=since + 5 * 86400)


def _accepted(broker_id, doc, version, path=None):
    with closing(connect(path)) as conn:
        try:
            return bool(conn.execute("SELECT 1 FROM broker_consent WHERE broker_id=? AND doc=? AND version=? LIMIT 1",
                                     (broker_id, doc, version)).fetchone())
        except sqlite3.OperationalError:
            return False


def accepted_at(broker_id, path=None):
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT MAX(accepted_at) FROM broker_consent WHERE broker_id=? AND "
                               "((doc='tos' AND version=?) OR (doc='privacy' AND version=?))",
                               (broker_id, TOS_VERSION, PRIVACY_VERSION)).fetchone()
        except sqlite3.OperationalError:
            return None
    return row[0] if row and row[0] is not None else None


def accept(broker_id, tos_version, privacy_version, now=None, path=None):
    if tos_version != TOS_VERSION or privacy_version != PRIVACY_VERSION:
        raise ValueError("stale consent version")
    from .broker_terms import CURRENT_VERSION, _SCHEMA as BROKER_TERMS_SCHEMA
    from .brokers import get_broker
    if not get_broker(broker_id, path=path):
        raise ValueError("unknown broker")
    stamp = float(_now() if now is None else now)
    with closing(connect(path)) as conn:
        conn.executescript(_SCHEMA)
        conn.executescript(BROKER_TERMS_SCHEMA)
        conn.execute("INSERT INTO broker_consent(broker_id,doc,version,accepted_at,channel) "
                     "SELECT ?,?,?,?,'miniapp' WHERE NOT EXISTS "
                     "(SELECT 1 FROM broker_consent WHERE broker_id=? AND doc='tos' AND version=?)",
                     (broker_id, "tos", TOS_VERSION, stamp, broker_id, TOS_VERSION))
        conn.execute("INSERT INTO broker_consent(broker_id,doc,version,accepted_at,channel) "
                     "SELECT ?,?,?,?,'miniapp' WHERE NOT EXISTS "
                     "(SELECT 1 FROM broker_consent WHERE broker_id=? AND doc='privacy' AND version=?)",
                     (broker_id, "privacy", PRIVACY_VERSION, stamp, broker_id, PRIVACY_VERSION))
        conn.execute("INSERT INTO broker_terms_acceptance(broker_id,terms_version,accepted_at) SELECT ?,?,? "
                     "WHERE NOT EXISTS (SELECT 1 FROM broker_terms_acceptance WHERE broker_id=? AND terms_version=?)",
                     (broker_id, CURRENT_VERSION, stamp, broker_id, CURRENT_VERSION))
        conn.commit()


def grace_until(broker_id, path=None):
    since = rule_since(path=path)
    if since is None:
        return None
    from .brokers import get_broker
    broker = get_broker(broker_id, path=path)
    if not broker or float(broker["created_at"]) >= since:
        return None
    return since + GRACE_DAYS * 86400


def state(broker_id, now=None, path=None):
    if not enabled(path):
        return "off"
    if config.is_admin(broker_id):
        return "ok"
    if _accepted(broker_id, "tos", TOS_VERSION, path) and _accepted(broker_id, "privacy", PRIVACY_VERSION, path):
        return "ok"
    since = rule_since(now=now, path=path)
    until = grace_until(broker_id, path=path)
    stamp = float(_now() if now is None else now)
    return "grace" if until is not None and stamp < until else "required"


def nudge_due(broker_id, channel, now=None, path=None):
    if channel not in {"tg", "zalo", "whatsapp", "grace"}:
        raise ValueError("unknown consent nudge channel")
    stamp = float(_now() if now is None else now)
    name = f"consent_nudge:{int(broker_id)}:{channel}"
    bucket = int(datetime.fromtimestamp(stamp, timezone(timedelta(hours=7))).strftime("%Y%m%d"))
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS ops_counters (name TEXT NOT NULL, day TEXT NOT NULL, "
                     "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(name,day))")
        if channel == "tg":
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day='last'", (name,)).fetchone()
            if row and stamp - float(row[0]) < 60:
                conn.rollback()
                return False
            conn.execute("INSERT INTO ops_counters(name,day,n) VALUES (?,'last',?) "
                         "ON CONFLICT(name,day) DO UPDATE SET n=excluded.n", (name, int(stamp)))
            conn.commit()
            return True
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day='last'", (name,)).fetchone()
        if row and int(row[0]) == bucket:
            conn.rollback()
            return False
        conn.execute("INSERT INTO ops_counters(name,day,n) VALUES (?,'last',?) "
                     "ON CONFLICT(name,day) DO UPDATE SET n=excluded.n", (name, bucket))
        conn.commit()
        return True


def hold_kind(broker_id, now=None, path=None):
    """Telegram hold reply for a broker who has not agreed: 'full' (T-HOLD) for the first one of the Vietnam day,
    'short' (T-HOLD-SHORT) afterwards, None inside the 60 s throttle (shared with nudge_due 'tg')."""
    if not nudge_due(broker_id, "tg", now=now, path=path):
        return None
    stamp = float(_now() if now is None else now)
    name = f"consent_holdday:{int(broker_id)}"
    bucket = int(datetime.fromtimestamp(stamp, timezone(timedelta(hours=7))).strftime("%Y%m%d"))
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day='last'", (name,)).fetchone()
        if row and int(row[0]) == bucket:
            conn.rollback()
            return "short"
        conn.execute("INSERT INTO ops_counters(name,day,n) VALUES (?,'last',?) "
                     "ON CONFLICT(name,day) DO UPDATE SET n=excluded.n", (name, bucket))
        conn.commit()
        return "full"


def pending_notifications(limit=20, path=None):
    """Unsent consent rows for bot.py's narrow dispatcher; unknown kinds stay untouched."""
    with closing(connect(path)) as conn:
        try:
            rows = conn.execute("SELECT id,ntype,payload FROM outbox_notifications WHERE sent_at IS NULL "
                                "AND ntype IN ('consent_ok','consent_grace') AND (not_before IS NULL OR not_before<=?) "
                                "ORDER BY created_at LIMIT ?", (_now(), limit)).fetchall()
        except sqlite3.OperationalError:
            return []
    out = []
    for row in rows:
        try:
            payload = json.loads(row["payload"] or "{}")
        except (TypeError, ValueError):
            payload = {}
        out.append({"id": row["id"], "ntype": row["ntype"], "payload": payload})
    return out
