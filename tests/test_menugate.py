"""MENUGATE (Khanh 29/11): /menu /clients /contacts /phone typed by someone who never did /start.

Before: each of them called db.get_or_create_broker and left an empty brokers row (status 'new', no
pronoun, no phone) and skipped the greeting. Now: no row is made by these commands; they run the /start
newcomer path (bot.cmd_start -> _onboard2_start: row + greeting + Anh/Chi question).
Real handlers: bot.cmd_menu, feat_clients.cmd_clients, bot.cmd_contacts, bot.cmd_phone, bot.cmd_start.
"""
import asyncio
import sqlite3

import pytest

import bot
import db
from core import config
from broker_clients import feat_clients

STRANGER = 880001


class _User:
    def __init__(self, uid):
        self.id = uid
        self.username = f"u{uid}"
        self.full_name = f"User {uid}"


class _Chat:
    def __init__(self, uid):
        self.id = uid


class _Msg:
    def __init__(self, out, uid):
        self._out = out
        self.chat = _Chat(uid)
        self.chat_id = uid
        self.from_user = _User(uid)

    async def reply_text(self, text, reply_markup=None, **kw):
        self._out.append({"text": text, "markup": reply_markup})
        return self


class _Update:
    def __init__(self, out, uid):
        self.message = _Msg(out, uid)
        self.callback_query = None
        self.effective_user = self.message.from_user
        self.effective_chat = self.message.chat
        self.effective_message = self.message


class _Bot:
    username = "truenest_test_bot"

    async def send_message(self, *a, **k):
        return None

    async def send_chat_action(self, *a, **k):
        return None


class _Ctx:
    def __init__(self, args=None):
        self.user_data = {}
        self.bot = _Bot()
        self.args = list(args or [])


@pytest.fixture
def env(tmp_path, monkeypatch):
    path = str(tmp_path / "menugate.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()

    async def _noop(*a, **k):
        return None
    monkeypatch.setattr(bot, "natural_delay", _noop)
    monkeypatch.setattr(feat_clients, "natural_delay", _noop)
    from account import feat_premium as _fp
    from listings import feat_listings as _fl
    monkeypatch.setattr(_fp, "natural_delay", _noop)
    monkeypatch.setattr(_fl, "natural_delay", _noop)
    return path


def _rows(path):
    con = sqlite3.connect(path)
    try:
        return con.execute("SELECT user_id, status, pronoun, phone FROM brokers").fetchall()
    finally:
        con.close()


def _run(handler, uid, args=None, ctx=None):
    out = []
    ctx = ctx or _Ctx(args)

    async def go():
        await handler(_Update(out, uid), ctx)
    asyncio.run(go())
    return out, ctx


def _buttons(entry):
    rows = getattr(entry.get("markup"), "inline_keyboard", None) or []
    return [(b.text, b.callback_data) for row in rows for b in row]


from account import feat_premium
from listings import feat_listings

COMMANDS = [("premium", lambda: feat_premium.cmd_premium), ("edit", lambda: feat_listings.cmd_edit),
            ("menu", lambda: bot.cmd_menu), ("clients", lambda: feat_clients.cmd_clients),
            ("contacts", lambda: bot.cmd_contacts), ("phone", lambda: bot.cmd_phone)]


@pytest.mark.parametrize("name,getter", COMMANDS)
def test_stranger_gets_start_greeting_not_an_empty_row(env, name, getter):
    out, ctx = _run(getter(), STRANGER)
    # bot.py _onboard2_start: greeting "Em là Daisy" + Anh/Chị buttons onboard2:pronoun:*
    assert len(out) == 1, out
    assert "Em là Daisy" in out[0]["text"]
    assert ("Anh", "onboard2:pronoun:anh") in _buttons(out[0])
    assert ("Chị", "onboard2:pronoun:chi") in _buttons(out[0])
    # the only row is the one /start's newcomer path makes (same as typing /start); nothing else
    assert [r[0] for r in _rows(env)] == [STRANGER]
    # no menu / list / phone prompt leaked ahead of the greeting
    assert ctx.user_data.get("editing_contact") is None
    assert ctx.user_data.get("active_text_flow") is None


def test_stranger_menu_equals_typing_start(env, tmp_path, monkeypatch):
    out_menu, _ = _run(bot.cmd_menu, STRANGER)
    # second DB for /start
    path2 = str(tmp_path / "second.db")
    monkeypatch.setattr(config, "DB_PATH", path2)
    monkeypatch.setenv("BOT_DB_PATH", path2)
    db.init_db()
    out_start, _ = _run(bot.cmd_start, STRANGER)
    assert out_menu[0]["text"] == out_start[0]["text"]
    assert _buttons(out_menu[0]) == _buttons(out_start[0])


def test_menu_with_argument_is_not_a_start_parameter(env):
    # "/menu photos_x" must not reach cmd_start's photos_ branch: still the greeting
    out, _ = _run(bot.cmd_menu, STRANGER, args=["photos_tg_1"])
    assert "Em là Daisy" in out[0]["text"]


def test_after_start_menu_is_normal(env):
    ctx = _Ctx()
    _run(bot.cmd_start, STRANGER, ctx=ctx)
    assert [r[0] for r in _rows(env)] == [STRANGER]
    out, _ = _run(bot.cmd_menu, STRANGER, ctx=ctx)
    # the normal menu: feat_menu.menu_text + main_menu_keyboard (not the greeting)
    from account import feat_menu
    assert out[0]["text"] == feat_menu.menu_text(STRANGER)
    assert "Em là Daisy" not in out[0]["text"]
    assert _buttons(out[0])


def test_registered_broker_phone_and_contacts_unchanged(env):
    db.get_or_create_broker(STRANGER, "u", "U")
    db.update_broker(STRANGER, pronoun="anh", phone="0905123456")
    out, ctx = _run(bot.cmd_phone, STRANGER)
    assert "0905123456" in out[0]["text"]
    assert ctx.user_data["editing_contact"] == "phone"
    out, _ = _run(bot.cmd_contacts, STRANGER)
    assert "Em là Daisy" not in out[0]["text"]
