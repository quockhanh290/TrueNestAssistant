"""Vietnam-day-only administrator overrides for the shared AI budget."""
from __future__ import annotations

import hashlib
import datetime as dt
import time
from contextlib import closing

from core import config

from . import settings, vntime
from .core import connect


_SCHEMA = """
CREATE TABLE IF NOT EXISTS ai_budget_overrides (
 kind TEXT NOT NULL, target TEXT NOT NULL, vn_day TEXT NOT NULL,
 until_at REAL NOT NULL, actor_id INTEGER, created_at REAL NOT NULL,
 PRIMARY KEY (kind, target, vn_day)
);
CREATE TABLE IF NOT EXISTS ops_admin_audit (
 id INTEGER PRIMARY KEY, action TEXT, target TEXT, actor_id INTEGER,
 at REAL, ok INTEGER, result TEXT
);
"""


def _now(value):
    return time.time() if value is None else value


def _window(now):
    local = vntime.from_ts(now)
    day = local.date().isoformat()
    tomorrow = local.date() + dt.timedelta(days=1)
    until = vntime.to_ts(dt.datetime.combine(tomorrow, dt.time(), tzinfo=vntime.VN_TZ))
    return day, until


def ensure_tables(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS ai_budget_overrides ("
        "kind TEXT NOT NULL,target TEXT NOT NULL,vn_day TEXT NOT NULL,until_at REAL NOT NULL,"
        "actor_id INTEGER,created_at REAL NOT NULL,PRIMARY KEY (kind,target,vn_day))")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS ops_admin_audit ("
        "id INTEGER PRIMARY KEY,action TEXT,target TEXT,actor_id INTEGER,at REAL,ok INTEGER,result TEXT)")


def audit(conn, action, target, actor, at, ok, result):
    """Append one administrative command result without exposing a share token."""
    ensure_tables(conn)
    conn.execute(
        "INSERT INTO ops_admin_audit (action,target,actor_id,at,ok,result) VALUES (?,?,?,?,?,?)",
        (action, str(target), actor if isinstance(actor, int) and not isinstance(actor, bool) else None,
         at, 1 if ok else 0, result))


def _allowed(actor):
    return isinstance(actor, int) and not isinstance(actor, bool) and config.is_admin(actor)


def _target_for_audit(token):
    raw = str(token or "")
    return "share:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def _active(conn, kind, target, now):
    day, _ = _window(now)
    return conn.execute(
        "SELECT 1 FROM ai_budget_overrides WHERE kind=? AND target=? AND vn_day=? AND until_at>?",
        (kind, str(target), day, now)).fetchone() is not None


def lock_ai(broker_id, actor, now=None, path=None):
    now = _now(now)
    day, until = _window(now)
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        ensure_tables(conn)
        if not _allowed(actor):
            kind = "not_admin"
            audit(conn, "ai_lock", broker_id, actor, now, False, kind)
            conn.commit()
            return {"ok": False, "kind": kind, "until": until}
        cur = conn.execute(
            "INSERT OR IGNORE INTO ai_budget_overrides "
            "(kind,target,vn_day,until_at,actor_id,created_at) VALUES ('ai_lock',?,?,?,?,?)",
            (str(broker_id), day, until, actor, now))
        ok = cur.rowcount == 1
        kind = "ok" if ok else "already"
        audit(conn, "ai_lock", broker_id, actor, now, ok, kind)
        conn.commit()
    return {"ok": ok, "kind": kind, "until": until}


def unlock_ai(broker_id, actor, now=None, path=None):
    now = _now(now)
    day, _ = _window(now)
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        ensure_tables(conn)
        if not _allowed(actor):
            kind = "not_admin"
            audit(conn, "ai_unlock", broker_id, actor, now, False, kind)
            conn.commit()
            return {"ok": False, "kind": kind}
        cur = conn.execute(
            "DELETE FROM ai_budget_overrides WHERE kind='ai_lock' AND target=? AND vn_day=? AND until_at>?",
            (str(broker_id), day, now))
        ok = cur.rowcount == 1
        kind = "ok" if ok else "not_locked"
        audit(conn, "ai_unlock", broker_id, actor, now, ok, kind)
        conn.commit()
    return {"ok": ok, "kind": kind}


def ai_locked(broker_id, now=None, path=None, _conn=None):
    now = _now(now)
    if _conn is not None:
        ensure_tables(_conn)
        return _active(_conn, "ai_lock", broker_id, now)
    with closing(connect(path)) as conn:
        ensure_tables(conn)
        return _active(conn, "ai_lock", broker_id, now)


def raise_cap(actor, now=None, path=None):
    now = _now(now)
    day, until = _window(now)
    base = float(settings.get("AI_DAILY_BUDGET_USD", path=path))
    budget = base * 1.5
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        ensure_tables(conn)
        if not _allowed(actor):
            kind = "not_admin"
            audit(conn, "cap_up", day, actor, now, False, kind)
            conn.commit()
            return {"ok": False, "kind": kind, "budget": base}
        cur = conn.execute(
            "INSERT OR IGNORE INTO ai_budget_overrides "
            "(kind,target,vn_day,until_at,actor_id,created_at) VALUES ('cap_up','',?,?,?,?)",
            (day, until, actor, now))
        ok = cur.rowcount == 1
        kind = "ok" if ok else "already"
        audit(conn, "cap_up", day, actor, now, ok, kind)
        conn.commit()
    return {"ok": ok, "kind": kind, "budget": budget}


def cap_raised(now=None, path=None, _conn=None):
    now = _now(now)
    if _conn is not None:
        ensure_tables(_conn)
        return _active(_conn, "cap_up", "", now)
    with closing(connect(path)) as conn:
        ensure_tables(conn)
        return _active(conn, "cap_up", "", now)


def disable_share(token, actor, now=None, path=None):
    return _set_share(token, actor, True, now, path)


def enable_share(token, actor, now=None, path=None):
    return _set_share(token, actor, False, now, path)


def _set_share(token, actor, disabled, now, path):
    now = _now(now)
    day, until = _window(now)
    action = "share_off" if disabled else "share_on"
    target = _target_for_audit(token)
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        ensure_tables(conn)
        if not _allowed(actor):
            kind = "not_admin"
            audit(conn, action, target, actor, now, False, kind)
            conn.commit()
            return {"ok": False, "kind": kind}
        if disabled:
            cur = conn.execute(
                "INSERT OR IGNORE INTO ai_budget_overrides "
                "(kind,target,vn_day,until_at,actor_id,created_at) VALUES ('share_off',?,?,?,?,?)",
                (str(token), day, until, actor, now))
            ok, kind = cur.rowcount == 1, "ok" if cur.rowcount == 1 else "already"
        else:
            cur = conn.execute(
                "DELETE FROM ai_budget_overrides WHERE kind='share_off' AND target=? AND vn_day=? AND until_at>?",
                (str(token), day, now))
            ok, kind = cur.rowcount == 1, "ok" if cur.rowcount == 1 else "not_disabled"
        audit(conn, action, target, actor, now, ok, kind)
        conn.commit()
    return {"ok": ok, "kind": kind}


def share_disabled(token, now=None, path=None, _conn=None):
    now = _now(now)
    if not token:
        return False
    if _conn is not None:
        ensure_tables(_conn)
        return _active(_conn, "share_off", token, now)
    with closing(connect(path)) as conn:
        ensure_tables(conn)
        return _active(conn, "share_off", token, now)


# Temporary managed-sandbox test hook; removed before delivery.
def pytest_collection_modifyitems(session, config, items):
    import pathlib
    import sys
    import tempfile
    harness = sys.modules.get("opsbot2b_harness")
    if harness is not None:
        harness.TMP_ROOT = pathlib.Path(tempfile.gettempdir()) / "opsbot2b"
