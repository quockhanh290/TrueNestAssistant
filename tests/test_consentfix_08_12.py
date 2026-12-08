"""CONSENTFIX + GROUPGATE follow-ups (Khanh 08/12): handler groups, consent after /start, pronoun after consent,
Vietnamese-only group refusal, greeting when a broker joins the test group.

Run: python -m pytest tests/test_consentfix_08_12.py -q --timeout=120
"""
import asyncio
import os
import pathlib
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "consent"))

from consent_harness import (  # noqa: E402,F401
    NEWB, RecBot, flag_on, has_terms_button, make_ctx, message_update, prod, rw,
)


def _real_app():
    """The installers main() calls, in main()'s order, on a real Application."""
    import bot as bot_module
    from telegram.ext import Application
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    bot_module.install_outbound_group_gate(app)
    bot_module.install_group_gate(app)
    bot_module.install_flood_gate(app)
    bot_module.install_early_handlers(app)
    bot_module.install_consent_gate(app)
    return app


def test_a_type_handler_group_has_no_dead_handler_behind_it():
    """PTB runs only the first matching handler of a group; TypeHandler(Update) matches everything, so it must lead
    its group and nothing may sit behind it (PILOTBUG at -3 and HOTRO at -4 sat behind / ahead wrongly)."""
    from telegram import Update
    from telegram.ext import TypeHandler
    app = _real_app()
    for group, handlers in sorted(app.handlers.items()):
        for i, h in enumerate(handlers):
            # exact class: GuestHandler (a subclass) overrides check_update and matches guest updates only
            if type(h) is TypeHandler and h.type is Update:
                names = [getattr(x.callback, "__name__", str(x)) for x in handlers]
                assert i == 0 and len(handlers) == 1, (group, names)


async def _dispatch(app, update, ctx):
    """PTB's own rule, on the app's real handler table: per group (ascending) the first matching handler runs; an
    ApplicationHandlerStop ends the dispatch. Returns the callbacks that ran."""
    from telegram.ext import ApplicationHandlerStop
    ran = []
    try:
        for group in sorted(app.handlers):
            for h in app.handlers[group]:
                check = h.check_update(update)
                if check is None or check is False:
                    continue
                ctx.args = []
                ran.append(getattr(h.callback, "__name__", None) or getattr(h.callback, "_mock_name", "mock"))
                await h.callback(update, ctx)
                break
    except ApplicationHandlerStop:
        pass
    return ran


def _with_commands(app, start, menu):
    """main() registers the commands after the install_* calls (group 0)."""
    from telegram.ext import CommandHandler
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    return app


def _terms_button(call):
    return any("/v3/terms" in b.web_app.url for row in call["markup"].inline_keyboard for b in row if b.web_app)


def test_b_new_broker_start_gets_the_consent_sentence_and_button_not_cmd_start(rw):
    from account.consent_text import TEXTS
    from db import consent
    flag_on(rw)
    rw.clock.advance(3600)
    assert consent.state(NEWB) == "required"
    start, menu = AsyncMock(name="cmd_start"), AsyncMock(name="cmd_menu")
    app = _with_commands(_real_app(), start, menu)
    bot = RecBot()
    ran = asyncio.run(_dispatch(app, message_update(bot, NEWB, "/start"), make_ctx(bot)))
    start.assert_not_called()
    sends = bot.sends(NEWB)
    assert [c["text"] for c in sends] == [TEXTS["T-START"]["vi"]], (ran, [c["text"] for c in sends])
    assert _terms_button(sends[0])


def test_c_menu_before_consent_is_held_too(rw):
    from account.consent_text import TEXTS
    from consent_harness import new_broker
    new_broker(rw)
    start, menu = AsyncMock(name="cmd_start"), AsyncMock(name="cmd_menu")
    app = _with_commands(_real_app(), start, menu)
    bot = RecBot()
    asyncio.run(_dispatch(app, message_update(bot, NEWB, "/menu"), make_ctx(bot)))
    menu.assert_not_called()
    sends = bot.sends(NEWB)
    assert [c["text"] for c in sends] == [TEXTS["T-HOLD"]["vi"]]
    assert _terms_button(sends[0])


def test_d_both_drop_wait_functions_really_run_on_a_command(rw):
    from account import feat_hotro, feat_pilotbug
    start, menu = AsyncMock(name="cmd_start"), AsyncMock(name="cmd_menu")
    app = _with_commands(_real_app(), start, menu)
    bot = RecBot()
    with patch.object(feat_pilotbug, "drop_wait") as pb, patch.object(feat_hotro, "drop_wait") as hr:
        asyncio.run(_dispatch(app, message_update(bot, 77000300, "/menu"), make_ctx(bot)))
    assert pb.call_count == 1 and hr.call_count == 1
    menu.assert_called_once()


# ---- item 2: after agreeing, the pronoun question follows -------------------------------------------------------

def _outbox_tick(monkeypatch, bot):
    import types
    import bot as bot_module

    async def _noop(ctx):
        return None
    monkeypatch.setattr(bot_module.feat_match, "send_outbox_notifications", _noop)
    asyncio.run(bot_module._outbox_send_job(types.SimpleNamespace(bot=bot)))


def test_e_consent_ok_with_empty_pronoun_sends_thanks_then_the_existing_pronoun_question(rw, monkeypatch):
    from account.consent_text import TEXTS
    from consent_harness import new_broker
    from db import notify
    import bot as bot_module
    new_broker(rw)
    notify.queue_notification("consent_ok", payload={"broker_id": NEWB, "language_code": "vi"})
    bot = RecBot()
    _outbox_tick(monkeypatch, bot)
    sends = bot.sends(NEWB)
    assert [c["text"] for c in sends] == [TEXTS["T-THANKS"]["vi"], bot_module._onboard2_greeting(NEWB)[0]]
    assert "Em gọi anh hay chị ạ?" in sends[1]["text"]
    data = [b.callback_data for row in sends[1]["markup"].inline_keyboard for b in row]
    assert data == ["onboard2:pronoun:anh", "onboard2:pronoun:chi"]


def test_f_consent_ok_with_a_pronoun_already_chosen_keeps_the_old_behaviour(rw, monkeypatch):
    from account.consent_text import TEXTS
    from consent_harness import new_broker
    from db import notify
    import db as dbm
    new_broker(rw)
    dbm.update_broker(NEWB, pronoun="chị")
    notify.queue_notification("consent_ok", payload={"broker_id": NEWB, "language_code": "vi"})
    bot = RecBot()
    _outbox_tick(monkeypatch, bot)
    assert [c["text"] for c in bot.sends(NEWB)] == [TEXTS["T-THANKS"]["vi"]]
