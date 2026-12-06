"""RENTERGATE (Khanh 05/12): who may use the renter bot and the renter mini app during the broker trial.

One rule for both renter doors (renter bot updates, renter mini app API). Admin setting RENTERGATE_MODE:

1. only renters who came through a broker's link (default);
2. mode 1 + members of one Telegram renter test group RENTERGATE_CHAT_ID (Bot API getChatMember);
3. open to every renter.

In every mode the admin (ADMIN_TELEGRAM_ID) and the owner test accounts (UNLIMITED_TELEGRAM_IDS) pass.

"Came through a broker's link" = one of:
- /start m_<code>: a shortlist handoff saved on a broker's page /m/<name> (row in broker_page_handoff, any age);
- /start mb_<slug>: the «no fitting home» link of a broker page /m/<slug> (row in broker_pages);
- /start k_<code>: «Xin xem» on the public /kho page, the code naming a live kho entry (Khanh 05/12);
- a broker-linked record that is valid for good: renter_gate_pass (written the first time one of the two links above
  is used), an open renter request (open / proposed / chosen, not expired), a /s/ booking signed by this renter
  (share_bookings.renter_telegram_id), or a broker contact record (renter_contact_intents of one of his requests).
The landing page and a bare t.me link are NOT broker links.

The public pages /s/<token> and /m/<name> never call this module. Data is never touched.
Mode 2 keeps the group_gate semantics (core/group_gate.py on claude/groupgate-0512, not on main yet, hence a copy):
pass cached 10 min, refusal 1 min, Telegram error -> member confirmed within 24 h passes.
"""
import json
import logging
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import closing

log = logging.getLogger("rentergate")

MODE_BROKER_LINK, MODE_GROUP, MODE_OPEN = 1, 2, 3
GATE_GROUP = -3          # renter bot: after the group guard (-5), before the flood gate (-2) and every handler
POSITIVE_TTL = 600
NEGATIVE_TTL = 60
GRACE_SECONDS = 24 * 3600
NOTICE_GAP = 60
HTTP_TIMEOUT = 5
OK_STATUSES = frozenset({"creator", "administrator", "member"})
OPEN_REQUEST_STATUSES = ("open", "proposed", "chosen")

_clock = time.time
_lock = threading.Lock()
_cache = {}        # uid -> (member: bool, checked_at)
_last_ok = {}      # uid -> last time Telegram confirmed membership
_notice_at = {}    # uid -> last refusal reply to a non-/start message


def reset_state():
    """Tests: forget everything this module remembers."""
    with _lock:
        _cache.clear()
        _last_ok.clear()
        _notice_at.clear()


# --- settings -----------------------------------------------------------------------------------------------------

def mode():
    from db import settings as db_settings
    try:
        value = int(db_settings.get("RENTERGATE_MODE"))
    except (TypeError, ValueError):
        return MODE_BROKER_LINK
    return value if value in (MODE_BROKER_LINK, MODE_GROUP, MODE_OPEN) else MODE_BROKER_LINK


def group_id():
    from db import settings as db_settings
    raw = str(db_settings.get("RENTERGATE_CHAT_ID") or "").strip()
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if value < 0 else None


def exempt(uid):
    from core import config
    from db import gate
    return config.is_admin(uid) or gate.is_unlimited(uid)


# --- broker links and the records that keep a renter valid -------------------------------------------------------

def _connect(path=None):
    from db.core import connect
    return connect(path)


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS renter_gate_pass (renter_telegram_id INTEGER PRIMARY KEY,"
                 " source TEXT NOT NULL, first_at REAL NOT NULL)")


def broker_link_source(start_arg, path=None):
    """'m' / 'mb' when the /start argument names a real broker link, else None."""
    arg = str(start_arg or "").strip()
    try:
        if arg.startswith("m_"):
            from renter.renter_mhand import START_RE
            match = START_RE.match(arg)
            if not match:
                return None
            with closing(_connect(path)) as conn:
                row = conn.execute("SELECT 1 FROM broker_page_handoff WHERE code = ?", (match.group(1),)).fetchone()
            return "m" if row else None
        if arg.startswith("k_"):   # Khanh 05/12: «Xin xem» on the public /kho page counts as a broker link
            from db import public_stock
            return "k" if public_stock.entry_from_start_code(arg, path) is not None else None
        if arg.startswith("mb_"):
            from db import broker_page as bp
            return "mb" if bp.broker_id_for_slug(arg[3:], path) is not None else None
    except sqlite3.OperationalError:
        return None
    return None


def record_pass(uid, source, path=None):
    with closing(_connect(path)) as conn:
        _ensure(conn)
        conn.execute("INSERT OR IGNORE INTO renter_gate_pass (renter_telegram_id, source, first_at) VALUES (?,?,?)",
                     (uid, source, _clock()))
        conn.commit()


_PASS_QUERIES = (
    "SELECT 1 FROM renter_gate_pass WHERE renter_telegram_id = ?",
    "SELECT 1 FROM renter_requests WHERE renter_telegram_id = ? AND status IN (%s) AND expires_at > ?"
    % ",".join("'%s'" % s for s in OPEN_REQUEST_STATUSES),
    "SELECT 1 FROM share_bookings WHERE renter_telegram_id = ?",
    "SELECT 1 FROM renter_contact_intents i JOIN renter_requests r ON r.id = i.request_id"
    " WHERE r.renter_telegram_id = ?",
)


def has_pass(uid, path=None):
    """A broker-linked record that keeps this renter valid for good (see the module docstring)."""
    now = time.time()
    with closing(_connect(path)) as conn:
        for sql in _PASS_QUERIES:
            args = (uid, now) if "expires_at" in sql else (uid,)
            try:
                if conn.execute(sql + " LIMIT 1", args).fetchone():
                    return True
            except sqlite3.OperationalError:     # table not created yet on this database
                continue
    return False


# --- the decision -------------------------------------------------------------------------------------------------

def _pre(uid, start_arg=None):
    """(decided, allowed, chat). decided=False means Telegram must be asked about `chat` (mode 2 only)."""
    if not isinstance(uid, int) or isinstance(uid, bool) or uid <= 0:
        return True, False, None
    source = broker_link_source(start_arg) if start_arg else None
    if source:
        try:
            record_pass(uid, source)
        except sqlite3.Error:
            log.warning("rentergate: pass for %s not recorded", uid, exc_info=True)
        return True, True, None
    current = mode()
    if current == MODE_OPEN or exempt(uid) or has_pass(uid):
        return True, True, None
    if current != MODE_GROUP:
        return True, False, None
    chat = group_id()
    if chat is None:
        log.warning("rentergate: mode 2 but RENTERGATE_CHAT_ID is empty or invalid")
        return True, False, None
    now = _clock()
    with _lock:
        hit = _cache.get(uid)
    if hit is not None:
        ok, at = hit
        if now - at < (POSITIVE_TTL if ok else NEGATIVE_TTL):
            return True, ok, chat
    return False, False, chat


def _post(uid, outcome, error=None):
    """outcome True / False from Telegram, None = Telegram error (24 h grace)."""
    now = _clock()
    with _lock:
        if outcome is None:
            last = _last_ok.get(uid)
            ok = last is not None and now - last < GRACE_SECONDS
            log.warning("rentergate: getChatMember failed for %s (%s): %s", uid, error,
                        "let through, member within 24 h" if ok else "blocked")
            return ok
        _cache[uid] = (outcome, now)
        if outcome:
            _last_ok[uid] = now
    return outcome


def _not_member_text(desc):
    d = str(desc).lower()
    return any(s in d for s in ("user not found", "participant_id_invalid", "member not found",
                                "user_not_participant"))


def _fetch_http(chat, uid):
    """Sync getChatMember with the renter bot token (the renter bot must be in the renter test group)."""
    token = os.environ.get("RENTER_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("no renter bot token")
    url = ("https://api.telegram.org/bot%s/getChatMember?%s"
           % (token, urllib.parse.urlencode({"chat_id": chat, "user_id": uid})))
    try:
        with urllib.request.urlopen(url, timeout=HTTP_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8"))
        except Exception:
            raise RuntimeError("HTTP %s" % e.code) from None
    if body.get("ok"):
        res = body.get("result") or {}
        return res.get("status") if res.get("status") != "restricted" or res.get("is_member") else "left"
    if body.get("error_code") == 400 and _not_member_text(body.get("description")):
        return "left"
    raise RuntimeError(str(body.get("description") or "telegram error"))


def allowed(uid, start_arg=None, fetch=None):
    """Sync check (webapp). fetch(chat, uid) -> status string; tests pass a fake."""
    decided, ok, chat = _pre(uid, start_arg)
    if decided:
        return ok
    try:
        outcome = str((fetch or _fetch_http)(chat, uid) or "").lower() in OK_STATUSES
    except Exception as e:  # noqa: BLE001 - network / Telegram error -> grace rule
        return _post(uid, None, e)
    return _post(uid, outcome)


async def allowed_async(uid, bot, start_arg=None):
    """Async check for the renter bot process: bot.get_chat_member, same rule as allowed()."""
    decided, ok, chat = _pre(uid, start_arg)
    if decided:
        return ok
    try:
        member = await bot.get_chat_member(chat, uid)
        status = str(getattr(member, "status", "") or "").lower()
        outcome = status in OK_STATUSES or (status == "restricted" and bool(getattr(member, "is_member", False)))
    except Exception as e:  # noqa: BLE001
        if e.__class__.__name__ == "BadRequest" and _not_member_text(e):
            outcome = False
        else:
            return _post(uid, None, e)
    return _post(uid, outcome)


# --- texts and doors ----------------------------------------------------------------------------------------------

def lang_of(language_code):
    return "vi" if str(language_code or "").lower().startswith("vi") else "en"


def refusal_text(lang):
    from renter import renter_text
    return renter_text.rentergate_text(lang)


def app_refusal():
    """The renter mini app 403 body."""
    return {"error": "renter_closed", "error_vi": refusal_text("vi"), "error_en": refusal_text("en")}


def notice_due(uid):
    now = _clock()
    with _lock:
        last = _notice_at.get(uid)
        if last is not None and now - last < NOTICE_GAP:
            return False
        _notice_at[uid] = now
    return True


def start_arg_of(text):
    """'/start m_abc' or '/start@bot m_abc' -> 'm_abc'; anything else -> None."""
    parts = str(text or "").strip().split()
    if len(parts) >= 2 and parts[0].split("@", 1)[0] == "/start":
        return parts[1]
    return None


async def bot_gate(update, context):
    """TypeHandler for the renter bot (GATE_GROUP). Private chats only; groups stay with core.group_guard."""
    from telegram.ext import ApplicationHandlerStop
    user = getattr(update, "effective_user", None)
    chat = getattr(update, "effective_chat", None)
    message = getattr(update, "message", None) or getattr(update, "edited_message", None)
    query = getattr(update, "callback_query", None)
    if user is None or (message is None and query is None):
        return
    if chat is not None and getattr(chat, "type", "private") != "private":
        return
    text = getattr(message, "text", None) if message is not None else None
    if await allowed_async(user.id, context.bot, start_arg=start_arg_of(text)):
        return
    line = refusal_text(lang_of(getattr(user, "language_code", None)))
    if query is not None:
        try:
            await query.answer(line[:200], show_alert=True)
        except Exception:  # noqa: BLE001
            log.debug("rentergate: callback answer failed", exc_info=True)
        raise ApplicationHandlerStop
    is_start = str(text or "").startswith("/start")
    if is_start or notice_due(user.id):
        try:
            await message.reply_text(line)
        except Exception:  # noqa: BLE001
            log.info("rentergate: refusal to %s not delivered", user.id, exc_info=True)
    raise ApplicationHandlerStop


def install(app):
    from telegram import Update
    from telegram.ext import TypeHandler
    app.add_handler(TypeHandler(Update, bot_gate), group=GATE_GROUP)
