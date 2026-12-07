"""MENUFIX items 1 + 2 (Khanh 10/11): the broker bot's Telegram command menu is exactly six commands
/menu, /clients, /viewings, /premium, /thongbao, /help (in that order); /start keeps working but is not in
the menu; every command handler that exists on main stays registered; the "Lệnh: ..." line of /help names
the same six commands, read from ONE shared constant (spec section 1-2: feat_menu.MENU_COMMANDS).

Today: feat_menu.py:88-93 sends start/menu/thongbao/help; bot.py:178 says /menu · /clients · /viewings · /premium.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Real paths (R7): feat_menu.post_init with a fake Bot (same double as tests/test_bot_menu.py:132), bot.main()
with a fake Application that records CommandHandler names (same double as tests/test_high_fixes.py:377),
and the real /help handler bot.cmd_help with fake Update objects.
"""
import asyncio
import re

import pytest
from telegram import MenuButtonWebApp
from telegram.ext import CommandHandler

import bot
from core import config
from account import feat_menu
from mf_harness import OWNER, Harness

# Khanh 10/11 item 1: exactly these six, this order. Khanh 27/11 (popup, PILOTPREP): nine, adds linkzalo,
# linkwhatsapp, macdinh after viewings and puts thongbao before premium.
MENU = ["menu", "clients", "viewings", "linkzalo", "linkwhatsapp", "macdinh", "thongbao", "premium", "help", "hotro"]  # HOTRO 07/12: /baoloi là tên khác, không trong menu

# Every CommandHandler bot.main() registers on main ca4141a (bot.py:2012-2038), counted by reading the file.
HANDLERS_ON_MAIN = {
    "start", "menu", "help", "contacts", "phone", "edit", "clients", "viewings", "templates",
    "commission", "premium", "approve", "testtier", "pilotmode", "matchstats", "metrics", "deallog",
    "baocao", "shares", "skip", "huy", "thongbao", "moi",
}
NOT_IN_MENU = {"start", "approve", "testtier", "pilotmode", "metrics", "deallog", "baocao", "skip", "huy"}


class _FakeBot:
    def __init__(self):
        self.commands = None
        self.menu_button = None

    async def set_my_commands(self, commands, scope=None, language_code=None, **kw):
        self.commands = list(commands)

    async def set_chat_menu_button(self, chat_id=None, menu_button=None, **kw):
        self.menu_button = menu_button


def _menu_sent():
    class App:
        bot = _FakeBot()
    asyncio.run(feat_menu.post_init(App()))
    return App.bot


def _menu_constant():
    cmds = getattr(feat_menu, "MENU_COMMANDS", None)
    assert cmds is not None, "feat_menu.MENU_COMMANDS (one shared menu constant, spec 1.1) does not exist"
    return [(str(c), str(d)) for c, d in cmds]


def _registered_commands(monkeypatch):
    names = []

    class FakeJobQueue:
        def __getattr__(self, _name):
            return lambda *a, **k: None

    class FakeApp:
        job_queue = FakeJobQueue()

        def add_handler(self, handler, *a, **k):
            if isinstance(handler, CommandHandler):
                names.extend(sorted(handler.commands))

        def add_error_handler(self, *a, **k):
            pass

        def run_polling(self, *a, **k):
            pass

    class FakeBuilder:
        def token(self, *_):
            return self

        def build(self):
            return FakeApp()

    class FakeApplication:
        @staticmethod
        def builder():
            return FakeBuilder()

    monkeypatch.setattr(bot, "Application", FakeApplication)
    monkeypatch.setattr(bot, "_single_instance_lock", lambda: None)
    monkeypatch.setattr(config, "BOT_TOKEN", "x")
    bot.main()
    return names


def test_mf1_menu_is_exactly_the_six_commands_in_order():
    # blocks: M1.1 keep "start" in the command list; M1.2 drop /clients (or any of the six).
    sent = _menu_sent()
    assert [c.command for c in sent.commands] == MENU


def test_mf1_menu_is_sent_from_the_shared_constant():
    # blocks: M1.3 post_init types its own list instead of reading MENU_COMMANDS (two sources drift).
    sent = _menu_sent()
    pairs = _menu_constant()
    assert [(c.command, c.description) for c in sent.commands] == pairs
    for command, desc in pairs:
        # Telegram BotCommand limits: 1-32 chars [a-z0-9_]; description 1-256 chars (core.telegram.org/bots/api#botcommand)
        assert re.fullmatch(r"[a-z0-9_]{1,32}", command), command
        assert 1 <= len(desc.strip()) <= 256, desc
    assert len({d for _, d in pairs}) == len(pairs), "two menu rows share one description"


def test_mf1_menu_button_still_opens_the_mini_app():
    # must-stay (green on main): the chat menu button (feat_menu.py:99-101) is unchanged.
    sent = _menu_sent()
    assert isinstance(sent.menu_button, MenuButtonWebApp)
    # V3CUT 27/11 (Khanh chuyển v3 qua công tắc WEBAPP_UI): đuôi theo công tắc, không cứng /v2/
    assert sent.menu_button.web_app.url.endswith("/%s/" % (config.WEBAPP_UI if config.WEBAPP_UI in ("v2", "v3") else "v2"))


def test_mf1_every_menu_command_has_a_handler_and_no_handler_is_removed(monkeypatch, tmp_path):
    # blocks: M1.4 remove a handler (e.g. /start or /skip) while trimming the menu; a menu entry with no handler.
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "mf1.db"))
    monkeypatch.setenv("BOT_DB_PATH", str(tmp_path / "mf1.db"))
    registered = set(_registered_commands(monkeypatch))
    assert HANDLERS_ON_MAIN <= registered, sorted(HANDLERS_ON_MAIN - registered)
    assert set(MENU) <= registered, sorted(set(MENU) - registered)


def test_mf1_admin_flow_and_start_commands_stay_out_of_the_menu():
    # edge (owner item 1): /start, admin/test and flow commands never enter the menu.
    # blocks: M1.5 add all registered handlers to the menu.
    sent = _menu_sent()
    assert not ({c.command for c in sent.commands} & NOT_IN_MENU)


# ---------------------------------------------------------------- /help and /start
@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _run_command(h, handler, text):
    from gd_harness import FakeChat, FakeMessage, FakeUpdate, FakeUser
    cursor = len(h.outbox)
    msg = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text=text)

    async def go():
        await handler(FakeUpdate(message=msg), h.ctx(OWNER))
        await h._drain()
    asyncio.run(go())
    return [e for e in h.outbox[cursor:] if e.get("chat_id") == OWNER]


def _commands_named(text):
    return re.findall(r"/([a-z0-9_]+)", text)


def test_mf2_help_command_line_matches_the_menu(h):
    # bot.py:178 today: "Lệnh: /menu · /clients · /viewings · /premium" (4 of the 6).
    # blocks: M2.1 HELP_TEXT keeps its own typed list; M2.2 the line drops /thongbao or /help.
    out = _run_command(h, bot.cmd_help, "/help")
    assert out, "no /help reply"
    text = out[0].get("text") or ""
    line = [ln for ln in text.splitlines() if ln.strip().startswith("Lệnh:")]
    assert len(line) == 1, text
    assert _commands_named(line[0]) == [c for c, _ in _menu_constant()], line[0]


def test_mf2_help_line_follows_the_constant_not_a_typed_copy(h, monkeypatch):
    # blocks: M2.1 (a typed copy that happens to match today's six would pass the test above).
    # Changing the one constant must change the help line too (one source, Khanh item 2).
    pairs = _menu_constant()
    monkeypatch.setattr(feat_menu, "MENU_COMMANDS", list(reversed(pairs)))
    out = _run_command(h, bot.cmd_help, "/help")
    text = out[0].get("text") or ""
    line = [ln for ln in text.splitlines() if ln.strip().startswith("Lệnh:")]
    assert len(line) == 1 and _commands_named(line[0]) == [c for c, _ in reversed(pairs)], text


def _keyboard(entry):
    rows = getattr(entry.get("markup"), "inline_keyboard", None) or []
    return [(b.text, getattr(b, "callback_data", None), getattr(getattr(b, "web_app", None), "url", None))
            for row in rows for b in row]


def test_mf1_start_and_menu_still_give_the_same_menu(h):
    # must-stay (green on main, owner item 1): /start (registered broker) and /menu show the same keyboard
    # (bot.py:228-231 and :350-351). blocks: a /start that stops answering once it leaves the menu.
    start = _run_command(h, bot.cmd_start, "/start")
    menu = _run_command(h, bot.cmd_menu, "/menu")
    assert start and menu
    assert _keyboard(start[0]) and _keyboard(start[0]) == _keyboard(menu[0])
    assert feat_menu.menu_text(OWNER) in (start[0].get("text") or "")
