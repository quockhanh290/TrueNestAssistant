"""OPSLOG (Khanh 06/12): one append-only table of what the ops side saw and told the administrator.

ops_events: one row per message sent to the administrator through tgkit.admin_notify (text masked, topic, whether
Telegram took it) and per event that has no message of its own (an error on the public renter page /s/, recorded
without any identity). The ops_act alerts keep their own tables (ops_alerts/ops_action_log); their messages land
here with ref "alert:<id>".

Rows are never edited, with one exception: `delivered` goes from NULL (sending) to ok|fail once, because the row is
written before the message so that the message can carry a «Xem chi tiết» button to its own row.
Keep: warn/error/crit 90 days, info 30 days (purge(), called by the daily purge job of bot.py).

Logic only: no telegram import, no HTTP. The writer never raises; readers treat a missing table as «nothing yet».
"""
import logging
import re
import sqlite3
import time
from contextlib import closing

from . import core
from .logsetup import redact

log = logging.getLogger(__name__)

LEVELS = ("info", "warn", "error", "crit")
SOURCES = ("bot", "web", "ai", "bridge", "outbox", "money", "system", "kho", "renter_page")
TITLE_MAX = 120
DETAIL_MAX = 500
KIND_MAX = 80
REF_MAX = 120
KEEP_DAYS_INFO = 30
KEEP_DAYS_WARN = 90

SCHEMA = """
CREATE TABLE IF NOT EXISTS ops_events (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 at REAL NOT NULL,
 level TEXT NOT NULL CHECK (level IN ('info', 'warn', 'error', 'crit')),
 source TEXT NOT NULL,
 kind TEXT NOT NULL DEFAULT '',
 broker_id INTEGER,
 ref TEXT NOT NULL DEFAULT '',
 title TEXT NOT NULL DEFAULT '',
 detail TEXT NOT NULL DEFAULT '',
 topic TEXT,
 delivered TEXT CHECK (delivered IS NULL OR delivered IN ('ok', 'fail')),
 send_error TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_ops_events_at ON ops_events(at);
CREATE INDEX IF NOT EXISTS idx_ops_events_broker_at ON ops_events(broker_id, at);
CREATE INDEX IF NOT EXISTS idx_ops_events_ref ON ops_events(ref);
"""

# 0905123456, 090 512 3456, 090.512.3456, +84 905 123 456, 84905123456: keep the first 3 digits, hide the rest.
_PHONE = re.compile(r"(?<![\d*])(?:\+?84|0)(?:[\s.\-]?\d){8,10}(?!\d)")


def mask_phone(text):
    def _one(m):
        digits = re.sub(r"\D", "", m.group(0))
        return digits[:3] + "***"
    return _PHONE.sub(_one, str(text if text is not None else ""))


def mask(text):
    """Bot tokens -> ***, phone numbers -> first 3 digits + ***."""
    return mask_phone(redact(str(text if text is not None else "")))


def ensure(conn):
    conn.executescript(SCHEMA)


def _missing_table(exc):
    return isinstance(exc, sqlite3.OperationalError) and "no such table" in str(exc).lower()


def _int_or_none(value):
    if isinstance(value, bool):
        return None
    try:
        v = int(value)
    except (TypeError, ValueError):
        return None
    return v if v > 0 else None


def _strip_lead(line):
    """Drop leading emoji, symbols and spaces (ℹ️ is a letter to Python, so the code point is tested too)."""
    i = 0
    while i < len(line) and not ((line[i].isalnum() and ord(line[i]) < 0x2000) or line[i] in "/«([\"'"):
        i += 1
    return line[i:]


def title_of(text):
    """First non-empty line, without the leading emoji / symbols and the [Bản thử] label, cut to TITLE_MAX."""
    for line in str(text or "").splitlines():
        line = line.strip()
        if line.startswith("[") and "]" in line[:20]:
            line = line.split("]", 1)[1].strip()
        line = _strip_lead(line).strip()
        if line:
            return mask(line)[:TITLE_MAX]
    return ""


# ------------------------------------------------------------------ writers (never raise)
def record(level, source, kind="", title="", *, detail="", broker_id=None, ref="", topic=None, delivered=None,
           send_error="", at=None, path=None):
    """One ops_events row; returns its id, or None when nothing was written. Never raises."""
    try:
        if level not in LEVELS:
            level = "info"
        if source not in SOURCES:
            source = "system"
        if delivered not in (None, "ok", "fail"):
            delivered = "ok" if delivered is True else "fail" if delivered is False else None
        args = (float(time.time() if at is None else at), level, source, str(kind or "")[:KIND_MAX],
                _int_or_none(broker_id), str(ref or "")[:REF_MAX], mask(title)[:TITLE_MAX],
                mask(detail)[:DETAIL_MAX], (str(topic) if topic else None), delivered,
                str(send_error or "")[:KIND_MAX])
        sql = ("INSERT INTO ops_events (at, level, source, kind, broker_id, ref, title, detail, topic, delivered,"
               " send_error) VALUES (?,?,?,?,?,?,?,?,?,?,?)")
        with closing(core.connect(path)) as conn:
            try:
                cur = conn.execute(sql, args)
            except sqlite3.OperationalError as exc:
                if not _missing_table(exc):
                    raise
                ensure(conn)
                cur = conn.execute(sql, args)
            conn.commit()
            return int(cur.lastrowid)
    except Exception as exc:  # noqa: BLE001 - the log of the ops side must never break a send
        log.warning("ops_events: row not written: %s", type(exc).__name__)
        return None


def mark_delivered(event_id, ok, send_error="", path=None):
    """Set delivered once (NULL -> ok|fail). True when a row changed. Never raises."""
    try:
        if not _int_or_none(event_id):
            return False
        with closing(core.connect(path)) as conn:
            n = conn.execute("UPDATE ops_events SET delivered=?, send_error=? WHERE id=? AND delivered IS NULL",
                             ("ok" if ok else "fail", "" if ok else str(send_error or "")[:KIND_MAX],
                              int(event_id))).rowcount
            conn.commit()
            return bool(n)
    except Exception as exc:  # noqa: BLE001
        log.warning("ops_events: delivered not set: %s", type(exc).__name__)
        return False


def purge(now=None, path=None):
    """info older than 30 days, warn/error/crit older than 90 days. Rows deleted; never raises."""
    now = float(time.time() if now is None else now)
    try:
        with closing(core.connect(path)) as conn:
            try:
                n = conn.execute("DELETE FROM ops_events WHERE (level = 'info' AND at < ?) OR at < ?",
                                 (now - KEEP_DAYS_INFO * 86400, now - KEEP_DAYS_WARN * 86400)).rowcount
            except sqlite3.OperationalError as exc:
                if not _missing_table(exc):
                    raise
                n = 0
            conn.commit()
    except Exception as exc:  # noqa: BLE001
        log.warning("ops_events: purge failed: %s", type(exc).__name__)
        return 0
    if n:
        log.info("ops_events: purged %s", n)
    return n


# ------------------------------------------------------------------ readers
def rows(conn, where="1=1", args=(), limit=1000):
    """Newest first; [] when the table does not exist yet."""
    try:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM ops_events WHERE %s ORDER BY at DESC, id DESC LIMIT ?" % where, tuple(args) + (int(limit),))]
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            return []
        raise


# ------------------------------------------------------------------ pure rules
_SHARE_PATH = re.compile(r"^/s/([^/]+)(/.*)?$")


def renter_page_line(method, path, status):
    """(level, title) for an error answer of the public renter page /s/<token>[/...], else None.
    >= 500 -> error; 4xx except 404 (an old link) and 429 (rate limit) -> warn. The token is cut to 6 characters."""
    try:
        status = int(status)
    except (TypeError, ValueError):
        return None
    m = _SHARE_PATH.match(str(path or ""))
    if not m or status < 400 or status in (404, 429):
        return None
    token = m.group(1)
    short = "/s/%s…%s" % (token[:6], m.group(2) or "")
    return ("error" if status >= 500 else "warn"), "%s %s · %d" % (str(method or "GET")[:8], short[:80], status)
