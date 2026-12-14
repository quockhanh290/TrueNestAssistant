"""RENTERGATE (Khanh 05/12): who may use the renter bot and the renter mini app during the broker trial.

One rule for both renter doors (renter bot updates, renter mini app API). Admin setting RENTERGATE_MODE:

1. only renters who came through a broker's link (default);
2. mode 1 + members of one Telegram renter test group RENTERGATE_CHAT_ID (Bot API getChatMember);
3. open to every renter.

In every mode the admin (ADMIN_TELEGRAM_ID) and the owner test accounts (UNLIMITED_TELEGRAM_IDS) pass.

"Came through a broker's link" = one of:
- /start m_<code>: a shortlist handoff saved on a broker's page /m/<name> (row in broker_page_handoff, any age);
- /start mb_<slug>: the «no fitting home» link of a broker page /m/<slug> (row in broker_pages);
- /start s_<token>: the «Tạo yêu cầu thuê nhà» button of a live /s/ page (db.share_entry: token live, broker not shut
  out by GROUPGATE, per-broker daily cap SHARE_START_DAILY_CAP; also writes the source broker of the renter's next
  request) (Khanh 09/12);
- /start k_<code>: «Xin xem» on the public /kho page, the code naming a live kho entry (Khanh 05/12);
- /start b_<code>: «Nhận báo qua Telegram» on the sent screen of a /s/ booking made on the web, the code unused and not
  expired (db.share_notify, WEBNOTIFY 12/12);
- a broker-linked record that is valid for good: renter_gate_pass (written the first time one of the two links above
  is used), an open renter request (open / proposed / chosen, not expired), a /s/ booking signed by this renter
  (share_bookings.renter_telegram_id), or a broker contact record (renter_contact_intents of one of his requests).
The landing page and a bare t.me link are NOT broker links.

The public pages /s/<token> and /m/<name> never call this module. Data is never touched.
Mode 2 uses GROUPGATE's membership rule and getChatMember call (core/group_gate.py: member_ok, NotMember, _fetch_http
with the renter bot token) with its own cache: pass 10 min, refusal 1 min, Telegram error -> member confirmed within
24 h passes. Mode 2 with no valid group id blocks everyone outside the other rules and tells ops once (like GROUPGATE).
The refusal line goes out at most once per 60 s per renter, for every message including /start.
"""
import logging
import os
import sqlite3
import threading
import time
from contextlib import closing

log = logging.getLogger("rentergate")

MODE_BROKER_LINK, MODE_GROUP, MODE_OPEN = 1, 2, 3
GATE_GROUP = -4          # renter bot: after the group guard (-5), before renter consent (-3)
POSITIVE_TTL = 600
NEGATIVE_TTL = 60
GRACE_SECONDS = 24 * 3600
NOTICE_GAP = 60
ALERT_MAX = 200          # Telegram callback alert text limit
OPEN_REQUEST_STATUSES = ("open", "proposed", "chosen")

_clock = time.time
_lock = threading.Lock()
_cache = {}        # uid -> (member: bool, checked_at)
_last_ok = {}      # uid -> last time Telegram confirmed membership
_chat_seen = [None]  # the group id the two dicts above were filled for; a different id wipes them
_notice_at = {}    # uid -> last refusal reply (any message, /start included)
_ops_warned = [False]


def reset_state():
    """Tests: forget everything this module remembers."""
    with _lock:
        _cache.clear()
        _last_ok.clear()
        _chat_seen[0] = None
        _notice_at.clear()
        _ops_warned[0] = False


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
        if arg.startswith("b_"):   # WEBNOTIFY 12/12: «Nhận báo qua Telegram» of a /s/ booking made on the web
            from db import share_notify
            return "b" if share_notify.live(arg, path=path) else None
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

def _note_bad_code(uid):
    try:
        from webapp import public_rate
        public_rate.note_bad_link_code(uid)
    except Exception:
        log.warning("rentergate: bad-code count failed", exc_info=True)


def _pre(uid, start_arg=None):
    """(decided, allowed, chat). decided=False means Telegram must be asked about `chat` (mode 2 only)."""
    if not isinstance(uid, int) or isinstance(uid, bool) or uid <= 0:
        return True, False, None
    if start_arg and str(start_arg).startswith("s_"):
        # SHAREENTRY 09/12: the /s/ page's «Tạo yêu cầu thuê nhà» button. A live token of a broker inside the test group
        # gives the broker-link pass (and the source); over the broker's daily cap the pass is still given but no source is
        # written (TERMS8, Điều 8.5); a bad token is a bare /start.
        from db import share_entry
        try:
            if share_entry.grant(uid, start_arg):
                record_pass(uid, "s")
                return True, True, None
        except sqlite3.Error:
            log.warning("rentergate: s_ entry for %s not recorded", uid, exc_info=True)
        if share_entry.live_page(start_arg) is None:
            _note_bad_code(uid)
        start_arg = None
    source = broker_link_source(start_arg) if start_arg else None
    if source:
        try:
            record_pass(uid, source)
        except sqlite3.Error:
            log.warning("rentergate: pass for %s not recorded", uid, exc_info=True)
        return True, True, None
    if start_arg and str(start_arg).startswith(("m_", "k_", "mb_", "b_")):
        _note_bad_code(uid)   # OPS2 06/12: a deep-link code that names nothing
    current = mode()
    if current == MODE_OPEN or exempt(uid) or has_pass(uid):
        return True, True, None
    if current != MODE_GROUP:
        return True, False, None
    chat = group_id()
    if chat is None:
        _warn_ops_no_group()
        return True, False, None
    now = _clock()
    with _lock:
        if _chat_seen[0] is not None and _chat_seen[0] != chat:
            # RENTERGATE_CHAT_ID changed in Quan tri: answers (and the 24 h grace memory) belong to the old group
            _cache.clear()
            _last_ok.clear()
        _chat_seen[0] = chat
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


def _warn_ops_no_group():
    """Mode 2 with no valid group id: renters outside the other rules are blocked; ops is told once per process."""
    with _lock:
        if _ops_warned[0]:
            return
        _ops_warned[0] = True
    log.error("rentergate: mode 2 but RENTERGATE_CHAT_ID is empty or invalid -> renters without a broker link are blocked")

    def _send():
        try:
            from renter import renter_text
            from tgkit.admin_notify import send_ops_sync
            send_ops_sync(renter_text.RENTERGATE_OPS_NO_GROUP, [])
        except Exception:  # noqa: BLE001 - the log line above is the fallback
            log.warning("rentergate: ops notice failed", exc_info=True)

    threading.Thread(target=_send, name="rentergate-ops", daemon=True).start()


def _fetch_http(chat, uid):
    """Sync getChatMember with the renter bot token (the renter bot must be in the renter test group).
    The HTTP call and its answers are GROUPGATE's: core.group_gate._fetch_http with the renter token."""
    from core import group_gate
    token = os.environ.get("RENTER_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("no renter bot token")
    return group_gate._fetch_http(chat, uid, token=token)


def allowed(uid, start_arg=None, fetch=None):
    """Sync check (webapp). fetch(chat, uid) -> (status, is_member) or a status string; tests pass a fake.
    Membership rule, NotMember and the not-member texts come from core.group_gate (one rule for both gates)."""
    from core import group_gate
    decided, ok, chat = _pre(uid, start_arg)
    if decided:
        return ok
    try:
        answer = (fetch or _fetch_http)(chat, uid)
        status, is_member = answer if isinstance(answer, tuple) else (answer, None)
        outcome = group_gate.member_ok(status, is_member)
    except group_gate.NotMember:
        outcome = False
    except Exception as e:  # noqa: BLE001 - network / Telegram error -> grace rule
        return _post(uid, None, e)
    return _post(uid, outcome)


async def allowed_async(uid, bot, start_arg=None):
    """Async check for the renter bot process: bot.get_chat_member, same rule as allowed()."""
    from core import group_gate
    decided, ok, chat = _pre(uid, start_arg)
    if decided:
        return ok
    try:
        member = await bot.get_chat_member(chat, uid)
        outcome = group_gate.member_ok(getattr(member, "status", None), getattr(member, "is_member", None))
    except Exception as e:  # noqa: BLE001
        if e.__class__.__name__ == "BadRequest" and group_gate._not_member_text(str(e)):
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
    lang = lang_of(getattr(user, "language_code", None))
    line = refusal_text(lang)
    try:        # RENTWAIT 13/12: keep who was turned away (never a broker / admin) to tell him once we open
        from db import rentwait
        rentwait.note_blocked(user.id, getattr(chat, "id", None) or user.id, lang)
    except Exception:  # noqa: BLE001 - the refusal still goes out
        log.warning("rentergate: waitlist note for %s failed", user.id, exc_info=True)
    due = notice_due(user.id)          # one refusal per NOTICE_GAP per renter, /start included (review 05/12)
    if query is not None:
        try:
            if due and len(line) <= ALERT_MAX:
                await query.answer(line, show_alert=True)
            else:
                await query.answer()      # stop the button spinner without repeating the line
                if due:
                    # RENTWAIT 13/12: the approved line is longer than Telegram's 200-char alert; never cut it, send it whole
                    await context.bot.send_message(chat_id=getattr(chat, "id", None) or user.id, text=line)
        except Exception:  # noqa: BLE001
            log.debug("rentergate: callback answer failed", exc_info=True)
        raise ApplicationHandlerStop
    if due:
        try:
            await message.reply_text(line)
        except Exception:  # noqa: BLE001
            log.info("rentergate: refusal to %s not delivered", user.id, exc_info=True)
    raise ApplicationHandlerStop


def install(app):
    from telegram import Update
    from telegram.ext import TypeHandler
    app.add_handler(TypeHandler(Update, bot_gate), group=GATE_GROUP)
