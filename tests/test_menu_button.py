"""MENU-KB-1: legacy result screens use one route back to the v2 hub."""
import _layout  # reorg: topic dirs on sys.path
import asyncio
from pathlib import Path
import re

import bot
from account import feat_menu
from core import utils


class _Query:
    def __init__(self, data="menu:home"):
        self.data = data
        self.from_user = type("User", (), {"id": 1})()
        self.edits = []

    async def answer(self):
        return None

    async def edit_message_text(self, text, reply_markup=None, **_kwargs):
        self.edits.append((text, reply_markup))


class _Update:
    def __init__(self, data="menu:home"):
        self.callback_query = _Query(data)
        self.effective_chat = type("Chat", (), {"id": 1})()


def test_menu_button_keyboard_has_one_button():
    keyboard = utils.menu_button_keyboard().inline_keyboard
    assert len(keyboard) == len(keyboard[0]) == 1
    assert keyboard[0][0].text == "☰ Trang chính"


def test_menu_button_opens_the_same_menu_as_menu_renderer(monkeypatch):
    monkeypatch.setattr(feat_menu, "menu_text", lambda _uid: "from feat_menu")
    marker = object()
    monkeypatch.setattr(feat_menu, "main_menu_keyboard", lambda broker_id=None: marker)
    update = _Update()

    asyncio.run(bot.on_callback(update, type("Ctx", (), {"user_data": {}})()))

    assert update.callback_query.edits == [("from feat_menu", marker)]


def test_root_python_modules_do_not_use_legacy_menu_keyboard():
    root = Path(__file__).resolve().parents[1]
    sources = sorted(_layout.root_py(root, "*.py"))
    assert sources
    violations = [
        path.relative_to(root).as_posix() for path in sources
        if path.name != "utils.py"
        and re.search(r"\bMENU_KB\b", path.read_text(encoding="utf-8"))
    ]
    assert violations == []


def test_legacy_menu_callbacks_still_dispatch(monkeypatch):
    reached = []

    async def mark(name):
        reached.append(name)

    async def release(*_args, **_kwargs):
        return None

    async def no_hint(_update, _ctx, _data, run):
        await run()

    monkeypatch.setattr(bot, "_release_steps", release)
    monkeypatch.setattr(bot, "_maybe_show_hint", no_hint)
    monkeypatch.setattr(bot.feat_intake, "on_new_listing_prompt", lambda *_: mark("new"))
    monkeypatch.setattr(bot.feat_clients, "show_clients", lambda *_: mark("clients"))
    monkeypatch.setattr(bot.feat_write, "on_write_post_prompt", lambda *_: mark("write"))
    monkeypatch.setattr(bot.feat_viewings, "cmd_viewings_cb", lambda *_: mark("viewings"))
    # F11: readonly entitlement is owned by db.gate, so patch that shared seam.
    monkeypatch.setattr(bot.feat_premium.gate, "requires_tier_readonly", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(bot.feat_deals, "cmd_commission", lambda *_: mark("deals"))
    monkeypatch.setattr(bot.feat_templates, "tpl_list_cb", lambda *_: mark("templates"))
    monkeypatch.setattr(bot.feat_premium, "cmd_premium", lambda *_: mark("premium"))
    monkeypatch.setattr(bot, "show_profile", lambda *_: mark("profile"))
    monkeypatch.setattr(bot, "show_help", lambda *_: mark("help"))
    ctx = type("Ctx", (), {"user_data": {}})()
    callbacks = {
        "menu:new": "new", "menu:clients": "clients", "menu:write": "write",
        "menu:viewings": "viewings", "menu:deals": "deals",
        "menu:templates": "templates", "menu:premium": "premium",
        "menu:profile": "profile", "menu:help": "help",
    }

    for callback in callbacks:
        asyncio.run(bot.on_callback(_Update(callback), ctx))

    assert reached == list(callbacks.values())
