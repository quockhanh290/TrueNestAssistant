"""AIKEY 29/11: one place where every Anthropic call reports how it went.

Staging lost its key on 27/11 and nobody knew for two days: each module swallowed the error and the bot fell
back to the rules in silence.  Now a failed call logs ONE warning line (module, HTTP status, error type, time)
and is written to the DB; a success clears the streak.  The ops-act timer (another process) reads the table
through ``account.ops_signals_ai.ai_broken`` and the ops bot tells the admin.

Never logs the key, a header, the prompt or the provider's message: only the status code and the provider's
error ``type`` (a short word such as ``authentication_error``).  Never raises.
"""
import json
import logging
import re
import socket
import threading
import time
import urllib.error
from contextlib import closing

log = logging.getLogger(__name__)

AUTH_STATUSES = (401, 403)
STREAK_WINDOW = 600          # other errors: >= STREAK_MIN in a row inside 10 minutes
STREAK_MIN = 5
REPEAT_SECONDS = 3600        # the same broken state is announced again at most once an hour
_OK_EVERY = 60               # a process writes a success at most once a minute unless it saw a failure
_KEEP = 2 * 86400
_SAFE_TYPE = re.compile(r"^[a-z_]{1,40}$")
_BY_STATUS = {400: "invalid_request_error", 401: "authentication_error", 403: "permission_error",
              404: "not_found_error", 413: "request_too_large", 429: "rate_limit_error",
              500: "api_error", 529: "overloaded_error"}
_LOCK = threading.Lock()
_STATE = {"ok_written": 0.0, "dirty": False}


# --- seams for tests --------------------------------------------------------------------------------------
def _now():
    return time.time()


def _db(path=None):
    from db.core import connect
    return connect(path)


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS ai_failures (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                 "module TEXT NOT NULL, status INTEGER, kind TEXT NOT NULL, at REAL NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ai_failures_at ON ai_failures(at)")
    conn.execute("CREATE TABLE IF NOT EXISTS ai_health (name TEXT PRIMARY KEY, at REAL NOT NULL)")


def _provider_type(exc):
    try:
        body = exc.read()
        data = json.loads(body.decode("utf-8")) if body else None
    except Exception:
        return None
    error = data.get("error") if isinstance(data, dict) else None
    value = error.get("type") if isinstance(error, dict) else None
    return value if isinstance(value, str) and _SAFE_TYPE.match(value) else None


def classify(exc):
    """(status or None, kind) of one failure, without any text of the provider or of the request."""
    if isinstance(exc, urllib.error.HTTPError):
        status = int(getattr(exc, "code", 0) or 0)
        kind = _provider_type(exc) or _BY_STATUS.get(status) or ("api_error" if status >= 500 else "http_error")
        return status, kind
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return None, "timeout"
    if isinstance(exc, urllib.error.URLError):
        reason = getattr(exc, "reason", None)
        if isinstance(reason, (TimeoutError, socket.timeout)) or "timed out" in str(reason).lower():
            return None, "timeout"
        return None, "network"
    if isinstance(exc, (json.JSONDecodeError, UnicodeDecodeError)):
        return None, "json"
    if isinstance(exc, OSError):
        return None, "network"
    return None, type(exc).__name__


def _pilot_record(module, kind, detail):
    """PILOTLOG 06/12: a failed call made for a broker (ai_budget actor role 'broker') -> one pilot_errors row.
    Same rule as this module: status and error type only, never the provider's message. Never raises."""
    try:
        from ai import ai_budget
        from db import pilot_log
        actor = ai_budget.current_actor()
        if actor and actor[1] == "broker":
            pilot_log.record_error("ai", broker_id=actor[0], step=str(module), kind=str(kind), detail=detail)
    except Exception:  # noqa: BLE001
        log.debug("pilot log of an AI failure not written", exc_info=True)


def failed(module, exc=None, *, status=None, kind=None, started=None, path=None):
    """Log and record one failed Anthropic call. Returns (status, kind). Never raises."""
    try:
        if exc is not None and kind is None:
            status, kind = classify(exc)
        if kind is None and status:
            kind = _BY_STATUS.get(int(status)) or ("api_error" if int(status) >= 500 else "http_error")
        kind = kind if isinstance(kind, str) and re.match(r"^[A-Za-z_]{1,40}$", kind) else "unknown"
        now = _now()
        try:
            from db import vntime
            stamp = vntime.fmt(now, "%Y-%m-%d %H:%M:%S")
        except Exception:
            stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now))
        latency = "" if started is None else " latency=%.3f" % (time.monotonic() - started)
        log.warning("ai_error module=%s status=%s kind=%s at=%s%s", module, status if status else "-", kind,
                    stamp, latency)
        _pilot_record(module, kind, "status %s" % status if status else "")
        with _LOCK:
            _STATE["dirty"] = True
        with closing(_db(path)) as conn:
            _ensure(conn)
            conn.execute("INSERT INTO ai_failures (module, status, kind, at) VALUES (?, ?, ?, ?)",
                         (str(module), status, str(kind), now))
            conn.execute("DELETE FROM ai_failures WHERE at < ?", (now - _KEEP,))
            conn.commit()
        return status, kind
    except Exception as err:
        log.warning("ai_health record failed: %s", type(err).__name__)
        return status, kind


def ok(module=None, path=None):
    """Record that Anthropic answered. Cheap: at most one write a minute per process. Never raises."""
    try:
        now = _now()
        with _LOCK:
            if not _STATE["dirty"] and now - _STATE["ok_written"] < _OK_EVERY:
                return
            _STATE["ok_written"], _STATE["dirty"] = now, False
        with closing(_db(path)) as conn:
            _ensure(conn)
            conn.execute("INSERT INTO ai_health (name, at) VALUES ('last_ok', ?) "
                         "ON CONFLICT(name) DO UPDATE SET at=MAX(at, excluded.at)", (now,))
            conn.commit()
    except Exception as err:
        log.warning("ai_health ok failed: %s", type(err).__name__)


def broken(now, path=None):
    """The current broken state for ops, or None. Read-only apart from creating the tables."""
    with closing(_db(path)) as conn:
        _ensure(conn)
        conn.commit()
        row = conn.execute("SELECT at FROM ai_health WHERE name='last_ok'").fetchone()
        last_ok = float(row[0]) if row else 0.0
        rows = conn.execute("SELECT module, status, kind, at FROM ai_failures WHERE at > ? ORDER BY at, id",
                            (last_ok,)).fetchall()
    rows = [(r[0], r[1], r[2], float(r[3])) for r in rows]
    auth = [r for r in rows if r[1] in AUTH_STATUSES]
    if auth:
        start = auth[0][3]
        return {"kind": "auth", "status": int(auth[-1][1]), "since": start, "n": len(auth),
                "modules": sorted({r[0] for r in auth}), "bucket": int((now - start) // REPEAT_SECONDS)}
    recent = [r for r in rows if r[3] >= now - STREAK_WINDOW]
    if len(recent) < STREAK_MIN:
        return None
    start = rows[0][3]
    kinds = sorted({r[2] for r in recent})
    return {"kind": "other", "since": start, "n": len(recent), "kinds": kinds,
            "modules": sorted({r[0] for r in recent}), "bucket": int((now - start) // REPEAT_SECONDS)}


def _reset_for_tests():
    with _LOCK:
        _STATE["ok_written"], _STATE["dirty"] = 0.0, False
