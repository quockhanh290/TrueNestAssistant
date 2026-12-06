"""PILOTLOG (Khanh 06/12): during the broker trial, read which broker hit which error at which step, and what the bot
answered him.

Two small tables of their own, created on the first write (no change to a shared table):
  * pilot_errors: one row per failure seen by the bot (on_error), the webapp (an answer >= 500, or >= 400 except
    401/404 for a signed-in broker), the AI ledger (a call refused by a cap, or a failed call) and the outbox (a row of
    an unknown kind dropped).  detail is cut to 500 characters after db.logsetup.redact (no bot token ever stored).
  * bot_reply_log: the text of every message Daisy sends or edits in a broker's private chat (one point:
    tgkit/reply_log_request.py around the Bot API transport), cut to 1000 characters.
Both keep 30 days (purge(), called by the daily intake-events purge job of bot.py).

Logic only: no telegram import, no HTTP. Writers never raise: a failure here is logged and the caller goes on.
Readers treat a missing table as «nothing yet».
"""
import logging
import re
import sqlite3
import time
from contextlib import closing

from . import core
from .logsetup import redact

log = logging.getLogger(__name__)

SOURCES = ("bot", "webapp", "ai", "outbox")
KEEP_DAYS = 30
DETAIL_MAX = 500
TEXT_MAX = 1000
STEP_MAX = 120
KIND_MAX = 80

SCHEMA = """
CREATE TABLE IF NOT EXISTS pilot_errors (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 at REAL NOT NULL,
 broker_id INTEGER,
 source TEXT NOT NULL CHECK (source IN ('bot', 'webapp', 'ai', 'outbox')),
 step TEXT NOT NULL DEFAULT '',
 kind TEXT NOT NULL DEFAULT '',
 detail TEXT NOT NULL DEFAULT '',
 update_id INTEGER
);
CREATE INDEX IF NOT EXISTS idx_pilot_errors_broker_at ON pilot_errors(broker_id, at);
CREATE INDEX IF NOT EXISTS idx_pilot_errors_at ON pilot_errors(at);
CREATE TABLE IF NOT EXISTS bot_reply_log (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 broker_id INTEGER NOT NULL,
 chat_id INTEGER NOT NULL,
 at REAL NOT NULL,
 kind TEXT NOT NULL,
 text TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_bot_reply_log_broker_at ON bot_reply_log(broker_id, at);
CREATE INDEX IF NOT EXISTS idx_bot_reply_log_at ON bot_reply_log(at);
"""


def ensure(conn):
    conn.executescript(SCHEMA)


def _missing_table(exc):
    return isinstance(exc, sqlite3.OperationalError) and "no such table" in str(exc).lower()


def _insert(sql, args, path):
    with closing(core.connect(path)) as conn:
        try:
            conn.execute(sql, args)
        except sqlite3.OperationalError as exc:
            if not _missing_table(exc):
                raise
            ensure(conn)
            conn.execute(sql, args)
        conn.commit()


def _int_or_none(value):
    try:
        v = int(value)
    except (TypeError, ValueError):
        return None
    return v if not isinstance(value, bool) else None


def _cut(text, limit):
    return redact(str(text if text is not None else ""))[:limit]


# ------------------------------------------------------------------ writers (never raise)
def record_error(source, *, broker_id=None, step="", kind="", detail="", update_id=None, at=None, path=None):
    """One pilot_errors row. True when written. Never raises."""
    try:
        if source not in SOURCES:
            raise ValueError("unknown source %r" % (source,))
        bid = _int_or_none(broker_id)
        _insert("INSERT INTO pilot_errors (at, broker_id, source, step, kind, detail, update_id)"
                " VALUES (?,?,?,?,?,?,?)",
                (float(time.time() if at is None else at), bid if bid and bid > 0 else None, source,
                 _cut(step, STEP_MAX), _cut(kind, KIND_MAX), _cut(detail, DETAIL_MAX), _int_or_none(update_id)),
                path)
        return True
    except Exception as exc:  # noqa: BLE001 - the log of errors must never become an error
        log.warning("pilot_log: error row not written: %s", type(exc).__name__)
        return False


def record_reply(broker_id, chat_id, kind, text, *, at=None, path=None):
    """One bot_reply_log row. True when written. Never raises."""
    try:
        bid, cid = _int_or_none(broker_id), _int_or_none(chat_id)
        if not bid or bid <= 0 or cid is None:
            return False
        _insert("INSERT INTO bot_reply_log (broker_id, chat_id, at, kind, text) VALUES (?,?,?,?,?)",
                (bid, cid, float(time.time() if at is None else at), str(kind)[:KIND_MAX],
                 _cut(text, TEXT_MAX)), path)
        return True
    except Exception as exc:  # noqa: BLE001
        log.warning("pilot_log: reply row not written: %s", type(exc).__name__)
        return False


def purge(now=None, keep_days=KEEP_DAYS, path=None):
    """Delete rows older than keep_days (a row exactly keep_days old stays). (errors, replies) deleted; never raises."""
    cutoff = float(time.time() if now is None else now) - keep_days * 86400
    out = []
    try:
        with closing(core.connect(path)) as conn:
            for table in ("pilot_errors", "bot_reply_log"):
                try:
                    out.append(conn.execute("DELETE FROM %s WHERE at < ?" % table, (cutoff,)).rowcount)
                except sqlite3.OperationalError as exc:
                    if not _missing_table(exc):
                        raise
                    out.append(0)
            conn.commit()
    except Exception as exc:  # noqa: BLE001
        log.warning("pilot_log: purge failed: %s", type(exc).__name__)
        return (0, 0)
    if any(out):
        log.info("pilot_log: purged errors=%s replies=%s", out[0], out[1])
    return tuple(out)


# ------------------------------------------------------------------ what to log (pure rules)
# Bot API method -> (kind stored, where the visible text is).  Anything else (reactions, answers, getters) is not a reply.
_REPLY_ENDPOINTS = {
    "sendMessage": ("send", "text"), "editMessageText": ("edit", "text"),
    "sendPhoto": ("send_photo", "caption"), "sendDocument": ("send_document", "caption"),
    "sendVideo": ("send_video", "caption"), "sendAnimation": ("send_animation", "caption"),
    "sendVoice": ("send_voice", "caption"), "sendAudio": ("send_audio", "caption"),
    "editMessageCaption": ("edit_caption", "caption"), "sendMediaGroup": ("send_album", "media"),
    "sendLocation": ("send_location", None), "sendContact": ("send_contact", None),
}


def reply_from_request(endpoint, params):
    """(chat_id, kind, text) when this Bot API call puts a visible message in a private chat, else None.
    Private chat = numeric chat_id > 0; a Business connection (a customer's chat in the secretary) is not the broker."""
    spec = _REPLY_ENDPOINTS.get(endpoint)
    if spec is None or not isinstance(params, dict) or params.get("business_connection_id"):
        return None
    cid = _int_or_none(params.get("chat_id"))
    if cid is None or cid <= 0:
        return None
    kind, field = spec
    if field == "media":
        media = params.get("media")
        caps = [str(m.get("caption")) for m in media if isinstance(m, dict) and m.get("caption")] \
            if isinstance(media, (list, tuple)) else []
        n = len(media) if isinstance(media, (list, tuple)) else 0
        text = "[%d ảnh] %s" % (n, " | ".join(caps)) if caps else "[%d ảnh]" % n
    elif field is None:
        text = ""
    else:
        text = str(params.get(field) or "")
    return cid, kind, text


_CB_HEAD = re.compile(r"^[A-Za-z_]+")
_MSG_TYPES = ("photo", "document", "video", "voice", "audio", "animation", "sticker", "video_note", "location",
              "contact", "venue", "poll")


def update_step(update):
    """Where the broker was when an update failed: «nút <prefix>», «lệnh /x», «tin <type>», or «khác». Duck-typed."""
    try:
        q = getattr(update, "callback_query", None)
        if q is not None:
            data = str(getattr(q, "data", "") or "")
            head = data.split(":", 1)[0]
            m = _CB_HEAD.match(head)
            return "nút " + ((m.group(0).rstrip("_") if m else head[:20]) or "?")
        msg = getattr(update, "effective_message", None)
        if msg is None:
            return "khác"
        text = getattr(msg, "text", None)
        forwarded = getattr(msg, "forward_origin", None) is not None
        if isinstance(text, str) and text.startswith("/"):
            return "lệnh " + text.split()[0].split("@", 1)[0][:40]
        kind = "chữ" if isinstance(text, str) and text else None
        if kind is None:
            for name in _MSG_TYPES:
                if getattr(msg, name, None):
                    kind = name
                    break
        return ("tin chuyển tiếp " if forwarded else "tin ") + (kind or "khác")
    except Exception:  # noqa: BLE001
        return "khác"


def broker_of_update(update):
    """effective_user.id of an update, or None. Duck-typed, never raises."""
    try:
        return _int_or_none(getattr(getattr(update, "effective_user", None), "id", None))
    except Exception:  # noqa: BLE001
        return None


def webapp_should_record(status, broker_id):
    """>= 500 always (broker may be unknown); >= 400 except 401/404 only for a signed-in broker."""
    try:
        status = int(status)
    except (TypeError, ValueError):
        return False
    if status >= 500:
        return True
    return status >= 400 and status not in (401, 404) and bool(_int_or_none(broker_id))


# ------------------------------------------------------------------ readers
def _rows(conn, sql, args):
    try:
        return [dict(r) for r in conn.execute(sql, args)]
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            return []
        raise


def _conn_rows(sql, args, path):
    with closing(core.connect(path)) as conn:      # core.connect already gives sqlite3.Row rows
        return _rows(conn, sql, args)


def recent_errors(broker_id, limit=20, path=None):
    """Newest first. [] when the table does not exist yet; raises on any other database error."""
    return _conn_rows("SELECT at, source, step, kind, detail FROM pilot_errors WHERE broker_id = ?"
                      " ORDER BY at DESC, id DESC LIMIT ?", (int(broker_id), int(limit)), path)


def recent_replies(broker_id, limit=20, path=None):
    """Newest first, same rules as recent_errors."""
    return _conn_rows("SELECT at, kind, text FROM bot_reply_log WHERE broker_id = ?"
                      " ORDER BY at DESC, id DESC LIMIT ?", (int(broker_id), int(limit)), path)


def detail_block(broker_id, limit=20, path=None):
    """{"errors": [...] | None, "replies": [...] | None} for the admin screen; None = that part was unreadable."""
    out = {}
    for key, fn in (("errors", recent_errors), ("replies", recent_replies)):
        try:
            out[key] = fn(broker_id, limit, path)
        except Exception as exc:  # noqa: BLE001
            log.warning("pilot_log: %s unreadable: %s", key, type(exc).__name__)
            out[key] = None
    return out


# Order inside one second: what the broker sent, then the bot's answer, then the error.
_RANK = {"in": 0, "reply": 1, "error": 2}


def timeline(conn, broker_id, since):
    """intake_events + bot_reply_log + pilot_errors of one broker from `since` (epoch), oldest first.
    Each item: {"at", "who": in|reply|error, "what", "text"}. Missing tables are skipped."""
    bid = int(broker_id)
    conn.row_factory = sqlite3.Row
    items = []
    for r in _rows(conn, "SELECT id, received_at AS at, kind, text, caption, callback_data, door, status"
                         " FROM intake_events WHERE broker_id = ? AND received_at >= ?", (bid, since)):
        body = r["callback_data"] or r["text"] or r["caption"] or ""
        what = r["kind"] + ((" · " + r["door"]) if r["door"] else "")
        items.append({"at": r["at"], "who": "in", "what": what, "text": body, "_id": r["id"]})
    for r in _rows(conn, "SELECT id, at, kind, text FROM bot_reply_log WHERE broker_id = ? AND at >= ?",
                   (bid, since)):
        items.append({"at": r["at"], "who": "reply", "what": r["kind"], "text": r["text"], "_id": r["id"]})
    for r in _rows(conn, "SELECT id, at, source, step, kind, detail FROM pilot_errors WHERE broker_id = ? AND at >= ?",
                   (bid, since)):
        items.append({"at": r["at"], "who": "error", "what": "%s · %s · %s" % (r["source"], r["step"], r["kind"]),
                      "text": r["detail"], "_id": r["id"]})
    items.sort(key=lambda x: (float(x["at"]), _RANK[x["who"]], x["_id"]))
    for x in items:
        del x["_id"]
    return items
