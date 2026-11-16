"""RENTERMENU 16/11: the renter bot has a Menu button (opens the hub) and a command list in 5 languages."""
import asyncio
import types

import pytest
from telegram import MenuButtonWebApp

from core import config
from renter import feat_renter, renter_menu, renter_text


class FakeBot:
    def __init__(self, fail_commands=False):
        self.menu = []
        self.commands = {}
        self.fail_commands = fail_commands

    async def set_chat_menu_button(self, chat_id=None, menu_button=None, **kw):
        self.menu.append((chat_id, menu_button))

    async def set_my_commands(self, commands, scope=None, language_code=None, **kw):
        if self.fail_commands:
            raise RuntimeError("commands unavailable")
        self.commands[language_code] = [(c.command, c.description) for c in commands]


def _run(bot):
    asyncio.run(renter_menu.post_init(types.SimpleNamespace(bot=bot)))
    return bot


def test_menu_button_opens_the_renter_hub(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_URL", "https://mini.example")
    bot = _run(FakeBot())
    assert len(bot.menu) == 1
    chat_id, button = bot.menu[0]
    assert chat_id is None, "the default button for every chat"
    assert isinstance(button, MenuButtonWebApp)
    assert button.web_app.url == "https://mini.example/v2/me" and button.text == "Menu"


def test_commands_exist_for_all_five_languages_and_an_english_default():
    bot = _run(FakeBot())
    assert set(bot.commands) == {None, "en", "vi", "ru", "zh", "ko"}
    assert bot.commands[None] == bot.commands["en"], "the default is English"
    for lang in ("en", "vi", "ru", "zh", "ko"):
        names = [name for name, _ in bot.commands[lang]]
        assert names == ["start", "me"], lang
        assert all(description.strip() for _, description in bot.commands[lang]), lang
    assert len({tuple(d for _, d in bot.commands[l]) for l in ("en", "vi", "ru", "zh", "ko")}) == 5, "each is translated"


def test_one_failure_does_not_stop_the_other_and_is_logged(caplog):
    bot = _run(FakeBot(fail_commands=True))
    assert len(bot.menu) == 1, "the button is still set when commands fail"
    assert "Could not set the renter bot commands" in caplog.text


def test_build_application_registers_post_init_and_the_me_command(monkeypatch):
    app = feat_renter.build_application("1:test")
    assert app.post_init is renter_menu.post_init
    commands = {tuple(h.commands) for group in app.handlers.values() for h in group if hasattr(h, "commands")}
    assert ("me",) in commands and ("start",) in commands


@pytest.mark.parametrize("lang", ["en", "vi", "ru", "zh", "ko"])
def test_me_replies_with_a_button_that_opens_the_hub(monkeypatch, lang):
    monkeypatch.setattr(config, "WEBAPP_URL", "https://mini.example")
    sent = []

    class Message:
        async def reply_text(self, body, reply_markup=None, parse_mode=None):
            sent.append((body, reply_markup))

    update = types.SimpleNamespace(
        effective_chat=types.SimpleNamespace(type="private"), effective_message=Message(),
        effective_user=types.SimpleNamespace(id=424242, language_code=lang))
    monkeypatch.setattr(feat_renter, "_lang", lambda *a, **k: lang)
    monkeypatch.setattr(feat_renter, "_end_note_wait", lambda *a, **k: None)
    asyncio.run(feat_renter.on_me(update, types.SimpleNamespace(user_data={})))
    (body, markup), = sent
    button = markup.inline_keyboard[0][0]
    assert body == renter_text.hub_texts(lang)["hub_title"]
    assert button.web_app.url == "https://mini.example/v2/me" and button.text == renter_text.get("btn_hub", lang)
