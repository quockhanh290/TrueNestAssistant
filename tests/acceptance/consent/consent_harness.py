"""CONSENTGATE harness (Khanh 04/12/2026). Spec: docs/design/consent-gate-spec-2026-12-04.md

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

World: the CB3 world (temporary SQLite, fixed clock Tue 3/11/2026 08:00 VN, real HTTP server signed with the broker bot
token, sample brokers Linh L, Tuan T, Mai M, Hung H, ADMIN = config.ADMIN_TELEGRAM_ID). New product modules are reached
only through prod(): a missing module is an AssertionError in that test, never an ImportError at collection.

CONTRACT fixed by these tests where the spec leaves a name open (read this before coding):
- flag: a row CONSENT_GATE_ENABLED in the settings table. flag_on() writes the JSON text `true` (the form
  db.settings.set stores for a bool) and empties the db.settings cache; flag off = no row. db.consent.enabled()
  must read it (registering the key in db.settings.REGISTRY as a bool is fine, so is reading the raw row).
- account.consent_gate.gate(update, context): the coroutine bot.py registers as the TypeHandler(Update) callback.
  It answers with update.effective_message.reply_text(...) / context.bot.send_message(...) / query.answer(...);
  the fake bot below records all three the same way.
- account.consent_text.TEXTS: {code: {"vi": str, "en": str}} for the bot sentences of spec section 8, codes
  "T-START", "T-HOLD", "T-HOLD-SHORT", "T-BRIDGE", "T-GRACE-DM", "T-THANKS" and "BTN" (the row «Nút»).
- mini app sentences (T-SUM, T-CHK1, T-CHK2, T-GRACE, T-GRACE-ROW, «Nút đáy»): the vi sentence is a key of
  webapp.broker_text.EN with the en sentence as its value (that table generates i18n-en.js), and the vi sentence is
  written in a webapp/static/v3/*.js page. A placeholder may be renamed ({dd/mm} -> {date}); nothing else may change.
"""
import asyncio
import json
import pathlib
import re
import sqlite3
import sys
import types
from contextlib import closing

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("cb3", "compare", "reqedit", "cb2b", "cb2a"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cb3_harness import H, L, M, NAMES, T, T0, app, prod, rw, vn_ts  # noqa: E402,F401
from cb2a_harness import ADMIN, DAY, HOUR, ROOT  # noqa: E402,F401
from compare_harness import BROKER_TOKEN  # noqa: E402,F401

# Load the product modules that may hold a clock NOW, at collection (see feeblock_harness): a module first imported
# inside a test would keep that test's frozen clock. Missing today: ignored here, red inside the tests.
for _name in ("db.consent", "account.consent_text", "account.legal_docs", "account.consent_gate",
              "intake.feat_bridge"):
    try:
        __import__(_name)
    except ImportError:
        pass

SPEC = ROOT / "docs" / "design" / "consent-gate-spec-2026-12-04.md"
LEGAL = ROOT / "docs" / "legal" / "current"
FLAG = "CONSENT_GATE_ENABLED"
NEWB = 77000201          # a broker who first writes after the rule is on
STRANGER = 77000202      # a Telegram user with no brokers row at all


# ---- the product modules ----------------------------------------------------------------------------------------

def consent():
    return prod("db.consent")


def need_fn(mod, name):
    fn = getattr(mod, name, None)
    assert callable(fn), f"{mod.__name__}.{name} is missing"
    return fn


def versions():
    mod = consent()
    return mod.TOS_VERSION, mod.PRIVACY_VERSION


def accept(uid, tos=None, privacy=None, **kw):
    t, p = versions()
    return need_fn(consent(), "accept")(uid, tos or t, privacy or p, **kw)


def state(uid, **kw):
    return need_fn(consent(), "state")(uid, **kw)


# ---- the flag ---------------------------------------------------------------------------------------------------

def _clear_settings_cache():
    from db import settings
    cache = getattr(settings, "_cache", None)
    if isinstance(cache, dict):
        cache.clear()


def flag_on(rw):
    rw.mp.delenv(FLAG, raising=False)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, "
                     "updated_at REAL NOT NULL, updated_by INTEGER NOT NULL)")
        conn.execute("INSERT INTO settings (key, value, updated_at, updated_by) VALUES (?, 'true', ?, ?) "
                     "ON CONFLICT(key) DO UPDATE SET value='true'", (FLAG, rw.clock.t, ADMIN))
        conn.commit()
    _clear_settings_cache()


def flag_off(rw):
    rw.mp.delenv(FLAG, raising=False)
    with closing(sqlite3.connect(rw.path)) as conn:
        try:
            conn.execute("DELETE FROM settings WHERE key=?", (FLAG,))
            conn.commit()
        except sqlite3.OperationalError:
            pass
    _clear_settings_cache()


def mark_rows(rw):
    """ops_counters rows of the consent rule mark (none when the table does not exist)."""
    try:
        return rw.q("SELECT * FROM ops_counters WHERE name='consent_rule'")
    except sqlite3.OperationalError:
        return []


def rule_on(rw):
    """Switch the flag on and set the mark at the clock; returns the mark."""
    flag_on(rw)
    since = need_fn(consent(), "rule_since")()
    assert since is not None, "rule_since() is None with the flag on"
    return since


def new_broker(rw, uid=NEWB):
    """The rule is on (mark = now), then one hour later this broker appears: he must agree first."""
    rule_on(rw)
    rw.clock.advance(HOUR)
    rw.named_broker(uid, name="Broker Mới")
    return uid


def old_broker(rw, uid=L):
    """The broker exists, then a day later the rule is switched on: 7 days of grace from the mark."""
    rw.named_broker(uid)
    rw.clock.advance(DAY)
    return rule_on(rw)


def count(rw, table, where="1=1", *args):
    try:
        return rw.q(f"SELECT COUNT(*) AS n FROM {table} WHERE {where}", *args)[0]["n"]
    except sqlite3.OperationalError:
        return 0


# ---- spec section 8, read from the spec file ---------------------------------------------------------------------

def spec_sentences():
    """{code: (vi, en)} from the table of section 8 of the spec (so changing a sentence = spec + code only)."""
    text = SPEC.read_text(encoding="utf-8").replace("\r\n", "\n")
    part = text.split("## 8.", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in part.splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("|---") or line.startswith("| Mã"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == 3:
            rows[cells[0]] = (cells[1], cells[2])
    missing = (set(BOT_CODES) | set(MINI_CODES)) - set(rows)
    assert not missing, f"harness: spec section 8 has no row {missing}"
    return rows


BOT_CODES = {"T-START": "T-START", "T-HOLD": "T-HOLD", "T-HOLD-SHORT": "T-HOLD-SHORT", "T-BRIDGE": "T-BRIDGE",
             "T-GRACE-DM": "T-GRACE-DM", "T-THANKS": "T-THANKS", "Nút": "BTN"}
MINI_CODES = ("T-SUM", "T-CHK1", "T-CHK2", "T-GRACE", "T-GRACE-ROW", "Nút đáy")


def norm(text):
    """Placeholders compare by position only: {dd/mm}, {date}, {d} are all {}."""
    return re.sub(r"\{[^{}]*\}", "{}", text or "")


def spec_vi(code):
    return spec_sentences()[code][0]


# ---- a fake Telegram: real PTB Update objects, a bot that records every call ------------------------------------

class RecBot:
    """Any awaited bot method is recorded as {"method", "chat_id", "text", "markup", "kw"}."""

    defaults = None          # PTB reads bot.defaults while building Update objects
    username = "TrueNestTestBot"
    id = 111111

    def __init__(self):
        self.calls = []
        self._ids = iter(range(1000, 10**6))

    def _record(self, name, kw):
        self.calls.append({"method": name, "chat_id": kw.get("chat_id"), "text": kw.get("text") or "",
                           "markup": kw.get("reply_markup"), "kw": kw})
        sent = types.SimpleNamespace(message_id=next(self._ids), photo=None, media_group_id=None,
                                     chat_id=kw.get("chat_id"))
        return sent

    async def send_message(self, chat_id=None, text=None, **kw):
        return self._record("send_message", dict(kw, chat_id=chat_id, text=text))

    async def answer_callback_query(self, callback_query_id=None, text=None, **kw):
        return self._record("answer_callback_query", dict(kw, text=text))

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        async def _rec(*a, **kw):
            return self._record(name, kw)
        return _rec

    # helpers
    def sends(self, chat_id=None):
        return [c for c in self.calls if c["method"] == "send_message"
                and (chat_id is None or c["chat_id"] == chat_id)]

    def answers(self):
        return [c for c in self.calls if c["method"] == "answer_callback_query"]


_UPDATE_IDS = iter(range(500_000, 10**7))


def _user(uid, code="vi", username="ann_tg"):
    return {"id": uid, "is_bot": False, "first_name": "Ann", "username": username, "language_code": code}


def message_update(bot, uid, text=None, photo=False, chat_type="private", code="vi", chat_id=None):
    from telegram import Update
    msg = {"message_id": next(_UPDATE_IDS), "date": int(T0),
           "chat": {"id": chat_id if chat_id is not None else uid, "type": chat_type, "first_name": "Ann"},
           "from": _user(uid, code)}
    if text is not None and str(text).startswith("/"):
        msg["text"] = text
        msg["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]
    elif photo:
        msg["photo"] = [{"file_id": "f1", "file_unique_id": "u1", "width": 90, "height": 90}]
        if text:
            msg["caption"] = text
    else:
        msg["text"] = text or "Cho thuê căn hộ 2PN Sơn Trà 12 triệu"
    return Update.de_json({"update_id": next(_UPDATE_IDS), "message": msg}, bot)


def callback_update(bot, uid, data="menu", code="vi"):
    from telegram import Update
    return Update.de_json({"update_id": next(_UPDATE_IDS), "callback_query": {
        "id": "cq1", "chat_instance": "ci", "data": data, "from": _user(uid, code),
        "message": {"message_id": 7, "date": int(T0), "chat": {"id": uid, "type": "private", "first_name": "Ann"},
                    "from": {"id": 111111, "is_bot": True, "first_name": "Daisy"}, "text": "menu"}}}, bot)


def make_ctx(bot):
    return types.SimpleNamespace(bot=bot, user_data={}, chat_data={}, bot_data={}, application=None, args=[],
                                 job_queue=None)


def run_gate(update, bot):
    """(stopped, bot). stopped = the gate raised ApplicationHandlerStop."""
    from telegram.ext import ApplicationHandlerStop
    gate = need_fn(prod("account.consent_gate"), "gate")
    try:
        asyncio.run(gate(update, make_ctx(bot)))
    except ApplicationHandlerStop:
        return True
    return False


def web_buttons(markup):
    if markup is None:
        return []
    rows = getattr(markup, "inline_keyboard", None) or getattr(markup, "keyboard", None) or []
    return [b for row in rows for b in row if getattr(b, "web_app", None)]


def has_terms_button(call):
    want = spec_sentences()["Nút"][0]
    return any(b.text == want and "/v3/terms" in b.web_app.url for b in web_buttons(call["markup"]))


def legal_hash(text):
    import hashlib
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)
