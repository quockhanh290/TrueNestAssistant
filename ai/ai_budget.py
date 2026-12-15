"""SEC3a: one ledger and one set of caps for every paid AI request (spec tests/acceptance/sec3/spec.md).

Every module that talks to the Anthropic API calls ``reserve`` right before the request (a blocked call must not
be sent) and ``settle`` right after it.  Caps: per account per Vietnam day, and one system-wide USD budget.
A failure of the ledger never raises out of this file: reserve fails closed, settle is silent.
"""
import contextlib
import contextvars
import datetime as dt
import json
import logging
import os
import threading
import time
import urllib.request

from core import config
from tgkit import admin_notify

log = logging.getLogger(__name__)

# model -> (USD per million input tokens, USD per million output tokens).  Haiku 5.5 list price, unchanged.
PRICES = {"claude-haiku-5-5": (0.10, 0.50)}

# AI3 (review bao mat 15/11): reserve giu cho gia xau nhat cua mot lan goi de cac loi goi dang chay cung
# tinh vao tran tong; settle ghi de bang gia that (tra lai phan thua). Xau nhat: dau vao cat 8000 ky tu
# (line_ai) + prompt he thong, dau ra max_tokens 2048 -> ~0,0018 USD o gia Haiku; lam tron len.
# Dong khong bao gio settle (tien trinh chet giua chung) giu nguyen gia nay: an toan ve phia chan.
RESERVE_USD = 0.002


def _reserve_usd():
    return RESERVE_USD

_VN = dt.timezone(dt.timedelta(hours=7))
_ACTOR = contextvars.ContextVar("ai_budget_actor", default=None)
# SECFIX15b M4: True while a call is counted for the OWNER of the thing (owner_context), not made by that person.
_ON_BEHALF = contextvars.ContextVar("ai_budget_on_behalf", default=False)
# SECFIX15b M4: set when a call was refused because the caller is muted/banned, so the web layer can answer with
# the account-blocked message instead of a misleading "AI cap reached" one. Cleared per request by set_actor.
_MUTED_HIT = contextvars.ContextVar("ai_budget_muted_hit", default=False)
_SHARE_TOKEN = contextvars.ContextVar("ai_budget_share_token", default=None)


# --- seams for tests ---------------------------------------------------------------------------------------
def _now():
    return time.time()


def _db():
    from db.core import connect
    return connect()


def _spawn(fn, *args):
    threading.Thread(target=fn, args=args, daemon=True).start()


def _deliver(role, chat_id, text):
    """Send one Telegram message synchronously (broker bot or renter bot). Never raises, never leaks the token."""
    try:
        if role == "renter":
            token = os.environ.get("RENTER_BOT_TOKEN", "").strip()
            if not token:
                try:
                    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    with open(os.path.join(base, "renter_token.txt"), encoding="utf-8") as fh:
                        token = fh.read().strip()
                except OSError:
                    token = ""
        else:
            token = (os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("BOT_TOKEN")
                     or getattr(config, "BOT_TOKEN", "") or "").strip()
        if not token:
            return False
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=json.dumps({"chat_id": int(chat_id), "text": text}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return bool(body.get("ok"))
    except Exception as exc:
        log.warning("ai_budget notice not delivered: %s", type(exc).__name__)
        return False


# --- prices ------------------------------------------------------------------------------------------------
def _num(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def cost_usd(model, input_tokens, output_tokens):
    price = PRICES.get(model)
    if price is None:
        price = max(PRICES.values(), key=lambda p: p[0] + p[1])
        log.warning("ai_budget: unknown model %r priced at the highest known rate", model)
    return (_num(input_tokens) * price[0] + _num(output_tokens) * price[1]) / 1e6


# --- who is calling ----------------------------------------------------------------------------------------
@contextlib.contextmanager
def acting_as(telegram_id, role, lang=None):
    token = _ACTOR.set((telegram_id, role, lang))
    try:
        yield
    finally:
        _ACTOR.reset(token)


def set_actor(telegram_id, role=None, lang=None):
    """Set the caller for the rest of this task/thread (one update handler task, one HTTP request thread).
    set_actor(None) clears it (no caller)."""
    _ACTOR.set(None if telegram_id is None else (telegram_id, role, lang))
    _MUTED_HIT.set(False)


def muted_hit():
    """True if an AI call in this request/task was refused because the caller is muted or banned (M4)."""
    return _MUTED_HIT.get()


def current_actor():
    return _ACTOR.get()


@contextlib.contextmanager
def owner_context(owner_id):
    """Count calls made without a caller for the owner of the thing being worked on (spec 3.1)."""
    if current_actor() is None and isinstance(owner_id, int) and owner_id > 0:
        token = _ON_BEHALF.set(True)
        try:
            with acting_as(owner_id, "broker"):
                yield
        finally:
            _ON_BEHALF.reset(token)
    else:
        yield


SHARE_ROLE = "share"


@contextlib.contextmanager
def share_context(token=None):
    """SECFIX15b M7 (Khanh 15/11): AI work started by a visitor of a public /s/ page goes to its own ledger
    (role 'share', no person): never charged to the listing owner (owner_context keeps an actor already set),
    capped at AI_SHARE_DAILY_USD a day inside the AI_DAILY_BUDGET_USD total."""
    actor_token = _ACTOR.set((None, SHARE_ROLE, None))
    share_token = _SHARE_TOKEN.set(token)
    try:
        yield
    finally:
        _SHARE_TOKEN.reset(share_token)
        _ACTOR.reset(actor_token)


def _exempt(telegram_id):
    if not isinstance(telegram_id, int) or isinstance(telegram_id, bool) or telegram_id <= 0:
        return False
    from db import gate
    admin = getattr(config, "ADMIN_TELEGRAM_ID", 0)
    return gate.is_unlimited(telegram_id) or (admin > 0 and telegram_id == admin)


# --- ledger ------------------------------------------------------------------------------------------------
def _day(ts=None):
    return dt.datetime.fromtimestamp(_now() if ts is None else ts, tz=_VN).date().isoformat()


def _migrate(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS ai_calls ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, actor_id INTEGER, role TEXT, module TEXT NOT NULL, "
        "model TEXT, called_at REAL NOT NULL, input_tokens INTEGER NOT NULL DEFAULT 0, "
        "output_tokens INTEGER NOT NULL DEFAULT 0, cost_usd REAL NOT NULL DEFAULT 0, "
        "ok INTEGER NOT NULL DEFAULT 1, vn_day TEXT NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ai_calls_day_actor ON ai_calls(vn_day, actor_id, role)")
    if "pool" not in {row[1] for row in conn.execute("PRAGMA table_info(ai_calls)")}:
        conn.execute("ALTER TABLE ai_calls ADD COLUMN pool TEXT")      # SECFIX15c: 'new' = new-broker pool
    if "share_token" not in {row[1] for row in conn.execute("PRAGMA table_info(ai_calls)")}:
        conn.execute("ALTER TABLE ai_calls ADD COLUMN share_token TEXT")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS ai_budget_notices ("
        "kind TEXT NOT NULL, target_id INTEGER NOT NULL, vn_day TEXT NOT NULL, "
        "PRIMARY KEY (kind, target_id, vn_day))")


def _setting(key, default, path=None):
    try:
        from db import settings
        value = settings.get(key, path=path)
        return default if value is None else value
    except Exception:
        log.warning("ai_budget: setting %s unreadable, using %r", key, default)
        return default


def daily_budget_usd(now=None, path=None, conn=None):
    """Effective system budget for the Vietnam day containing ``now``. ``conn``: reuse the caller's open
    connection for the read (a second connection would wait on the caller's own write lock)."""
    base = float(_setting("AI_DAILY_BUDGET_USD", 5.0, path=path))
    try:
        from db import ai_budget_overrides
        raised = ai_budget_overrides.cap_raised(now=_now() if now is None else now, path=path, _conn=conn)
        return base * 1.5 if raised else base
    except Exception:
        return base


def _is_new_broker(conn, tid):
    """SECFIX15c (Khanh 15/11): a broker with no COMPLETE listing yet draws from the small shared new-broker pool.
    Complete = passed the required-field check once (any status past 'draft' / 'pending_info'); a post still
    missing fields does not count, or one rental-looking junk post would lift the cap to 100."""
    if not isinstance(tid, int) or isinstance(tid, bool) or tid <= 0:
        return False
    row = conn.execute("SELECT 1 FROM tg_listings WHERE broker_id=? AND status NOT IN ('draft', 'pending_info')"
                       " LIMIT 1", (tid,)).fetchone()
    return row is None


def _new_pool(role, tid, exempt, conn):
    return (role == "broker" and not exempt and not _ON_BEHALF.get() and _is_new_broker(conn, tid))


def _cap_for(role):
    if role == "renter":
        return int(_setting("AI_RENTER_DAILY_CAP", 10))
    return int(_setting("AI_BROKER_DAILY_CAP", 100))


def _spent(conn, day):
    row = conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM ai_calls WHERE vn_day=?", (day,)).fetchone()
    return float(row[0] or 0)


def _resolve(actor):
    ctx = current_actor()
    if actor is not None:
        tid, role = actor[0], actor[1]
        lang = ctx[2] if ctx and ctx[0] == tid else None
        return tid, role, lang
    if ctx:
        return ctx[0], ctx[1], ctx[2]
    return None, None, None


def _claim(conn, kind, target_id, day):
    cur = conn.execute("INSERT OR IGNORE INTO ai_budget_notices (kind, target_id, vn_day) VALUES (?,?,?)",
                       (kind, int(target_id), day))
    return cur.rowcount == 1


def _send(role, chat_id, text):
    def run():
        try:
            _deliver(role, chat_id, text)
        except Exception as exc:
            log.warning("ai_budget notice failed: %s", type(exc).__name__)
    try:
        _spawn(run)
    except Exception as exc:
        log.warning("ai_budget notice not started: %s", type(exc).__name__)


def _notices(items):
    from ai.ai_budget_text import text
    for role, chat_id, key, lang, slots in items:
        try:
            message = text(key, lang, **slots)
            if (config.is_admin(chat_id) and key in ("admin_warn", "admin_cap")
                    and os.environ.get("OPS_BOT_TOKEN", "").strip()):
                _spawn(admin_notify.send_sync, message)
            else:
                _send(role, chat_id, message)
        except Exception as exc:
            log.warning("ai_budget notice text failed: %s", type(exc).__name__)


def _check(conn, tid, role, day):
    """None | a reason code (no business writes)."""
    exempt = _exempt(tid)
    from db import ai_budget_overrides
    now = _now()
    if not exempt and isinstance(tid, int) and tid > 0 and ai_budget_overrides.ai_locked(tid, now=now, _conn=conn):
        return "locked"
    if role == SHARE_ROLE and ai_budget_overrides.share_disabled(_SHARE_TOKEN.get(), now=now, _conn=conn):
        return "share_off"
    if role == "broker" and not exempt and not _ON_BEHALF.get() and _broker_blocked(tid):
        return "muted"
    if not exempt:
        budget = daily_budget_usd(now=now, conn=conn)
        if _spent(conn, day) >= budget:
            return "system"
    if role == "renter" and not exempt:
        pool_usd = float(_setting("AI_RENTER_DAILY_USD", 1.5))
        row = conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM ai_calls WHERE vn_day=? AND role='renter'",
                           (day,)).fetchone()
        if float(row[0] or 0) >= pool_usd:
            return "renter_pool"
    if role == SHARE_ROLE:
        share_cap = float(_setting("AI_SHARE_DAILY_USD", 1.0))
        row = conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM ai_calls WHERE vn_day=? AND role=?",
                           (day, SHARE_ROLE)).fetchone()
        if float(row[0] or 0) >= share_cap:
            return "share"
    new = _new_pool(role, tid, exempt, conn)
    if new:
        pool_cap = float(_setting("AI_NEW_BROKER_DAILY_USD", 1.0))
        row = conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM ai_calls WHERE vn_day=? AND pool='new'",
                           (day,)).fetchone()
        if float(row[0] or 0) >= pool_cap:
            return "new"
    if tid is not None and not exempt:
        # AIGATE 15/12: the secretary's first-message reading (sec_intent) has its own count (200 a day, db.secretary_auto)
        # and does not use up the broker's general count of AI calls
        n = conn.execute("SELECT COUNT(*) FROM ai_calls WHERE actor_id=? AND role=? AND vn_day=? AND module<>?",
                         (tid, role, day, "sec_intent")).fetchone()[0]
        cap = int(_setting("AI_NEW_BROKER_DAILY_CAP", 30)) if new else _cap_for(role)
        if n >= cap:
            return "new" if new else "user"
    return None


def _broker_blocked(tid):
    """SECFIX15b M4 (decision 10/11 #9): a muted or banned broker gets no AI anywhere (bot = mini app).
    Same check the bot uses (db.spam.is_muted_or_banned); an error here propagates and the caller blocks."""
    if not isinstance(tid, int) or isinstance(tid, bool) or tid <= 0:
        return False
    from db import spam
    return bool(spam.is_muted_or_banned(tid)[0])


def _block_notices(conn, reason, tid, role, lang, day):
    out = []
    if reason in ("locked", "share_off"):
        return out
    if reason == "muted":
        _MUTED_HIT.set(True)
        return out          # the broker was already told about the mute; no "AI cap" notice on top
    # reason "new" (new-broker own cap or the shared new pool) falls through: the broker gets the
    # existing broker_cap sentence once a day (Khanh 03/12; replaces the SECFIX15c silence)
    if reason == "share":
        log.info("ai_budget: /s/ visitor ledger reached its daily cap; pages show the Vietnamese original")
        return out
    if reason == "renter_pool":
        log.info("ai_budget: renter pool reached its daily cap; renters read with the standard reader")
    if tid is not None and role in ("broker", "renter"):
        if _claim(conn, "user", tid, day):
            if role == "renter":
                key = "renter_system" if reason in ("system", "renter_pool") else "renter_cap"
            else:
                key = "broker_cap"
            out.append((role, tid, key,
                        lang or ("en" if role == "renter" else "vi"), {}))
    admin = getattr(config, "ADMIN_TELEGRAM_ID", 0)
    if reason == "system" and admin > 0 and _claim(conn, "admin_cap", admin, day):
        out.append(("broker", admin, "admin_cap", "vi",
                    {"budget": "%.2f" % daily_budget_usd(now=_now(), conn=conn)}))
    return out


def reserve(module, *, actor=None):
    """Write one ledger row BEFORE the request. Returns a ticket, or None = blocked (do not send)."""
    conn = None
    try:
        tid, role, lang = _resolve(actor)
        conn = _db()
        conn.execute("BEGIN IMMEDIATE")
        _migrate(conn)
        ts = _now()
        day = _day(ts)
        reason = _check(conn, tid, role, day)
        if reason:
            out = _block_notices(conn, reason, tid, role, lang, day)
            conn.commit()
            _notices(out)
            if role == "broker":    # PILOTLOG 06/12: a broker's AI call refused by a cap (record_error never raises)
                from db import pilot_log
                pilot_log.record_error("ai", broker_id=tid, step=str(module), kind="blocked_" + str(reason))
            return None
        pool = "new" if _new_pool(role, tid, _exempt(tid), conn) else None
        cur = conn.execute(
            "INSERT INTO ai_calls (actor_id, role, module, called_at, vn_day, cost_usd, pool, share_token) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (tid, role, module, ts, day, float(_reserve_usd()), pool,
             _SHARE_TOKEN.get() if role == SHARE_ROLE else None))
        conn.commit()
        return (cur.lastrowid, day)
    except Exception as exc:
        log.warning("ai_budget reserve failed, blocking the call: %s", type(exc).__name__)
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def settle(ticket, model, input_tokens, output_tokens, ok=True):
    """Fill in the cost of a reserved call; checks the 80 % warning. Never raises."""
    if ticket is None:
        return 0
    try:
        cost = cost_usd(model, input_tokens, output_tokens)
    except Exception:
        cost = 0
    conn = None
    try:
        conn = _db()
        conn.execute("BEGIN IMMEDIATE")
        _migrate(conn)
        row_id, day = ticket
        conn.execute(
            "UPDATE ai_calls SET model=?, input_tokens=?, output_tokens=?, cost_usd=?, ok=? WHERE id=?",
            (model, int(_num(input_tokens)), int(_num(output_tokens)), cost, 1 if ok else 0, row_id))
        out = []
        budget = daily_budget_usd(now=_now(), conn=conn)
        admin = getattr(config, "ADMIN_TELEGRAM_ID", 0)
        if budget > 0 and admin > 0:
            spent = _spent(conn, day)
            if spent >= 0.8 * budget and _claim(conn, "admin_warn", admin, day):
                out.append(("broker", admin, "admin_warn", "vi",
                            {"spent": "%.2f" % spent, "budget": "%.2f" % budget}))
        conn.commit()
        _notices(out)
    except Exception as exc:
        log.warning("ai_budget settle failed: %s", type(exc).__name__)
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    return cost


def blocked_reason(actor=None, notify=False):
    """None | 'user' | 'system'. Reads only (``notify`` also sends the once-a-day notice). Errors count as blocked."""
    conn = None
    try:
        tid, role, lang = _resolve(actor)
        conn = _db()
        if notify:
            conn.execute("BEGIN IMMEDIATE")
        _migrate(conn)
        day = _day()
        reason = _check(conn, tid, role, day)
        out = _block_notices(conn, reason, tid, role, lang, day) if (reason and notify) else []
        if notify:
            conn.commit()
        _notices(out)
        return reason
    except Exception as exc:
        log.warning("ai_budget blocked_reason failed: %s", type(exc).__name__)
        return "system"
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def calls_today(telegram_id=None, role=None, module=None):
    sql, args = "SELECT COUNT(*) FROM ai_calls WHERE vn_day=?", [_day()]
    for column, value in (("actor_id", telegram_id), ("role", role), ("module", module)):
        if value is not None:
            sql += f" AND {column}=?"
            args.append(value)
    conn = _db()
    try:
        _migrate(conn)
        return int(conn.execute(sql, args).fetchone()[0])
    finally:
        conn.close()


def spent_today_usd():
    conn = _db()
    try:
        _migrate(conn)
        return _spent(conn, _day())
    finally:
        conn.close()
